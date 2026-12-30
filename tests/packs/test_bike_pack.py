"""The bike market pack (knowledge/bike: tyre and tube ISO/ETRTO bead seat diameter and width, valve vs rim hole, chain speeds, cassette
freehub body, brake rotor mount and size, bottom bracket shell, width and spindle, seatpost, handlebar clamp, stem steerer; ported from the v1
pack `bike` plus new research): it loads, it validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two
independent domains (one a maker or a standard); every port has a unit or an enum and a Romanian label; every role is in the catalogue
and in the scope; the shop words map to ports; and the engine gives the expected verdicts on invented rows."""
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

MARKET = 'bike'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
V1_RULES = ['etrto', 'speeds', 'rotor_mount', 'freehub', 'rider', 'valve', 'other_part']   # the 7 engine rules of the v1 pack `bike`
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'www.parktool.com', 'parktool.com', 'www.schwalbe.com', 'sram.com', 'www.sram.com', 'enve.com', 'www.whiteind.com',
                       'www.iso.org', 'www.etrto.org', 'www.continental-tires.com', 'www.schwalbetires.com', 'www.canecreek.com', 'wheelsmfg.com'}
REFERENCE_HOSTS = MAKERS_OR_STANDARDS | {'www.sheldonbrown.com'}
HOST_RE = re.compile(r'\bh\.([a-z_][a-z0-9_]*)')
SP_RE = re.compile(r'\bsp\.([a-z_][a-z0-9_]*)')


@pytest.fixture(scope='module')
def pack():
    return load_pack(MARKET)


def jl(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def rules_of(pack):
    return pack['engine']['rules']


def type_roles(pack):
    return {t['id'].split('.', 1)[1] for t in pack['types']}


def host_slots(pack):
    return set(HOST_RE.findall(json.dumps(rules_of(pack), ensure_ascii=False)))


def evidence():
    return {q['id']: q for q in jl(KDIR / 'evidence' / (MARKET + '.json'))['quotes']}


# ---------------------------------------------------------------- loads and validates
def test_loads_and_index_schema(pack):
    jsonschema.validate(jl(paths.pack_dir(MARKET) / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    assert pack['domain'] == MARKET
    for k in ('attr_synonyms', 'role_rules', 'types', 'roles', 'ports', 'groups', 'name_ro', 'scope', 'open_questions', 'known_gaps'):
        assert pack.get(k), k
    assert rules_of(pack) and set(pack['engine']['msgs']) >= {'empty_host', 'nothing_related'}
    assert pack['blocked_sites'] == [] and pack['readable_sites'] == []   # no shop named in git
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'fact_cues.json'), jl(paths.SCHEMA / 'pack_fact_cues.schema.json'))
    jsonschema.validate(pack['other_nouns'], jl(paths.SCHEMA / 'pack_other_nouns.schema.json'))


def test_files_are_json_and_lf():
    files = [f for f in KDIR.rglob('*') if f.is_file()] + [Path(__file__)]
    assert len(files) > 30
    for f in files:
        b = f.read_bytes()
        assert b'\r\n' not in b, f
        if f.suffix == '.json':
            json.loads(b.decode('utf-8'))


def test_only_reference_sources_or_test_domains():
    """a link is a parts or tool maker, a reference site or a standard body; a shop page would be an invented *.example.test host"""
    for f in KDIR.rglob('*'):
        if f.is_file():
            for host in re.findall(r'https?://([^/"\s)]+)', f.read_text(encoding='utf-8')):
                assert host.endswith('.example.test') or host in REFERENCE_HOSTS, (f.name, host)


# ---------------------------------------------------------------- rules: kind, basis, evidence
def test_enough_rules_and_ports(pack):
    assert len(rules_of(pack)) >= 8
    assert len(fit_ports(pack)) >= 4


def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids))
    for r in rules_of(pack):
        assert r['kind'] in KINDS, r['id']
        assert r.get('basis') in BASES, r['id']
        assert r.get('slot'), r['id']
        assert set(r.get('roles') or []) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}


def _can_block(r):
    if r['basis'] not in CAN_BLOCK:
        return False
    if r['kind'] == 'table':
        return any(c['lvl'] == 'block' for c in r['cases'])
    return True


def test_no_block_on_practice_or_premise(pack):
    for r in rules_of(pack):
        if r['basis'] in ('practice', 'premise'):
            assert r.get('out_lvl') in (None, 'warn', 'unknown') and all(c['lvl'] != 'block' for c in r.get('cases') or []), r['id']


def test_every_rule_has_evidence(pack):
    ev = evidence()
    ids = {r['id'] for r in rules_of(pack)}
    for r in rules_of(pack):
        assert r.get('evidence_id') in ev, r['id']
        assert r['evidence_id'] == r['evidence_ids'][0] and set(r['evidence_ids']) <= set(ev), r['id']
        e = ev[r['evidence_id']]
        assert e['url'] == r['evidence_url'] and e['quote'] == r['evidence_quote'], r['id']
        for i in r['evidence_ids']:
            assert r['id'] in ev[i]['rules'], (r['id'], i)
    for e in ev.values():
        assert e['rules'] and set(e['rules']) <= ids, e['id']
        assert len(e['quote'].split()) < 15, e['id']
        assert e['url'].startswith('https://') and re.fullmatch(r'\d{4}-\d{2}-\d{2}', e['read']), e['id']


def test_block_rules_cite_two_independent_domains(pack):
    ev = evidence()
    for r in rules_of(pack):
        if _can_block(r) and r['basis'] != 'list':
            hosts = {urlparse(ev[i]['url']).netloc for i in r['evidence_ids']}
            assert len(hosts) >= 2 and hosts & MAKERS_OR_STANDARDS, (r['id'], hosts)
            assert (r.get('src') or {}).get('text'), r['id']


def test_list_basis_never_blocks_without_the_page(pack):
    for r in rules_of(pack):
        if r['basis'] == 'list':
            assert all(c['lvl'] != 'block' or c.get('quote') for c in r.get('cases') or []), r['id']


def test_messages_follow_the_label_words(pack):
    for r in rules_of(pack):
        m = r.get('msgs') or {}
        for k in ('below', 'above', 'block', 'unmet'):
            if k in m:
                start = 'Nu știm:' if r.get('out_lvl') == 'unknown' else 'Atenție:' if r['basis'] in ('practice', 'premise') or r.get('out_lvl') == 'warn' else 'Nu se potrivește:'
                assert m[k].startswith(start), (r['id'], k)
        for k in ('ok', 'fits', 'fits_wild', 'met'):
            if k in m:
                assert m[k].startswith('Se potrivește:') and 'nu știm' not in m[k].lower(), (r['id'], k)
        for k in ('missing_prod', 'missing_host', 'unknown', 'out_of_enum'):
            if k in m:
                assert m[k].startswith('Nu știm:'), (r['id'], k)
        for c in r.get('cases') or []:
            want = {'block': ('Nu se potrivește',), 'warn': ('Atenție:',), 'unknown': ('Nu știm:',), 'fits': ('Se potrivește:',)}[c['lvl']]
            assert c['msg'].startswith(want), r['id']


# ---------------------------------------------------------------- ports: unit or enum, labels
def test_no_port_without_a_unit_or_an_enum(pack):
    syn = pack['attr_synonyms']
    for a, e in syn.items():
        assert e['type'] in ('number', 'range', 'enum', 'bool'), a
        assert set(e.get('roles') or []) <= type_roles(pack), a
        if e['type'] == 'number':
            assert e.get('to') is not None, a
            for rx in e['re']:
                re.compile(rx)
        for rxs in (e.get('enum') or {}).values():
            for rx in rxs:
                re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] in ('numeric', 'enum', 'range', 'bool'), p['key']
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro'), p['key']
        assert p['side'] == 'buyer' or p.get('label_product_ro'), p['key']
    labels = pack['engine']['labels']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))):
        assert a in syn and a in ports, a
    for s in host_slots(pack):
        assert s in ports, 'buyer slot %s has no port (label, unit)' % s
        assert ports[s]['kind'] != 'enum' or s in labels, 'enum buyer slot %s has no engine.labels (select options)' % s


def test_every_attr_has_a_romanian_label(pack):
    keys = {p['key'] for p in pack['ports']} | set(pack['attr_synonyms'])
    for product in (False, True):
        lab = attr_labels(pack, product=product)
        assert sorted(k for k in keys if not lab.get(k)) == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'attr_labels.json'), jl(paths.SCHEMA / 'pack_attr_labels.schema.json'))


def test_buyer_slots_get_romanian_labels(pack):
    slots = make_config.infer_slots(pack)
    assert set(slots) == host_slots(pack)
    for n, s in slots.items():
        assert not s['label'].lower().startswith(n.replace('_', ' ')), n
    assert all(slots[s]['type'] == 'number' for s in ('tyre_width_mm', 'rotor_mm', 'seat_tube_mm', 'bar_clamp_mm'))
    assert all(slots[s]['type'] == 'select' for s in ('bsd', 'rim_valve', 'speeds', 'freehub', 'rotor_mount', 'bb_shell', 'bb_width', 'spindle', 'steerer_mm'))


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'bsd', 'tube_width_mm', 'valve', 'speeds', 'freehub', 'rotor_mount', 'rotor_mm', 'bb_shell', 'bb_width', 'spindle', 'seatpost_mm',
            'bar_clamp_mm', 'steerer_mm'} <= set(fp)
    assert all(p['label_ro'] and p['label_product_ro'] for p in fp.values())
    assert not set(fp) & set(pack['port_optional'])


# ---------------------------------------------------------------- roles: catalogue, scope, groups
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    sc = in_scope(pack)
    jsonschema.validate(pack['scope'], jl(paths.SCHEMA / 'pack_scope.schema.json'))
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k]} | {x['to'] for x in rr['veto']} | {x['role'] for x in rr['veto']}
    used |= type_roles(pack) | set(pack['type_roles'].values()) | set(pack['role_labels'])
    used -= {'uncertain'}   # a veto may send a title to the review queue
    assert used <= cat, sorted(used - cat)
    assert sc == type_roles(pack) and sc <= cat
    for r in rules_of(pack):
        assert set(r.get('roles') or []) <= sc, r['id']
    assert {r for _, rs in pack['groups'] for r in rs} == sc
    assert 'other' not in used and not [r for r in used if r.startswith('other')]


def test_role_rules_compile(pack):
    rr = pack['role_rules']
    for part in ('categories', 'title', 'veto', 'suspect'):
        for x in rr[part]:
            re.compile(x['re'])
            for k in ('page_re', 'unless'):
                if x.get(k):
                    re.compile(x[k])


def test_hosts_use_rule_slots(pack):
    h = jl(KDIR / 'hosts.json')
    slots = host_slots(pack)
    labels = pack['engine']['labels']
    assert set(h['slots_of_the_market']) == slots
    for name, host in h['hosts'].items():
        assert host and set(host) <= slots, name
        assert len(h['host_sources'].get(name) or []) >= 2, name
        for s, v in host.items():
            if s in labels:
                assert str(v) in labels[s], (name, s, v)
            else:
                assert isinstance(v, (int, float)) and v > 0, (name, s)


def test_rounds_pair_slots_and_research_files():
    r = jl(KDIR / 'rounds.json')
    assert r['market'] == MARKET and r['thresholds']['max_false_allows'] == 0 and r['rounds'] == []
    doc = jl(KDIR / 'pair_slots.json')
    jsonschema.validate(doc, jl(paths.SCHEMA / 'pair_slots.schema.json'))
    assert doc['market'] == MARKET
    assert jl(paths.pack_dir(MARKET) / 'known_gaps.json') and jl(paths.pack_dir(MARKET) / 'open_questions.json')
    terms = (KDIR / 'terms.md').read_text(encoding='utf-8')
    assert len([ln for ln in terms.splitlines() if ln.startswith('| ') and not ln.startswith('| term')]) >= 40
    dec = (KDIR / 'decisions.md').read_text(encoding='utf-8')
    for rid in [r['id'] for r in rules_of(load_pack(MARKET))] + V1_RULES:
        assert '`%s`' % rid in dec, rid


# ---------------------------------------------------------------- shop rows (invented)
def R(i, t, cats, spec, desc=''):
    return {'id': str(i), 'title': t, 'categories': cats, 'spec': spec, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


ROWS = [
    R(1, 'Cameră bicicletă SV17 28/47-622 valvă Presta 40 mm', [], {}),
    R(2, 'Camera bicicleta 26x1.75-2.125 (47/57-559) AV 40mm', [], {}),
    R(3, 'Camera 28 inch, valva Dunlop', [], {}),
    R(4, 'Anvelopă Grand Prix 700x25C', [], {}),
    R(5, 'Anvelopa MTB 29x2.25 (57-622)', [], {}),
    R(6, 'Anvelopa 26x1.95 (50-559)', [], {}),
    R(7, 'Anvelopa 28 x 1 3/8', [], {}),
    R(8, 'Lanț X11 11 viteze 118 zale', [], {}),
    R(9, 'Lant CN-HG40 6/7/8 viteze', [], {}),
    R(10, 'Lant bicicleta 9 viteze', [], {}),
    R(11, 'Lant Flattop 12 viteze', [], {}),
    R(12, 'Caseta Deore CS-M6100 12 viteze 10-51T Micro Spline', [], {}),
    R(13, 'Caseta CS-HG50 8 viteze 11-32T, corp HG', [], {}),
    R(14, 'Caseta XG-1275 Eagle 12 viteze 10-52 XD', [], {}),
    R(15, 'Caseta 105 11 viteze 11-28 HG', [], {}),
    R(16, 'Disc frana SM-RT56 160 mm 6 suruburi', [], {}),
    R(17, 'Disc frână SM-RT70 Center Lock 180mm', [], {}),
    R(18, 'Placute frana B01S', [], {}),
    R(19, 'Monobloc BB-MT501 BSA 68/73 mm Hollowtech II', [], {}),
    R(20, 'Monobloc DUB BB92 Press Fit', [], {}),
    R(21, 'Monobloc patrat BSA 68x113 mm', [], {}),
    R(22, 'Angrenaj Deore FC-M6100 Hollowtech II 170 mm', [], {}),
    R(23, 'Tija sa 27.2 x 350 mm aluminiu', [], {}),
    R(24, 'Tija de sa 31.6 mm telescopica', [], {}),
    R(25, 'Ghidon MTB 31.8 x 780 mm', [], {}),
    R(26, 'Ghidon oras 25.4 mm', [], {}),
    R(27, 'Pipa ghidon 60 mm 31.8 1 1/8"', [], {}),
    R(28, 'Pipa ghidon 90 mm 1 1/8', [], {}),
    R(29, 'Pinion filetat 7 viteze 14-28T', [], {}),
    R(30, 'Lant antifurt cu lacat 120 cm', [], {}),
    R(31, 'Camera video sport 4K', [], {}),
]
WANT_ROLES = ['bike_tube', 'bike_tube', 'bike_tube', 'bike_tyre', 'bike_tyre', 'bike_tyre', 'bike_tyre', 'bike_chain', 'bike_chain', 'bike_chain', 'bike_chain',
              'bike_cassette', 'bike_cassette', 'bike_cassette', 'bike_cassette', 'bike_brake_rotor', 'bike_brake_rotor', 'bike_brake_pad',
              'bike_bottom_bracket', 'bike_bottom_bracket', 'bike_bottom_bracket', 'bike_crankset', 'bike_seatpost', 'bike_seatpost', 'bike_handlebar',
              'bike_handlebar', 'bike_stem', 'bike_stem', 'bike_freewheel', 'uncertain', 'uncertain']


def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


@pytest.fixture(scope='module')
def built(pack):
    roles, why, _, _ = classify_role.classify_all(ROWS, pack)
    mapped, _ = map_attrs.map_all(ROWS, pack, roles)
    return roles, why, mapped


def test_shop_rows_roles(built):
    assert [built[0][r['id']] for r in ROWS] == WANT_ROLES


def test_shop_rows_values(built):
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built[2].items()}
    tw = {k: (v['tube_width_mm']['lo'], v['tube_width_mm']['hi']) for k, v in sp.items() if 'tube_width_mm' in v}
    sp = {k: {a: v for a, v in d.items() if a != 'tube_width_mm'} for k, d in sp.items()}
    assert sp['1'] == {'bsd': '622', 'valve': 'presta'} and tw['1'] == (28, 47)
    assert {k: v for k, v in sp['2'].items() if k != 'tube_width_in'} == {'bsd': '559', 'valve': 'schrader'} and tw['2'] == (47, 57)
    assert sp['3'] == {'valve': 'dunlop'}                                   # «28 inch» is never a BSD (622 or 635)
    assert sp['4'] == {'bsd': '622', 'tyre_width_mm': 25}                   # 700x25C = 622
    assert sp['5'] == {'bsd': '622', 'tyre_width_mm': 57} and sp['6'] == {'bsd': '559', 'tyre_width_mm': 50}
    assert sp['7'] == {}                                                    # an inch size alone
    assert sp['8'] == {'speeds': '11'} and sp['9'] == {'speeds': 'c678'} and sp['10'] == {'speeds': '9'}
    assert sp['11'] == {}                                                   # 12 speeds and Flattop on one page: a conflict, unknown
    assert sp['12'] == {'speeds': '12', 'freehub': 'microspline'} and sp['13'] == {'speeds': 'c678', 'freehub': 'hg'}
    assert sp['14'] == {'speeds': '12', 'freehub': 'xd'} and sp['15'] == {'speeds': '11', 'freehub': 'hg'}
    assert sp['16'] == {'rotor_mount': 'six_bolt', 'rotor_mm': 160} and sp['17'] == {'rotor_mount': 'centerlock', 'rotor_mm': 180}
    assert sp['19'] == {'bb_shell': 'bsa', 'bb_width': ['68', '73'], 'spindle': '24'}
    assert sp['20'] == {'bb_shell': 'pf41', 'bb_width': ['92'], 'spindle': 'dub'}      # round 5: «BB92» names the 92 mm shell only
    assert sp['21'] == {'bb_shell': 'bsa', 'bb_width': ['68'], 'spindle': 'square'}   # «68x113» = shell 68, axle 113 (round 2: read like «68/113»)
    assert sp['22'] == {'spindle': '24'}
    assert sp['23'] == {'seatpost_mm': 27.2} and sp['24'] == {'seatpost_mm': 31.6}
    assert sp['25'] == {'bar_clamp_mm': 31.8} and sp['26'] == {'bar_clamp_mm': 25.4}
    assert sp['27'] == {'bar_clamp_mm': 31.8, 'steerer_mm': '28.6'} and sp['28'] == {'steerer_mm': '28.6'}


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
ROAD, MTB29, MTB27 = 'Bicicletă de șosea 700C, valvă Presta', 'MTB 29" (622), gaură de valvă auto', 'MTB 27,5" (584), gaură de valvă auto'
DT11, DT12, DT9 = 'Transmisie 11 viteze, corp HG', 'Transmisie MTB 12 viteze, corp Micro Spline', 'Transmisie 9 viteze, corp HG'
CL160, B6 = 'Butuc Center Lock, disc de 160 mm', 'Butuc cu 6 șuruburi, disc de 180 mm'
BSA73, PF92 = 'Cadru BSA 73 mm, angrenaj Hollowtech II', 'Cadru Press Fit BB92, angrenaj DUB'
P272, P316, COCK = 'Tijă de șa 27,2 mm', 'Tijă de șa 31,6 mm', 'Ghidon și pipă 31,8 mm, furcă 1 1/8"'
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', ROAD, {}, 'fits', None),
    ('1', MTB29, {}, 'warn', 'valve'),                                     # a Presta tube in a car-valve hole: a grommet
    ('1', MTB27, {}, 'warn', 'bsd'),                                       # fix 2026-12-31: a 622 tube on a 584 rim warns (close diameters only sometimes share)
    ('2', ROAD, {}, 'block', 'valve'),                                     # a Schrader valve does not pass a Presta hole
    ('2', {}, {'bsd': '559', 'rim_valve': 'schrader', 'tyre_width_mm': 50}, 'fits', None),
    ('2', {}, {'bsd': '559', 'rim_valve': 'schrader', 'tyre_width_mm': 35}, 'warn', 'tube_width'),
    ('3', MTB29, {}, 'unknown', 'bsd'),                                    # «28 inch»: never fits
    ('3', {}, {'bsd': '622', 'rim_valve': 'schrader'}, 'unknown', 'bsd'),
    ('4', ROAD, {}, 'warn', 'tyre_width'),                                 # fix 2026-12-31: 3 mm narrower warns
    ('4', MTB27, {}, 'block', 'bsd'),
    ('5', MTB29, {}, 'fits', None),
    ('6', MTB29, {}, 'block', 'bsd'),
    ('7', ROAD, {}, 'unknown', 'bsd'),
    ('8', DT11, {}, 'fits', None),
    ('8', DT9, {}, 'warn', 'chain'),                                       # a narrower chain on fewer cogs
    ('8', DT12, {}, 'block', 'chain'),                                     # an 11-speed chain on 12 cogs: too wide
    ('9', DT11, {}, 'block', 'chain'),
    ('9', {}, {'speeds': 'c678'}, 'fits', None),
    ('10', DT11, {}, 'block', 'chain'),
    ('11', DT12, {}, 'unknown', 'chain'),
    ('12', DT12, {}, 'fits', None),
    ('12', DT11, {}, 'block', 'freehub'),
    ('13', DT9, {}, 'unknown', 'cassette_speeds'),                         # round 2: an 8-speed cassette on a 9-speed drivetrain never fits
    ('13', {}, {'freehub': 'hg_road11'}, 'warn', 'freehub'),               # 8-10 speed HG on the long road body: a spacer
    ('13', DT12, {}, 'block', 'freehub'),
    ('14', DT12, {}, 'block', 'freehub'),
    ('14', {}, {'freehub': 'xdr'}, 'warn', 'freehub'),                     # XD on XDR: the 1,85 mm spacer
    ('14', DT11, {}, 'block', 'freehub'),
    ('15', DT11, {}, 'unknown', 'freehub'),                                # HG 11 speed: short or long body, not proven
    ('16', B6, {}, 'warn', 'rotor_size'),
    ('16', CL160, {}, 'warn', 'rotor_mount'),                              # a 6-bolt rotor on Center Lock: an adapter
    ('17', B6, {}, 'block', 'rotor_mount'),                                # Center Lock never on a 6-bolt hub
    ('17', {}, {'rotor_mount': 'centerlock'}, 'fits', None),
    ('18', CL160, {}, 'unknown', None),                                    # pads: no model list, never fits
    ('19', BSA73, {}, 'fits', None),
    ('19', PF92, {}, 'block', 'bb_shell'),
    ('19', {}, {'bb_shell': 'bsa', 'bb_width': '68', 'spindle': 'dub'}, 'block', 'spindle'),
    ('19', {}, {'bb_shell': 'bsa', 'bb_width': '83', 'spindle': '24'}, 'block', 'bb_width'),
    ('20', PF92, {}, 'fits', None),
    ('21', BSA73, {}, 'block', 'bb_width'),                                # a 68 mm cartridge in a 73 mm shell
    ('22', BSA73, {}, 'unknown', 'crank_shell'),                           # round 3: a road crank (68 mm axle) on a 73 mm shell? the page gives no axle length
    ('22', {}, {'spindle': '24'}, 'fits', None),
    ('22', PF92, {}, 'block', 'spindle'),
    ('23', P272, {}, 'fits', None),
    ('23', P316, {}, 'warn', 'seatpost_small'),
    ('24', P272, {}, 'block', 'seatpost'),
    ('25', COCK, {}, 'fits', None),
    ('25', {}, {'bar_clamp_mm': 25.4}, 'block', 'bar_clamp'),
    ('26', COCK, {}, 'warn', 'bar_clamp_small'),
    ('27', COCK, {}, 'fits', None),
    ('27', {}, {'bar_clamp_mm': 35, 'steerer_mm': '28.6'}, 'block', 'bar_clamp'),
    ('27', {}, {'bar_clamp_mm': 31.8, 'steerer_mm': '38.1'}, 'block', 'steerer'),
    ('27', {}, {'bar_clamp_mm': 25.4, 'steerer_mm': '28.6'}, 'warn', 'bar_clamp_small'),
    ('28', COCK, {}, 'unknown', 'bar_clamp'),                              # no bar clamp on the page: the steerer alone never makes it fit
    ('4', {}, {}, 'unknown', None),                                        # empty host
]


def _host(h, extra):
    return dict(HOSTS[h] if isinstance(h, str) else h, **extra)


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts_on_shop_rows(pack, built):
    from portmatch.engine import bundle, run
    roles, why, mapped = built
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': _host(h, extra)} for rid, h, extra, _, _ in EXPECT])
        for (rid, h, extra, lvl, slot), r in zip(EXPECT, res):
            assert r['lvl'] == lvl, (rid, h, extra, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)
        empty = run.evaluate(p, [{'u': url[r['id']], 'host': {}} for r in ROWS if roles[r['id']] != 'uncertain'])
        assert not [x for x in empty if x['lvl'] == 'block']   # an empty host never blocks


# ---------------------------------------------------------------- round 2 (from the built rows of 12 shops; invented titles)
ROLE2 = [   # (title, categories, role)
    ('Anvelopa 120/90-17 K60 TT 64T M+S', ['Anvelope'], 'uncertain'),          # moto sizes in a tyre category
    ('Anvelopa 150/70 R18 TL 70V', ['Anvelope'], 'uncertain'),
    ('Anvelopa 2,75-21 TT 45P', ['Anvelope'], 'uncertain'),
    ('Camera 3,00/3,50-10 TR87', ['Camere'], 'uncertain'),
    ('Camera 2,25/2,50-19 TR4', ['Camere'], 'uncertain'),
    ('Camera Trotineta 10x2.125, Valva Auto Dreapta', ['Camere'], 'uncertain'),
    ('Anvelopa Carucior Handicap 37-590 26x1 3/8', [], 'uncertain'),
    ('Cauciuc Carucior Copii 8x2.0-5', ['Anvelope'], 'uncertain'),
    ('Cauciuc Plin 10x2.5 - 45 mm', ['Anvelope'], 'uncertain'),
    ('Banda protectoare 26', ['Anvelope bicicleta'], 'uncertain'),
    ('Valve tubeless 60mm negre', ['Anvelope'], 'uncertain'),
    ('Capac valva auto', ['Camere'], 'uncertain'),
    ('Camera 29x2.10 Ventil Auto 48 mm', [], 'bike_tube'),                      # «valvă auto» is a valve, not a car
    ('Anvelopa tubulara 28x25mm', [], 'bike_tubular'),
    ('Baieu 28X23 foldabil Road', ['Anvelope'], 'bike_tubular'),
    ('Unealta cu carlig pentru contrapiulita monobloc', [], 'uncertain'),
    ('Cheie Monobloc BSA', [], 'uncertain'),
    ('Extractor freewheel BT-404', [], 'uncertain'),
    ('Cheie pinioane freewheel removal', [], 'uncertain'),
    ('Placute pedale SPD-SL', [], 'uncertain'),
    ('Placute frana trotineta / bicicleta rotunde', [], 'uncertain'),
    ('Distantier placute frana 2 pistoane', [], 'uncertain'),
    ('Cartus tija sa dropper seatpost cartridge 34.9mm', [], 'uncertain'),
    ('Portbagaj Seatpost Carrier Spring Clamp', [], 'uncertain'),
    ('Angrenaj foaie 44T', [], 'uncertain'),
    ('Lanterna LED 250 lumeni', [], 'uncertain'),
    ('Lantisor schimbator butuc 3 viteze', [], 'uncertain'),
    ('Pinion casetat 8 viteze 11-32T', [], 'bike_cassette'),
    ('Pinion de 9V pe caseta cursiera 11-25T', [], 'bike_cassette'),
    ('Bloc de pinioane pe caseta 105 CS-R7000', [], 'bike_cassette'),
    ('Pinion Tiagra 12-28 10spd', [], 'bike_cassette'),
    ('Pinion pe filet 7V 14-28 T', [], 'bike_freewheel'),
    ('Pinioane pe filet 7 viteze 14-28T', [], 'bike_freewheel'),
    ('Caseta pinioane MF-TZ21 7V', [], 'bike_freewheel'),
    ('Caseta Ratchet XD Hybrid', [], 'uncertain'),
    ('Pinion cu filet 13T', [], 'bike_freewheel'),
    ('BBB Tija sa BSP-20 30.9/400mm', [], 'bike_seatpost'),
    ('Zoom Ghidon Mtb 580x25.4mm', [], 'bike_handlebar'),
    ('Pipa reglabila 0-60, furca filet 1-1/8", ghidon 25.4', [], 'bike_stem'),  # fix 2026-12-31: a quill stem is a stem; the fork type decides it
    ('Pipa RFR 31,8mm x 17, 80mm', [], 'bike_stem'),
    ('Lant KMC S1 Wide Single Speed 112 zale', [], 'bike_chain'),
    ('Butuc pedalier BB-ES300, BSA, ax Octalink, fara suruburi, 73-126mm', [], 'bike_bottom_bracket'),   # «șuruburi» inside is not a screw
    ('Monobloc pedalier 119 mm 2 rulmenti', [], 'bike_bottom_bracket'),
    ('Surub monobloc ISIS M15x1.0', [], 'uncertain'),
    ('Saboti frana cu surub 70 mm', [], 'bike_brake_pad'),
    ('Angrenaj 52T 170mm Alu, Dubla Protectie', [], 'bike_crankset'),
]


def test_round2_roles(pack):
    rows = [R(500 + i, t, c, {}) for i, (t, c, _) in enumerate(ROLE2)]
    roles = classify_role.classify_all(rows, pack)[0]
    got = [(t, roles[str(500 + i)]) for i, (t, _, _) in enumerate(ROLE2)]
    assert got == [(t, w) for t, _, w in ROLE2]


ROWS2 = [
    R(101, 'Camera 650X18/25C FV48 Presta', [], {}),
    R(102, 'Camera Race 28 Supersonic, 20/25-622/630, S60', [], {}),
    R(103, 'Camera Compact 20 Hermetic Plus, 32/47-406, A40', [], {}),
    R(104, 'Camera Compact 8, 54-110, D26', [], {}),
    R(105, 'Camera SCHWALBE AV13F Freeride 26 (54/75-559)', [], {}),
    R(106, 'Camera SCHWALBE SV16 28 (28/32-622/630)', [], {}),
    R(107, 'Camera 27.5X2.5/3.0 SV Plus 48mm', [], {}),
    R(108, 'Disc frana 203mm SM-RT30 pe centerlook', [], {}),
    R(109, 'Butuc pedalier BB-RS501 holowtech II', [], {}),
    R(110, 'Butuc pedalier BB-6200 Road MegaExo 24', [], {}),
    R(111, 'Monobloc Octalink 68x126 BB-ES25', [], {}),
    R(112, 'Monobloc BB BSA SQ 110,5/20,5 mm', [], {}),
    R(113, 'Pipa 31.8/70mm, gat furca 1.1/8', [], {}),
    R(114, 'Ghidon Atlas 35x800 40mm', [], {}),
    R(115, 'Anvelopa 650x23C', [], {}),
    R(116, 'Pinion Tiagra 12-28 10spd', [], {}),
    R(117, 'Anvelopa Road Race 700C', [], {'Balon [mm]': '28'}),
    R(118, 'Butuc pedalier Press Fit 86.5MM', [], {}),
    R(119, 'Anvelopa tubulara 28x25mm', [], {}),
    R(120, 'Camera 26x1.75 valva SV40', [], {}),
    R(121, 'Caseta pinioane Shimano CS-HG500 10 viteze 11-32T HG', [], {}),
    R(122, 'Caseta pinioane Shimano CS-HG400 9 viteze 11-34T HG', [], {}),
]


@pytest.fixture(scope='module')
def built2(pack):
    roles, why, _, _ = classify_role.classify_all(ROWS2, pack)
    mapped, _ = map_attrs.map_all(ROWS2, pack, roles)
    return roles, why, mapped


def test_round2_values(built2):
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built2[2].items()}
    tw = {k: (v['tube_width_mm']['lo'], v['tube_width_mm']['hi']) for k, v in sp.items() if 'tube_width_mm' in v}
    assert sp['101']['bsd'] == '571' and sp['101']['valve'] == 'presta' and tw['101'] == (18, 25)   # 650C = ISO 571
    assert sp['102']['valve'] == 'presta' and sp['103']['valve'] == 'schrader'   # Continental S / A codes
    assert built2[0]['104'] == 'uncertain'                                 # round 3: an 8" (54-110) scooter or pram tube is out of scope
    assert sp['105']['valve'] == 'schrader' and sp['105']['bsd'] == '559' and sp['106']['valve'] == 'presta'   # Schwalbe AV / SV codes
    assert 'valve' not in sp['107'] and 'valve' not in sp['120']           # a bare «SV» is Presta at one maker and Schrader at another
    assert sp['108'] == {'rotor_mount': 'centerlock', 'rotor_mm': 203}
    assert sp['109'] == {'spindle': '24'} and 'spindle' not in sp['110']   # «MegaExo 24»: no maker page read
    assert sp['111'] == {'bb_width': ['68'], 'spindle': 'octalink'}
    assert sp['112'] == {'bb_shell': 'bsa', 'spindle': 'square'}
    assert sp['113'] == {'bar_clamp_mm': 31.8, 'steerer_mm': '28.6'}
    assert sp['114'] == {'bar_clamp_mm': 35}
    assert sp['115'] == {'bsd': '571', 'tyre_width_mm': 23}
    assert sp['116'] == {'speeds': '10'}
    assert sp['117'] == {'bsd': '622', 'tyre_width_mm': 28}
    assert 'bb_shell' not in sp['118']                                     # «Press Fit 86,5»: PF41 (BB86) or PF46 (BB386EVO)
    assert sp['119'] == {} and built2[0]['119'] == 'bike_tubular'


EXPECT2 = [
    ('101', ROAD, {}, 'warn', 'bsd'),                                      # fix 2026-12-31: another diameter warns
    ('101', {}, {'bsd': '571', 'rim_valve': 'presta', 'tyre_width_mm': 23}, 'fits', None),
    ('115', ROAD, {}, 'block', 'bsd'),                                     # a 650C tyre on a 700C rim
    ('119', ROAD, {}, 'unknown', None),                                    # a tubular needs a tubular rim: never fits a clincher buyer
    ('111', BSA73, {}, 'block', None),
    ('114', COCK, {}, 'block', 'bar_clamp'),
    ('107', ROAD, {}, 'unknown', 'valve'),
    ('121', DT11, {}, 'unknown', 'cassette_speeds'),                       # a 10-speed cassette on an 11-speed drivetrain never fits
    ('121', DT9, {}, 'unknown', 'cassette_speeds'),
    ('122', DT9, {}, 'fits', None),                                        # same speed count, same freehub
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_round2_verdicts(pack, built2):
    from portmatch.engine import bundle, run
    roles, why, mapped = built2
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS2, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS2}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': _host(h, extra)} for rid, h, extra, _, _ in EXPECT2])
        for (rid, h, extra, lvl, slot), r in zip(EXPECT2, res):
            assert r['lvl'] == lvl, (rid, h, extra, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)


# ---------------------------------------------------------------- round 3 (review round 1 fixes 1-10; invented titles shaped like the built rows)
ROLE3 = [   # (title, categories, role)
    ('Set Anvelopa + Camera SXT 29 x 2.10(54-622) AV 33 mm Negru', ['Anvelope pe Sarma'], 'bike_tyre_tube_set'),   # fix 2: a set has its own role
    ('Set Cauciuc + Camera City Lite 28x2.0 Presta', ['Cauciucuri Bicicleta'], 'bike_tyre_tube_set'),
    ('Caseta Instant Drive 360 Micro Spline 12S', ['Butuci', 'Componente si accesorii butuci'], 'uncertain'),   # fix 3: a freehub body
    ('Corp caseta freehub body Micro Spline', [], 'uncertain'),
    ('Anvelopa pliabila Hometrainer II 50-584 negru', ['Anvelope'], 'uncertain'),          # fix 7: trainer-only tyre
    ('Anvelopa Airless Solid rubber Semi-slick anti-puncture 700x28c', ['Anvelope'], 'uncertain'),   # fix 7: airless / solid
    ('Anvelopa Tannus Armour 700x28c', [], 'uncertain'),
    ('Camera 2 1/4-19 SV40', ['Anvelopa moto', 'Camera aer moto'], 'uncertain'),         # fix 7: moto category
    ('Camera 25-540/541 24x1 FV', ['Anvelopa pt carucior handicap', 'Camera pt carucior handicap'], 'uncertain'),
    ('Placute Frana Disc Semi-Metalice Rotunde 18mm cu Ureche', ['Piese Trotinete'], 'uncertain'),
    ('Camera 8 1/2 x 2 AV 25mm', [], 'uncertain'),                                        # scooter / pram sizes
    ('Camera Compact 8, 54-110, 8x1/2-1 3/4, D26', [], 'uncertain'),
    ('Caseta Deore CS-M6100 12 viteze 10-51T Micro Spline', [], 'bike_cassette'),         # still a cassette
    ('Anvelopa MTB 29x2.25 (57-622)', ['Anvelope'], 'bike_tyre'),
    ('Camera 28/47-622 valva Presta', ['Camere'], 'bike_tube'),
]


def test_round3_roles(pack):
    rows = [R(700 + i, t, c, {}) for i, (t, c, _) in enumerate(ROLE3)]
    roles = classify_role.classify_all(rows, pack)[0]
    got = [(t, roles[str(700 + i)]) for i, (t, _, _) in enumerate(ROLE3)]
    assert got == [(t, w) for t, _, w in ROLE3]


ROWS3 = [
    R(201, 'Anvelopa MTB 29x2.40 (60-622)', [], {}),
    R(202, 'Anvelopa 700x25C (25-622)', [], {}),
    R(203, 'Anvelopa Road 28-622', [], {}),
    R(204, 'Anvelopa Road Race 700C', [], {}),
    R(205, 'Anvelopa 27.5x2.25 (57-584)', [], {}),
    R(206, 'Set Anvelopa + Camera SXT 29 x 2.10(54-622) AV 33 mm Negru', [], {}),
    R(207, 'Set Cauciuc + Camera City Lite 28x2.0 Presta', [], {}),
    R(209, '25/35-622 AV Camera', ['Camere'], {}, '25/35-622/630 / (700x25/38 C)'),
    R(210, 'Camera 700x25/38 C Presta', [], {}),
    R(211, 'Camera 29 Plus AV 48mm', [], {'ETRTO': '622'}),
    R(212, 'Camera 16x1.75 (47/57-305) AV', [], {}),
    R(213, 'Camera 28/32-630 Presta', [], {}),
    R(214, 'Caseta Micro Spline 10-51T', [], {}),
    R(215, 'Disc frana Center Lock SM-RT64', [], {}),
    R(216, 'Angrenaj Deore 170 mm', [], {}),
    R(217, 'Tija de sa carbon 350 mm', [], {}),
    R(218, 'Ghidon MTB 780 mm', [], {}),
    R(219, '25/35-622 AV Camera', ['Camere'], {}),
]


@pytest.fixture(scope='module')
def built3(pack):
    roles, why, _, _ = classify_role.classify_all(ROWS3, pack)
    mapped, _ = map_attrs.map_all(ROWS3, pack, roles)
    return roles, why, mapped


def test_round3_values(built3):
    roles = built3[0]
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built3[2].items()}
    tw = {k: (v['tube_width_mm']['lo'], v['tube_width_mm']['hi']) for k, v in sp.items() if 'tube_width_mm' in v}
    assert roles['206'] == roles['207'] == 'bike_tyre_tube_set'
    assert sp['206'] == {'bsd': '622', 'tyre_width_mm': 54, 'valve': 'schrader'}   # the set: tyre BSD and width, tube valve
    assert sp['207'] == {'valve': 'presta'}                                         # «28x2.0»: an inch size alone
    assert tw['219'] == (25, 35) and sp['219']['bsd'] == '622'                       # fix 4: a range at the title start
    assert tw['210'] == (25, 38) and sp['210']['bsd'] == '622'                       # fix 4: «700x25/38 C»
    assert 'tube_width_mm' not in sp['211'] and sp['211']['bsd'] == '622'
    assert 'speeds' not in sp['214'] and sp['214']['freehub'] == 'microspline'
    assert sp['215'] == {'rotor_mount': 'centerlock'}


ROAD54 = {'bsd': '622', 'rim_valve': 'schrader', 'tyre_width_mm': 54}
EXPECT3 = [   # (row id, host, extra, level, slot that decides or None)
    ('201', ROAD, {}, 'unknown', 'tyre_width'),                          # fix 1: a 60 mm tyre for the 28 mm road buyer never fits
    ('201', ROAD, {}, 'unknown', 'tyre_rim_width'),                       # ... and the rim-width rule warns (Park Tool 1.5-2 x rim)
    ('202', MTB29, {}, 'unknown', 'tyre_width'),                          # a 25 mm tyre for the 57 mm MTB buyer
    ('203', ROAD, {}, 'fits', None),                                      # same width, same BSD
    ('203', {}, {'bsd': '622', 'rim_valve': 'presta', 'tyre_width_mm': 29}, 'fits', None),   # within Schwalbe's +/- 1 mm
    ('203', {}, {'bsd': '622', 'rim_valve': 'presta', 'tyre_width_mm': 32}, 'unknown', 'tyre_width'),
    ('204', ROAD, {}, 'unknown', 'tyre_width'),                           # no width on the page: unknown, never fit
    ('205', MTB27, {}, 'fits', None),
    ('206', ROAD, {}, 'block', 'valve'),                                  # fix 2: the AV tube of the set never passes a Presta hole
    ('206', {}, ROAD54, 'fits', None),
    ('207', MTB29, {}, 'unknown', 'bsd'),
    ('207', MTB29, {}, 'unknown', 'valve'),                               # a Presta tube in a car-valve hole: a grommet (warn) under the unknown
    ('209', MTB29, {}, 'block', 'tube_width'),                             # fix 4: never fits the 57 mm buyer
    ('219', MTB29, {}, 'block', 'tube_width'),
    ('210', ROAD, {}, 'fits', None),
    ('210', {}, {'bsd': '622', 'rim_valve': 'presta', 'tyre_width_mm': 45}, 'warn', 'tube_width'),
    ('211', MTB29, {}, 'unknown', 'tube_width'),                          # fix 4: a tube with no width range
    ('212', MTB29, {}, 'block', 'bsd'),                                   # fix 5: a 305 tube in a 622 tyre
    ('213', ROAD, {}, 'warn', 'bsd'),                                     # a 630 tube in a 622 tyre (Park Tool): a warning
    ('214', DT12, {}, 'unknown', 'cassette_speeds'),                      # fix 6: no speed count
    ('215', CL160, {}, 'unknown', 'rotor_size'),                          # fix 6: no rotor diameter
    ('217', P272, {}, 'unknown', 'seatpost'),
    ('218', COCK, {}, 'unknown', 'bar_clamp'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_round3_verdicts(pack, built3):
    from portmatch.engine import bundle, run
    roles, why, mapped = built3
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS3, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS3}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': _host(h, extra)} for rid, h, extra, _, _ in EXPECT3])
        for (rid, h, extra, lvl, slot), r in zip(EXPECT3, res):
            assert r['lvl'] == lvl, (rid, h, extra, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] in (lvl, 'warn' if slot in ('tyre_rim_width', 'valve') else lvl) for x in r['parts']), (rid, h, r)
        sp = run.evaluate(p, [{'u': url['216'], 'host': {'bb_shell': 'bsa'}}])[0]   # fix 10: no spindle on either side
        assert [x for x in sp['parts'] if x['slot'] == 'spindle' and x['lvl'] == 'unknown'], sp
        assert 'axul' in sp['msg'] and 'axul ;' not in sp['msg'] and ' ;' not in sp['msg'], sp


# ---------------------------------------------------------------- round 4 (review round 2 fixes 2-5; invented titles shaped like the built rows)
TABLE = ('Caracteristici: Cod produs ETRTO Dimensiune Culoare 150548 65-622 29x2.60 Negru 150545 58-622 29x2.30 Negru '
         '150541 54-622 29x2.10 Negru')
ROWS4 = [
    R(301, 'Anvelopa pe sarma Trail 29, Negru, 54-622, 29x2.1', [], {}, TABLE),   # fix 3: a comma after the size; a size table in the text
    R(302, 'Anvelopa Trail 29x2.30', [], {}, TABLE),                             # fix 3: no title size, a size table: varies
    R(303, 'Anvelopa Khan K935 - 622 - 35mm', [], {}),                           # fix 3: a model number is never a width
    R(304, 'Anvelopa City 47-622, 28x1.75, negru', [], {}),
    R(305, 'Anvelopa Road 700x25C', [], {}, 'Dimensiuni disponibile: 700x23C, 700x25C, 700x28C.'),
    R(306, 'Tija de sa SP-D215', [], {}, 'Material: Aluminiu Lungime: 380 mm Diametru: 27.2 mm, 31.6 mm'),   # fix 4: two diameters
    R(307, 'Ghidon city 25.4 / 31.8 mm', [], {}),
    R(308, 'Butuc pedalier Deore XT BB-MT800-PA, Press Fit', [], {}, 'Monobloc Press Fit, 2 rulmenti Latime 89.5 mm'),   # fix 2
    R(309, 'Butuc pedalier Press Fit 92 mm DUB', [], {}),
    R(310, 'Camera bicicleta 28 inch', [], {}),                                  # fix 5: no valve, no width, no BSD
    R(311, 'Lant bicicleta 116 zale', [], {}),
    R(312, 'Caseta 12 viteze 10-51T', [], {}),
    R(313, 'Disc frana 160 mm', [], {}),
    R(314, '25/35-622 AV Camera', ['Camere'], {}),
]


@pytest.fixture(scope='module')
def built4(pack):
    roles, why, _, _ = classify_role.classify_all(ROWS4, pack)
    mapped, _ = map_attrs.map_all(ROWS4, pack, roles)
    return roles, why, mapped


def test_round4_values(built4):
    roles = built4[0]
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built4[2].items()}
    assert roles['301'] == roles['302'] == roles['303'] == roles['304'] == roles['305'] == 'bike_tyre'
    assert sp['301'] == {'bsd': '622'}                         # title 54 vs a table of 65 / 58 / 54: varies, unknown (never the first row)
    assert sp['302'] == {'bsd': '622'}                         # a size table only (every row 622): the width is unknown
    assert sp['303'] == {'bsd': '622'}                         # «K935 - 622»: never a width of 935 mm
    assert sp['304'] == {'bsd': '622', 'tyre_width_mm': 47}    # «47-622,»: the comma ends the size
    assert sp['305'] == {'bsd': '622'}                         # three French sizes on one page: varies
    assert roles['306'] == 'bike_seatpost' and sp['306'] == {}  # «27.2 mm, 31.6 mm»: two diameters, unknown
    assert roles['307'] == 'bike_handlebar' and 'bar_clamp_mm' not in sp['307']
    assert sp['308']['bb_width'] == ['89.5']
    assert sp['309']['bb_width'] == ['92']


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_round4_verdicts(pack, built4):
    from portmatch.engine import bundle, run
    roles, why, mapped = built4
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS4, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS4}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        ev = lambda rid, h, extra=None: run.evaluate(p, [{'u': url[rid], 'host': _host(h, extra or {})}])[0]
        for rid in ('301', '302', '303', '305'):
            assert ev(rid, MTB29)['lvl'] != 'fits' and ev(rid, ROAD)['lvl'] != 'fits', rid   # no width: never fits
        for h in (PF92, {}):   # round 5: 89,5 vs 92 mm: no maker quote says one bottom bracket fits both shells: «nu știm», never fit, never block
            r = ev('308', h, {} if h else {'bb_width': '92'})
            assert r['lvl'] == 'unknown' and any(x['slot'] == 'bb_width' and x['lvl'] == 'unknown' for x in r['parts']), r
            assert not any(x['slot'] == 'bb_width' and x['lvl'] in ('fits', 'block') for x in r['parts']), r
        r = ev('309', {}, {'bb_width': '89.5'})
        assert [x['lvl'] for x in r['parts'] if x['slot'] == 'bb_width'] == ['unknown'], r
        r = ev('309', {}, {'bb_width': '73'})
        assert any(x['slot'] == 'bb_width' and x['lvl'] == 'block' for x in r['parts']), r
        # fix 5: a value missing on both sides never prints an empty value («camera are valvă ;»)
        for rid in ('310', '311', '312', '313'):
            r = ev(rid, {}, {'bb_shell': 'bsa'})
            msgs = [r.get('msg') or ''] + [x.get('msg') or '' for x in r.get('all') or []]
            assert not [m for m in msgs if re.search(r'\s[;,.]|\{|de ;|  ', m)], (rid, msgs)
        r = ev('314', {}, {'bb_shell': 'bsa'})   # the tube range is named when the buyer's tyre width is missing
        assert '25-35' in json.dumps(r, ensure_ascii=False), r


# ---------------------------------------------------------------- round 5 (review round 3 fixes 2-5; invented titles shaped like the built rows)
ROLE5 = [   # (title, categories, spec, desc, role)
    ('Angrenaj single speed 46 T', [], {}, '- Dinti: 46 | Cod Produs: 00001', 'uncertain'),       # fix 5: one ring, no arm length, no axle: a chainring?
    ('Angrenaj Vela C8.5 42T otel negru', [], {}, 'Cod Produs: 00002', 'uncertain'),
    ('Angrenaj Brandx 36T negru', [], {}, '-Lungimea bratului: 127 mm', 'bike_crankset'),            # an arm length on the page: a crankset
    ('Angrenaj Sturmey Archer T66 46T rosu', [], {}, '- numar de dinti: 46 | - lungime brat: 170 mm', 'bike_crankset'),
    ('Angrenaj Kidsy bicicleta junior 36 T', [], {}, 'Model: 36TDimensiune: 127 mmUtilizare: CityMarca: XTip ax: patrat', 'bike_crankset'),
    ('Angrenaj Prowheel Pro-648PP 48T, aluminiu, 170mm', [], {}, '', 'bike_crankset'),
    ('Angrenaj Shimano FC-M351 44T', [], {}, '', 'bike_crankset'),                                # a crankset model code
    ('Angrenaj pedalier Sturmey Archer FCT24 44T', [], {}, '', 'bike_crankset'),
]


def test_round5_roles(pack):
    rows = [R(900 + i, t, c, sp, d) for i, (t, c, sp, d, _) in enumerate(ROLE5)]
    roles = classify_role.classify_all(rows, pack)[0]
    got = [(t, roles[str(900 + i)]) for i, (t, _, _, _, _) in enumerate(ROLE5)]
    assert got == [(t, w) for t, _, _, _, w in ROLE5]


SPEED_TABLE = ('ETRTO Dimension Technology Color TPI g PSI 47-622 28x1.75 SafetySystem Breaker black 3/180 770 45-58 '
               '42-622 28x1.60 SafetySystem Breaker black 3/180 645 50-85 28-622 28x1 5/8x1 1/8 SafetySystem Breaker black 3/180 480 80-102')
ROWS5 = [
    R(401, 'Anvelopa Marathon 700 X 35C 28 X 1.40 (37-622) Negru', [], {}),              # fix 2: «700xNNC (WW-622)» is one size: the ETRTO width
    R(402, 'Cauciuc 28x1 5/8x1 3/8 Luta (37-622 / 700x35C), Oras', [], {}),
    R(403, 'Anvelopa 700x40C (42-622) Land', [], {}, 'Anvelopa de oras. Dimensiune 700x40C (42-622).'),
    R(404, 'Anvelopa 40-622 700x38C Road crema', [], {}, '-marimea: 40-622 700x40c'),   # two French sizes, one ETRTO: the ETRTO width
    R(405, 'Cauciuc 700x23C (23-622) Cursiera', [], {}, 'Cauciuc 700x23C (ETRTO 23-622) pentru cursiere. Poate inlocui si 700x25C sau 700x28C pe asfalt.'),
    R(406, 'Anvelopa Contact Speed 28, Negru, 28-622, 700x28C', [], {}, SPEED_TABLE),  # a size table of the model on the page
    R(407, 'Anvelopa Contact Speed 28x1.60', [], {}, SPEED_TABLE),                     # no title size, a size table: never a table row
    R(408, 'Anvelopa Atacama 700x45C (47-622)', [], {}, 'Dimensiune 37-622 Greutate 600 g'),   # the page writes another width: conflict
    R(409, 'Anvelopa Road 700x25C', [], {}, 'Dimensiuni disponibile: 700x23C, 700x25C, 700x28C.'),   # several French sizes, no ETRTO: varies
    R(410, 'Butuc pedalier Press Fit BB92 DUB', [], {}),
    R(411, 'Butuc pedalier Deore XT BB-MT800-PA, 41 x 89.5/92 mm', [], {}),           # the page names both shell widths
    R(412, 'Tija de sa SP-D215', [], {}, 'Material: Aluminiu Lungime: 380 mm Diametru: 27.2 mm, 31.6 mm'),
]


@pytest.fixture(scope='module')
def built5(pack):
    roles, why, _, _ = classify_role.classify_all(ROWS5, pack)
    mapped, _ = map_attrs.map_all(ROWS5, pack, roles)
    return roles, why, mapped


def test_round5_values(built5):
    roles = built5[0]
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built5[2].items()}
    assert all(roles[str(i)] == 'bike_tyre' for i in range(401, 410))
    assert sp['401'] == {'bsd': '622', 'tyre_width_mm': 37}     # not 35 (the French width) and not a «list»
    assert sp['402'] == {'bsd': '622', 'tyre_width_mm': 37}
    assert sp['403'] == {'bsd': '622', 'tyre_width_mm': 42}
    assert sp['404'] == {'bsd': '622', 'tyre_width_mm': 40}     # the French veto needs a page with no ETRTO size
    assert sp['405'] == {'bsd': '622', 'tyre_width_mm': 23}     # «poate înlocui 700x25C»: another tyre, not a second size
    assert sp['406'].get('tyre_width_mm') in (None, 28)         # a size table never gives a width (47, 42); the title size or unknown
    assert sp['407'] == {'bsd': '622'}                          # a table only: unknown
    assert 'tyre_width_mm' not in sp['408']                     # title 47 vs page 37: unknown
    assert sp['409'] == {'bsd': '622'}
    assert sp['410']['bb_width'] == ['92'] and sp['411']['bb_width'] == ['89.5', '92']
    assert roles['412'] == 'bike_seatpost' and 'seatpost_mm' not in sp['412']


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_round5_verdicts(pack, built5):
    from portmatch.engine import bundle, run
    roles, why, mapped = built5
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS5, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS5}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        ev = lambda rid, h, extra=None: run.evaluate(p, [{'u': url[rid], 'host': _host(h, extra or {})}])[0]
        r37 = {'bsd': '622', 'rim_valve': 'presta', 'tyre_width_mm': 37}
        assert ev('401', {}, r37)['lvl'] == 'fits' and ev('402', {}, r37)['lvl'] == 'fits'
        assert ev('401', {}, dict(r37, tyre_width_mm=35))['lvl'] == 'warn'  # fix 2026-12-31: 2 mm off warns
        for rid in ('406', '407'):   # a table row never fits
            assert ev(rid, {}, dict(r37, tyre_width_mm=47))['lvl'] != 'fits' and ev(rid, {}, dict(r37, tyre_width_mm=42))['lvl'] != 'fits', rid
        # fix 3: a value dropped because the page gives several sizes is never «pagina nu scrie»
        for rid, h in (('409', {'bsd': '622', 'rim_valve': 'presta', 'tyre_width_mm': 25}), ('412', P272)):
            r = ev(rid, h)
            assert r['lvl'] == 'unknown' and 'mai multe' in r['msg'] and 'pagina nu scrie' not in r['msg'], (rid, r)
        # fix 4: 89,5 vs 92 mm is «nu știm»; a page that names both fits both; 92 vs 92 fits; 73 vs 92 blocks
        for w in ('89.5', '92'):
            r = ev('411', {}, {'bb_width': w})
            assert [x['lvl'] for x in r['parts'] if x['slot'] == 'bb_width'] == ['fits'], (w, r)
        assert [x['lvl'] for x in ev('410', {}, {'bb_width': '92'})['parts'] if x['slot'] == 'bb_width'] == ['fits']
        assert [x['lvl'] for x in ev('410', {}, {'bb_width': '89.5'})['parts'] if x['slot'] == 'bb_width'] == ['unknown']
        assert [x['lvl'] for x in ev('410', {}, {'bb_width': '73'})['parts'] if x['slot'] == 'bb_width'] == ['block']
        r = ev('410', {}, {'bb_width': '89.5'})
        assert '89,5' in json.dumps(r, ensure_ascii=False) and 'BB92)' not in json.dumps(r, ensure_ascii=False), r


# fix round 2026-12-31
def _fix(pack, rows, cases):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in rows}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        return run.evaluate(p, [{'u': url[i], 'host': h} for i, h in cases])


def test_fix_words(pack):
    rows = [
        R(901, 'Camera 26x1.75-2,125 Ventil Auto', [], {}, 'Nu intra pe jantele facute doar pentru ventil subtire Presta.'),
        R(902, 'Camera bicicleta 29x1.95 - 2.50', [], {}),
        R(903, 'Tija Sa Aluminiu 27.2 x 500 mm, 1 Surub', [], {}),
        R(904, 'Surub colier tija sa', [], {}),
        R(905, 'Disc Frana 160 mm cu Flansa Filetata si 6 Suruburi', [], {}),
        R(906, 'Disc Frana 160 mm 6 Suruburi', [], {}, 'Sfaturi de montaj: verifica daca butucul are 6 gauri (nu Center Lock) pentru montaj.'),
        R(907, 'Pipa Reglabila, Furca Filet 1-1/8", Ghidon 25.4', [], {}),
        R(908, 'Pipa ghidon A-Head 1 1/8" 31.8 mm', [], {}),
    ]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    sp = {k: {a: _val(v) for a, v in m['sp'].items()} for k, m in mapped.items()}
    assert sp['901']['valve'] == 'schrader' and (sp['901']['tube_width_in']['lo'], sp['901']['tube_width_in']['hi']) == (1.75, 2.125)
    assert (sp['902']['tube_width_in']['lo'], sp['902']['tube_width_in']['hi']) == (1.95, 2.5)
    assert roles['903'] == 'bike_seatpost' and roles['904'] != 'bike_seatpost'
    assert sp['905']['rotor_mount'] == 'threaded' and sp['906']['rotor_mount'] == 'six_bolt' and sp['906']['no_centerlock'] == 'yes'
    assert roles['907'] == 'bike_stem' and sp['907']['stem_type'] == 'quill' and sp['908']['stem_type'] == 'threadless'


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_fix_verdicts(pack):
    rows = [
        R(911, 'Camera 700x18/26C (18/26-622) Presta', [], {}),
        R(912, 'Camera 29x1.95 - 2.50 (50/62-622) Presta', [], {}),
        R(913, 'Camera bicicleta 26x1.75-2.125', [], {}),
        R(914, 'Anvelopa 37-622', [], {}),
        R(915, 'Disc frana 160 mm 6 suruburi', [], {}, 'Atentie: nu Center Lock.'),
        R(916, 'Disc frana 160 mm cu flansa filetata si 6 suruburi', [], {}),
        R(917, 'Monobloc SRAM GXP BSA 68 mm', [], {}),
        R(918, 'Monobloc patrat BSA 68x113 mm', [], {}),
        R(919, 'Pipa ghidon furca filet 1-1/8" 25.4', [], {}),
        R(920, 'Pipa ghidon A-Head 1 1/8" 25.4', [], {}),
    ]
    w = lambda x: {'tyre_width_mm': x, 'bsd': '622', 'rim_valve': 'presta'}
    cases = [('911', w(57), 'block'), ('911', w(32), 'warn'), ('912', w(32), 'warn'), ('912', {'bsd': '584', 'rim_valve': 'presta', 'tyre_width_mm': 57}, 'warn'),
             ('913', {'tyre_width_mm': 47}, 'unknown'), ('914', w(40), 'warn'), ('914', w(34), 'warn'), ('914', w(50), 'unknown'),
             ('915', {'rotor_mount': 'centerlock'}, 'block'), ('915', {'rotor_mount': 'six_bolt'}, 'fits'),
             ('916', {'rotor_mount': 'centerlock'}, 'unknown'), ('916', {'rotor_mount': 'six_bolt'}, 'unknown'),
             ('917', {'spindle': 'square'}, 'block'), ('918', {'spindle': '24'}, 'block'), ('918', {'spindle': 'square'}, 'unknown'),
             ('919', {'fork_type': 'threadless'}, 'block'), ('920', {'fork_type': 'threaded', 'bar_clamp_mm': 25.4, 'steerer_mm': 28.6}, 'warn'), ('919', {}, 'unknown')]
    res = _fix(pack, rows, [(i, h) for i, h, _ in cases])
    got = [(i, r['lvl']) for (i, _, _), r in zip(cases, res)]
    assert got == [(i, lvl) for i, _, lvl in cases]
