#!/usr/bin/env python3
"""Golden set: a FIXED list of buyer questions with a known right answer (L126). The score only moves when the site gets better.

  python -m portmatch.measure.golden <build> <golden.json> [--out result.json]      (or the path of <build>/data/engine.js)
  <build> = store/shops/<id> (or PORTMATCH2_BUILD/<id>). stdout: at most 5 misses (none with --out), `misses: N`, then ONE summary line (last).

The set runs on the DATA only: the products of `<build>/data_site.json` with the final values of `data/products.json`, and the shared
engine in Node (`portmatch/engine/` on `data/engine.js`). There is no web page and no browser (Alex, 2026-11-29).

golden.json = {"site": "11b", "hosts": {"<name>": {<slot>: <value>, ...}}, "cases": [
   {"id": "g001", "host": "<name>", "product": "<url or a unique text of the title>", "expect": ["block"],
    "why": "plain reason", "basis": "page quote or standard", "source": "URL", "checked": "2026-11-27", "by": "who wrote it"}]}
`expect` lists the ACCEPTED verdicts (fits / warn / block / unknown). A false allow = the site says fits (or warn) when the case accepts only block.
The set only grows: a new tester finding becomes a new case; a case is changed only when its basis was wrong (write why in `history`).
Exit 1 when a case cannot be found on the site or when any false allow exists.
"""
import argparse, json, re, sys
from pathlib import Path
from portmatch import paths
from portmatch.engine import run
from portmatch.engine.bundle import engine_path
from portmatch.ids import key

ID_RX = re.compile(r"[?&](?:product_id|id_product|products_id|p|id)=(\d+)(?!\d)", re.I)
PATH_ID_RX = re.compile(r"(?:^|/)(\d+)-[^/]*\.html?$")   # the shop's numeric product id leading the last path part


def shop_ids(site_dir):
    """G25w (wheels 30w): {the shop's own numeric product id: its crawled URL}, from the raw rows (<build>/raw/*.jsonl)"""
    out = {}
    for fp in sorted((Path(site_dir) / 'raw').glob('*.jsonl')) if (Path(site_dir) / 'raw').is_dir() else []:
        for line in fp.read_text(encoding='utf-8').splitlines():
            try: r = json.loads(line)
            except Exception: continue
            if str(r.get('id') or '').isdigit() and r.get('url'): out[str(r['id'])] = r['url']
    return out


def find_product(P, product, ids=None):
    """the product of a case, as the page finds it: by URL path (the site keeps the shop path or only the slug), then by a text of the
    title; it must be exactly ONE. Returns (u, None) or (None, error).
    G25w (wheels 30w): a URL with the shop's numeric product id («?route=product/product&product_id=28018») is the same product as its slug page:
    `ids` ({shop id: crawled url}, `shop_ids`) turns it into the crawled URL first."""
    f = lambda s: re.sub(r'\s+', ' ', (s or '').lower()).strip()
    m = ID_RX.search(product or '')
    if m and ids:
        if m.group(1) not in ids: return None, 'product not found'
        product = ids[m.group(1)]
    kc = key(product)
    ps = [p for p in P if key(p.get('u')) and (key(p['u']) == kc or kc.endswith('/' + key(p['u'])) or ('/' not in kc and key(p['u']).endswith('/' + kc)))]   # G20m: a bare slug
    pid = PATH_ID_RX.search(kc)
    if not ps and pid:   # 22m: the same product under another category folder or with a code after the slug (PrestaShop)
        ps = [p for p in P if (PATH_ID_RX.search(key(p.get('u'))) or [None, None])[1] == pid.group(1)]
    if not ps: ps = [p for p in P if f(product) in f(p.get('t'))]
    if len(ps) != 1: return None, ('ambiguous (%d products)' % len(ps)) if ps else 'product not found'
    return ps[0]['u'], None


def final_sets(site_dir):
    """G21: {product key: engine set} from the data export (data/products.json): the values the export added over the page values
    (learned keys, AI key map, Claude readings, inferred, owner). Empty when the shop has no data export."""
    p = Path(site_dir) / 'data' / 'products.json'
    if not p.exists(): return {}
    from portmatch.build import export_data
    return {x['id']: export_data.engine_set(x) for x in json.loads(p.read_text(encoding='utf-8')).get('products') or []}


def run_data(site, golden):
    """the set on the FINAL data (G21): products from data_site.json with the values of the data export over them (data/products.json,
    as matches.json), verdicts from the engine in Node. No browser."""
    site = Path(site); site = engine_path(site) if site.is_dir() else site; G = json.loads(Path(golden).read_text(encoding='utf-8')); hosts = G.get('hosts') or {}
    P = json.loads((site.parent.parent / 'data_site.json').read_text(encoding='utf-8')).get('P') or []
    FS = final_sets(site.parent.parent); IDS = shop_ids(site.parent.parent)
    res = []; evals = []; ids = []; c_u = {}
    for c in G['cases']:
        u, err = find_product(P, c['product'], IDS)
        if err: res.append({'id': c['id'], 'err': err}); continue
        evals.append(dict({'u': u, 'host': hosts.get(c.get('host')) or {}}, **({'set': FS[key(u)]} if key(u) in FS else {}))); ids.append(c); res.append(None); c_u[c['id']] = u
    it = iter(zip(ids, run.evaluate(site, evals)))
    for i, x in enumerate(res):
        if x is None:
            c, e = next(it)
            res[i] = {'id': c['id'], 'err': e['err']} if e.get('err') else {'id': c['id'], 'lvl': e['lvl'], 'msg': (e.get('msg') or '')[:200], 't': e.get('t'), 'r': e.get('r') or 'uncertain', 'host': c.get('host'), 'u': c_u[c['id']],
                                                                          'unk_slots': [x.get('slot') for x in e.get('parts') or [] if x.get('lvl') == 'unknown']}   # G19: which value is missing
    out = score(res, G['cases']); out['js_errors'] = []; out['site'] = G.get('site'); out['backend'] = 'data (engine in Node)'
    out['values'] = 'final (data/products.json)' if FS else 'page only (no data export: run export_data.py)'
    out['slots_no_host'] = slots_no_host(list((json.loads((site.parent.parent / 'site_config.json').read_text(encoding='utf-8')).get('slots') or {})), hosts); return out


def slots_no_host(slots, hosts):
    """buyer slots of the site that NO reference host of the set carries (class G15): a rule that reads such a slot always answers
    «nu știm» on this set, so the set cannot measure it. Reported, never a failure (some slots are the buyer's own, e.g. the rim bore)."""
    return sorted(s for s in slots if not any((h or {}).get(s) not in (None, '') for h in (hosts or {}).values()))


def score(results, cases):
    by = {c['id']: c for c in cases}; ok = fa = fb = miss = 0; rows = []
    for r in results:
        c = by[r['id']]; exp = c['expect'] if isinstance(c['expect'], list) else [c['expect']]
        if r.get('err'): miss += 1; rows.append(dict(r, expect=exp, result='missing')); continue
        good = r['lvl'] in exp
        false_allow = not good and r['lvl'] in ('fits', 'warn') and set(exp) <= {'block'}
        false_block = not good and r['lvl'] == 'block' and 'block' not in exp
        ok += good; fa += false_allow; fb += false_block
        rows.append(dict(r, expect=exp, result='ok' if good else 'FALSE ALLOW' if false_allow else 'false block' if false_block else 'wrong'))
    n = len(cases)
    return {'cases': n, 'correct': ok, 'correct_pct': round(100.0 * ok / n, 1) if n else 0.0, 'false_allows': fa, 'false_blocks': fb, 'missing': miss,
            'unknown': sum(1 for r in rows if r.get('lvl') == 'unknown'),
            'unknown_shop': sum(1 for r in rows if r.get('lvl') == 'unknown' and 'unknown' in r['expect']), 'rows': rows}   # G19: the shop did not write it


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('golden'); ap.add_argument('--out', help='write the full result (every row) here'); a = ap.parse_args(argv)
    o = run_data(a.site, a.golden)
    if a.out: Path(a.out).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    miss = [r for r in o['rows'] if r['result'] != 'ok']
    if not a.out:   # no file: the first 5 misses only
        for r in miss[:5]: print('%-11s %s expect %s got %s | %s | %s' % (r['result'], r['id'], '/'.join(r['expect']), r.get('lvl') or r.get('err'), (r.get('t') or '')[:50], (r.get('msg') or '')[:90]))
    if o.get('slots_no_host'): print('NOT MEASURED by this set (no reference host carries the slot): %s' % ', '.join(o['slots_no_host']))
    print('misses: %d (%s)' % (len(miss), 'rows in --out' if a.out else 'first %d shown above; --out FILE has every row' % min(5, len(miss))))
    print('golden %s: %d/%d correct (%.1f%%), false allows %d, false blocks %d, missing %d, «nu știm» %d (shop did not write it %d, ours %d)' % (o['site'], o['correct'], o['cases'], o['correct_pct'], o['false_allows'], o['false_blocks'], o['missing'], o['unknown'], o['unknown_shop'], o['unknown'] - o['unknown_shop']))
    return 1 if o['false_allows'] or o['missing'] or o['js_errors'] else 0


if __name__ == '__main__':
    sys.exit(main())
