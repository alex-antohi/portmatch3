#!/usr/bin/env python3
"""engine_bundle.py - the DATA engine of one shop, with no web page (Alex, 2026-11-29: we work on the data only; the page is made later).

  python -m portmatch.engine.bundle <build dir>      -> <build dir>/data/engine.js

One JS file = `const DATA` (data_site.json) + `const PACK` (the engine part of the pack) + `const SITE` (site_config.json: slots, hosts,
search words) + the levers (engine/levers/*.js, byte for byte) + engine.js. `engine/run.py` runs it in Node (node_runner.js) and answers
{evals} -> {results} (golden.py, export_data.py, check_answers.py ...). Nothing here draws a page. A BE service function with a thin CLI.
"""
import argparse, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

from portmatch import paths
from portmatch.packs import load_pack
HERE = Path(__file__).resolve().parent; EXT = HERE / 'levers'
LEVERS = ['compat_list', 'site_ux', 'recipe_calc', 'gift_safety', 'search_norm']   # the levers beads uses (P2c); the others were removed
PACK_KEYS = ['engine', 'model_aliases', 'series_models', 'gift_hints', 'intent_section_rules', 'intent_synonyms', 'gloss', 'search_aliases', 'search_model_forms', 'domain', 'name_ro']


def jl(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(b): return hashlib.sha256(b).hexdigest()[:16]
def js_json(o): return json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def lever_src(name):
    b = (EXT / (name + '.js')).read_text(encoding='utf-8')
    if name == 'search_norm':   # a CommonJS module: wrapped so it is a global like the others
        return 'const SearchNorm = (function () { const module = {exports: {}};\n' + b + '\n; return module.exports; })();\n'
    return b + '\n'


def bundle(data, pack, cfg):
    """-> the JS text of the data engine"""
    if 'engine' not in pack: raise SystemExit('the pack has no `engine` section')
    eng = (HERE / 'engine.js').read_text(encoding='utf-8')
    parts = ['const DATA = %s;\nconst PACK = %s;\nconst SITE = %s;\n' % (js_json(data), js_json({k: pack[k] for k in PACK_KEYS if k in pack}), js_json(cfg))]
    parts += [lever_src(n) for n in LEVERS]
    parts.append('/*@engine sha256=%s*/\n%s\n' % (sha(eng.encode('utf-8')), eng))
    return ''.join(parts)


def check(js):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f: f.write(js); tmp = f.name
    r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True, encoding='utf-8', errors='replace'); os.unlink(tmp)
    return r.returncode, r.stderr[:1500]


def build(site_dir, pack_path=None):
    """<build dir> -> <build dir>/data/engine.js; returns {path, bytes, products}"""
    d = Path(site_dir); data = jl(d / 'data_site.json'); cfg = jl(d / 'site_config.json')
    pack = jl(pack_path) if pack_path else load_pack((jl(d / 'pack_used.json') if (d / 'pack_used.json').exists() else {}).get('domain') or 'auto')
    js = bundle(data, pack, cfg)
    rc, err = check(js)
    if rc: raise SystemExit('node --check failed on the engine bundle:\n' + err)
    out = d / 'data' / 'engine.js'; out.parent.mkdir(parents=True, exist_ok=True); out.write_text(js, encoding='utf-8', newline='\n')
    return {'path': str(out), 'bytes': len(js.encode('utf-8')), 'products': len(data['P'])}


def engine_path(site_dir):
    """<build dir>/data/engine.js, built now when it is missing or older than its inputs (data_site.json, site_config.json, the pack,
    engine.js, the levers). Every caller of the engine (engine/run.py) gets the path from here, so a fresh checkout or a copied shop just works."""
    d = Path(site_dir); out = d / 'data' / 'engine.js'
    if not ((d / 'data_site.json').exists() and (d / 'site_config.json').exists()): return out   # not a built shop (a test stub): nothing to build
    dom = ((jl(d / 'pack_used.json') if (d / 'pack_used.json').exists() else {}).get('domain') or 'auto')
    ins = [d / 'data_site.json', d / 'site_config.json', d / 'desc_kept.json', HERE / 'engine.js'] + [EXT / (n + '.js') for n in LEVERS] + list(paths.pack_dir(dom).rglob('*.json'))
    newest = max((p.stat().st_mtime for p in ins if p.exists()), default=0)
    if not out.exists() or out.stat().st_mtime < newest: build(d)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('--pack'); a = ap.parse_args()
    r = build(a.site, a.pack); print('engine bundle %s: %d bytes, %d products' % (r['path'], r['bytes'], r['products']))
