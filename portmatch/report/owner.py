#!/usr/bin/env python3
"""Owner report: what we find in one shop's catalogue. Gaps only, plain Romanian.

  python -m portmatch.report.owner <shop>     -> store/report/<shop>/report.json (schema/owner_report.schema.json) + report.html

Reads the build of the shop (paths.build_dir, else the build cache): data/products.json and review_queue.json.
Nothing here invents a value: a missing value stays missing. Only the owner-facing items of the queue are shown (audience owner, status open).
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from portmatch import paths

EXAMPLES = 5
HTML_GAP_ROWS = 15
QUESTION_LABELS = {   # review item type -> heading (plain Romanian)
    'missing': 'Valori de completat', 'conflict': 'Valori care se contrazic pe pagină', 'role': 'Produse al căror tip trebuie stabilit',
    'ai_confirm': 'Valori citite de noi, de confirmat', 'shop_duplicate_title': 'Produse care par dubluri',
    'shop_same_title': 'Produse diferite cu același titlu'}
ROLE_UNKNOWN = ('uncertain', '')


def out_dir(shop):
    return Path(paths.STORE) / 'report' / shop


def _load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def _ro_count(n):
    """Romanian number + noun: 1 -> «un produs», 2..19 -> «5 produse», 20+ -> «120 de produse»"""
    if n == 1:
        return 'un produs'
    return '%d %sproduse' % (n, '' if 1 <= n % 100 <= 19 else 'de ')


def _product(p):
    url = p.get('url')
    return {'title': p.get('title') or '', 'url': url if isinstance(url, str) and re.match(r'https?://', url) else None}


def _port_labels(market):
    f = paths.pack_dir(market) / 'ports.json' if market else None
    if not f or not f.is_file():
        return {}
    return {p['key']: p.get('label_product_ro') or p.get('label_ro') or p['key'] for p in _load(f) if isinstance(p, dict) and 'key' in p}


def _role_labels(queue):
    out = {}
    for it in queue.get('items', []):
        for f in it.get('fields', []):
            if f.get('attr') == 'role':
                out.update(f.get('option_labels') or {})
    return out


def _shop_name(shop):
    f = paths.shop_dir(shop) / 'shop.json'
    try:
        return _load(f).get('name') or shop
    except (OSError, ValueError):
        return shop


def build_report(shop, build, name=None):
    """the report dict for one shop from its build folder (`build` has data/products.json and review_queue.json)"""
    build = Path(build)
    prods = _load(build / 'data' / 'products.json')
    qf = build / 'review_queue.json'
    queue = _load(qf) if qf.is_file() else {'items': []}
    products = prods['products']
    plabel, rlabel = _port_labels(prods.get('pack')), _role_labels(queue)
    for it in queue.get('items', []):   # a value the pack does not name: the label the queue gives it
        for f in it.get('fields', []):
            if f.get('label') and f.get('attr') not in plabel:
                plabel[f['attr']] = f['label']
    by_url = {}
    for p in products:
        if p.get('url'):
            by_url[p['url'].rstrip('/').rsplit('/', 1)[-1]] = p

    unknown = [p for p in products if p['role_source'] == 'none' or p['role'] in ROLE_UNKNOWN]
    unknown_ids = {id(p) for p in unknown}
    role_total = Counter(p['role'] for p in products)
    miss = defaultdict(list)
    for p in products:
        if id(p) in unknown_ids:
            continue
        for port, v in p['ports'].items():
            if v.get('source') == 'missing':
                miss[(p['role'], port)].append(p)
    gaps = [{'role': r, 'role_label': rlabel.get(r, r.replace('_', ' ')), 'port': k, 'label': plabel.get(k, k), 'missing': len(ps),
             'of': role_total[r], 'examples': [_product(p) for p in ps[:EXAMPLES]]} for (r, k), ps in miss.items()]
    gaps.sort(key=lambda g: (-g['missing'], g['role'], g['port']))

    groups = defaultdict(list)
    for it in queue.get('items', []):
        if it.get('audience') == 'owner' and it.get('status') == 'open':
            groups[it['type']].append(it)
    questions = []
    for t, items in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        items.sort(key=lambda i: -i.get('impact', 0))
        ex = [{'question': i['question'], 'products': [_product({'title': x.get('t', ''), 'url': (by_url.get(x.get('u')) or {}).get('url')}) for x in i.get('products', [])[:3]]}
              for i in items[:EXAMPLES]]
        questions.append({'type': t, 'label': QUESTION_LABELS.get(t, 'Alte întrebări'), 'count': len(items), 'examples': ex})

    fixes, per_port = [], Counter()
    for g in gaps:
        per_port[g['port']] += g['missing']
    for k, n in per_port.most_common():
        fixes.append({'text': 'Adăugați %s în descriere la %s.' % (plabel.get(k, k), _ro_count(n)), 'count': n})
    if unknown:
        fixes.append({'text': 'Scrieți în titlu ce fel de produs este, la %s.' % _ro_count(len(unknown)), 'count': len(unknown)})

    def n_products(types):
        return len({x.get('u') for t in types for i in groups.get(t, []) for x in i.get('products', [])})
    for types, text in ((('conflict',), 'Alegeți valoarea corectă la %s, unde pagina scrie valori diferite.'),
                        (('shop_same_title', 'shop_duplicate_title'), 'Deosebiți titlurile sau ștergeți dublurile la %s.')):
        n = n_products(types)
        if n:
            fixes.append({'text': text % _ro_count(n), 'count': n})
    return {'format': 1, 'shop': shop, 'shop_name': name or _shop_name(shop), 'products_read': len(products),
            'role_unknown': {'count': len(unknown), 'examples': [_product(p) for p in unknown[:EXAMPLES]]},
            'gaps': gaps, 'questions': questions, 'fix_list': fixes}


def _link(p):
    t = escape(p['title'])
    return '<a href="%s">%s</a>' % (escape(p['url'], quote=True), t) if p['url'] else t


def _plist(ps):
    return '<ul class="ex">%s</ul>' % ''.join('<li>%s</li>' % _link(p) for p in ps)


CSS = """body{font:16px/1.5 system-ui,Segoe UI,Arial,sans-serif;color:#1d2530;max-width:820px;margin:2rem auto;padding:0 1rem}
h1{font-size:1.7rem;margin:0 0 .2rem}h2{font-size:1.25rem;margin:2.2rem 0 .6rem;border-bottom:2px solid #d9e0e8;padding-bottom:.25rem}
.sub{color:#5b6673;margin:0 0 1.5rem}.big{font-size:1.1rem}ul{padding-left:1.2rem}li{margin:.25rem 0}
.card{border:1px solid #d9e0e8;border-radius:8px;padding:.8rem 1rem;margin:.8rem 0;break-inside:avoid}.card h3{margin:0 0 .3rem;font-size:1.05rem}
.n{font-weight:600}.ex{font-size:.93rem;color:#33404f;margin:.3rem 0 0}a{color:#1b5fa8}.q{margin:.5rem 0}
@media print{body{margin:0;max-width:none;font-size:11pt}a{color:inherit;text-decoration:none}h2{break-after:avoid}}"""


def render_html(r):
    h = ['<!doctype html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>Raport pentru %s</title><style>%s</style></head><body>' % (escape(r['shop_name']), CSS),
         '<h1>Raport pentru %s</h1>' % escape(r['shop_name']),
         '<p class="sub">Am citit <b>%d</b> produse din magazinul dumneavoastră. Mai jos sunt lucrurile pe care le putem completa împreună.</p>' % r['products_read']]
    if r['fix_list']:
        h.append('<h2>Ce puteți face</h2><ol>%s</ol>' % ''.join('<li>%s</li>' % escape(f['text']) for f in r['fix_list']))
    if r['gaps']:
        h.append('<h2>Valori care lipsesc din descrieri</h2><p>Cumpărătorul nu poate verifica potrivirea fără aceste valori. Arătăm cele mai frecvente %d.</p>' % min(len(r['gaps']), HTML_GAP_ROWS))
        for g in r['gaps'][:HTML_GAP_ROWS]:
            h.append('<div class="card"><h3>%s: lipsește %s</h3><p><span class="n">%d</span> din %d produse. Exemple:</p>%s</div>'
                     % (escape(g['role_label']), escape(g['label']), g['missing'], g['of'], _plist(g['examples'])))
    if r['role_unknown']['count']:
        ru = r['role_unknown']
        h.append('<h2>Produse al căror tip nu l-am putut stabili</h2><p><span class="n">%d</span> produse. Un titlu clar, cu tipul produsului, ajută. Exemple:</p>%s' % (ru['count'], _plist(ru['examples'])))
    if r['questions']:
        h.append('<h2>Întrebări la care ne puteți răspunde</h2>')
        for q in r['questions']:
            h.append('<div class="card"><h3>%s (%d)</h3>' % (escape(q['label']), q['count']))
            for e in q['examples']:
                h.append('<div class="q">%s%s</div>' % (escape(e['question']), _plist(e['products']) if e['products'] else ''))
            h.append('</div>')
    h.append('</body></html>')
    return '\n'.join(h) + '\n'


def validate(r):
    import jsonschema
    jsonschema.validate(r, _load(paths.SCHEMA / 'owner_report.schema.json'))


def write_report(shop, build, out=None, name=None):
    """build the report, validate it, write report.json and report.html into `out` (default store/report/<shop>); returns the dict"""
    r = build_report(shop, build, name)
    validate(r)
    out = Path(out) if out else out_dir(shop)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'report.json').write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    (out / 'report.html').write_text(render_html(r), encoding='utf-8', newline='\n')
    return r


def run(shop, out=None):
    """the report of a shop from its build folder; builds with the cache when the folder is missing"""
    b = paths.build_dir(shop)
    if not (b / 'data' / 'products.json').is_file():
        from portmatch.build.cache import cached_build
        b = cached_build(shop)
    return write_report(shop, b, out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('shop')
    ap.add_argument('--out', help='output folder (default store/report/<shop>)')
    a = ap.parse_args(argv)
    r = run(a.shop, a.out)
    o = a.out or out_dir(a.shop)
    print('products read: %d | gap rows: %d | role unknown: %d | question groups: %d | fixes: %d\nwritten: %s' % (
        r['products_read'], len(r['gaps']), r['role_unknown']['count'], len(r['questions']), len(r['fix_list']), Path(o) / 'report.html'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
