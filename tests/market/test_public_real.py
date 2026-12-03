"""Slow: take the cached builds of the real shops of the craft market (fixture shop_build, one xdist group per shop), copy them
into a temp build folder, make every public file (market_gap, fit_funnel, index) and check them together:
schemas, no leaked shop string, numbers that agree. This test also covers the old tests/market/test_gap_real.py (market_gap:
ports not empty, 0 < missing_pct < 100)."""
import json
import os
import subprocess
import sys

import pytest

from portmatch import paths
from portmatch.market import common, gap, index


def _run(args, env):
    r = subprocess.run([sys.executable] + args, cwd=str(paths.ROOT), capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]
    assert len(r.stdout.strip().splitlines()) <= 10, r.stdout


def _shops():
    return gap.market_shops('craft')


pytestmark = [pytest.mark.real, pytest.mark.skipif(not _shops(), reason='no craft shops in paths.SHOPS')]   # reads the real data folder


@pytest.mark.slow
@pytest.mark.parametrize('shop', [pytest.param(s, marks=pytest.mark.xdist_group(s)) for s in _shops()] or [pytest.param(None)])
def test_craft_shop_is_built(shop, shop_build):
    """the cached build of every craft shop exists (it is built here, once per worker; the file test below reads the same cache)"""
    assert (shop_build(shop) / 'data_site.json').is_file()


@pytest.mark.slow
def test_real_craft_public_files(tmp_path, shop_build, copy_build):
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT), PORTMATCH2_BUILD=str(tmp_path / 'b'))
    shops = _shops()
    assert len(shops) >= 3
    for s in shops:
        copy_build(s, tmp_path / 'b')
    pub = tmp_path / 'pub'
    for name, mod in (('market_gap', 'gap'), ('fit_funnel', 'funnel')):
        _run(['-m', 'portmatch.market.%s' % mod, 'craft', '--out', str(pub / ('%s.json' % name))], env)
    _run(['-m', 'portmatch.market.index', 'craft', '--dir', str(pub)], env)

    built = ('market_gap', 'fit_funnel')    # feed_readiness needs a crawl, not a build: not made here
    docs = {n: json.loads((pub / ('%s.json' % n)).read_text(encoding='utf-8')) for n in built}
    for n, doc in docs.items():
        common.validate(doc, n)
        assert doc['publishable'] and doc['method']['shop_count'] == len(shops), n
    assert docs['market_gap']['ports'] and 0 < docs['market_gap']['headline']['missing_pct'] < 100
    idx = json.loads((pub / 'index.json').read_text(encoding='utf-8'))
    common.validate(idx, 'public_index')
    assert sorted(f['name'] for f in idx['files']) == sorted(built)

    f = docs['fit_funnel']['funnel']
    parts = [f['products_role_unknown'], f['products_no_fit_port'], f['products_checkable']]
    if None not in parts and f['products_total'] is not None:
        assert sum(parts) == f['products_total']
    if None not in (f['products_no_value'], f['products_all_values'], f['products_checkable']):
        assert f['products_no_value'] + f['products_all_values'] <= f['products_checkable']

    text = ' '.join(json.dumps(d, ensure_ascii=False) for d in list(docs.values()) + [idx]).lower()
    for s in shops:
        sj = json.loads((paths.SHOPS / s / 'shop.json').read_text(encoding='utf-8'))
        for bad in (sj.get('domain'), sj.get('name'), sj.get('origin'), s):
            assert not bad or bad.lower() not in text, bad
