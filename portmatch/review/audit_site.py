#!/usr/bin/env python3
"""Audit a built site: COUNT the problems and say who can fix each one. It changes nothing (L125).

  python -m portmatch.review.audit_site <build dir> [--pack <domain>]     -> <build dir>/audit.json + AUDIT.md

Reads only the files a build leaves: data_site.json, site_config.json, review.json, auto_report.json (data only; no page, no gate)
(and the pack: pack_used.json's domain, or --pack). Every problem has a class, a count of products, and an owner:
  pack        the market agent can fix it in the pack (roles, synonyms, rules)         -> fixable by us
  tool        a generic tool change (engine, build, extract)                        -> fixable by us (a task in docs/PLAN.md)
  shop_data   the shop does not give the value (no price, no image, no text)           -> NOT fixable by us; tell the shop
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

from portmatch.packs import in_scope, load_pack


def jl(p, default=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return default


SHOP_KEYS = {'cod produs', 'cod', 'sku', 'ean', 'producator', 'producător', 'brand', 'marca', 'garantie', 'garanție', 'greutate', 'tara de origine', 'țara de origine', 'an fabricatie', 'an fabricație', 'culoare', 'material', 'model'}   # shop bookkeeping keys, never a fit value


def rule_attrs(pack):
    """{role: {attr}}: the product attributes (sp.X) the pack's rules read, per role (a rule with no roles counts for every role)"""
    out = defaultdict(set)
    for r in (pack.get('engine') or {}).get('rules') or []:
        attrs = {a for a in set(re.findall(r'\bsp\.([a-z_][a-z0-9_]*)', json.dumps(r, ensure_ascii=False))) - {'fin', 'models', 'price_shop'} if not a.endswith('_q')}   # sp.X_q = a page quote
        for role in (r.get('roles') or ['*']): out[role] |= attrs
    return out


def audit(site_dir, pack_name=None):
    d = Path(site_dir); P = (jl(d / 'data_site.json') or {}).get('P') or []
    cfg = jl(d / 'site_config.json') or {}; review = jl(d / 'review.json') or []
    pack_name = pack_name or (jl(d / 'pack_used.json') or {}).get('domain') or ((jl(d / 'auto_report.json') or {}).get('pack_status') or {}).get('domain')
    pack = load_pack(pack_name) if pack_name else {}
    n = len(P); probs = []
    def add(cls, owner, count, what, examples=()):
        if count: probs.append({'class': cls, 'owner': owner, 'products': count, 'what': what, 'examples': [str(e)[:120] for e in list(examples)[:3]]})
    roles = Counter(p.get('r') for p in P)
    unk = [p for p in P if not p.get('r') or p.get('r') == 'uncertain']
    add('role_unknown', 'pack', len(unk), 'products with no role: no verdict, no section (add role_rules / type_roles)', [p.get('t') for p in unk])
    sc = in_scope(pack)   # K1: a catalogue role outside the market's scope.json is a role for the gate, but the market does not judge it
    out = [p for p in P if p.get('r') and p['r'] != 'uncertain' and sc is not None and p['r'] not in sc]
    add('role_out_of_scope', 'pack', len(out), 'products of a role this market does not judge (%.1f%%): no ports, never a gift, the engine says «nu știm»' % (100.0 * len(out) / n if n else 0), [p.get('t') for p in out])
    ra = rule_attrs(pack); ruled = set(ra) - {'*'}
    eng = (pack.get('engine') or {}); fin_roles = {p.get('r') for p in P if p.get('finished')}
    norule = [p for p in P if p.get('r') and p['r'] != 'uncertain' and p['r'] not in ruled and '*' not in ra and p['r'] not in fin_roles]
    add('role_without_rule', 'pack', len(norule), 'products whose role has no fit rule: always «nu știm»', sorted({p['r'] for p in norule}))
    unmapped_roles = set()   # roles that have spec keys the pack does not read
    for x in review:
        if x.get('kind') == 'unmapped_key' and not x.get('bucket') and str(x.get('key') or '').strip().lower() not in SHOP_KEYS: unmapped_roles |= set(x.get('roles') or [])   # a filter bucket (class A10m) is not an unread value
    blind = defaultdict(list)   # products with NONE of the attributes their role's rules read: the rules cannot run
    for p in P:
        need = ra.get(p.get('r'), set()) | ra.get('*', set())
        sp = dict(p.get('sp') or {}, **{k: v for x in p.get('var') or [] for k, v in (x.get('sp') or {}).items()})   # v20.17 (L140): values given per variant count
        if need and not any(sp.get(a) not in (None, '', []) for a in need): blind[p['r']].append(p.get('t'))
    for role, ts in sorted(blind.items(), key=lambda x: -len(x[1])):
        if len(ts) < max(3, 0.05 * roles.get(role, 0)): continue
        owner = 'check' if not review else 'pack' if role in unmapped_roles else 'shop_data'
        add('rule_inputs_missing', owner, len(ts), 'role %s: %d of %d products have none of the values its rules read (%s)' % (role, len(ts), roles.get(role, 0),
            {'pack': 'maybe a synonym: the review lists spec keys the pack does not read', 'shop_data': 'the shop does not write them', 'check': 'no review.json: look at the pages'}[owner]), ts)
    # class N19w (wheels 22w, v20.20): a port a rule of the role reads, found on almost none of the role's products, keeps the whole role at «nu știm»;
    # announce it at the first build (22w: centre bore read on 0 of 66 spacers, while every rule input taken together looked present). Optional ports and ports
    # that apply only under a condition (pack port_optional / port_applies) are left out: their absence is normal.
    # class N24w (wheels 26w, v20.21): a port that applies only under a condition (port_applies: the car thread of a DOUBLE-mount spacer) is measured on the
    # products where the condition holds (26w: car thread on 0 of 284 double-mount kits was not announced, because such ports were skipped).
    skip = set(pack.get('port_optional') or [])
    applies = pack.get('port_applies') or {}
    def full_sp(p): return dict(p.get('sp') or {}, **{k: v for x in p.get('var') or [] for k, v in (x.get('sp') or {}).items()})
    for role, cnt in sorted(roles.items(), key=lambda x: -x[1]):
        if not role or role == 'uncertain' or cnt < 5: continue
        ps = [p for p in P if p.get('r') == role]
        low = []
        syn = pack.get('attr_synonyms') or {}   # a port the pack reads only for other roles (stud_kind: studs) is not this role's port
        for a in sorted(x for x in ra.get(role, set()) - skip if not (syn.get(x) or {}).get('roles') or role in syn[x]['roles']):
            qs = ps
            if a in applies:
                cond = (applies[a] or {}).get(role)
                if not cond: continue
                qs = [p for p in ps if all(full_sp(p).get(k) == v for k, v in cond.items())]
                if len(qs) < 5: continue
            have = sum(1 for p in qs if full_sp(p).get(a) not in (None, '', []))
            if have < 0.2 * len(qs): low.append('%s %d of %d' % (a, have, len(qs)) + (' (where %s)' % ', '.join('%s = %s' % kv for kv in cond.items()) if a in applies else ''))
        if low:
            add('port_missing_on_role', 'pack', cnt, 'role %s: a port its rules read is found on almost no product (%s): the role stays «nu știm» (a key or a form the pack does not read, or the shop does not write it)' % (role, '; '.join(low)), [p.get('t') for p in ps])
    for x in review:
        k = x.get('kind')
        if k == 'unmapped_key' and not x.get('bucket') and x.get('products', 0) >= max(5, 0.02 * n) and x.get('rules_affected') and str(x.get('key') or '').strip().lower() not in SHOP_KEYS:
            add('spec_key_unread', 'pack', x['products'], 'spec key «%s» is not read (attr_synonyms, or ignore it)' % x.get('key'), [x.get('example')])
        elif k == 'conflict_title_vs_other':
            add('value_conflict', 'pack', x.get('products', 0), 'title and page give different «%s»: left unknown (refine / compose, or a shop data error)' % x.get('attr'), [e.get('title') for e in x.get('examples') or []])
        elif k == 'role_suspect':   # v20.17 (L138): a product that keeps a role although its title looks like another class (pack role_rules.suspect)
            add('role_suspect', 'pack', x.get('products', 0), 'role %s: %s' % (x.get('role'), x.get('what')), x.get('examples') or [])
        elif k == 'list_unread':   # v20.17 (L139, class B2): the page lists several accepted values («acceptă X și Y»); no list port holds them
            add('list_unread', 'pack', x.get('products', 0), '«%s»: the page lists several accepted values and no list port of the role holds them (multi entry + list_cue + a list rule)' % x.get('attr'), [e.get('quote') or e.get('title') for e in x.get('examples') or []])
        elif k == 'uncertain_value' and str(x.get('attr') or '').endswith(':ambiguous_number'):   # class N7m (beads 17m): «gaura 07mm» was read 7 mm (a false allow)
            add('ambiguous_number', 'shop_data', x.get('products', 0), '«%s»: a number written with a leading zero and no separator («07mm»: 0,7 or 7?) is not read; the shop admin writes it again' % x['attr'].split(':')[0],
                [e.get('title') for e in x.get('examples') or []])
        elif k == 'uncertain_value' and str(x.get('attr') or '').split(':')[-1] in {v['name'] for e in (pack.get('attr_synonyms') or {}).values() for v in e.get('veto') or []}:   # class N11m (beads 19m)
            add('value_vetoed', 'shop_data', x.get('products', 0), '«%s»: the page says the value does not apply as written (pack veto `%s`, e.g. a half-drilled bead): unknown, never a fit; the shop admin confirms' % tuple(x['attr'].split(':')[:2]),
                [e.get('title') for e in x.get('examples') or []])
        elif k == 'uncertain_scope':
            add('value_scope', 'pack', x.get('products', 0), '«%s» found in a text that may be about another product: left unknown' % x.get('attr'), [e.get('title') for e in x.get('examples') or []])
    add('no_price', 'shop_data', sum(1 for p in P if p.get('p') in (None, '')), 'products with no price on the shop')
    add('no_image', 'shop_data', sum(1 for p in P if not p.get('img')), 'products with no image in the crawl (shop or crawler)')
    dup = Counter((p.get('t') or '').strip().lower() for p in P); d2 = [t for t, k in dup.items() if k > 1 and t]
    add('duplicate_title', 'shop_data', sum(dup[t] for t in d2), 'products that share a title with another product', d2)
    labels = [s.get('label', '') for s in (cfg.get('slots') or {}).values()]
    eng_words = [l for l in labels if re.search(r'\b(wheel|bolt|nut|size|type|pattern)\b', l, re.I)]
    add('english_label', 'pack', len(eng_words), 'buyer field labels with English words (slot_labels)', eng_words)
    by = Counter(); fx = Counter()
    for q in probs:
        by[q['owner']] += 1; fx[q['owner']] += q['products']
    fixable = sum(1 for q in probs if q['owner'] in ('pack', 'tool', 'check'))
    return {'site': d.name, 'pack': pack_name, 'products': n, 'roles': dict(roles), 'no_role_pct': round(100.0 * len(unk) / n, 1) if n else None, 'problems_found': len(probs), 'fixable_by_us': fixable,
            'not_fixable_by_us': by.get('shop_data', 0), 'by_owner': dict(by), 'products_by_owner': dict(fx), 'problems': probs}


def md(a):
    L = ['# Audit %s (pack %s, %d products)' % (a['site'], a['pack'], a['products']), '',
         '- Problems found: **%d** (classes of problems; one class can touch many products)' % a['problems_found'],
         '- We can fix: **%d** (pack: %d, tool: %d)' % (a['fixable_by_us'], a['by_owner'].get('pack', 0), a['by_owner'].get('tool', 0)),
         '- We cannot fix (shop data): **%d**' % a['not_fixable_by_us'], '',
         '| # | class | owner | products | what |', '|---|---|---|---:|---|']
    for i, q in enumerate(sorted(a['problems'], key=lambda q: -q['products']), 1):
        L.append('| %d | %s | %s | %d | %s |' % (i, q['class'], q['owner'], q['products'], q['what'].replace('|', '/')))
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('--pack'); ap.add_argument('--no-write', action='store_true'); x = ap.parse_args()
    a = audit(x.site, x.pack)
    if not x.no_write:
        Path(x.site, 'audit.json').write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); Path(x.site, 'AUDIT.md').write_text(md(a), encoding='utf-8', newline='\n')
    print('%s: %d problems found, %d we can fix, %d shop data' % (a['site'], a['problems_found'], a['fixable_by_us'], a['not_fixable_by_us']))
