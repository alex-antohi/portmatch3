"""The bearings market pack (knowledge/bearings: bearings, V-belts, oil seals, O-rings, timing belts, round 1): it loads, it validates, every rule has
evidence, a rule that can block cites two independent domains (a maker or a standards body among them), the shop words map to ports, and the engine
gives the expected verdicts on invented rows."""
import json
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import jsonschema
import pytest

from portmatch import paths
from portmatch.build import classify_role, make_config, make_data, map_attrs
from portmatch.market.gap import fit_ports
from portmatch.packs import attr_labels, in_scope, load_pack, load_roles

MARKET = 'bearings'
KDIR = paths.KNOWLEDGE / MARKET
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
ROLES = {'bearing', 'v_belt', 'oil_seal', 'o_ring', 'timing_belt'}
MAKERS = {'cdn.standards.iteh.ai', 'ntnamericas.com', 'garlock.com', 'www.timken.com', 'a.storyblok.com', 'www.rubena.eu', 'www.gates.com', 'uk.misumi-ec.com', 'www.parker.com', 'www.jtekt.co.jp'}
OTHER_SOURCES = {'o-ring.info', 'blog.pgnbearings.com'}
HOST_RE = re.compile(r'\bh\.([a-z_][a-zA-Z0-9_]*)')
SP_RE = re.compile(r'\bsp\.([a-z_][a-zA-Z0-9_]*)')


@pytest.fixture(scope='module')
def pack():
    return load_pack(MARKET)


def jl(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def rules_of(pack):
    return pack['engine']['rules']


def evidence():
    return {q['id']: q for q in jl(KDIR / 'evidence' / (MARKET + '.json'))['quotes']}


def type_roles(pack):
    return {t['id'].split('.', 1)[1] for t in pack['types']}


def test_loads_and_index_schema(pack):
    jsonschema.validate(jl(paths.pack_dir(MARKET) / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    assert pack['domain'] == MARKET
    for k in ('attr_synonyms', 'role_rules', 'types', 'roles', 'ports', 'groups', 'name_ro', 'scope', 'open_questions', 'known_gaps'):
        assert pack.get(k), k
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'fact_cues.json'), jl(paths.SCHEMA / 'pack_fact_cues.schema.json'))
    jsonschema.validate(pack['scope'], jl(paths.SCHEMA / 'pack_scope.schema.json'))


def test_files_are_json_and_lf():
    files = [f for f in KDIR.rglob('*') if f.is_file()] + [Path(__file__)]
    assert len(files) > 30
    for f in files:
        b = f.read_bytes()
        assert b'\r\n' not in b, f
        if f.suffix == '.json':
            json.loads(b.decode('utf-8'))


def test_only_reference_sources_or_test_domains():
    for f in KDIR.rglob('*'):
        if f.is_file():
            for host in re.findall(r'https?://([^/"\s)]+)', f.read_text(encoding='utf-8')):
                assert host.endswith('.example.test') or host in MAKERS | OTHER_SOURCES, (f.name, host)


def test_rules_and_evidence(pack):
    ev = evidence()
    ids = {r['id'] for r in rules_of(pack)}
    assert len(ids) == len(rules_of(pack)) == 8
    for r in rules_of(pack):
        assert r['kind'] == 'table' and r['basis'] in BASES and set(r['roles']) <= type_roles(pack), r['id']
        e = ev[r['evidence_id']]
        assert r['evidence_id'] == r['evidence_ids'][0] and e['url'] == r['evidence_url'] and e['quote'] == r['evidence_quote'], r['id']
        assert all(r['id'] in ev[i]['rules'] for i in r['evidence_ids']), r['id']
    for e in ev.values():
        assert e['rules'] and set(e['rules']) <= ids, e['id']
    dec = (KDIR / 'decisions.md').read_text(encoding='utf-8')
    assert all('`%s`' % i in dec for i in ids)


def test_only_the_quoted_blocks(pack):
    ev = evidence()
    blocking = [r for r in rules_of(pack) if any(c['lvl'] == 'block' for c in r['cases'])]
    assert {r['id'] for r in blocking} == {'bearing_dims', 'bearing_bore', 'seal_dims', 'vbelt_profile', 'tbelt_pitch'}
    for r in blocking:
        hosts = {urlparse(ev[i]['url']).netloc for i in r['evidence_ids']}
        assert len(hosts) >= 2 and hosts & MAKERS, (r['id'], hosts)


def test_messages_follow_the_label_words(pack):
    want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}
    for r in rules_of(pack):
        for c in r['cases']:
            assert c['msg'].startswith(want[c['lvl']]), (r['id'], c['msg'])


def test_ports_labels_and_slots(pack):
    syn = pack['attr_synonyms']
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro') and (p['side'] == 'buyer' or p.get('label_product_ro')), p['key']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))):
        assert a in syn, a
    for s in set(HOST_RE.findall(json.dumps(rules_of(pack)))):
        assert s in ports, s
        assert ports[s]['kind'] != 'enum' or s in pack['engine']['labels'], s
    keys = set(ports) | set(syn)
    for product in (False, True):
        assert sorted(k for k in keys if not attr_labels(pack, product=product).get(k)) == []
    assert set(make_config.infer_slots(pack)) == set(HOST_RE.findall(json.dumps(rules_of(pack))))


def test_fit_ports(pack):
    fp = {p['id'] for p in fit_ports(pack)}
    assert fp == {'brg_code', 'vb_profile', 'vb_len', 'seal_id', 'seal_od', 'seal_w', 'or_id', 'or_cs', 'tb_pitch', 'tb_len', 'tb_width'}


def test_roles_are_in_the_catalogue_and_the_scope(pack):
    used = {x['role'] for x in pack['role_rules']['title']} | type_roles(pack) | set(pack['role_labels'])
    assert used <= set(load_roles())
    assert in_scope(pack) == type_roles(pack) == ROLES
    assert {r for _, rs in pack['groups'] for r in rs} == ROLES


def R(i, t, spec=None, desc=''):
    return {'id': str(i), 'title': t, 'categories': [], 'spec': spec or {}, 'desc': desc, 'variants': {}, 'url': 'https://shop.example.test/produs/p%d/' % i}


def role_of(title):
    return classify_role.classify_row(R(1, title), load_pack(MARKET)['role_rules'])[0]


def one(title, role, spec=None):
    mapped, _ = map_attrs.map_all([R(1, title, spec)], load_pack(MARKET), {'1': role})
    return {a: (v['v'] if isinstance(v, dict) and 'v' in v else v) for a, v in mapped['1']['sp'].items() if not a.endswith('_q')}


@pytest.mark.parametrize('title,role', [
    ('Rulment 6204 2RS SKF', 'bearing'), ('SKF rulment 30210', 'bearing'), ('Rulment 6203 pentru alternator', 'bearing'),
    ('Simering 35x52x7 TC', 'oil_seal'), ('O-ring NBR 20x3 mm', 'o_ring'), ('Oring 19x3,5', 'o_ring'),
    ('Curea SPA 1250 Lw', 'v_belt'), ('Curea 17x2500 Li', 'v_belt'), ('Curea B 2500', 'v_belt'), ('Curea HTD 8M 1000 latime 20 mm', 'timing_belt'), ('Curea AT10 1200', 'timing_belt'),
])
def test_role_of_title(title, role):
    assert role_of(title) == role


NO_ROLE = {
    'housed unit and insert': ['Rulment UC 205', 'Rulment UCFL 207 - 62470', 'Rulment YET 208-108', 'Rulment GYE30 XL KRR B', 'Rulment de insertie SA209'],
    'housing': ['Lagar cu rulment UCP 204', 'Suport rulment'],
    'clutch release': ['Rulment presiune ambreiaj 52x84x21'],
    'plain bearing': ['Cuzineti biela STD'],
    'inch set and wheel hub': ['Rulment LM11949/LM11910', 'Rulment roata fata', 'Set rulment roata'],
    'poly-V belt': ['Curea PJ 483', 'Curea 8PK2515', 'Curea PK 1200'],
    'banded belt': ['Curea 2HB3220 La', 'Curea HB3 4475 La'],
    'belt with an OEM number only': ['Curea AGRI 1514182', 'Curea 0203351 Z36949'],
    'chain, pulley, idler': ['Lant 08B-1', 'Roata lant 12B', 'Fulie curea SPA 125', 'Intinzator curea'],
    'other seals and kits': ['Simering caseta 100x130x14', 'Simering supapa 7 mm', 'V-ring 40', 'Set simeringuri motor', 'Simering de stergator 30x40x5'],
    'puller, grease, flange': ['Extractor rulment', 'Vaselina rulmenti', 'Flansa simering'],
    'fitting with a ring': ['Mufa rapida cu oring 8 mm'],
}


@pytest.mark.parametrize('what,titles', sorted(NO_ROLE.items()))
def test_no_role(what, titles):
    for t in titles:
        assert role_of(t) in ('drop', 'uncertain'), (what, t, role_of(t))


@pytest.mark.parametrize('title,code', [
    ('Rulment 6204 2RS', 6204), ('Rulment SKF6302-2RSH', 6302), ('RULMENT – 6210-2RS1/C3', 6210), ('Rulment NJ 307', 307), ('Rulment 624-2Z', 624),
    ('Rulment cu bile 62204', 62204), ('Rulment 25x52x15', None), ('Rulment 3-23-112-01', None), ('Rulment 1403254', None), ('Rulment 6204/6205', None),
    ('Rulment pompa U650 6-07-100-02', None), ('Rulment ax U650', None),
])
def test_bearing_code(title, code):
    assert one(title, 'bearing').get('brg_code') == code, title


def test_bearing_sizes_suffixes_and_seal():
    sp = one('Rulment 6204 2RS/C3 SKF 20x47x14', 'bearing')
    assert (sp['brg_id'], sp['brg_od'], sp['brg_w'], sp['brg_seal'], sp['brg_c3']) == (20, 47, 14, '2rs', 'yes') and 'brg_extra' not in sp
    assert 'brg_id' not in one('Rulment 6204', 'bearing')   # a code never gives sizes
    for t in ('Rulment 6306 2RSNR', 'Rulment 6314N', 'Rulment 6004 TN9/C3', 'Rulment 6310 ZZ/C4', 'Rulment 32005 X', 'Rulment 6207 E'):
        sp = one(t, 'bearing')
        assert sp.get('brg_extra') == 'yes' or sp.get('brg_sfx') or sp.get('brg_c4'), t
    assert 'brg_seal' not in one('Rulment 6204 ZZ/2RS', 'bearing')
    assert one('Rulment NU 213 ECP', 'bearing')['brg_prefix'] == 'nu'


@pytest.mark.parametrize('title,want', [
    ('Curea SPA 1250 Lw', {'vb_profile': 'spa', 'vb_len_ld': 1250}),
    ('Curea 17x2500 Li (B98)', {'vb_profile': 'b', 'vb_width': 17, 'vb_len_li': 2500}),
    ('Curea AX 29 737 Li/767 Ld', {'vb_profile': 'ax', 'vb_len_li': 737, 'vb_len_ld': 767}),
    ('Curea transmisie Z 10X6X1600 Li', {'vb_profile': 'z', 'vb_width': 10, 'vb_len_li': 1600}),
    ('Curea AVX 10x950 La', {'vb_profile': 'avx10', 'vb_len_la': 950}),
])
def test_v_belt_numbers(title, want):
    sp = one(title, 'v_belt')
    assert {k: sp.get(k) for k in want} == want, sp


def test_v_belt_traps():
    assert 'vb_profile' not in one('Curea 17x2500 Li', 'v_belt')          # the width alone gives no profile
    assert 'vb_profile' not in one('Curea 2450 Z51708', 'v_belt')         # an OEM number is no profile
    sp = one('Curea 20x1740/1760 Li', 'v_belt')
    assert 'vb_len_li' not in sp and 'vb_len_x' not in sp                  # two lengths under one mark
    assert 'vb_len_li' not in one('Curea B98', 'v_belt') and 'vb_len_x' not in one('Curea B98', 'v_belt')   # inches
    assert 'vb_len_la' not in one('Curea SPA pentru masina la 1000 ore', 'v_belt')   # «la» the word


def test_oil_seal_and_o_ring_numbers():
    sp = one('Simering 35x52x7 TC viton', 'oil_seal')
    assert (sp['seal_id'], sp['seal_od'], sp['seal_w'], sp['seal_type'], sp['seal_mat']) == (35, 52, 7, 'tc', 'fkm')
    assert one('Simering 22.23*38.1*6.35 TC', 'oil_seal')['seal_w'] == 6.35
    for t in ('Simering 20x30x7/8 mm', 'Semering 55-80-17 / 19', 'Simering 55x80x8x11', 'Simering 35x52'):
        assert 'seal_w' not in one(t, 'oil_seal'), t
    assert 'seal_id' not in one('Simering 3-23-112-01', 'oil_seal')
    sp = one('O-ring NBR 70 Shore A | 15x2,4 mm (interior x grosime)', 'o_ring')
    assert (sp['or_id'], sp['or_cs'], sp['or_mat'], sp['or_shore']) == (15, 2.4, 'nbr', 70)
    assert 'or_id' not in one('ORING', 'o_ring') and 'or_id' not in one('O-ring 3x69 mm', 'o_ring')


def test_timing_belt_numbers():
    sp = one('Curea HTD 8 M 1280 mm latime 30 mm', 'timing_belt')
    assert (sp['tb_pitch'], sp['tb_form'], sp['tb_len'], sp['tb_width']) == ('p8', 'htd', 1280, 30)
    sp = one('Curea AT10 1200', 'timing_belt')
    assert (sp['tb_pitch'], sp['tb_form'], sp['tb_len']) == ('p10', 'at', 1200) and 'tb_width' not in sp


ROWS = {
    'b6204': ('bearing', 'Rulment 6204 2RS SKF'), 'b6204c3': ('bearing', 'Rulment 6204 2RS C3'), 'b6204zz': ('bearing', 'Rulment 6204 ZZ'), 'b6204n': ('bearing', 'Rulment 6204 2RS NR'),
    'b6204bare': ('bearing', 'Rulment 6204'), 'b62204': ('bearing', 'Rulment 62204 2RS'), 'bnj': ('bearing', 'Rulment NJ 204'), 'b204': ('bearing', 'Rulment 7204 20x47x14'),
    'b6205': ('bearing', 'Rulment 6205 25x52x15'), 'bbad': ('bearing', 'Rulment 6407 100x35x25'), 'b30205': ('bearing', 'Rulment 30205 25x52x16.25'),
    's35': ('oil_seal', 'Simering 35x52x7 TC'), 's35w': ('oil_seal', 'Simering 35x52x10'), 's40': ('oil_seal', 'Simering 40x62x10'),
    's2w': ('oil_seal', 'Simering 35x52x7/8 mm'),
    'spa': ('v_belt', 'Curea SPA 1250 Ld'), 'spa_li': ('v_belt', 'Curea SPA 1250 Li'), 'spa_x': ('v_belt', 'Curea SPA 1250'), 'spa_o': ('v_belt', 'Curea SPA 1300 Ld'),
    'a_belt': ('v_belt', 'Curea A 1250 Ld'), 'spb': ('v_belt', 'Curea SPB 1250 Ld'), 'w': ('v_belt', 'Curea 13x1250 La'),
    'o20': ('o_ring', 'O-ring 20x3 mm'), 'o20cs': ('o_ring', 'O-ring 20x4 mm'), 'o_none': ('o_ring', 'ORING'),
    't8': ('timing_belt', 'Curea HTD 8M 1000 latime 20 mm'), 't5': ('timing_belt', 'Curea HTD 5M 1000 latime 20 mm'), 't8l': ('timing_belt', 'Curea HTD 8M 1200 latime 20 mm'),
}
B = {'brg_code': 6204, 'brg_seal': '2rs'}
SEAL = {'seal_id': 35, 'seal_od': 52, 'seal_w': 7}
SPA = {'vb_profile': 'spa', 'vb_len': 1250, 'vb_len_kind': 'ld'}
OR = {'or_id': 20, 'or_cs': 3}
TB = {'tb_pitch': 'p8', 'tb_form': 'htd', 'tb_len': 1000, 'tb_width': 20}
SH = {'brg_id': 20, 'brg_od': 47, 'brg_w': 14}
EXPECT = [
    ('b6204', B, 'fits'), ('b6204c3', B, 'warn'), ('b6204zz', B, 'warn'), ('b6204n', B, 'warn'), ('b6204bare', B, 'unknown'), ('b62204', B, 'unknown'),
    ('bnj', {'brg_code': 204}, 'unknown'), ('b204', B, 'unknown'), ('b204', SH, 'warn'), ('b6205', SH, 'block'), ('bbad', SH, 'unknown'), ('b6204', SH, 'unknown'),
    ('b6205', {'brg_code': 6204}, 'block'), ('b6204bare', {'brg_code': 6205}, 'block'), ('b30205', {'brg_code': 30204}, 'block'), ('bnj', {'brg_code': 205}, 'unknown'),
    ('b204', {'brg_code': 6204}, 'unknown'), ('b62204', {'brg_code': 6205}, 'unknown'),
    ('s2w', SEAL, 'warn'), ('s2w', dict(SEAL, seal_id=36), 'block'), ('s2w', dict(SEAL, seal_od=55), 'block'),
    ('b30205', {'brg_id': 25, 'brg_od': 52, 'brg_w': 15}, 'warn'),
    ('s35', SEAL, 'fits'), ('s35w', SEAL, 'warn'), ('s40', SEAL, 'block'), ('s35', dict(SEAL, seal_mat='fkm'), 'unknown'),
    ('spa', SPA, 'fits'), ('spa_li', SPA, 'warn'), ('spa_x', SPA, 'warn'), ('spa_o', SPA, 'warn'), ('a_belt', SPA, 'warn'), ('spb', SPA, 'block'), ('w', SPA, 'unknown'),
    ('o20', OR, 'fits'), ('o20cs', OR, 'warn'), ('o_none', OR, 'unknown'),
    ('t8', TB, 'fits'), ('t5', TB, 'block'), ('t8l', TB, 'warn'),
]


def verdicts(pack, table, expect):
    from portmatch.engine import bundle, run
    names = list(table)
    rows = [R(i, table[n][1]) for i, n in enumerate(names)]
    roles = {str(i): table[n][0] for i, n in enumerate(names)}
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, {r['id']: 'title' for r in rows})
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': rows[names.index(n)]['url'][len(shop['url_base']):], 'host': h} for n, h, _ in expect])
    return res


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts(pack):
    res = verdicts(pack, ROWS, EXPECT)
    wrong = [(n, h, lvl, r.get('lvl'), r.get('msg'), r.get('err')) for (n, h, lvl), r in zip(EXPECT, res) if r.get('lvl') != lvl]
    assert not wrong, '\n'.join(map(str, wrong))


def test_research_files(pack):
    h = jl(KDIR / 'hosts.json')
    slots = set(HOST_RE.findall(json.dumps(rules_of(pack))))
    assert set(h['slots_of_the_market']) <= slots
    for name, host in h['hosts'].items():
        assert set(host) <= slots and len(h['host_sources'][name]) >= 2, name
    doc = jl(KDIR / 'pair_slots.json')
    jsonschema.validate(doc, jl(paths.SCHEMA / 'pair_slots.schema.json'))
    assert jl(KDIR / 'rounds.json')['thresholds']['max_false_allows'] == 0
    terms = (KDIR / 'terms.md').read_text(encoding='utf-8')
    assert len([ln for ln in terms.splitlines() if ln.startswith('| ') and not ln.startswith('| term')]) >= 40


@pytest.mark.parametrize('line,profile', [('Coduri echivalente: B', 'b'), ('Coduri echivalente: B 98', 'b'), ('Coduri echivalente: SPA', 'spa'), ('Coduri echivalente:A', 'a'),
                                          ('Coduri echivalente: 32/D', 'd'), ('Coduri echivalente: 25', None)])
def test_v_belt_profile_from_the_equivalent_code_line(line, profile):
    row = dict(R(1, 'Curea transmisie 2500 mm'), facts=[['Material: cauciuc'], [line], ['La = Li + 51 mm']])
    del row['desc']
    sp = map_attrs.map_all([row], load_pack(MARKET), {'1': 'v_belt'})[0]['1']['sp']
    assert sp.get('vb_profile') == profile
    assert not [k for k in sp if k.startswith('vb_len')], sp


@pytest.mark.parametrize('title,d,D', [
    ('SIMERING BUTUC ROATA FATA JOHN DEERE 5310 / 150x180x14.5/16 / 2-08-122-03', 150, 180),
    ('SIMERING MERLO 12016896, 041695 190 mm x 215 x 15.5/17 mm', 190, 215),
    ('SIMERING ARBORE 122.7×146.2×13/19 RE17352, AR264', 122.7, 146.2),
    ('Simering auto 170x200x13,6/17,4 mm', 170, 200),
    ('Simering 150 mm x 180 mm x 14.5/16 mm', 150, 180),
])
def test_seal_with_two_widths_keeps_shaft_and_bore(title, d, D):
    sp = one(title, 'oil_seal')
    assert (sp.get('seal_id'), sp.get('seal_od'), sp.get('seal_w')) == (d, D, None)


@pytest.mark.parametrize('title', ['Oring John Deere R26375 279x3,4', 'Inel O 279 X 3.4 mm R26375, AL12345'])
def test_o_ring_with_oem_numbers(title):
    sp = one(title, 'o_ring')
    assert (sp.get('or_id'), sp.get('or_cs')) == (279, 3.4)


def test_htd_with_the_width_glued_to_the_pitch():
    sp = one('Curea Masa rapita claas HTD6355M15, 110265819, HTD635-5M15 5m635', 'timing_belt')
    assert (sp.get('tb_pitch'), sp.get('tb_form'), sp.get('tb_len'), sp.get('tb_width')) == ('p5', 'htd', 635, 15)


@pytest.mark.parametrize('title', ['Rulment ambreiaj 50x90x22 case 87345759', 'RULMENT AMBREIAJ 67X38 MM KUBOTA', 'Lagar 6204 fara rulment',
                                   'Inel scaun rulment 6204', 'Curea CT HTD 5M-12 mm, 8 metrii liniarii'])
def test_no_role_round_2(title):
    assert role_of(title) in ('drop', 'uncertain')


@pytest.mark.parametrize('text,d,cs', [('278.99 mm x 285.80 mm x 3.4 mm', 278.99, 3.4), ('O-ring 20 x 26 x 3', 20, 3), ('O-ring 20 x 30 x 3', None, None), ('278.99x285.80x3.4', 278.99, 3.4)])
def test_o_ring_with_three_numbers_is_id_od_section(text, d, cs):
    syn = load_pack(MARKET)['attr_synonyms']
    for key, want in (('or_id', d), ('or_cs', cs)):   # the same reading checks an AI answer (claude_read.verify)
        assert [v for vals, _ in map_attrs.find_numbers(syn[key], text) for v in vals] == ([] if want is None else [want]), key
    sp = one(text if text.startswith('O-ring') else 'O-ring ' + text, 'o_ring')
    assert (sp.get('or_id'), sp.get('or_cs')) == (d, cs)


@pytest.mark.parametrize('title,code,seal', [
    ('Rulment 62092RS', 6209, '2rs'), ('Rulment UTB62072RS', 6207, '2rs'), ('Rulment 622042RS', 62204, '2rs'), ('Rulment 6082RS', 608, '2rs'),
    ('Rulment 6202RS', 6202, '2rs'), ('Rulment 6210 ZZNR SKF', 6210, 'zz'), ('Rulment 6206 2RSNR', 6206, '2rs'),
])
def test_glued_suffixes(title, code, seal):
    sp = one(title, 'bearing')
    assert (sp.get('brg_code'), sp.get('brg_seal')) == (code, seal), sp


@pytest.mark.parametrize('title,sfx', [('Rulment 6210 ZZNR SKF', 'nr'), ('Rulment 6311 NRC3 SKF', 'nr'), ('Rulment 6206 2RS NR SKF', 'nr'), ('Rulment 6206 2RSNR', 'nr'), ('Rulment 6314N', 'n')])
def test_snap_ring_letters(title, sfx):
    sp = one(title, 'bearing')
    assert sfx in (sp.get('brg_sfx') or []), sp


def test_c3_glued_to_nr_and_c4():
    assert one('Rulment 6311 NRC3 SKF', 'bearing').get('brg_c3') == 'yes'
    assert one('Rulment 6310 ZZ/C4', 'bearing').get('brg_c4') == 'yes'


@pytest.mark.parametrize('title', ['Simering 45x52x4 KC', 'Simering fara arc 45x52x4'])
def test_seal_without_spring(title):
    assert one(title, 'oil_seal').get('seal_type') == 'kc'


@pytest.mark.parametrize('cue,profile', [('10x/Z', 'z'), ('13x/A', 'a'), ('17x/B', 'b'), ('22x/C', 'c'), ('32x/D', 'd'), ('40x/E', 'e'), ('32/D', 'd'), ('40/E', 'e')])
def test_v_belt_profile_cue_in_title_and_category(cue, profile):
    assert one('Curea %s 2500 Li' % cue, 'v_belt').get('vb_profile') == profile
    row = dict(R(1, 'Curea 2500 Li'), categories=['Curele trapezoidale %s' % cue])
    assert map_attrs.map_all([row], load_pack(MARKET), {'1': 'v_belt'})[0]['1']['sp'].get('vb_profile') == profile


@pytest.mark.parametrize('title', ['CAMASA RULMENT', 'Bucse L3408', 'Camasa rulment ax spate'])
def test_bush_and_sleeve_have_no_role(title):
    assert role_of(title) in ('drop', 'uncertain')


ROWS2 = {
    'plain': ('bearing', 'Rulment 6206 2RS SKF'), 'c3': ('bearing', 'Rulment 6206 2RS C3'), 'nr': ('bearing', 'Rulment 6206 2RS NR'),
    'bad': ('bearing', 'Rulment 6013 2RS 65x100x18'), 'badw': ('bearing', 'Rulment 6002 2RS 15x32x8'),
    'kc': ('oil_seal', 'Simering 45x52x4 KC'), 'notype': ('oil_seal', 'Simering 45x52x4'),
}
S6 = {'brg_code': 6206, 'brg_seal': '2rs'}
KS = {'seal_id': 45, 'seal_od': 52, 'seal_w': 4}
EXPECT2 = [
    ('plain', S6, 'fits'), ('plain', dict(S6, brg_sfx=['nr']), 'warn'), ('plain', dict(S6, brg_extra='yes'), 'warn'),
    ('plain', dict(S6, brg_c3='yes'), 'warn'), ('plain', dict(S6, brg_c4='yes'), 'warn'), ('c3', dict(S6, brg_c3='yes'), 'fits'), ('c3', dict(S6, brg_c4='yes'), 'warn'),
    ('nr', S6, 'warn'),
    ('bad', {'brg_code': 6013, 'brg_id': 65, 'brg_od': 100, 'brg_w': 18}, 'fits'),
    ('bad', {'brg_code': 6013, 'brg_id': 65, 'brg_od': 60, 'brg_w': 18}, 'unknown'),
    ('badw', {'brg_code': 6002, 'brg_id': 15, 'brg_od': 32, 'brg_w': 9}, 'unknown'),
    ('bad', {'brg_id': 65, 'brg_od': 60}, 'block'), ('bad', {'brg_code': 6014, 'brg_id': 70, 'brg_od': 110}, 'block'),
    ('kc', dict(KS, seal_type='tc'), 'warn'), ('notype', dict(KS, seal_type='tc'), 'warn'), ('notype', KS, 'fits'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts_review_1(pack):
    res = verdicts(pack, ROWS2, EXPECT2)
    wrong = [(n, h, lvl, r.get('lvl'), r.get('msg'), r.get('err')) for (n, h, lvl), r in zip(EXPECT2, res) if r.get('lvl') != lvl]
    assert not wrong, '\n'.join(map(str, wrong))
    assert 'NR' in res[1]['msg'] and 'C3' in res[3]['msg']


@pytest.mark.parametrize('code', ['VB', 'VC'])
def test_springless_type_code_stays(code):
    assert one('Simering fara arc 45x52x4 %s' % code, 'oil_seal').get('seal_type') == code.lower()


@pytest.mark.parametrize('title,sfx,c,rest', [
    ('Rulment 6008 2RS/C3GJN', None, ('c3',), 'yes'), ('Rulment 6201 ZZ/C2ELHT23', ['e'], ('c2',), 'yes'), ('Rulment 21308 MBC3', ['mb'], ('c3',), None),
    ('Rulment 21308 C3CCW33', ['cc', 'w33'], ('c3',), None), ('Rulment 22309 MBW33', ['mb', 'w33'], (), None), ('Rulment 22309 CCW33C3', ['cc', 'w33'], ('c3',), None),
    ('Rulment 22210 CKC3W33', ['c', 'k', 'w33'], ('c3',), None), ('Rulment 22210 CCK/C3W33', ['cc', 'k', 'w33'], ('c3',), None), ('Rulment 6309 ZNR (6309 NR)', ['nr', 'z'], (), None),
    ('Rulment 2206 E2RS1KTN9', ['e', 'k', 'tn9'], (), None), ('Rulment 22310 MAC4F80W', ['ma'], ('c4',), 'yes'), ('Rulment 6310 C4WT', None, ('c4',), 'yes'),
    ('Rulment 6208 ZZ/VA208 SKF', None, (), 'yes'), ('Rulment 6204 2RS SKF', None, (), None), ('Rulment 6204 2RS compresor U-650', None, (), None),
    ('Rulment 6205 ZZ FAG (25X52X15)', None, (), None), ('Rulment 6205 cu bile 12 lei 1234567', None, (), None),
])
def test_suffix_run(title, sfx, c, rest):
    sp = one(title, 'bearing')
    assert tuple(k for k in ('c2', 'c3', 'c4') if sp.get('brg_' + k)) == c, sp
    assert (sp.get('brg_sfx'), sp.get('brg_extra')) == (sfx, rest), sp


def test_glued_2rs_after_another_code():
    sp = one('Rulment BK26419 62052RS', 'bearing')
    assert (sp.get('brg_code'), sp.get('brg_seal')) == (6205, '2rs')
    assert 'brg_code' not in one('Rulment BK26419 62052RS 62062RS', 'bearing')


def test_o_ring_labelled_first_and_two_bare_numbers():
    row = dict(R(1, 'O-Ring 70×64 7-21-102-03'), facts=[['– Diametru exterior: 70 mm.'], ['– Diametru interior: 64 mm.']])
    del row['desc']
    sp = map_attrs.map_all([row], load_pack(MARKET), {'1': 'o_ring'})[0]['1']['sp']
    assert (sp.get('or_id'), sp.get('or_cs')) == (64, None), sp
    sp = one('O-ring 70x64', 'o_ring')
    assert 'or_id' not in sp and 'or_cs' not in sp
    assert (one('O-ring 20x5', 'o_ring').get('or_cs'), one('O-ring 120x8', 'o_ring').get('or_cs')) == (5, 8)
    assert (one('O-ring 10x3', 'o_ring').get('or_id'), one('O-ring 10x3', 'o_ring').get('or_cs')) == (10, 3)
    assert 'or_id' not in one('O-ring 12x8', 'o_ring') and 'or_id' not in one('O-ring 9x7', 'o_ring')


@pytest.mark.parametrize('title,want', [('Curea Tractoras | Cod OEM: A-22432-VH7-A00', None), ('Curea cod produs A 1250', None), ('Curea AB-12-A00', None),
                                        ('Curea A997 Lw – 13×1017 La', 'a'), ('Curea A 1250 cod 123', 'a')])
def test_no_profile_from_a_code(title, want):
    assert one(title, 'v_belt').get('vb_profile') == want


ROWS3 = {
    'p': ('bearing', 'Rulment 6008 2RS SKF'), 'gjn': ('bearing', 'Rulment 6008 2RS/C3GJN'), 'c3': ('bearing', 'Rulment 6008 2RS C3'), 'c2': ('bearing', 'Rulment 6008 2RS/C2'),
    'mb': ('bearing', 'Rulment 21308 MBC3'), 'cc': ('bearing', 'Rulment 21308 C3CCW33'), 'va': ('bearing', 'Rulment 6008 2RS/VA208'),
    'nbr': ('o_ring', 'O-ring NBR 120x8'),
}
P8 = {'brg_code': 6008, 'brg_seal': '2rs'}
M8 = {'brg_code': 21308, 'brg_sfx': ['mb'], 'brg_c3': 'yes'}
EXPECT3 = [
    ('p', P8, 'fits'), ('gjn', P8, 'warn'), ('c3', P8, 'warn'), ('c2', P8, 'warn'), ('p', dict(P8, brg_c2='yes'), 'warn'), ('va', P8, 'warn'),
    ('c3', dict(P8, brg_c3='yes'), 'fits'), ('mb', M8, 'fits'), ('cc', M8, 'warn'), ('mb', {'brg_code': 21308, 'brg_c3': 'yes'}, 'warn'),
    ('nbr', {'or_id': 120, 'or_mat': 'vmq'}, 'warn'), ('nbr', {'or_id': 120}, 'fits'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts_review_2(pack):
    res = verdicts(pack, ROWS3, EXPECT3)
    wrong = [(n, h, lvl, r.get('lvl'), r.get('msg'), r.get('err')) for (n, h, lvl), r in zip(EXPECT3, res) if r.get('lvl') != lvl]
    assert not wrong, '\n'.join(map(str, wrong))
    assert 'grosime' in res[-1]['msg']


@pytest.mark.parametrize('title,sfx,rest', [('Rulment 6308 Z NR SKF', ['nr', 'z'], None), ('Rulment 6309 M4 SKF', None, 'yes'), ('Rulment 6205 Z', ['z'], None),
                                            ('Rulment 6205 ZZ', None, None), ('Rulment 6205-2Z', None, None), ('Rulment 6004 2RSLTN9/C3VT162', ['tn9'], 'yes')])
def test_single_shield_and_other_codes(title, sfx, rest):
    sp = one(title, 'bearing')
    assert (sp.get('brg_sfx'), sp.get('brg_extra')) == (sfx, rest), sp


@pytest.mark.parametrize('title', ['Rulment D30 D72 B19 6306 2RSC3', 'Rulment de presiune 6010ZZC3'])
def test_c3_glued_to_the_seal_without_a_code_cue(title):
    assert one(title, 'bearing').get('brg_c3') == 'yes'


@pytest.mark.parametrize('title', ['Rulment 6212 ZZ VA 208 SKF', 'Rulment 22315 EK/C3 (22315 EJA/VA405) SKF', 'Rulment 6208 2Z/VA208 SKF'])
def test_a_special_version_code_is_an_undecoded_rest_wherever_it_stands(title):
    assert one(title, 'bearing').get('brg_extra') == 'yes'
