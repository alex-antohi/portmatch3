#!/usr/bin/env python3
"""run_auto - ONE command: raw rows dir -> canonical -> roles -> attrs -> data_site -> site_config -> data/engine.js -> auto_report.md
(v2 decision 10: the pack is named by the call or by shop.json, never guessed)

  python -m portmatch.build.run_auto RAW_DIR --out OUT_DIR --pack craft [--allow-missing-img]
  python -m portmatch build <shop>        (reads shops/<id>/raw, writes store/shops/<id>, copies the stored AI answers first)

stdout: 2-3 lines (the counts, then `run_auto: exit N; report <OUT_DIR>/auto_report.md` last). The full report is that file.
Exit code: 0 = built, 2 = data problem (normalize / pack), 3 = the engine bundle failed."""
import argparse, json, os, re, shutil, sys, time
from collections import Counter
from pathlib import Path

from portmatch import paths
from portmatch.ai import category_map
from portmatch.build import detect_platform, normalize, classify_role, map_attrs, make_data, make_config
from portmatch.build.common import AutoError, fold, jdump, jload, load_pack
from portmatch.engine import bundle as engine_bundle
from portmatch.ids import key
from portmatch.packs import PackError

AI_FILES = ('category_map.json', 'key_map.json', 'ai_reads.json')
AI_DIRS = ('ai_catmap', 'ai_keymap', 'ai_jobs')


def stage_ai_answers(shop_id, out):
    """copy the stored AI answers of shops/<id>/ai/ to where the v1 stages look: <out>/data/ (category_map.json, key_map.json, ai_reads.json, ai_*/)"""
    src = paths.shop_dir(shop_id) / 'ai'; dst = Path(out) / 'data'
    if not src.is_dir():
        return []
    dst.mkdir(parents=True, exist_ok=True); done = []
    for n in AI_FILES:
        if (src / n).is_file():
            _stage_file(src / n, dst / n); done.append(n)
    for n in AI_DIRS:
        if (src / n).is_dir():
            for f in sorted((src / n).rglob('*')):
                if f.is_file():
                    t = dst / n / f.relative_to(src / n); t.parent.mkdir(parents=True, exist_ok=True); _stage_file(f, t)
            done.append(n + '/')
    return done


def _map_at(p):
    """the time of the newest answer in a category_map.json / key_map.json ('' = none)"""
    try: by = json.loads(p.read_text(encoding='utf-8')).get('by') or {}
    except (ValueError, AttributeError): return ''
    return max((b.get('at') or '' for b in by.values()), default='')


def _stage_file(f, t):
    """copy a stored AI file into the build; answers.jsonl lines and ai_reads.json reads already in the build are kept
    (merged by key, the build wins): a session agent may have answered there after the last save to shops/<id>/ai.
    For the same reason a category_map.json / key_map.json of the build stays when its answer is newer than the stored one"""
    if t.exists() and f.name in ('category_map.json', 'key_map.json') and _map_at(t) > _map_at(f): return
    if not t.exists() or f.name not in ('answers.jsonl', 'ai_reads.json'):
        shutil.copyfile(f, t); return
    if f.name == 'ai_reads.json':
        old, new = json.loads(f.read_text(encoding='utf-8')), json.loads(t.read_text(encoding='utf-8'))
        new['reads'] = dict(old.get('reads') or {}, **(new.get('reads') or {}))
        t.write_bytes(json.dumps(new, ensure_ascii=False, indent=1).encode('utf-8')); return
    lines = {}
    for p in (f, t):
        for l in p.read_text(encoding='utf-8').splitlines():
            try: lines[json.loads(l).get('key')] = l
            except (ValueError, AttributeError): pass
    t.write_bytes(''.join(l + '\n' for l in lines.values()).encode('utf-8'))


def prepare_pack(rows, shop, out, report):
    dom = shop.get('pack')
    if not dom:
        raise AutoError('no pack: name it with --pack or in shop.json "pack" (v2 never guesses a pack)')
    try:
        pack = load_pack(dom)
    except PackError as e:
        raise AutoError('pack %r cannot be loaded: %s' % (dom, e))
    report['pack_status'] = 'existing pack %s' % dom
    if not pack.get('attr_synonyms') or not pack.get('role_rules') or not (pack.get('engine') or {}).get('rules'):
        raise AutoError('pack %r is incomplete (attr_synonyms, role_rules and engine.rules are needed; v2 does not draft packs)' % dom)
    pack.setdefault('engine', {'version': 1, 'main_slots': [], 'rules': []})
    pack['engine'].setdefault('msgs', {'empty_host': 'Completează în stânga ce ai și fiecare produs primește un verdict.', 'nothing_related': 'Nu știm: nimic din ce ai completat nu se leagă de acest produs; verifică pe pagina lui.'})
    p = out / 'pack_used.json'
    jdump(pack, p)
    return pack, p


def merged_review(ra, rr, extra=()):
    items = [dict(x, source='attrs') for x in ra] + [dict(x, source='roles') for x in rr] + list(extra)
    items.sort(key=lambda x: -x.get('score', 0))
    return items


def coverage(rows, data):
    n = len(rows)
    f = lambda k: sum(1 for r in rows if r.get(k)) / max(1, n)
    P = data['P']
    per_role = {}
    for role in sorted({p['r'] for p in P}):
        ps = [p for p in P if p['r'] == role]
        per_role[role] = {'n': len(ps), 'with_sp': sum(1 for p in ps if p['sp'])}
    return {'rows': n, 'price': f('price') if False else sum(1 for r in rows if r.get('price') is not None) / max(1, n), 'img': f('img'), 'desc': f('desc'), 'brand': f('brand'), 'categories': f('categories'), 'stock_known': sum(1 for r in rows if r.get('stock') is not None) / max(1, n),
            'sp_any': sum(1 for p in P if p['sp']) / max(1, len(P)), 'per_role': per_role}


def run(raw, out, pack_name=None, allow_missing_img=False, shop=None):
    raw, out = Path(raw), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rep = {'steps': {}}
    shop = dict(shop) if shop is not None else (jload(raw / 'shop.json', {}) if raw.is_dir() else {})
    if pack_name:
        shop['pack'] = pack_name
    # 1 detect
    plan = detect_platform.detect(raw, shop.get('origin', ''))
    jdump(plan, out / 'crawl_plan.json'); rep['platform'] = plan['platform']
    # 2 normalize (loud failures propagate)
    rows, nrep = normalize.normalize_dir(raw, shop, allow_missing_img)
    jdump({'rows': rows, 'report': nrep}, out / 'canonical.json'); rep['normalize'] = {k: v for k, v in nrep.items() if k != 'notes'}
    # 3 pack
    pack, pack_path = prepare_pack(rows, shop, out, rep)
    # 4 roles
    catmap = category_map.applied(out); rep['category_map'] = len(catmap)
    roles, why, rcount, rev_roles = classify_role.classify_all(rows, pack, catmap)
    jdump({'roles': roles, 'why': why, 'counts': rcount}, out / 'roles.json'); rep['roles'] = rcount
    # 5 attrs
    mapped, rev_attrs = map_attrs.map_all(rows, pack, roles)
    jdump(mapped, out / 'mapped.json')
    # 6 data + config (slots, hosts, search words: the engine reads them)
    data, drep = make_data.build_data(rows, roles, mapped, pack, shop, why)
    jdump(data, out / 'data_site.json')
    facets = jload(raw / 'shop_facets.json') if raw.is_dir() and (raw / 'shop_facets.json').exists() else None
    cfg = make_config.build_config(data, pack, shop, facets)
    jdump(cfg, out / 'site_config.json'); jdump(make_config.tree(data), out / 'categories_tree.json')
    review = merged_review(rev_attrs, rev_roles)
    jdump(review, out / 'review.json')
    rep['cov'] = coverage(rows, data); rep['review'] = {'items': len(review), 'by_kind': dict(Counter(x['kind'] for x in review)), 'top': review[:8]}
    # 7 the data engine (one JS file, no web page; Alex 2026-11-29): golden.py / export_data.py run it in Node
    try:
        rep['engine'] = engine_bundle.build(out, pack_path)
    except SystemExit as e:
        rep['engine'] = {'error': str(e)[:400]}; write_report(out, shop, rep, 3); return 3
    code = 0
    write_report(out, shop, rep, code)
    return code


def write_report(out, shop, rep, code):
    c = rep.get('cov', {})
    L = ['# auto_report: %s' % (shop.get('domain') or shop.get('name') or out.name), '',
         'platform: %s | pack: %s | exit %s' % (rep.get('platform'), rep.get('pack_status'), code), '',
         '## Coverage', 'rows %s; price %.0f%%, image %.0f%%, description %.0f%%, brand %.0f%%, categories %.0f%%, stock known %.0f%%; products with any mapped sp: %.0f%%' % (c.get('rows'), 100 * c.get('price', 0), 100 * c.get('img', 0), 100 * c.get('desc', 0), 100 * c.get('brand', 0), 100 * c.get('categories', 0), 100 * c.get('stock_known', 0), 100 * c.get('sp_any', 0)),
         '', '| role | products | with sp |', '|---|---:|---:|'] + ['| %s | %d | %d |' % (r, v['n'], v['with_sp']) for r, v in (c.get('per_role') or {}).items()]
    L += ['', 'roles: %s' % rep.get('roles'), '', '## Review list', '%d items %s (review.json, ranked by products x (1 + rules affected))' % (rep.get('review', {}).get('items', 0), rep.get('review', {}).get('by_kind'))]
    for x in rep.get('review', {}).get('top', [])[:8]:
        L.append('- %s %s: %s products, %s rules' % (x['kind'], x.get('key') or x.get('attr') or x.get('signature'), x['products'], x.get('rules_affected')))
    e = rep.get('engine') or {}
    L += ['', '## Data engine', ('error: %s' % e['error']) if e.get('error') else '%s: %s bytes, %s products' % (e.get('path'), e.get('bytes'), e.get('products'))]
    (out / 'auto_report.md').write_text('\n'.join(L) + '\n', encoding='utf-8', newline='\n')
    jdump(rep, out / 'auto_report.json')


def short_summary(out, code):
    """2-3 lines about a finished run (the numbers of auto_report.json); the LAST line names the report file"""
    out = Path(out); rep = jload(out / 'auto_report.json', {}) or {}
    c = rep.get('cov') or {}; e = rep.get('engine') or {}
    L = []
    if c:
        L.append('rows %s, products %s, %d roles; review items %s' % (c.get('rows'), e.get('products'), len(rep.get('roles') or {}), (rep.get('review') or {}).get('items')))
    if e.get('error'):
        L.append('engine error: %s' % e['error'][:150])
    L.append('run_auto: exit %s; report %s' % (code, out / 'auto_report.md'))
    return L


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('raw'); ap.add_argument('--out', required=True); ap.add_argument('--pack'); ap.add_argument('--allow-missing-img', action='store_true')
    for old in ('--no-gate', '--no-load'): ap.add_argument(old, action='store_true', help=argparse.SUPPRESS)   # old briefs: accepted, no effect
    ap.add_argument('--gate-timeout', type=int, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    code = run(a.raw, a.out, a.pack, a.allow_missing_img)
    for line in short_summary(a.out, code): print(line)
    return code


if __name__ == '__main__':
    sys.exit(main())
