"""Bug (network, 2026-12-02): export_data stored an ai_read value bare («19») while a page value of the same port carries the pack's value
shape ({"k": "19", "q": "<quote>"}), so the engine rules could not read it (the pack needed twin rules). An ai_read value now gets the pack
shape, with the AI's checked quote as $q. No network, no paid call."""
import json
from pathlib import Path

import pytest

from portmatch.build import export_data as E


def _w(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')


@pytest.fixture
def build_root(tmp_path, monkeypatch):
    r = tmp_path / 'build'
    r.mkdir()
    monkeypatch.setenv('PORTMATCH2_BUILD', str(r))
    return r


def make_shop(root):
    """network shop: two patch panels; a has the width from the page (shaped), b only from an AI reading; b's height is an AI number"""
    d = Path(root) / 's1'
    _w(d / 'pack_used.json', {'domain': 'network'})
    page_w = {'k': '19', 'q': 'Panou 19"'}
    _w(d / 'data_site.json', {'shop': {'currency': 'RON'}, 'P': [
        {'u': 'https://x.ro/a', 't': 'Panou a', 'r': 'patch_panel', 'p': 10, 'sp': {'mount_width_in': page_w}},
        {'u': 'https://x.ro/b', 't': 'Panou b', 'r': 'patch_panel', 'p': 10, 'sp': {}}]})
    rows = [{'id': 1, 'url': 'https://x.ro/a', 'title': 'Panou a', 'spec': {}, 'desc': ''}, {'id': 2, 'url': 'https://x.ro/b', 'title': 'Panou b', 'spec': {}, 'desc': 'rack standard 19 inch, 1U'}]
    (d / 'raw').mkdir(parents=True, exist_ok=True)
    (d / 'raw' / 'products.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    _w(d / 'data' / 'ai_reads.json', {'format': 2, 'reads': {'k1': {'id': 'b', 'by': {'agent': {'model': 'm', 'values': {
        'mount_width_in': {'value': '19', 'quote': 'rack standard 19', 'check': 'quoted'},
        'height_u': {'value': 1.0, 'quote': '1U', 'check': 'quoted'}}}}}}})
    return d


def test_ai_read_value_gets_the_pack_shape(build_root):
    d = make_shop(build_root)
    out = E.build(d, write=False)
    P = {p['id']: p['ports'] for p in out['products']['products']}
    a, b = P[next(k for k in P if k.endswith('a'))], P[next(k for k in P if k.endswith('b'))]
    assert a['mount_width_in']['source'] == 'page' and set(a['mount_width_in']['value']) == {'k', 'q'}
    assert b['mount_width_in']['source'] == 'ai_read'
    assert b['mount_width_in']['value'] == {'k': '19', 'q': 'rack standard 19'}           # enum: the same shape as the page value
    assert b['mount_width_in']['quote'] == 'rack standard 19' and b['mount_width_in']['check'] == 'quoted'
    assert b['height_u'] == dict(b['height_u'], source='ai_read', value={'v': 1.0, 'q': '1U'})   # number: {v, q}


def test_shape_of_ai_value_multi_and_range():
    multi = {'type': 'enum', 'multi': True, 'shape': {'k': '$v', 'q': '$q'}}
    assert E.ai_value(multi, 'c13', 'C13') == {'k': ['c13'], 'q': 'C13'}                   # a list port: the page writes a list of keys
    rng = {'type': 'range', 'shape': {'lo': '$lo', 'hi': '$hi', 'q': '$q'}}
    assert E.ai_value(rng, 23.0, '23AWG') == 23.0                                         # a range is never made from one number: kept as read
    assert E.ai_value({'type': 'enum'}, '19', 'q') == '19'                                 # no shape in the pack: bare, as the page value
