"""T4: judge a pair of products with the real (local, Node) engine on a tiny fake build; no network."""
import json
import shutil

import jsonschema
import pytest

from portmatch import paths
from portmatch.build import pair_fit
from portmatch.packs import load_pack



def needs_build(f):
    """the test reads site_config.json and pack_used.json of the build of the invented shop craft1 (cached: fixture shop_build)"""
    return pytest.mark.xdist_group('craft1')(f)


SCHEMA = json.loads((paths.SCHEMA / 'pair_slots.schema.json').read_text(encoding='utf-8'))


def port(v, src='page'):
    return {'value': v, 'source': src}


def prod(pid, role, ports):
    return {'id': pid, 'url': 'https://shop.test/' + pid, 'title': pid, 'role': role, 'ports': ports}


def mm(x):
    return port({'mm': x, 'q': '%s mm' % x})


PRODUCTS = [
    prod('bead_ok.html', 'bead', {'hole_mm': mm(2.0)}),
    prod('bead_small.html', 'bead', {'hole_mm': mm(0.8)}),
    prod('bead_nohole.html', 'bead', {'hole_mm': port(None, 'missing')}),
    prod('cord_thin.html', 'cord', {'thickness_mm': mm(1.0)}),
    prod('cord_thick.html', 'cord', {'thickness_mm': mm(2.5)}),
    prod('cord_unknown.html', 'cord', {'thickness_mm': port(None, 'missing')}),
    prod('cord_untrusted.html', 'cord', {'thickness_mm': port({'mm': 1.0, 'q': '1 mm'}, 'missing')}),
    prod('pliers.html', 'pliers', {}),
]


@pytest.fixture(scope='module')
def build(tmp_path_factory, shop_build):
    d = tmp_path_factory.mktemp('fake_build')
    for f in ('site_config.json', 'pack_used.json'):
        shutil.copy(shop_build('craft1') / f, d / f)
    (d / 'data_site.json').write_text(json.dumps({'P': [{'t': p['title'], 'u': p['id'], 'r': p['role'], 'p': 1, 'sp': {}, 'c': []} for p in PRODUCTS]}), encoding='utf-8')
    (d / 'data').mkdir()
    (d / 'data' / 'products.json').write_text(json.dumps({'format': 1, 'site': 'fake', 'products': PRODUCTS}), encoding='utf-8')
    return d


def judge(build, a, b):
    return pair_fit.judge_pairs(build, [(a, b)], 'craft')[0]


@needs_build
def test_fits_thin_cord_through_big_hole(build):
    r = judge(build, 'bead_ok.html', 'cord_thin.html')
    assert r['verdict'] == 'fits' and r['direction'] == 'both' and r['reason']


@needs_build
def test_block_thick_cord_small_hole(build):
    r = judge(build, 'bead_ok.html', 'cord_thick.html')
    assert r['verdict'] == 'block' and r['reason'].startswith('Nu se potrivește')


@needs_build
def test_both_directions_give_the_same_pair_verdict(build):
    a = judge(build, 'bead_ok.html', 'cord_thick.html')
    b = judge(build, 'cord_thick.html', 'bead_ok.html')
    assert a['verdict'] == b['verdict'] == 'block'


@needs_build
def test_a_single_direction_decides_when_only_one_row_joins(build):
    rows = [r for r in pair_fit.load_rows('craft') if r['attr'] == 'thickness_mm']   # only the cord can be a host
    r = pair_fit.judge_pairs(build, [('bead_ok.html', 'cord_thick.html')], rows=rows)[0]
    assert r['verdict'] == 'block' and r['direction'] == 'a_on_b'


@needs_build
def test_no_proof_when_the_hole_of_a_is_missing(build):
    r = judge(build, 'bead_nohole.html', 'cord_thin.html')
    assert r['verdict'] == 'no_proof'


@needs_build
def test_no_proof_when_the_value_of_b_is_missing(build):
    r = judge(build, 'bead_ok.html', 'cord_unknown.html')
    assert r['verdict'] == 'no_proof' and 'missing' in r['reason']


@needs_build
def test_no_check_when_no_row_joins_the_roles(build):
    assert judge(build, 'bead_ok.html', 'bead_small.html')['verdict'] == 'no_check'
    assert judge(build, 'pliers.html', 'cord_thin.html')['verdict'] == 'no_check'
    assert judge(build, 'bead_ok.html', 'not_in_build.html')['verdict'] == 'no_check'


@needs_build
def test_missing_value_never_becomes_a_slot(build, monkeypatch):
    seen = []
    monkeypatch.setattr(pair_fit.run, 'evaluate', lambda js, evals: seen.extend(evals) or [{'u': e['u'], 'lvl': 'unknown', 'parts': []} for e in evals])
    r = pair_fit.judge_pairs(build, [('bead_ok.html', 'cord_unknown.html'), ('bead_ok.html', 'cord_untrusted.html'), ('bead_nohole.html', 'cord_thin.html')])
    assert [x['verdict'] for x in r] == ['no_proof'] * 3
    u = 'https://shop.test/'
    assert seen == [{'u': u + 'cord_unknown.html', 'host': {'hole_mm': 2.0}, 'set': {'r': 'cord', 'sp': {}}},          # no cord value is set
                    {'u': u + 'cord_untrusted.html', 'host': {'hole_mm': 2.0}, 'set': {'r': 'cord', 'sp': {}}},        # a value with source `missing` is not used
                    {'u': u + 'bead_nohole.html', 'host': {'cord_mm': 1.0}, 'set': {'r': 'bead', 'sp': {}}}]           # no hole slot and no hole value are invented


def test_slot_value_rules():
    row = {'value_key': 'mm'}
    assert pair_fit.slot_value(mm(1.5), row) == 1.5
    for bad in (port(None, 'missing'), port({'mm': 1.0}, 'missing'), port({'mm': 1.0}, 'not_applicable'), port([1.0, 2.0]), port({'mm': 0}), port({'lo': 1}), port(True), None):
        assert pair_fit.slot_value(bad, row) is None
    assert pair_fit.slot_value(dict(mm(2), varies=True), row) is None
    for src in ('page', 'ai_read', 'inferred', 'owner'):
        assert pair_fit.slot_value(port({'mm': 2}, src), row) == 2


def test_pair_slots_schema():
    doc = json.loads((paths.KNOWLEDGE / 'craft' / 'pair_slots.json').read_text(encoding='utf-8'))
    jsonschema.validate(doc, SCHEMA)
    bad = {'format': 1, 'market': 'craft', 'note': '', 'rows': [{'roles': ['x'], 'attr': 'a', 'slot': 's', 'with_roles': ['y'], 'basis': 'guess', 'source': 'a long enough source', 'note': ''}]}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, SCHEMA)


def test_rows_agree_with_the_pack():
    pack = load_pack('craft')
    rules = pack['engine']['rules']
    roles = {r.split('.')[-1] for g in pack['roles'].values() for r in g}
    for row in pair_fit.load_rows('craft'):
        reading = {r for rule in rules if 'h.' + row['slot'] in json.dumps(rule) for r in rule.get('roles') or []}
        assert set(row['with_roles']) <= reading, row['slot']
        assert set(row['roles']) <= roles and set(row['with_roles']) <= roles


def test_no_domain_word_in_pair_fit():
    text = open(pair_fit.__file__, encoding='utf-8').read().lower()
    for w in ('bead', 'cord', 'mărgel', 'margel', 'hole'):
        assert w not in text, w


def test_files_use_lf():
    for f in (pair_fit.__file__, str(paths.KNOWLEDGE / 'craft' / 'pair_slots.json'), str(paths.SCHEMA / 'pair_slots.schema.json'), __file__):
        assert b'\r\n' not in open(f, 'rb').read(), f
