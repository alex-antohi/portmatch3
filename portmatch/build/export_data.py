#!/usr/bin/env python3
"""Export the data sets of a shop: the FE is built from these files only (L129). A BE service, mimicked; contracts in levers/data/schema/.

  python -m portmatch.build.export_data <build dir>   -> <build dir>/data/{products,inference,pairs}.json (+ review_queue.json refreshed)

products.json : every product with its role and the value of every port of its role, each with its SOURCE:
                page (where: spec / title / desc) · inferred (rule, agreement) · owner (answered review item) · missing (asked in the review queue)
inference.json: the inference rules tried on THIS shop, accepted or rejected with their agreement, and what they filled
ports and matches are not files: build/views.py computes them (`views.ports`, `views.matches`) from these files.
pairs.json    : product × product ports (pack.port_pairs), grouped by the shared value
"""
import argparse, json, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
from portmatch import paths
from portmatch.build import ports as PORTS, infer as INFER, learn_keys as LEARN
from portmatch.build.map_attrs import cut_within, final_veto, shape_apply
from portmatch.build.views import engine_set   # moved: the name stays here for measure/golden.py
from portmatch.ids import key
from portmatch.review import review_queue as R
from portmatch.ai import key_map as KEYMAP, claude_read as CR
SCHEMA = paths.SCHEMA
known = INFER.known


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def validate(name, obj):
    """raise when obj breaks its contract (schema/<name>.schema.json)"""
    import jsonschema
    jsonschema.validate(obj, json.loads((SCHEMA / ('%s.schema.json' % name)).read_text(encoding='utf-8')))


def port_values_optional(pv, pack):
    """v20.17 (L139): a port listed in pack `port_optional` exists only when the page writes it (a list of accepted bolt threads): absent = not_applicable, never «missing»"""
    for a in pack.get('port_optional') or []:
        if a in pv and pv[a]['source'] == 'missing':
            pv[a] = {'value': None, 'source': 'not_applicable', 'why': 'optional port: the page writes no list'}
    return pv


def port_values_one_port(pv, pack):
    """class G10m (beads): several readers of ONE port (pack `attr_synonyms[a].port`: «hole_mm» and «hole_range» both read the hole; «rec_needle»
    and «rec_needle1») are ONE port value. When a reader has the value, the empty readers are not_applicable; when none has it, only the first
    reader stays «missing» (asked once in the review queue, counted once in the data score)."""
    syn = pack.get('attr_synonyms') or {}; groups = {}
    for a in pv:
        groups.setdefault((syn.get(a) or {}).get('port') or a, []).append(a)
    for port, attrs in groups.items():
        if len(attrs) < 2: continue
        have = [a for a in attrs if pv[a]['source'] not in ('missing', 'not_applicable')]
        empty = [a for a in attrs if pv[a]['source'] == 'missing']   # an optional reader is already not_applicable: it must not hide the port
        keep = (have or empty or attrs)[0]
        for a in attrs:
            if a != keep and pv[a]['source'] == 'missing':
                pv[a] = {'value': None, 'source': 'not_applicable', 'why': 'the port %s is read as %s' % (port, keep)}
    return pv


def ai_value(entry, value, quote):
    """an ai_read value in the pack's value shape, as map_attrs gives a page value of the same port ({k, q} / {v, q} with the checked quote);
    a list port (`multi`) holds a list of keys. A range port holds [lo, hi], or [n] when the page states one number: [n] is the range n-n
    (never wider than the quote says), or nothing when the pack sets `ai_single: "none"` on the entry. An old reading of a range port (one
    bare number, asked as «a number» before 2026-12-11) gives nothing: the port stays missing and is asked again as a range. -> None = no value"""
    if entry.get('type') == 'range':
        if not isinstance(value, list) or not value or (len(value) == 1 and entry.get('ai_single') == 'none'): return None
        lo, hi = value[0], value[-1]
        return shape_apply(entry, [lo, hi], quote, {'$lo': lo, '$hi': hi})
    return shape_apply(entry, [value] if entry.get('multi') else value, quote)


def build(site_dir, write=True, ai_backends=('api', 'agent')):   # final tests: ai_backends=('api',) (L132)
    d = Path(site_dir); data = jl(d / 'data_site.json') or {}; P = [dict(p, sp=dict(p.get('sp') or {})) for p in data.get('P') or []]
    pack_name = (jl(d / 'pack_used.json') or {}).get('domain'); pack = PORTS.load_pack(pack_name); syn = pack.get('attr_synonyms') or {}
    roles = {p.get('r') for p in P if p.get('r') and p.get('r') != 'uncertain'}
    MP = PORTS.market_ports(pack, roles); by_role = {r: PORTS.port_attrs(MP, r) for r in roles}
    raw = {}
    for f in sorted((d / 'raw').glob('*.jsonl')) if (d / 'raw').is_dir() else []:
        for l in f.read_text(encoding='utf-8').splitlines():
            if l.strip():
                try: x = json.loads(l); raw[key(x.get('url'))] = x
                except Exception: pass
    tails = R.tail_index(raw)
    def rowof(p):
        k = key(p.get('u'))
        return raw.get(k) or tails.get(k)
    mapped = jl(d / 'mapped.json') or {}
    answers = (jl(d / 'answers.json') or {}).get('answers') or {}
    owner_vals = defaultdict(dict)   # product key -> {attr: (value, item id)}
    for a in answers.values():
        if not a.get('applied'): continue
        for u in a.get('products') or []:
            for k, v in (a.get('answer') or {}).items(): owner_vals[key(u)][k] = (v, a.get('item_id'))
    for p in P:   # the owner's answers are put over the page values first (they win)
        for k, (v, _) in owner_vals.get(key(p.get('u')), {}).items():
            if k == 'role': p['r'] = v
            elif k not in ('price', 'img', 'duplicate', 'verdict', 'page_fixed'): p['sp'][k] = v
    # L131: spec keys of THIS shop that carry a port value, learned and validated on its own data (plain code)
    pre = [{'id': key(p.get('u')), 'role': p.get('r') or 'uncertain', 'ports': {a: ({'value': p['sp'][a], 'source': 'page'} if known(p['sp'].get(a)) else {'value': None, 'source': 'missing'}) for a in by_role.get(p.get('r'), [])}} for p in P]
    learned, learn_report = LEARN.learn(pre, {x['id']: rowof(p) for x, p in zip(pre, P)}, pack)
    for p in P:
        for a, v in learned.get(key(p.get('u')), {}).items(): p['sp'][a] = v['value']
    km = KEYMAP.applied(d, ai_backends)   # L137: the AI key map of this shop, checked by code (validated / plausible)
    for p in P:
        for a, v in km.get(key(p.get('u')), {}).items():
            if not known(p['sp'].get(a)): p['sp'][a] = v[0]
    # L131: Claude readings of the page, already checked by code (ai/claude_read.py); only for ports still missing. ONLY the readings made on
    # the product's CURRENT page text count (its job keys, which hold the values carried from an earlier text after a re-check): a reading of
    # an old text may hold a value whose quote is gone (never invent a value). A value keeps its own reader (a carried value: the first one).
    reads = (jl(d / 'data' / 'ai_reads.json') or {}).get('reads') or {}; ai = {}
    for p in P:
        k = key(p.get('u')); row = rowof(p)
        if not row or not reads: continue
        for r in [reads[x] for x in CR.text_keys(k, CR.page_text(row)) if x in reads]:
            for be in [b for b in ('api', 'agent') if b in (r.get('by') or {}) and b in ai_backends][:1]:   # format 2: the API (production) wins over an agent (testing)
                for a, v in (r['by'][be].get('values') or {}).items(): ai.setdefault(k, {}).setdefault(a, dict(v, model=v.get('reader') or r['by'][be].get('model'), backend=be))
    filled, report = INFER.infer(P, by_role, pack.get('infer') or [], family_suffix=bool(pack.get('infer_family_suffix')))
    inferred = {key(P[i].get('u')): v for i, v in filled.items()}
    products = []
    for i, p in enumerate(P):
        k = key(p.get('u')); row = rowof(p) or {}; mrow = mapped.get(str(row.get('id'))) or {}; prov = mrow.get('prov') or {}; cf = mrow.get('conflicts') or {}
        ov = owner_vals.get(k, {}); pv = {}
        for a in by_role.get(p.get('r'), []):
            if a in ov: pv[a] = {'value': ov[a][0], 'source': 'owner', 'item': ov[a][1]}
            elif a in km.get(k, {}) and not known((mapped.get(str(row.get('id'))) or {}).get('sp', {}).get(a)): v_ = km[k][a]; pv[a] = {'value': v_[0], 'source': 'page', 'where': 'spec: %s (key map %s, %s)' % (v_[1], v_[2], v_[3])}
            elif a in learned.get(k, {}): pv[a] = {'value': learned[k][a]['value'], 'source': 'page', 'where': 'spec: %s (learned key, %d%% agree)' % (learned[k][a]['key'], round(100 * learned[k][a]['agree']))}
            elif known(p['sp'].get(a)): pv[a] = {'value': p['sp'][a], 'source': 'page', 'where': prov.get(a) or 'page'}
            elif any(known((x.get('sp') or {}).get(a)) for x in p.get('var') or []):   # v20.17 (L140): the value differs per variant: the list of offered values, a verdict per variant
                vs = [x['sp'][a] for x in p['var'] if known((x.get('sp') or {}).get(a))]
                pv[a] = {'value': [v for i_, v in enumerate(vs) if v not in vs[:i_]], 'source': 'page', 'where': 'variants: ' + ', '.join(x['l'] for x in p['var'])[:120], 'varies': True}
            elif a in cf: pv[a] = {'value': None, 'source': 'missing'}   # the page contradicts itself: only the owner decides, never an AI reading or the family
            elif row and final_veto(syn.get(a) or {}, row, p.get('r')): pv[a] = {'value': None, 'source': 'missing'}
            elif a in ai.get(k, {}) and (aiv := ai_value(syn.get(a) or {}, ai[k][a]['value'], ai[k][a]['quote'][:200])) is not None: x = ai[k][a]; pv[a] = {'value': cut_within(syn.get(a) or {}, p.get('r'), aiv, mrow.get('sp') or {}, prov), 'source': 'ai_read', 'quote': x['quote'][:200], 'check': x['check'], 'model': x.get('model') or '', 'backend': x['backend']}
            elif a in filled.get(i, {}): f = filled[i][a]; pv[a] = {'value': f['value'], 'source': 'inferred', 'rule': f['rule'], 'agree': f['agree'], 'from': (f.get('from') or '')[:120]}
            else: pv[a] = {'value': None, 'source': 'missing'}
        pv = port_values_one_port(port_values_optional(pv, pack), pack)
        for a, cond in ((pack.get('port_applies') or {}).items()):   # a port that does not apply to this product (a single-mount spacer has no car-side fixing)
            c = cond.get(p.get('r'))
            if c and a in pv and pv[a]['source'] == 'missing' and all(known((pv.get(k) or {}).get('value')) and (pv.get(k) or {}).get('value') != v for k, v in c.items()):
                pv[a] = {'value': None, 'source': 'not_applicable', 'why': ', '.join('%s = %s' % (k, (pv.get(k) or {}).get('value')) for k in c)}
        products.append({'id': k, 'url': row.get('url') or p.get('u'), 'title': p.get('t'), 'role': p.get('r') or 'uncertain', 'role_source': 'owner' if 'role' in ov else ('none' if p.get('r') in (None, 'uncertain') else 'page'),
                         'price': p.get('p'), 'currency': p.get('cur') or (data.get('shop') or {}).get('currency') or 'RON', 'image': p.get('img') or None, 'categories': row.get('categories') or [], 'ports': pv})
    # product x product
    pairs = []
    for pp in MP['pairs']:
        A, B = defaultdict(list), defaultdict(list)
        for pr in products:
            for side, M in (('a', A), ('b', B)):
                s = pp[side]
                if pr['role'] in s['roles'] and known((pr['ports'].get(s['attr']) or {}).get('value')) and all((pr['ports'].get(k) or {}).get('value') == v for k, v in (s.get('when') or {}).items()):
                    for v in (pr['ports'][s['attr']]['value'] if isinstance(pr['ports'][s['attr']]['value'], list) else [pr['ports'][s['attr']]['value']]): M[str(v)].append(pr['id'])
        for v in sorted(set(A) & set(B)):
            pairs.append({'pair': pp['id'], 'value': v, 'a': sorted(A[v]), 'b': sorted(B[v]), 'combinations': len(A[v]) * len(B[v])})
    out = {'products': {'format': 1, 'site': d.name, 'pack': pack_name, 'products': products},
           'inference': {'format': 1, 'site': d.name, 'min_agree': INFER.MIN_AGREE, 'rules': report, 'filled': sum(len(v) for v in filled.values()),
                         'learned_keys': [x for x in learn_report if x['status'] == 'applied' or x['support'] >= LEARN.MIN_SUPPORT]},
           'pairs': {'format': 1, 'site': d.name, 'pairs': pairs}}
    for name, obj in out.items(): validate(name, obj)
    if write:
        (d / 'data').mkdir(exist_ok=True)
        for stale in ('matches', 'ports'): (d / 'data' / ('%s.json' % stale)).unlink(missing_ok=True)   # now views (build/views.py)
        for name, obj in out.items(): (d / 'data' / ('%s.json' % name)).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
        q = R.build(d); (d / 'review_queue.json').write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); (d / 'REVIEW_QUEUE.md').write_text(R.md(q), encoding='utf-8', newline='\n')
        validate('review_queue', q)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('--final', action='store_true', help='final tests: only API readings count (agent readings are for testing)'); a = ap.parse_args()
    o = build(a.site, ai_backends=('api',) if a.final else ('api', 'agent')); pr = o['products']['products']; src = defaultdict(int)
    for p in pr:
        for v in p['ports'].values(): src[v['source']] += 1
    print('%s: %d products, port values %s; inference filled %d; %d product-product groups' % (Path(a.site).name, len(pr), dict(src), o['inference']['filled'], len(o['pairs']['pairs'])))
