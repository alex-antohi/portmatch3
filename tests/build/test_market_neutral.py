"""Shared build code reads market facts from the pack, never from beads defaults (network market, 2026-12-02):
map_attrs (`other_nouns`, `no_bare_number`, number `sources`) and pair_fit (market from pack_used.json, enum slots)."""
import json

import pytest

from portmatch.build import map_attrs, pair_fit
from portmatch.packs import load_pack

NUM = {'type': 'number', 'keys': ['dimensiuni', 'lungime'], 're': [r'^\s*\d+\s*x\s*(\d+)\s*$', r'lungime\s*:?\s*(\d+)\s*(?=mm)']}


def row(spec=None, desc='', title='Produs'):
    return {'id': '1', 'title': title, 'desc': desc, 'spec': spec or {}}


# ---------- other_nouns ----------
def test_map_all_passes_the_pack_other_nouns():
    syn = {'len_mm': dict(NUM, keys=[])}
    r = row(desc='Se recomandă pentru switch-uri cu lungime 300 mm.')
    got = lambda nouns: map_attrs.map_all([r], {'attr_synonyms': syn, 'other_nouns': nouns}, {'1': 'x'})[0]['1']['sp']
    assert got(None) == {'len_mm': 300.0}
    assert got(load_pack('network')['other_nouns']) == {}      # the length is the switch's, not this product's


# ---------- no_bare_number ----------
def test_bare_number_fallback_and_its_opt_out():
    r = row({'Dimensiuni': '600 x 2000 x 800'})
    assert map_attrs.map_row(r, None, {'d': NUM})[0] == {'d': 600.0}                      # old behaviour kept (craft)
    assert map_attrs.map_row(r, None, {'d': dict(NUM, no_bare_number=True)})[0] == {}       # opt-out: no value, never the width
    assert map_attrs.map_row(row({'Dimensiuni': '600 x 800'}), None, {'d': dict(NUM, no_bare_number=True)})[0] == {'d': 800.0}


def test_network_rack_depth_reads_no_width_and_keeps_one_number():
    syn = load_pack('network')['attr_synonyms']
    assert syn['rack_depth_mm'].get('no_bare_number') is True
    e = {'rack_depth_mm': syn['rack_depth_mm']}
    sp = lambda spec: map_attrs.map_row(row(spec, title='Cabinet'), 'rack', e)[0].get('rack_depth_mm')
    assert sp({'Dimensiuni exterioare (L x A)': '600 x 2000 x 800'}) is None
    assert sp({'Dimensiuni exterioare (L × A)': '600 × 800 mm'})['v'] == 800
    assert sp({'Adâncime exterioară': '80 cm'})['v'] == 800


# ---------- sources on a number entry ----------
def test_number_sources_without_desc_skip_the_description():
    r = row(desc='Lungime: 30 mm.')
    assert map_attrs.map_row(r, None, {'l': NUM})[0] == {'l': 30.0}
    assert map_attrs.map_row(r, None, {'l': dict(NUM, sources=['spec', 'title'])})[0] == {}
    assert map_attrs.map_row(r, None, {'l': dict(NUM, sources=['spec', 'desc'])})[0] == {'l': 30.0}


def test_no_craft_number_entry_sets_sources():
    # the description skip is the default only because no craft number entry lists `sources` (craft output unchanged)
    for k, e in load_pack('craft')['attr_synonyms'].items():
        if e.get('type') in ('number', 'range'):
            assert 'sources' not in e, k


# ---------- pair_fit ----------
def port(v, src='page'):
    return {'value': v, 'source': src}


def prod(pid, role, ports):
    return {'id': pid, 'url': 'https://shop.test/' + pid, 'title': pid, 'role': role, 'ports': ports}


ENUM_ROW = {'roles': ['rack'], 'attr': 'mount_width_in', 'value_key': 'k', 'slot': 'rack_width_in', 'with_roles': ['rack_shelf']}


@pytest.fixture
def net_build(tmp_path):
    (tmp_path / 'pack_used.json').write_text(json.dumps(load_pack('network'), ensure_ascii=False), encoding='utf-8')
    (tmp_path / 'data').mkdir()
    ps = [prod('rack19', 'rack', {'mount_width_in': port({'k': '19', 'q': '19 inch'})}),
          prod('rack_odd', 'rack', {'mount_width_in': port({'k': '21', 'q': '21 inch'})}),
          prod('shelf', 'rack_shelf', {'mount_width_in': port({'k': '19', 'q': '19 inch'})})]
    (tmp_path / 'data' / 'products.json').write_text(json.dumps({'format': 1, 'site': 'fake', 'products': ps}), encoding='utf-8')
    return tmp_path


def test_market_comes_from_pack_used(net_build, monkeypatch):
    seen = []
    monkeypatch.setattr(pair_fit, 'load_rows', lambda m: seen.append(m) or [])
    assert pair_fit.judge_pairs(net_build, [('shelf', 'rack19')])[0]['verdict'] == 'no_check'
    assert seen == ['network']
    pair_fit.judge_pairs(net_build, [('shelf', 'rack19')], 'craft')
    assert seen == ['network', 'craft']   # a named market still wins


def test_enum_value_fills_an_enum_slot(net_build, monkeypatch):
    seen = []
    monkeypatch.setattr(pair_fit.run, 'evaluate', lambda js, evals: seen.extend(evals) or [{'u': e['u'], 'lvl': 'fits', 'parts': [1], 'msg': 'ok'} for e in evals])
    r = pair_fit.judge_pairs(net_build, [('shelf', 'rack19'), ('shelf', 'rack_odd')], rows=[ENUM_ROW])
    assert [x['verdict'] for x in r] == ['fits', 'no_proof']        # «21» is not a value of the slot: no slot, never a guess
    assert [e['host'] for e in seen] == [{'rack_width_in': '19'}]


def test_slot_value_strings_need_an_enum():
    assert pair_fit.slot_value(port({'k': '19'}), ENUM_ROW) is None                 # no enum: only numbers (craft behaviour)
    assert pair_fit.slot_value(port({'k': '19'}), ENUM_ROW, {'19', '10'}) == '19'
    assert pair_fit.slot_value(port({'k': '19'}), ENUM_ROW, {'10'}) is None
    assert pair_fit.slot_value(port({'k': 19}), ENUM_ROW, {'19'}) == 19
    assert pair_fit.enum_slots(load_pack('network'))['rack_width_in'] == {'19', '10'}
    assert pair_fit.enum_slots(load_pack('craft')) == {}
