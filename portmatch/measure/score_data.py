#!/usr/bin/env python3
"""Data score: the ORIGINAL shop's data against the data WE created, on the same measures (L129). No browser, no web page.

  python -m portmatch.measure.score_data <build dir>      -> <build>/data/score.json + SCORE_DATA.md   (run portmatch.build.export_data first)
It reads the held-out sets (golden/), so it lives in measure/: the build never sees golden/ (decision 4).

Measures (each 0..1, the same formula for both sides):
  types    products whose product type is known: ours = a role; the shop = a shop category in which 95%+ of the products are one type
  ports    port values known, over the ports that apply: ours = page + inferred + owner; the shop = only values in its own spec fields
  decided  product x reference car questions with an answer (not «nu știm»): the shop gives none, except products with a compatible-car list
  correct  golden cases answered right (held-out set when there is one, else the working set); the shop answers none
score = 15 types + 35 ports + 20 decided + 30 correct; any false allow caps the score at 59 (a wrong «se potrivește» is the worst error).
"""
import argparse, json, sys
from collections import Counter, defaultdict
from pathlib import Path

from portmatch.ids import key
from portmatch.build import views

W = {'types': 15, 'ports': 35, 'decided': 20, 'correct': 30}


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def total(m, fa):
    s = round(sum(W[k] * (m.get(k) or 0) for k in W), 1)
    return min(s, 59.0) if fa else s


def golden_on_data(d, matches):
    idx = {(x['product'], x['buyer']): x['verdict'] for x in matches['matches']}
    out = {}
    for f in ('golden.json', 'holdout.json'):
        G = jl(d / 'golden' / f)
        if not G: continue
        ok = fa = n = 0
        for c in G['cases']:
            k = key(c['product']); pid = next((p for (p, buyer) in idx if buyer == c['host'] and (p == k or k.endswith('/' + p))), None)
            v = idx.get((pid, c['host']), 'unknown'); exp = c['expect'] if isinstance(c['expect'], list) else [c['expect']]; n += 1
            ok += v in exp; fa += v in ('fits', 'warn') and set(exp) <= {'block'}
        out[f.split('.')[0]] = {'cases': n, 'correct': ok, 'correct_pct': round(100.0 * ok / n, 1) if n else 0.0, 'false_allows': fa}
    return out


def score(site_dir):
    d = Path(site_dir); P = jl(d / 'data' / 'products.json')['products']; M = views.matches(d); Q = jl(d / 'review_queue.json') or {}
    n = len(P)
    # types
    ours_t = sum(1 for p in P if p['role'] != 'uncertain') / n if n else 0
    cat = defaultdict(Counter)
    for p in P:
        for c in p.get('categories') or ['']: cat[c][p['role']] += 1
    clean = {c for c, k in cat.items() if c and k.most_common(1)[0][1] / sum(k.values()) >= 0.95 and k.most_common(1)[0][0] != 'uncertain'}
    shop_t = sum(1 for p in P if any(c in clean for c in p.get('categories') or [])) / n if n else 0
    # ports
    app = [(p, a, v) for p in P for a, v in p['ports'].items() if v['source'] != 'not_applicable']
    src = Counter(v['source'] for _, _, v in app)
    ours_p = sum(src[s] for s in ('page', 'inferred', 'owner', 'ai_read')) / len(app) if app else 0
    shop_p = sum(1 for _, _, v in app if v['source'] == 'page' and v.get('where') == 'spec') / len(app) if app else 0
    # decided
    mm = M['matches']; ours_d = sum(1 for x in mm if x['verdict'] != 'unknown') / len(mm) if mm else 0
    raw = {}
    for f in sorted((d / 'raw').glob('*.jsonl')) if (d / 'raw').is_dir() else []:
        for l in f.read_text(encoding='utf-8').splitlines():
            if l.strip():
                try: x = json.loads(l); raw[key(x.get('url'))] = x
                except Exception: pass
    has_list = lambda r: any('compatib' in k.lower() for k in (r or {}).get('spec') or {})
    ruled = {x['product'] for x in mm}
    shop_d = sum(1 for p in P if p['id'] in ruled and has_list(raw.get(p['id']) or next((x for k, x in raw.items() if k.endswith('/' + p['id'])), None))) / len(ruled) if ruled else 0
    # correct
    g = golden_on_data(d, M); gk = 'holdout' if 'holdout' in g else 'golden' if 'golden' in g else None
    ours_c = g[gk]['correct_pct'] / 100 if gk else 0; fa = g[gk]['false_allows'] if gk else 0
    ours = {'types': round(ours_t, 3), 'ports': round(ours_p, 3), 'decided': round(ours_d, 3), 'correct': round(ours_c, 3)}
    shop = {'types': round(shop_t, 3), 'ports': round(shop_p, 3), 'decided': round(shop_d, 3), 'correct': 0.0}
    items = Q.get('items') or []
    return {'format': 1, 'site': d.name, 'products': n, 'weights': W, 'golden_set_used': gk,
            'shop': dict(shop, score=total(shop, 0)), 'ours': dict(ours, score=total(ours, fa), false_allows=fa),
            'port_sources': dict(src), 'golden': g, 'problems_open': dict(Counter(i['audience'] for i in items if i['status'] == 'open')),
            'note': 'The shop side counts only what its own data gives a program: typed products (clean categories), values in its spec fields, compatible-car lists. Search, texts and design are FE measures, not here.'}


def md(s):
    L = ['# Data score %s (%d products)' % (s['site'], s['products']), '', '| measure | weight | original shop | our data |', '|---|---:|---:|---:|']
    for k in W: L.append('| %s | %d | %.0f%% | %.0f%% |' % (k, W[k], 100 * s['shop'][k], 100 * s['ours'][k]))
    L += ['| **score** | 100 | **%.1f** | **%.1f** |' % (s['shop']['score'], s['ours']['score']), '',
          'Port values: %s. Golden set used: %s; false allows: %d. Open problems for people: %s.' % (s['port_sources'], s['golden_set_used'], s['ours']['false_allows'], s['problems_open']), '', s['note']]
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('--final', action='store_true', help='final test: refuse agent (testing) readings; export with --final first'); a = ap.parse_args()
    if a.final:   # L132: the final test counts only API readings (production path); agent readings are for testing
        P_ = json.loads((Path(a.site) / 'data' / 'products.json').read_text(encoding='utf-8'))['products']
        n_ = sum(1 for p in P_ for v in p['ports'].values() if v.get('source') == 'ai_read' and v.get('backend') != 'api')
        if n_: sys.exit('final score refused: %d port values come from test agents; run export_data.py --final (API readings only)' % n_)
    s = score(a.site)
    (Path(a.site) / 'data' / 'score.json').write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); (Path(a.site) / 'data' / 'SCORE_DATA.md').write_text(md(s), encoding='utf-8', newline='\n')
    print('%s: original shop %.1f, our data %.1f (types %.0f%%/%.0f%%, ports %.0f%%/%.0f%%, decided %.0f%%/%.0f%%, correct -/%.0f%%, false allows %d)' % (
        s['site'], s['shop']['score'], s['ours']['score'], 100 * s['shop']['types'], 100 * s['ours']['types'], 100 * s['shop']['ports'], 100 * s['ours']['ports'],
        100 * s['shop']['decided'], 100 * s['ours']['decided'], 100 * s['ours']['correct'], s['ours']['false_allows']))
