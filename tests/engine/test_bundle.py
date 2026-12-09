"""Engine bundle tests on a copy of the build of the invented shop craft1 (cached build, fixture shop_build).
 1 engine_path builds data/engine.js when it is missing; the file has no HTML
 2 node_runner.js runs it and gives a verdict for a product with a buyer host
 3 an input newer than the bundle (data_site.json) rebuilds it; an unchanged shop is not rebuilt
 4 a folder that is not a built shop (no site_config.json) builds nothing
 5 engine.js has no domain words (v1 run_tests.engine_is_generic)
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

import pytest

from conftest import ENGINE, needs_node, utf8_env
from portmatch import paths
from portmatch.engine import bundle as EB

STORED = ('data_site.json', 'site_config.json', 'pack_used.json', 'desc_kept.json')


def copy_shop(tmp_path, shop, shop_build, copy_build):
    return copy_build(shop, tmp_path, [f for f in STORED if (shop_build(shop) / f).exists()])


def run_node(runner, engine_js, evals):
    r = subprocess.run(['node', str(runner), str(engine_js)], input=json.dumps({'evals': evals}), capture_output=True, text=True, encoding='utf-8', env=utf8_env())
    assert r.returncode == 0, r.stderr[-500:]
    return json.loads(r.stdout)


@needs_node
@pytest.mark.xdist_group('craft1')
def test_bundle_built_and_runs(tmp_path, shop_build, copy_build):
    d = copy_shop(tmp_path, 'craft1', shop_build, copy_build)
    p = EB.engine_path(d)
    js = p.read_text(encoding='utf-8') if p.exists() else ''
    assert p.exists() and 'const DATA = ' in js and '<html' not in js.lower() and '<script' not in js.lower()
    P = json.loads((d / 'data_site.json').read_text(encoding='utf-8'))['P']
    u = next(x['u'] for x in P if x.get('r') not in (None, 'uncertain'))
    out = run_node(ENGINE / 'node_runner.js', p, [{'u': u, 'host': {}}])['results']
    assert out[0].get('lvl') in ('fits', 'warn', 'block', 'unknown'), out
    m0 = p.stat().st_mtime
    EB.engine_path(d)
    assert p.stat().st_mtime == m0   # an unchanged shop is not rebuilt
    time.sleep(0.05)
    os.utime(d / 'data_site.json', None)
    EB.engine_path(d)
    assert p.stat().st_mtime > m0   # a newer data_site.json rebuilds it


def test_no_site_config_builds_nothing(tmp_path):
    e = tmp_path / '99x'
    e.mkdir()
    (e / 'data_site.json').write_text('{"P": []}', encoding='utf-8')
    assert not EB.engine_path(e).exists()


def test_engine_is_generic():
    eng = (ENGINE / 'engine.js').read_text(encoding='utf-8')
    found = [w for w in ['iphone', 'galaxy', 'prusa', 'bambu', 'filament', 'husa', 'imprimanta', 'magsafe', 'mk3', 'pla', 'petg', 'prezon', 'piulita', 'janta'] if re.search(r'\b' + w + r'\b', eng, re.I)]
    assert not found, found
