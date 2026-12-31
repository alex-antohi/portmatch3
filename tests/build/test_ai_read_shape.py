"""Bug (network, 2026-12-02): export_data stored an ai_read value bare («19») while a page value of the same port carries the pack's value
shape ({"k": "19", "q": "<quote>"}), so the engine rules could not read it (the pack needed twin rules). An ai_read value now gets the pack
shape, with the AI's checked quote as $q. No network, no paid call."""
import json
from pathlib import Path

import pytest

from portmatch.build import export_data as E
from portmatch.ai import claude_read as CR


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
    K1 = CR.job_key('b', CR.page_text(rows[1]), [])   # the job key of b's current page text (the export reads no other reading)
    _w(d / 'data' / 'ai_reads.json', {'format': 2, 'reads': {K1: {'id': 'b', 'by': {'agent': {'model': 'm', 'values': {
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
    assert E.ai_value(rng, [22.0, 24.0], '22-24AWG') == {'lo': 22.0, 'hi': 24.0, 'q': '22-24AWG'}   # a range reading: lo/hi as a page range
    assert E.ai_value(rng, [23.0], '23AWG') == {'lo': 23.0, 'hi': 23.0, 'q': '23AWG'}       # one number: never wider than the quote says
    assert E.ai_value(dict(rng, ai_single='none'), [23.0], '23AWG') is None                # the pack does not use one number as a range
    assert E.ai_value(rng, 23.0, '23AWG') is None                                          # an old reading (asked as «a number»): not used
    assert E.ai_value({'type': 'range'}, [1.0, 2.0], 'q') == [1.0, 2.0]                     # no shape: the bare pair, as map_attrs gives it
    assert E.ai_value({'type': 'enum'}, '19', 'q') == '19'                                 # no shape in the pack: bare, as the page value


def test_old_range_reading_is_missing_and_a_range_reading_reaches_lo_hi(build_root):
    """Bug (3dprint round 2): an AI number on a range port counted as filled but had no lo/hi, so no rule read it"""
    d = make_shop(build_root)
    rng = 'awg_range'   # a range port of the patch panel
    st = json.loads((d / 'data' / 'ai_reads.json').read_text(encoding='utf-8'))
    st['reads'][next(iter(st['reads']))]['by']['agent']['values'][rng] = {'value': 23.0, 'quote': '23AWG', 'check': 'quoted'}
    _w(d / 'data' / 'ai_reads.json', st)
    out = E.build(d, write=False)
    b = next(p for p in out['products']['products'] if p['id'].endswith('b'))['ports']
    assert b[rng]['source'] in ('missing', 'not_applicable') and b[rng]['value'] is None   # no value (one port read by two attrs: not_applicable)
    st['reads'][next(iter(st['reads']))]['by']['agent']['values'][rng] = {'value': [22.0, 24.0], 'quote': '22-24AWG', 'check': 'quoted'}
    _w(d / 'data' / 'ai_reads.json', st)
    b = next(p for p in E.build(d, write=False)['products']['products'] if p['id'].endswith('b'))['ports']
    assert b[rng]['source'] == 'ai_read' and b[rng]['value']['lo'] == 22.0 and b[rng]['value']['hi'] == 24.0


def test_an_ai_reading_never_fills_a_port_the_page_contradicts(build_root):
    """Bug (3dprint, 2026-12-31): the title said one value and the sheet another; an old AI reading then filled the port as if it were known.
    A port in conflict stays missing: only the shop owner decides."""
    d = make_shop(build_root)
    cf = {'mount_width_in': {'values': {'title': '10', 'desc': '19'}, 'quotes': {}}}
    _w(d / 'mapped.json', {'2': {'sp': {}, 'prov': {}, 'conflicts': cf}})
    out = E.build(d, write=False)
    b = next(p['ports'] for p in out['products']['products'] if p['id'].endswith('b'))
    assert b['mount_width_in'] == {'value': None, 'source': 'missing'}
    assert b['height_u']['source'] == 'ai_read'                                            # the other ports keep their reading


def test_an_ai_reading_never_fills_a_port_under_a_final_veto(build_root, monkeypatch):
    """Bug: the pack's veto («several sizes on one page») emptied the page value, then an AI reading filled the port again.
    A veto marked `final` holds for the AI reading too."""
    d = make_shop(build_root)
    load = E.PORTS.load_pack
    def with_veto(name):
        pack = json.loads(json.dumps(load(name)))
        pack['attr_synonyms']['mount_width_in'].setdefault('veto', []).append({'name': 'several', 're': 'standard 19', 'final': True})
        return pack
    monkeypatch.setattr(E.PORTS, 'load_pack', with_veto)
    b = next(p['ports'] for p in E.build(d, write=False)['products']['products'] if p['id'].endswith('b'))
    assert b['mount_width_in'] == {'value': None, 'source': 'missing'}
    assert b['height_u']['source'] == 'ai_read'


def test_an_ai_range_is_cut_to_the_title_range_like_a_page_range(build_root, monkeypatch):
    """Bug: `within` (a page range is cut to the part inside the title's range) did not reach the AI reading of the same attribute"""
    d = make_shop(build_root)
    load = E.PORTS.load_pack
    def with_within(name):
        pack = json.loads(json.dumps(load(name)))
        pack['attr_synonyms']['awg_range']['within'] = {'attr': 'mount_width_in', 'roles': ['patch_panel']}
        return pack
    monkeypatch.setattr(E.PORTS, 'load_pack', with_within)
    _w(d / 'mapped.json', {'2': {'sp': {'mount_width_in': {'lo': 23.0, 'hi': 30.0}}, 'prov': {'mount_width_in': 'title'}}})
    st = json.loads((d / 'data' / 'ai_reads.json').read_text(encoding='utf-8'))
    st['reads'][next(iter(st['reads']))]['by']['agent']['values']['awg_range'] = {'value': [22.0, 24.0], 'quote': '22-24AWG', 'check': 'quoted'}
    _w(d / 'data' / 'ai_reads.json', st)
    b = next(p['ports'] for p in E.build(d, write=False)['products']['products'] if p['id'].endswith('b'))
    assert b['awg_range']['value'] == {'lo': 23.0, 'hi': 24.0, 'q': '22-24AWG'}
