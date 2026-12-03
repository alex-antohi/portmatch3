"""fit_funnel: unit tests on small fake build outputs (real craft pack: hole_mm for beads, thickness_mm for cords)."""
import json
import re
from pathlib import Path
import subprocess
import sys

import jsonschema
import pytest

from portmatch import paths
from portmatch.build import views
from portmatch.market import common, funnel

SCHEMA = json.loads((paths.SCHEMA / 'fit_funnel.schema.json').read_text(encoding='utf-8'))
_n = [0]


def _fake_matches(build_dir, ai_backends=None):
    """the fake shops have no engine: the matches view reads the fixture data/fake_matches.json"""
    return json.loads((Path(build_dir) / 'data' / 'fake_matches.json').read_text(encoding='utf-8'))


@pytest.fixture(autouse=True)
def _patch_views(monkeypatch):
    monkeypatch.setattr(views, 'matches', _fake_matches)


def _prod(role, ports):
    _n[0] += 1
    return {'id': 'secret-product-%d' % _n[0], 'url': 'https://www.shop-x.example.test/p', 'title': 'Secret Title', 'price': 12.5,
            'role': role, 'ports': ports}


def _bead(source, value=2.0):
    return _prod('bead', {'hole_mm': {'value': value, 'source': source}})


def _shop(tmp_path, sid, products, buyers=9, verdicts=None):
    """verdicts: {product index: [verdict, ...]}"""
    d = tmp_path / 'build' / sid / 'data'
    d.mkdir(parents=True)
    (d / 'products.json').write_text(json.dumps({'format': 1, 'site': 'shop-x.example.test', 'pack': 'craft', 'products': products}), encoding='utf-8')
    ms = [{'product': products[i]['id'], 'buyer': 'c%d' % k, 'verdict': v, 'reason': 'r'} for i, vs in (verdicts or {}).items() for k, v in enumerate(vs)]
    (d / 'fake_matches.json').write_text(json.dumps({'format': 2, 'site': 'x', 'buyers': {'c%d' % i: {} for i in range(buyers)}, 'matches': ms}), encoding='utf-8')
    s = tmp_path / 'shops' / sid
    s.mkdir(parents=True)
    (s / 'shop.json').write_text(json.dumps({'domain': 'shop-x.example.test', 'name': 'Secret Shop', 'pack': 'craft',
                                             'crawled': '2026-11-29', 'note': 'x'}), encoding='utf-8')


def _run(tmp_path):
    return funnel.fit_funnel('craft', build_root=tmp_path / 'build', shops_root=tmp_path / 'shops')


def _mixed(tmp_path, sid, k=1, buyers=9):
    """per shop (x k), 11 products: 1 uncertain, 2 no-fit-port role, 1 bead not_applicable (no fit port), 3 beads with value,
    2 beads missing, 1 bead null value, 1 cord missing. Checkable 7, all values 3, no value 4."""
    ps = []
    for _ in range(k):
        ps += [_prod('uncertain', {}), _prod('packaging', {}), _prod('packaging', {'hole_mm': {'value': None, 'source': 'missing'}}),
               _bead('page'), _bead('ai_read'), _bead('inferred'), _bead('missing', None), _bead('missing', None),
               _bead('not_applicable', None),
               _prod('cord', {'thickness_mm': {'value': None, 'source': 'missing'}}), _bead('page', None)]
    verdicts = {i: ['fits', 'unknown', 'block'] for i, p in enumerate(ps) if p['ports'].get('hole_mm', {}).get('value') == 2.0}
    verdicts[6] = ['fits', 'warn']      # a bead with no value: its verdicts are not counted
    _shop(tmp_path, sid, ps, buyers, verdicts)


def test_exact_counts_and_stages_add_up(tmp_path):
    for s in 'abc':
        _mixed(tmp_path, s)
    out = _run(tmp_path)
    assert out['publishable'] and out['reason'] is None
    f = out['funnel']
    assert f['products_total'] == 33 and f['products_role_unknown'] == 3 and f['products_no_fit_port'] == 9
    assert f['products_checkable'] == 21
    assert f['products_role_unknown'] + f['products_no_fit_port'] + f['products_checkable'] == f['products_total']
    assert f['products_all_values'] == 9 and f['products_no_value'] == 12
    assert f['products_no_value'] + f['products_all_values'] == f['products_checkable']   # no partial product in this data
    assert f['no_value_pct'] == round(100 * 12 / 21, 1)
    assert f['products_with_answer'] == 9
    c = out['checks']
    assert c['reference_buyers'] == 9 and c['fits'] == 9 and c['block'] == 9 and c['warn'] == 0 and c['decided'] == 18
    assert 'unknown' not in c
    jsonschema.validate(out, SCHEMA)


def test_partial_values_stage(tmp_path):
    # a checkable product (a role with two ports) with a value for one of two ports counts neither as no_value nor as all_values
    def two():
        return _prod('knitting_yarn', {'rec_hook': {'value': 4.0, 'source': 'page'}, 'rec_needle': {'value': None, 'source': 'missing'}})
    for s in 'abc':
        _shop(tmp_path, s, [two(), _bead('page'), _bead('missing', None)])
    f = _run(tmp_path)['funnel']
    assert f['products_checkable'] == 9 and f['products_all_values'] == 3 and f['products_no_value'] == 3
    assert f['products_with_answer'] == 0   # 3 partial products are in neither count; with a value: 6


def test_fewer_than_3_shops(tmp_path):
    for s in 'ab':
        _mixed(tmp_path, s)
    out = _run(tmp_path)
    assert not out['publishable'] and out['reason'] and out['funnel'] is None and out['checks'] is None
    jsonschema.validate(out, SCHEMA)


def test_dominance_hides_counts(tmp_path):
    _mixed(tmp_path, 'a', k=20)
    _mixed(tmp_path, 'b')
    _mixed(tmp_path, 'c')
    out = _run(tmp_path)
    f = out['funnel']
    assert f['products_total'] is None and f['no_value_pct'] is None and f['products_checkable'] is None
    jsonschema.validate(out, SCHEMA)


def test_unequal_buyers_error(tmp_path):
    _mixed(tmp_path, 'a')
    _mixed(tmp_path, 'b')
    _mixed(tmp_path, 'c', buyers=8)
    with pytest.raises(common.MarketDataError):
        _run(tmp_path)


def test_no_secret_in_dump(tmp_path):
    for s in 'abc':
        _mixed(tmp_path, s)
    dump = json.dumps(_run(tmp_path), ensure_ascii=False)
    for secret in ('secret', 'Secret', 'https://', 'www.'):
        assert secret not in dump
    assert not re.search(r'"(?:a|b|c)"', dump)


def _cli(tmp_path, out):
    code = ('import sys, json; from pathlib import Path; from portmatch.build import views; from portmatch.market import funnel\n'
            'views.matches = lambda b, ai_backends=None: json.loads((Path(b) / "data" / "fake_matches.json").read_text(encoding="utf-8"))\n'
            'orig = funnel.fit_funnel\n'
            'funnel.fit_funnel = lambda m: orig(m, build_root=%r, shops_root=%r)\n'
            'sys.exit(funnel.main([%r, "--out", %r]))' % (str(tmp_path / 'build'), str(tmp_path / 'shops'), 'craft', str(out)))
    return subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=str(paths.ROOT))


def test_cli_ok_and_not_publishable(tmp_path):
    for s in 'abc':
        _mixed(tmp_path, s)
    out = tmp_path / 'o' / 'fit_funnel.json'
    r = _cli(tmp_path, out)
    assert r.returncode == 0, r.stderr
    assert len(r.stdout.strip().splitlines()) <= 3
    assert b'\r\n' not in out.read_bytes()
    jsonschema.validate(json.loads(out.read_text(encoding='utf-8')), SCHEMA)
    (tmp_path / 'shops' / 'c' / 'shop.json').unlink()      # now 2 shops
    out2 = tmp_path / 'o2' / 'fit_funnel.json'
    r = _cli(tmp_path, out2)
    assert r.returncode == 2 and not out2.exists()


def test_no_market_word_in_code():
    src = (paths.ROOT / 'portmatch' / 'market' / 'funnel.py').read_text(encoding='utf-8').lower()
    for w in ('bead', 'mărgel', 'margel', 'cord', 'hole', 'needle', 'yarn', 'thread', 'craft'):
        assert not re.search(r'%s' % w, src), w


def test_hidden_count_cannot_be_computed_by_subtraction(tmp_path):
    """shop a gives all the uncertain products: products_role_unknown is hidden (one shop). total = unknown + no_fit_port + checkable would give it back."""
    def shop(sid, n_unknown):
        _shop(tmp_path, sid, [_prod('uncertain', {}) for _ in range(n_unknown)] + [_prod('packaging', {}) for _ in range(5)] + [_bead('page') for _ in range(5)] + [_bead('missing', None) for _ in range(5)])
    shop('a', 50)
    shop('b', 0)
    shop('c', 0)
    f = _run(tmp_path)['funnel']
    assert f['products_role_unknown'] is None
    for total, parts in (('products_total', ('products_role_unknown', 'products_no_fit_port', 'products_checkable')),):
        assert sum(f[k] is None for k in (total,) + parts) >= 2, f
