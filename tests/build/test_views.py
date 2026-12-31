"""build/views.py: `ports` and `matches` are computed views (no files). Here: the small cases and the CLI."""
import json
import subprocess
import sys

import jsonschema
import pytest

from portmatch import paths
from portmatch.build import export_data, views

SCHEMA = paths.SCHEMA


def _schema(name):
    return json.loads((SCHEMA / ('%s.schema.json' % name)).read_text(encoding='utf-8'))


def _stub(tmp_path):
    """a build folder with a pack, one bead role, no engine.js"""
    d = tmp_path / 'shopx'
    (d / 'data').mkdir(parents=True)
    (d / 'pack_used.json').write_text(json.dumps({'domain': 'craft'}), encoding='utf-8')
    (d / 'data_site.json').write_text(json.dumps({'P': [{'u': 'https://x.example/p1', 'r': 'bead', 'sp': {}}, {'u': 'https://x.example/p2', 'r': 'uncertain', 'sp': {}}]}), encoding='utf-8')
    (d / 'data' / 'products.json').write_text(json.dumps({'format': 1, 'site': 'shopx', 'pack': 'craft', 'products': [
        {'id': 'x.example/p1', 'url': 'https://x.example/p1', 'role': 'bead', 'ports': {'hole_mm': {'value': 2.0, 'source': 'page', 'where': 'spec'}}}]}), encoding='utf-8')
    return d


def test_ports_view_is_the_market_ports_of_the_shop_roles(tmp_path):
    d = _stub(tmp_path)
    v = views.ports(d)
    assert v['site'] == 'shopx' and v['domain'] == 'craft' and v['ports']
    assert all('bead' in p['roles'] for p in v['ports'])   # only the roles the shop has
    jsonschema.validate(v, _schema('ports'))


def test_matches_view_empty_without_engine(tmp_path):
    d = _stub(tmp_path)
    v = views.matches(d)
    assert v['format'] == 2 and v['site'] == 'shopx' and v['matches'] == [] and v['buyers']
    jsonschema.validate(v, _schema('matches'))


def test_matches_view_empty_without_hosts(tmp_path, monkeypatch):
    d = _stub(tmp_path)
    monkeypatch.setattr(views.R, 'reference_hosts', lambda b: {})
    assert views.matches(d) == {'format': 2, 'site': 'shopx', 'buyers': {}, 'matches': []}


def test_matches_view_rows_come_from_the_engine(tmp_path, monkeypatch):
    d = _stub(tmp_path)
    (d / 'data' / 'engine.js').write_text('//', encoding='utf-8')
    monkeypatch.setattr(views.R, 'reference_hosts', lambda b: {'B1': {'h': 1}, 'B2': {'h': 2}})
    monkeypatch.setattr(views, 'engine_path', lambda b: d / 'data' / 'engine.js')
    seen = []
    monkeypatch.setattr(views.run, 'evaluate', lambda site, evals: seen.extend(evals) or [{'lvl': 'fits', 'msg': 'ok'}, {'msg': 'x' * 400}])
    v = views.matches(d)
    assert [(m['product'], m['buyer'], m['verdict']) for m in v['matches']] == [('x.example/p1', 'B1', 'fits'), ('x.example/p1', 'B2', 'unknown')]
    assert len(v['matches'][1]['reason']) == 300 and len(seen) == 2   # the uncertain product is not asked
    jsonschema.validate(v, _schema('matches'))


def test_engine_set_stays_importable_from_export_data():
    assert export_data.engine_set is views.engine_set
    pr = {'role': 'bead', 'ports': {'a': {'value': 1, 'source': 'inferred'}, 'b': {'value': 2, 'source': 'page', 'where': 'spec'}, 'c': {'value': 3, 'source': 'page', 'where': 'spec: k (learned key, 90% agree)'}}}
    assert views.engine_set(pr) == {'r': 'bead', 'sp': {'a': 1, 'b': 2, 'c': 3}}   # every final value (one engine_set, P2d)
    assert views.engine_set({'role': 'bead', 'ports': {'m': {'value': None, 'source': 'missing'}, 'v': {'value': [1, 2], 'source': 'page'},
                                                       'n': {'value': 4, 'source': 'not_applicable'}}}) == {'r': 'bead', 'sp': {}}


def test_cli_short_and_out_file(tmp_path):
    d = _stub(tmp_path)
    out = tmp_path / 'o' / 'ports.json'
    for view in ('ports', 'matches'):
        r = subprocess.run([sys.executable, '-m', 'portmatch.build.views', view, str(d), '--out', str(out)], capture_output=True, text=True, encoding='utf-8', cwd=str(paths.ROOT))
        assert r.returncode == 0, r.stderr
        assert 1 <= len(r.stdout.strip().splitlines()) <= 10
        raw = out.read_bytes()
        assert b'\r\n' not in raw and json.loads(raw.decode('utf-8'))['site'] == 'shopx'


def test_the_list_of_a_multi_port_is_a_value_and_a_list_of_variants_is_not():
    assert views.final_value({'value': ['a', 'b'], 'source': 'ai_read'}) == ['a', 'b']
    assert views.final_value({'value': ['a', 'b'], 'source': 'page', 'varies': True}) is None and views.final_value({'value': [1, 2], 'source': 'page'}) is None
    assert views.final_value({'value': [], 'source': 'page'}) is None and views.final_value({'value': True, 'source': 'page'}) is None
