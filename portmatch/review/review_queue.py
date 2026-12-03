#!/usr/bin/env python3
"""Review queue: everything the build could NOT decide by itself, as problems for a person to solve (L127).

  python -m portmatch.review.review_queue <build dir>        -> <build dir>/review_queue.json (+ REVIEW_QUEUE.md, a short summary)

Rule (Alex, 2026-11-28): automate everything we can; what we cannot decide is kept apart, marked «needs review», and shown to
the shop's admin in the admin panel of the final site. A person answers; the answer is stored with source «owner» and the checks run again.
Nothing here guesses a value and nothing is a random sample: every item comes from the build files.

Item: {id, type, audience, status: "open", question (plain Romanian), fields: [{attr, label, kind: enum|number|text, options?}],
       products: [{u, t}], evidence: [quote...], why, impact (number of products), answer: null, answered_by: null, answered_at: null}
audience: owner = the shop admin can answer from his own stock / supplier sheets; portmatch = a fix in our pack or tools (not shown to the shop);
          expert = a fit question of principle (shown to the admin as a choice, with our default).
Order of the steps: build -> export_data -> review_queue -> golden -> disputes (portmatch.measure.disputes). This module NEVER reads shops/<id>/golden/
(decision 4): the reference hosts come from knowledge/<market>/hosts.json; the disputes with the independent checker are made AFTER golden by
portmatch.measure.disputes and are written to their own file (disputes.json), not into this queue.
Item ids are stable (type + product + attribute), so answers survive a rebuild: an existing file's answers are kept for the same id.
"""
import argparse, hashlib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from portmatch import paths
from portmatch.engine import run
from portmatch.engine.bundle import engine_path
from portmatch.ids import key, iid
from portmatch.packs import load_pack
from portmatch.review import audit_site



def shown_value(v):
    """a port value as a person reads it: a shaped value ({'mm': 0.8, 'q': quote} or {'k': 'solid', 'q': ...}) shows its value
    parts without the quote; a list shows its items"""
    if isinstance(v, dict):
        parts = [str(x) for k, x in v.items() if k != 'q']
        return ' '.join(parts) if parts else str(v)
    if isinstance(v, list):
        return ', '.join(shown_value(x) for x in v)
    return str(v)

def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


VERDICT_RO = {'fits': 'Se potrivește', 'warn': 'Atenție', 'block': 'Nu se potrivește', 'unknown': 'Nu știm'}


def _same(a, b):
    try: return abs(float(str(a).replace(',', '.')) - float(str(b).replace(',', '.'))) < 1e-9
    except ValueError: return str(a).strip().lower() == str(b).strip().lower()


SRC_RO = {'title': 'titlul', 'spec': 'fișa tehnică', 'desc': 'descrierea'}


def apply_answers(P, answers):
    """the applied owner answers put over the products (a copy): role, sp values, price, image (L128). -> {product key: set of changed attrs}"""
    idx = {key(p.get('u')): p for p in P}; touched = defaultdict(set)
    for a in (answers or {}).values():
        if not a.get('applied'): continue
        for u in a.get('products') or []:
            p = idx.get(key(u))
            if not p: continue
            for k, v in (a.get('answer') or {}).items():
                if k == 'role': p['r'] = v
                elif k == 'price': p['p'] = v
                elif k == 'img': p['img'] = v
                elif k in ('duplicate', 'verdict'): continue
                else: p['sp'] = dict(p.get('sp') or {}, **{k: v})
                touched[key(u)].add(k)
    return touched


def engine_gaps(site_html, P, pack, hosts):
    """class G20 (2026-11-29): the values the ENGINE misses on each product, asked one by one (the old rule asked only a product with NONE of its values).
    Each product is judged with the engine of the built site (engine_node.js, no browser) against the market's reference hosts, which give every buyer value;
    a part that stays «nu știm» names its rule; the product values that rule reads and the product lacks (or holds outside the rule's own list: a sphere with no
    radius) are the gaps. -> {product url: {attr}}. No host, no node or no site: {} (nothing is asked from here)."""
    import shutil
    if not hosts or not P or not Path(site_html).exists() or not shutil.which('node'): return {}
    rules = (pack.get('engine') or {}).get('rules') or []
    ev = [{'u': p.get('u'), 'host': h} for p in P if p.get('r') not in (None, 'uncertain') for h in hosts]
    if not ev: return {}
    try: results = run.evaluate(site_html, ev)
    except RuntimeError: return {}
    by = {p.get('u'): p for p in P}; opt = set(pack.get('port_optional') or [])
    gaps = defaultdict(set)
    by_slot = defaultdict(list)   # slot -> [(rule, host keys it reads, product attrs it reads)]: read from the rule once, not per product
    for r in rules:
        txt = json.dumps(r, ensure_ascii=False)
        by_slot[r.get('slot')].append((r, set(re.findall(r'(?<![a-z_.])h\.([a-z_][a-z0-9_]*)', txt)), sorted(set(re.findall(r'\bsp\.([a-z_][a-z0-9_]*)', txt)) - opt)))
    for e, x in zip(ev, results or []):
        p = by.get(x.get('u'))
        if not p: continue
        h = e['host'] or {}
        sp = dict(p.get('sp') or {}, **{k: v for y in p.get('var') or [] for k, v in (y.get('sp') or {}).items()})
        for part in x.get('parts') or []:
            if part.get('lvl') != 'unknown': continue
            for r, hkeys, attrs in by_slot.get(part.get('slot'), ()):
                if r.get('roles') and p.get('r') not in r['roles']: continue
                if any(h.get(k) in (None, '', []) for k in hkeys):
                    continue   # G26w (wheels 30w): the reference host lacks a value this rule reads: the «nu știm» is the host's, never a question about the product
                for a in attrs:
                    if a.endswith('_q'): continue
                    v = sp.get(a)
                    if v in (None, '', []) or (r.get('kind') == 'enum_fit' and r.get('prod') == 'sp.' + a and r.get('enum') and isinstance(v, str) and v not in r['enum']):
                        gaps[p.get('u')].add(a)
    return dict(gaps)


def reference_hosts(d):
    """the reference buyers of the shop's market: knowledge/<market>/hosts.json, the market = the pack in the shop's pack_used.json. {name: {slot: value}}"""
    market = (jl(Path(d) / 'pack_used.json') or {}).get('domain')
    return dict(((jl(paths.KNOWLEDGE / market / 'hosts.json') or {}).get('hosts') or {})) if market else {}


def market_hosts(d):
    """the reference hosts of the shop's market, as a list without duplicates"""
    seen, out = set(), []
    for h in reference_hosts(d).values():
        k = json.dumps(h, sort_keys=True)
        if k not in seen: seen.add(k); out.append(h)
    return out


def labeler(pack):
    """attr -> Romanian label, from the pack"""
    ports = {p.get('key'): p.get('label_ro') for p in pack.get('ports') or [] if isinstance(p, dict)}
    return lambda a: (pack.get('attr_labels') or {}).get(a) or (pack.get('slot_labels') or {}).get(a) or ports.get(a) or a.replace('_', ' ')


def field_builder(pack):
    """attr -> the answer field of a question (kind enum / number / text), from the pack"""
    syn = pack.get('attr_synonyms') or {}; lab = labeler(pack)
    def field(a):
        e = syn.get(a) or {}
        f = {'attr': a, 'label': lab(a), 'kind': 'enum' if e.get('type') == 'enum' else 'number' if e.get('type') == 'number' else 'text'}
        if f['kind'] == 'enum' and isinstance(e.get('enum'), dict): f['options'] = sorted(e['enum'])
        return f
    return field


def make_item(typ, audience, question, products, why, fields=(), evidence=(), ident=None):
    """one open queue item (the format in the module docstring); the id is stable: type + ident (default: the product keys)"""
    return {'id': iid(typ, ident or '|'.join(sorted(key(p['u']) for p in products))), 'type': typ, 'audience': audience, 'status': 'open', 'question': question,
            'fields': list(fields), 'products': [{'u': p.get('u'), 't': p.get('t')} for p in products][:200], 'evidence': [str(e)[:240] for e in evidence if e][:5],
            'why': why, 'impact': len(products), 'answer': None, 'answered_by': None, 'answered_at': None}


def tail_index(raw):
    """every part of a raw-row key after a '/' -> its first row: the same answer as an endswith('/' + k) scan over all rows, in O(1)"""
    tails = {}
    for rk, x in raw.items():
        i = rk.find('/')
        while i >= 0:
            tails.setdefault(rk[i + 1:], x); i = rk.find('/', i + 1)
    return tails


def build(site_dir):
    d = Path(site_dir); data = jl(d / 'data_site.json') or {}; P = [dict(p) for p in data.get('P') or []]; ROLE = data.get('ROLE') or {}
    answers = (jl(d / 'answers.json') or {}).get('answers') or {}
    apply_answers(P, answers)   # L128: the queue is made over the data WITH the owner's applied answers
    dp = jl(d / 'data' / 'products.json') or {}   # L129: values inferred by a validated rule (portmatch/build/infer.py) are not asked again
    inf = {x['id']: {k: v['value'] for k, v in (x.get('ports') or {}).items() if v.get('source') == 'inferred'} for x in dp.get('products') or []}
    for q in P:
        for k, v in inf.get(key(q.get('u')), {}).items(): q['sp'] = dict(q.get('sp') or {}, **{k: v})
    allk = defaultdict(list)   # product key -> its products
    for q in P: allk[key(q.get('u'))].append(q)
    aiq = []   # L131: a Claude reading whose quote is real but that the pack's patterns do not confirm: the admin confirms it
    for x in dp.get('products') or []:
        for k, v in (x.get('ports') or {}).items():
            if v.get('source') == 'ai_read':
                for q in allk.get(x['id'], ()):
                    q['sp'] = dict(q.get('sp') or {}, **{k: v['value']})
                if v.get('check') == 'quoted': aiq.append((x, k, v))
    pack_name = (jl(d / 'pack_used.json') or {}).get('domain'); pack = load_pack(pack_name) if pack_name else {}
    lab, field = labeler(pack), field_builder(pack)
    syn = pack.get('attr_synonyms') or {}
    raw = {}
    for f in sorted((d / 'raw').glob('*.jsonl')) if (d / 'raw').is_dir() else []:
        for l in f.read_text(encoding='utf-8').splitlines():
            if l.strip():
                try: r = json.loads(l); raw[key(r.get('url'))] = r
                except Exception: pass
    mapped = jl(d / 'mapped.json') or {}
    tails = tail_index(raw)
    def row(p):
        k = key(p.get('u'))
        return raw.get(k) or tails.get(k)
    items = []
    def add(typ, audience, question, products, why, fields=(), evidence=(), ident=None):
        items.append(make_item(typ, audience, question, products, why, fields, evidence, ident))
    # 1 products with no role: the admin says what each one is
    opts = sorted(r for r in ROLE if r != 'uncertain')
    for p in P:
        if not p.get('r') or p['r'] == 'uncertain':
            add('role', 'owner', 'Ce fel de produs este «%s»?' % (p.get('t') or '')[:90], [p], 'Titlul și categoria nu spun clar tipul produsului, deci site-ul nu îi poate da un verdict.',
                [{'attr': 'role', 'label': 'tipul produsului', 'kind': 'enum', 'options': opts, 'option_labels': {r: ROLE.get(r, r) for r in opts}}], ident=key(p.get('u')))
    # 2 a value the page writes in two different ways (title vs sheet vs text): the admin says which one is right
    ra = audit_site.rule_attrs(pack)
    for p in P:
        r = row(p); m = mapped.get(str((r or {}).get('id'))) if r else None
        for a, c in ((m or {}).get('conflicts') or {}).items():
            if a not in (ra.get(p.get('r'), set()) | ra.get('*', set())): continue   # v20.17 (L140): a value no fit rule reads is never a question for the admin (15w: pcd / bolt_count of a pattern pair)
            vals = sorted({str(v) for vs in (c.get('values') or {}).values() for v in vs})
            add('conflict', 'owner', '«%s»: pagina scrie %s în mai multe feluri (%s). Care e corect?' % ((p.get('t') or '')[:70], lab(a), ' / '.join(vals)), [p],
                'Titlul, fișa și descrierea dau valori diferite; site-ul a lăsat valoarea «nu știm» ca să nu greșească.', [dict(field(a), options=vals)],
                ['%s: %s' % (s, q) for s, q in (c.get('quotes') or {}).items()], ident='%s|%s' % (key(p.get('u')), a))
            items[-1]['sources'] = {s: [str(v) for v in vs] for s, vs in (c.get('values') or {}).items()}
            got = next((x for x in answers.values() if x.get('applied') and x.get('item_id') == items[-1]['id']), None)
            if got and a in (got.get('answer') or {}):   # L128: the owner chose a value: the page parts that say otherwise are to fix
                ch = got['answer'][a]
                for src, vs in items[-1]['sources'].items():
                    if not any(_same(v, ch) for v in vs):
                        add('page_fix', 'owner', 'Pe pagina «%s», %s scrie %s = %s, dar ai ales %s. Corectezi %s?' % ((p.get('t') or '')[:60], SRC_RO.get(src, src), lab(a), ' / '.join(vs), ch, SRC_RO.get(src, src)), [p],
                            'Cumpărătorul citește și pagina: ce scrie acolo trebuie să fie la fel cu valoarea aleasă.', [{'attr': 'page_fixed', 'label': 'am corectat pagina', 'kind': 'enum', 'options': ['yes', 'later'], 'option_labels': {'yes': 'da', 'later': 'mai târziu'}}],
                            ['%s: %s' % (src, (c.get('quotes') or {}).get(src, ''))], ident='%s|%s|%s' % (key(p.get('u')), a, src))
    # 3 a product whose fit rules have none of the values they need: the admin fills them in (from his supplier sheet)
    for p in P:
        need = sorted(a for a in (ra.get(p.get('r'), set()) | ra.get('*', set())) - {'role'} if p.get('r') in ((syn.get(a) or {}).get('roles') or [p.get('r')]))   # only values a product of this role can have
        need = [a for a in need if a not in (pack.get('port_optional') or [])]   # v20.17 (L139): an optional port (a list the page may write) is never asked
        if not need or p.get('r') in (None, 'uncertain'): continue
        sp = dict(p.get('sp') or {}, **{k: v for x in p.get('var') or [] for k, v in (x.get('sp') or {}).items()})   # v20.17 (L140): a value given by the variants is known
        for a2, cond in ((pack.get('port_applies') or {}).items()):   # L129: never ask for a port that does not apply
            c = cond.get(p.get('r'))
            if c and a2 in need and all(sp.get(k) not in (None, '', []) and sp.get(k) != v for k, v in c.items()): need.remove(a2)
        if not need: continue
        if not any(sp.get(a) not in (None, '', []) for a in need):
            add('missing', 'owner', 'Completează pentru «%s»: %s.' % ((p.get('t') or '')[:70], ', '.join(lab(a) for a in need[:4])), [p],
                'Pagina produsului nu scrie niciuna dintre valorile după care se verifică potrivirea, deci verdictul e mereu «nu știm».', [field(a) for a in need[:6]], ident=key(p.get('u')))
    asked = {i['products'][0]['u'] for i in items if i['type'] == 'missing'}   # G20: the values the engine still misses on a product that has SOME of them
    byu = {}
    for q in P: byu.setdefault(q.get('u'), q)
    for u, attrs in sorted(engine_gaps(engine_path(d), P, pack, market_hosts(d)).items()):
        p = byu.get(u)
        if not p or u in asked: continue
        need = sorted(attrs)
        add('missing', 'owner', 'Completează pentru «%s»: %s.' % ((p.get('t') or '')[:70], ', '.join(lab(a) for a in need[:4])), [p],
            'Pagina nu scrie această valoare (sau nu complet), deci verdictul e «nu știm» pentru o parte a potrivirii.', [field(a) for a in need[:6]], ident='%s|%s' % (key(u), ','.join(need)))
    for x, k, v in aiq:
        pr = (allk.get(x['id']) or [{'u': x.get('url'), 't': x.get('title')}])[0]
        add('ai_confirm', 'owner', 'Pe pagina «%s» scrie «%s». Am citit %s = %s. E corect?' % ((x.get('title') or '')[:60], v['quote'][:120], lab(k), shown_value(v['value'])), [pr],
            'Valoarea a fost citită automat din pagină (cu citat verificat), dar regulile noastre nu o confirmă singure.', [dict(field(k), options=None) if field(k).get('kind') == 'number' else field(k)],
            ['citat: %s' % v['quote']], ident='%s|%s' % (x['id'], k))
    # 4 what only we can fix (pack / tools): kept for portmatch, not shown to the shop
    for q in audit_site.audit(d, pack_name)['problems']:
        if q['owner'] in ('pack', 'tool', 'check') and q['class'] not in ('role_unknown', 'rule_inputs_missing', 'value_conflict') and not q['class'].startswith('tester_'):
            add('portmatch_' + q['class'], 'portmatch', q['what'], [], 'De reparat de noi (pachet sau unelte), nu de magazin.', evidence=q.get('examples') or [], ident=q['what'])
    # 4b v20.17 (L141): a plausible TEXT key map (no overlap, no range to check) waits for a person before it is applied; we promote maps into the pack
    try:
        from portmatch.ai import key_map as KM
        for x in KM.to_confirm(d):
            vm = ', '.join('«%s» → %s' % (k, v) for k, v in (x.get('value_map') or {}).items())[:160]
            add('key_map_confirm', 'portmatch', 'Cheia «%s» din fișele magazinului înseamnă %s%s? (%d produse)' % (x['key'], lab(x['attr']), (' (' + vm + ')') if vm else '', len(x.get('fills') or {})), [],
                'Harta cheilor (AI) a propus-o, codul nu o poate verifica: nu există valori cunoscute cu care s-o compare. Până la răspuns nu se aplică.',
                [{'attr': 'decision', 'label': 'decizia', 'kind': 'enum', 'options': ['yes', 'no'], 'option_labels': {'yes': 'da, se aplică', 'no': 'nu'}}],
                [x.get('reason') or ''], ident='%s|%s' % (x['key'], x['attr']))
    except ImportError:
        pass
    try:   # G22: an AI category map with no title evidence waits for a person; until then its products keep «uncertain» (and their role items)
        from portmatch.ai import category_map as CM
        for x in CM.to_confirm(d):
            add('category_map_confirm', 'portmatch', 'Categoria magazinului «%s» înseamnă «%s»? (%d produse fără rol)' % (x['category'], ROLE.get(x['role'], x['role']), len(x.get('fills') or [])), [],
                'Harta categoriilor (AI) a propus-o, dar niciun titlu din categorie nu are un rol după regulile pachetului, deci codul nu o poate verifica. Până la răspuns nu se aplică.',
                [{'attr': 'decision', 'label': 'decizia', 'kind': 'enum', 'options': ['yes', 'no'], 'option_labels': {'yes': 'da, se aplică', 'no': 'nu'}}],
                [], ident='%s|%s' % (x['category'], x['role']))
    except ImportError:
        pass
    # 5 shop data we cannot complete: one item per product (price, image) or per group of same titles
    why_shop = 'Datele lipsesc sau se repetă în magazin; nu le putem completa noi.'
    for p in P:
        if p.get('p') in (None, ''):
            add('shop_no_price', 'owner', 'Ce preț are «%s»? Pe magazin nu apare.' % (p.get('t') or '')[:90], [p], why_shop, [{'attr': 'price', 'label': 'preț (lei)', 'kind': 'number'}], ident=key(p.get('u')))
        if not p.get('img'):
            add('shop_no_image', 'owner', 'Adaugă o imagine pentru «%s».' % (p.get('t') or '')[:90], [p], why_shop, [{'attr': 'img', 'label': 'imagine (link)', 'kind': 'text'}], ident=key(p.get('u')))
    same = defaultdict(list)
    for p in P: same[(p.get('t') or '').strip().lower()].append(p)
    dpv = {x['id']: {k: v.get('value') for k, v in (x.get('ports') or {}).items()} for x in (jl(d / 'data' / 'products.json') or {}).get('products') or []}
    for t, ps in same.items():
        if not t or len(ps) < 2: continue
        # v20.15 (L136): same title AND same price and port values = a duplicate; same title but different values = two products the buyer cannot tell apart
        sig = lambda q: json.dumps([q.get('p'), dpv.get(key(q.get('u'))) or q.get('sp') or {}], sort_keys=True, default=str)
        if len({sig(q) for q in ps}) == 1:
            add('shop_duplicate_title', 'owner', '%d produse identice se numesc «%s» (același preț și aceleași valori). Sunt dubluri?' % (len(ps), ps[0].get('t')[:80]), ps, why_shop,
                [{'attr': 'duplicate', 'label': 'răspuns', 'kind': 'enum', 'options': ['different', 'duplicate'], 'option_labels': {'different': 'produse diferite', 'duplicate': 'dubluri'}}], ident=t)
        else:
            diff = sorted({k for q in ps for k in set((dpv.get(key(q.get('u'))) or {})) if len({json.dumps((dpv.get(key(r.get('u'))) or {}).get(k), default=str) for r in ps}) > 1})
            what = ', '.join([lab(k) for k in diff][:3] + (['prețul'] if len({q.get('p') for q in ps}) > 1 else [])) or 'alte detalii'
            add('shop_same_title', 'owner', '%d produse diferite se numesc la fel: «%s». Diferă: %s. Scrie diferența în titlu, ca cumpărătorul să le poată deosebi.' % (len(ps), ps[0].get('t')[:70], what), ps,
                'Cumpărătorul vede două carduri cu același nume; doar fișa le deosebește.', [{'attr': 'title_fixed', 'label': 'am schimbat titlurile', 'kind': 'enum', 'options': ['yes', 'later'], 'option_labels': {'yes': 'da', 'later': 'mai târziu'}}], ident=t)
    prev = jl(d / 'review_queue.json') or {}
    old = {i['id']: i for i in prev.get('items') or []}   # keep the answers of a previous run
    for i in items:
        o = old.get(i['id'])
        if o and o.get('answer') is not None:
            i.update({k: o[k] for k in ('answer', 'answered_by', 'answered_at')}); i['status'] = o.get('status') or 'answered'
    by = Counter((i['audience'], i['type']) for i in items)
    return {'format': 2, 'site': d.name, 'pack': pack_name, 'queue_version': prev.get('queue_version') or 1, 'products': len(P), 'items': items,
            'summary': {'open': sum(1 for i in items if i['status'] == 'open'), 'by_audience': dict(Counter(i['audience'] for i in items)),
                        'by_type': {'%s/%s' % k: v for k, v in sorted(by.items())},
                        'products_needing_owner': len({x['u'] for i in items if i['audience'] in ('owner', 'expert') for x in i['products'] if x['u']})}}


def md(q):
    s = q['summary']; L = ['# Review queue %s (%d products)' % (q['site'], q['products']), '',
        'Open problems: **%d** (owner: %d, expert questions: %d, ours to fix: %d). Products that need the shop admin: %d.' % (s['open'], s['by_audience'].get('owner', 0), s['by_audience'].get('expert', 0), s['by_audience'].get('portmatch', 0), s['products_needing_owner']), '',
        '| type | audience | items |', '|---|---|---:|']
    L += ['| %s | %s | %d |' % (k.split('/')[1], k.split('/')[0], v) for k, v in s['by_type'].items()]
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('site'); a = ap.parse_args()
    q = build(a.site)
    Path(a.site, 'review_queue.json').write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); Path(a.site, 'REVIEW_QUEUE.md').write_text(md(q), encoding='utf-8', newline='\n')
    s = q['summary']; print('%s: %d open review items (owner %d, expert %d, portmatch %d); %d products need the shop admin' % (q['site'], s['open'], s['by_audience'].get('owner', 0), s['by_audience'].get('expert', 0), s['by_audience'].get('portmatch', 0), s['products_needing_owner']))
