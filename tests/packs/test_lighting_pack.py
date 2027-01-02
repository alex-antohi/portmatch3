"""The lighting market pack (knowledge/lighting: bulbs, luminaires with a holder, LED strips, constant voltage drivers, recessed spots,
track spots and parts, strip profiles, round 1): it loads, it validates, every rule has a v3 kind, a basis and an evidence id; a rule that
can block cites two independent domains; every port has a unit or an enum and a Romanian label; every role is in the catalogue and in the
scope; the shop words map to ports; the engine gives the expected verdicts on invented rows, and the false fits of the design stay stopped."""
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

MARKET = 'lighting'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
ROLES = {'bulb', 'socket_luminaire', 'led_strip', 'led_driver', 'recessed_spot', 'track_spot', 'track_part', 'strip_profile'}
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


def domain(url):
    return urlparse(url).netloc.split('.')[-2]


# ---------------------------------------------------------------- loads and validates
def test_loads_and_index_schema(pack):
    jsonschema.validate(jl(paths.pack_dir(MARKET) / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    assert pack['domain'] == MARKET
    for k in ('attr_synonyms', 'role_rules', 'types', 'roles', 'ports', 'groups', 'name_ro', 'scope', 'open_questions', 'known_gaps'):
        assert pack.get(k), k
    assert rules_of(pack) and set(pack['engine']['msgs']) >= {'empty_host', 'nothing_related'}
    assert pack['blocked_sites'] == [] and pack['readable_sites'] == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'fact_cues.json'), jl(paths.SCHEMA / 'pack_fact_cues.schema.json')) \
        if (paths.pack_dir(MARKET) / 'fact_cues.json').exists() else None
    jsonschema.validate(pack['other_nouns'], jl(paths.SCHEMA / 'pack_other_nouns.schema.json'))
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
    allowed = {urlparse(q['url']).netloc for q in evidence().values()}
    for f in KDIR.rglob('*'):
        if f.is_file():
            for host in re.findall(r'https?://([^/"\s)]+)', f.read_text(encoding='utf-8')):
                assert host.endswith('.example.test') or host in allowed, (f.name, host)


# ---------------------------------------------------------------- rules: kind, basis, evidence
def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids)) >= 8
    for r in rules_of(pack):
        assert r['kind'] in KINDS and r.get('basis') in BASES and r.get('slot'), r['id']
        assert set(r.get('roles') or []) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}


def _can_block(r):
    return (r['kind'] == 'range_fit' and r.get('out_lvl', 'block') == 'block') or any(c['lvl'] == 'block' for c in r.get('cases', []))


def test_only_the_design_blocks(pack):
    """another base, more watts than the holder takes, another voltage, a driver under the need, another track, a strip wider than
    the channel. A voltage of a bulb (one source) and a hole size only warn."""
    assert {r['id'] for r in rules_of(pack) if _can_block(r)} == {'base', 'lamp_max_w', 'volt', 'driver_power', 'track', 'profile_width'}


def test_every_rule_has_evidence(pack):
    ev = evidence()
    ids = {r['id'] for r in rules_of(pack)}
    for r in rules_of(pack):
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
        if _can_block(r):
            assert len({domain(ev[i]['url']) for i in r['evidence_ids']}) >= 2, r['id']
            assert (r.get('src') or {}).get('text'), r['id']


def test_messages_follow_the_label_words(pack):
    want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}
    for r in rules_of(pack):
        for c in r.get('cases', []):
            assert c['msg'].startswith(want[c['lvl']]), (r['id'], c['msg'])


def test_a_track_never_gives_a_clean_fit(pack):
    track = next(r for r in rules_of(pack) if r['id'] == 'track')
    assert 'fits' not in {c['lvl'] for c in track['cases']}


# ---------------------------------------------------------------- ports: unit or enum, labels
def test_no_port_without_a_unit_or_an_enum(pack):
    syn = pack['attr_synonyms']
    for a, e in syn.items():
        assert e['type'] in ('number', 'range', 'enum', 'bool'), a
        assert set(e.get('roles') or []) <= type_roles(pack), a
        for rx in e.get('re') or []:
            re.compile(rx)
        for rxs in (e.get('enum') or {}).values():
            for rx in rxs:
                re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] in ('numeric', 'enum', 'range', 'bool'), p['key']
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro') and (p['side'] == 'buyer' or p.get('label_product_ro')), p['key']
    labels = pack['engine']['labels']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))):
        assert a in syn and (a in ports or syn[a].get('port') in ports), a
    for s in host_slots(pack):
        assert s in ports, s
        assert ports[s]['kind'] != 'enum' or s in labels, s


def test_each_base_value_has_one_pattern(pack):
    for value, rxs in pack['attr_synonyms']['lamp_base']['enum'].items():
        assert len(rxs) == 1, value


def test_every_attr_has_a_romanian_label(pack):
    keys = {p['key'] for p in pack['ports']} | set(pack['attr_synonyms'])
    for product in (False, True):
        lab = attr_labels(pack, product=product)
        assert sorted(k for k in keys if not lab.get(k)) == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'attr_labels.json'), jl(paths.SCHEMA / 'pack_attr_labels.schema.json'))


def test_buyer_slots_and_fit_ports(pack):
    assert set(make_config.infer_slots(pack)) == host_slots(pack)
    assert not {p['id'] for p in fit_ports(pack)} & set(pack['port_optional'])
    assert len(fit_ports(pack)) >= 4


# ---------------------------------------------------------------- roles
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k]} | type_roles(pack) | set(pack['type_roles'].values()) | set(pack['role_labels'])
    assert used <= cat, sorted(used - cat)
    assert in_scope(pack) == type_roles(pack) == ROLES
    assert {r for _, rs in pack['groups'] for r in rs} == ROLES


def R(i, t, spec=None, desc=''):
    return {'id': str(i), 'title': t, 'categories': [], 'spec': spec or {}, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


def role_of(title, desc=''):
    return classify_role.classify_row(R(1, title, desc=desc), load_pack(MARKET)['role_rules'])[0]


ROLE_TITLES = [
    ('Bec LED E27 9W lumina calda', 'bulb'), ('Bec LED filament E14 G45 4W', 'bulb'), ('BEC HALOGEN G4 20W 12V', 'bulb'),
    ('Plafoniera 2xE27 max 60W alba', 'socket_luminaire'), ('Lustra suspendata 3 x E14, bec neinclus', 'socket_luminaire'),
    ('Banda LED 24V 14.4W/m IP20 rola 5m', 'led_strip'), ('Sursa alimentare LED 24V 100W IP20', 'led_driver'),
    ('Spot LED incastrat GU10 decupaj 68 mm', 'recessed_spot'), ('Proiector LED 30W pentru sina monofazata', 'track_spot'),
    ('Conector tip L pentru sina trifazata', 'track_part'), ('Profil aluminiu pentru banda LED 2 m', 'strip_profile'),
]


@pytest.mark.parametrize('title,role', ROLE_TITLES)
def test_role_of_title(title, role):
    assert role_of(title) == role, title


# the no-role list of the design and of the lead: every one gets no role
NO_ROLE = {
    'strip kit': ['Kit banda LED 5m cu sursa si dimmer', 'Set banda LED cu alimentator si telecomanda'],
    'sign module': ['Modul LED pentru reclame luminoase 12V'],
    'milling bit': ['Freza CNC pentru neon flex 8 mm'],
    'strip sensor': ['Senzor banda LED cu comutator tactil'],
    'strip connector': ['Conector banda LED 10 mm cu fir'],
    'controller and dimmer': ['Controler banda LED RGB cu telecomanda', 'Dimmer LED 12V 8A', 'Amplificator RGB 24A'],
    'constant current driver': ['Driver LED curent constant 350mA 12W', 'Driver LED 700 mA 25W'],
    'halogen transformer': ['Transformator electronic halogen 60W 12V'],
    'garland and solar': ['Ghirlanda LED 10 m exterior', 'Lampa solara de gradina', 'Lanterna LED reincarcabila'],
    'switch, sensor, tape, cable': ['Intrerupator simplu alb', 'Senzor de miscare 180 grade', 'Banda izolatoare neagra', 'Cablu electric 3x1.5 mm'],
    'cap and holder': ['Dispersor mat pentru profil banda LED', 'Capac pentru profil aluminiu', 'Dulie E27 ceramica'],
    'module, emergency, car, plant, neon': ['Modul LED 12W pentru aplica', 'Lampa de urgenta LED', 'Bec auto H7 LED', 'Lampa LED pentru plante',
                                            'Neon flex 12V rosu 5m'],
    'track kit': ['Set sina monofazata 2m cu 3 proiectoare'],
}


@pytest.mark.parametrize('what,titles', sorted(NO_ROLE.items()))
def test_drop_list_gets_no_role(what, titles):
    for t in titles:
        assert role_of(t) in ('drop', 'uncertain'), (what, t, role_of(t))


def test_a_luminaire_with_a_fixed_led_module_gives_no_role():
    assert role_of('Plafoniera LED 36W alba', desc='Modul LED integrat, sursa nu se inlocuieste.') in ('drop', 'uncertain')


# ---------------------------------------------------------------- values
def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


def one(title, role, spec=None, desc=''):
    row = R(1, title, spec, desc)
    mapped, _ = map_attrs.map_all([row], load_pack(MARKET), {'1': role})
    return {a: _val(v) for a, v in mapped['1']['sp'].items() if not a.endswith('_q')}


@pytest.mark.parametrize('title,want', [
    ('Bec LED E27 9W', 'E27'), ('Bec LED E14 G45 7W', 'E14'), ('Bec LED GU10 5W', 'GU10'), ('Bec LED MR16 12V GU5.3 5W', 'GU5.3'),
    ('Bec LED MR16 12V 5W', 'GU5.3'), ('Bec G9 4W', 'G9'), ('Bec G4 12V 20W', 'G4'), ('Bec LED GX53 6W', 'GX53'),
    ('Bec R7s 118mm 10W', 'R7s-118'), ('Tub LED T8 G13 1200 mm', 'G13-1200'),
    ('Bec R7s 10W', None), ('Tub LED G13 18W', None), ('Bec LED MR16 5W', None), ('Bec LED GU10 / MR16 5W', None),
    ('Adaptor dulie E27 la E14', None), ('Bec LED model AB-G4X 9W', None), ('Bec LED cod G5-100', None),
])
def test_lamp_base(title, want):
    assert one(title, 'bulb').get('lamp_base') == want, title


@pytest.mark.parametrize('title,want', [
    ('Plafoniera 1xE27 max 60W', 60), ('Plafoniera 5 x E14 max 5x40W', 40), ('Candelabru 12xE14/40W/230V', None),
    ('Spot 1xGU10 max 10W', 10), ('Lustra 5x60W E27', None),
    ('Plafoniera E27, bec recomandat 9W echivalent 60W', None), ('Lustra 54W E27 inclus', None),
])
def test_max_watts_per_holder(title, want):
    assert one(title, 'socket_luminaire').get('lamp_max_w') == want, title


def test_equivalent_watts_are_never_real_watts():
    sp = one('Bec LED E27 8.5W (Echivalent 60W)', 'bulb')
    assert 'lamp_max_w' not in sp and sp['lamp_base'] == 'E27'
    assert 'driver_w' not in one('Sursa LED 18W = 150W', 'led_driver') or one('Sursa LED 18W = 150W', 'led_driver')['driver_w'] == 18


@pytest.mark.parametrize('title,want', [
    ('Banda LED 24V 13W/m', '24'), ('Banda LED 12V 4.8W/m', '12'), ('Banda LED 12-24V', None),
])
def test_strip_volt(title, want):
    assert one(title, 'led_strip').get('strip_volt') == want, title


def test_a_roll_total_is_not_watts_per_metre():
    assert one('Banda LED 24V 14.4W/m rola 5m', 'led_strip').get('strip_wpm') == 14.4
    assert 'strip_wpm' not in one('Banda LED 24V 72W/5m', 'led_strip')
    assert 'strip_wpm' not in one('Banda LED 24V 24W 5m', 'led_strip')


def test_driver_volts_and_watts():
    sp = one('Sursa alimentare LED 12V 8.3A 100W', 'led_driver')
    assert sp['drv_volt'] == '12' and sp['driver_w'] == 100
    assert one('Transformator banda LED 230V-12V 30W', 'led_driver')['drv_volt'] == '12'
    assert one('Sursa LED 24V 100W', 'led_driver')['drv_volt'] == '24'


def test_cutout_is_the_hole_never_the_outer_size():
    assert one('Spot incastrat decupaj 68 mm', 'recessed_spot')['cutout_mm'] == 68
    assert one('Spot incastrat gaura de montaj Ø100', 'recessed_spot')['cutout_mm'] == 100
    sp = one('Spot incastrat decupaj 85-165 mm', 'recessed_spot')
    assert (sp['cutout_range']['lo'], sp['cutout_range']['hi']) == (85, 165) and 'cutout_mm' not in sp
    sp = one('Spot incastrat decupaj 105x105', 'recessed_spot')
    assert 'cutout_mm' not in sp and sp.get('cutout_a_mm') == 105
    assert 'cutout_mm' not in one('Spot incastrat Ø220 mm, dimensiune exterioara 220 mm', 'recessed_spot')
    sp = one('Spot incastrat decupaj reglabil 60-180 mm', 'recessed_spot',
             desc='Dimensiune exterioara 220 mm, nu trebuie confundat cu decupajul: 220 mm.')
    assert 'cutout_mm' not in sp


@pytest.mark.parametrize('title,want', [
    ('Proiector sina monofazata', '1phase'), ('Proiector sina monofazica', '1phase'), ('Spot sina trifazata', '3phase'),
    ('Conector sina 3 circuite', '3phase'), ('Spot sina magnetica 48V slim', 'magnetic48'), ('Proiector sina', None),
    ('Proiector sina magnetica', None),
])
def test_track_system(title, want):
    assert one(title, 'track_spot').get('track_sys') == want, title


def test_channel_width_is_never_the_outer_size():
    assert 'channel_w_mm' not in one('Profil aluminiu 17x8 mm 2m', 'strip_profile')
    assert one('Profil aluminiu 2m', 'strip_profile', {'Latime banda LED': 'Max 12 mm'}).get('channel_w_mm') == 12


# ---------------------------------------------------------------- engine verdicts
ROWS = [
    ('b_e27', 'bulb', 'Bec LED E27 9W'), ('b_e14', 'bulb', 'Bec LED E14 7W'), ('b_gu10', 'bulb', 'Bec LED GU10 5W'),
    ('b_none', 'bulb', 'Bec LED 5W'), ('b_12', 'bulb', 'Bec LED GU10 12V 5W'),
    ('l_40', 'socket_luminaire', 'Plafoniera 1xE27 max 40W 230V'), ('l_gz', 'socket_luminaire', 'Spot aparent 1xGZ10 max 35W'),
    ('s_24', 'led_strip', 'Banda LED 24V 14.4W/m'), ('s_12', 'led_strip', 'Banda LED 12V 4.8W/m'), ('s_none', 'led_strip', 'Banda LED alb cald'),
    ('d_100', 'led_driver', 'Sursa LED 24V 100W'), ('d_80', 'led_driver', 'Sursa LED 24V 80W'), ('d_60', 'led_driver', 'Sursa LED 24V 60W'),
    ('d_nw', 'led_driver', 'Sursa LED 24V'),
    ('r_68', 'recessed_spot', 'Spot incastrat decupaj 68 mm'), ('r_range', 'recessed_spot', 'Spot incastrat decupaj 60-180 mm'),
    ('r_outer', 'recessed_spot', 'Spot incastrat Ø220 mm'),
    ('t_1', 'track_spot', 'Proiector sina monofazata'), ('t_3', 'track_spot', 'Proiector sina trifazata'),
    ('t_m', 'track_spot', 'Spot sina magnetica 48V'), ('t_x', 'track_spot', 'Proiector sina'),
    ('p_10', 'strip_profile', 'Profil aluminiu banda led: max 10 mm'),
]
E27 = {'lamp_base': 'E27', 'lamp_volt': '230', 'lamp_w': 60}
EXPECT = [   # (row, host, level, deciding slot or None)
    ('b_e27', {'lamp_base': 'E27', 'lamp_volt': '230'}, 'fits', None),
    ('b_e14', {'lamp_base': 'E27'}, 'block', 'lamp_base'),
    ('b_gu10', {'lamp_base': 'GZ10'}, 'fits', None),                   # a GU10 bulb goes into a GZ10 holder
    ('l_gz', {'lamp_base': 'GU10'}, 'fits', None),
    ('b_none', {'lamp_base': 'E27'}, 'unknown', 'lamp_base'),
    ('b_12', {'lamp_base': 'GU10', 'lamp_volt': '230'}, 'warn', 'lamp_volt'),
    ('l_40', E27, 'block', 'lamp_w'),
    ('l_40', {'lamp_base': 'E27', 'lamp_w': 40}, 'fits', None),
    ('s_24', {'dc_volt': '12'}, 'block', 'dc_volt'), ('s_12', {'dc_volt': '24'}, 'block', 'dc_volt'),
    ('s_24', {'dc_volt': '24'}, 'fits', None), ('s_none', {'dc_volt': '24'}, 'unknown', 'dc_volt'),
    ('d_100', {'dc_volt': '24', 'need_w': 72}, 'fits', None), ('d_80', {'dc_volt': '24', 'need_w': 72}, 'warn', 'need_w'),
    ('d_60', {'dc_volt': '24', 'need_w': 72}, 'block', 'need_w'), ('d_nw', {'dc_volt': '24', 'need_w': 72}, 'unknown', 'need_w'),
    ('r_68', {'hole_mm': 68}, 'fits', None), ('r_68', {'hole_mm': 90}, 'warn', 'hole_mm'), ('r_range', {'hole_mm': 90}, 'fits', None),
    ('r_outer', {'hole_mm': 68}, 'unknown', 'hole_mm'),
    ('t_1', {'track_sys': '1phase'}, 'warn', 'track_sys'), ('t_1', {'track_sys': '3phase'}, 'block', 'track_sys'),
    ('t_3', {'track_sys': '1phase'}, 'block', 'track_sys'), ('t_m', {'track_sys': '1phase'}, 'warn', 'track_sys'),
    ('t_1', {'track_sys': 'magnetic48'}, 'warn', 'track_sys'), ('t_x', {'track_sys': '1phase'}, 'unknown', 'track_sys'),
    ('p_10', {'strip_w_mm': 10}, 'fits', None), ('p_10', {'strip_w_mm': 12}, 'block', 'strip_w_mm'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts(pack):
    from portmatch.engine import bundle, run
    rows = [R(i, t) for i, (_, _, t) in enumerate(ROWS)]
    roles = {str(i): role for i, (_, role, _) in enumerate(ROWS)}
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, {r['id']: 'title' for r in rows})
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {name: rows[i]['url'][len(shop['url_base']):] for i, (name, _, _) in enumerate(ROWS)}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[n], 'host': h} for n, h, _, _ in EXPECT])
    wrong = []
    for (n, h, lvl, slot), r in zip(EXPECT, res):
        parts = [(x['slot'], x['lvl']) for x in r.get('parts') or []]
        if r.get('lvl') != lvl or (slot and not [1 for s, l in parts if s == slot and l == lvl]):
            wrong.append((n, h, lvl, slot, r.get('lvl'), parts, r.get('err')))
    assert not wrong, '\n'.join(map(str, wrong))


# ---------------------------------------------------------------- market files
def test_hosts_use_rule_slots(pack):
    h = jl(KDIR / 'hosts.json')
    slots = host_slots(pack)
    labels = pack['engine']['labels']
    assert set(h['slots_of_the_market']) == slots
    for name, host in h['hosts'].items():
        assert host and set(host) <= slots, name
        for s, v in host.items():
            if s in labels:
                assert str(v) in labels[s], (name, s, v)
            else:
                assert isinstance(v, (int, float)) and v > 0, (name, s)


def test_rounds_pair_slots_and_research_files(pack):
    r = jl(KDIR / 'rounds.json')
    assert r['market'] == MARKET and r['thresholds']['max_false_allows'] == 0 and r['rounds'] == []
    doc = jl(KDIR / 'pair_slots.json')
    jsonschema.validate(doc, jl(paths.SCHEMA / 'pair_slots.schema.json'))
    assert doc['market'] == MARKET
    assert jl(paths.pack_dir(MARKET) / 'known_gaps.json') and jl(paths.pack_dir(MARKET) / 'open_questions.json')
    terms = (KDIR / 'terms.md').read_text(encoding='utf-8')
    assert len([ln for ln in terms.splitlines() if ln.startswith('| ') and not ln.startswith('| term')]) >= 40
    dec = (KDIR / 'decisions.md').read_text(encoding='utf-8')
    for rid in [x['id'] for x in rules_of(pack)] + ['driver_ma']:
        assert '`%s`' % rid in dec, rid


# ---------------------------------------------------------------- round 2: classes of misses
@pytest.mark.parametrize('desc,want', [
    ('1x bec LED E27 (max 40W)', 40), ('1x LED E27 max 15W', 15), ('Prevazuta cu doua socluri E27 (max. 25W fiecare, becuri neincluse)', 25),
    ('Soclu E27- maxim 60W bec reflector', 60), ('Bec G9 230V max 40W sau LED', 40), ('Soclurile E27 suporta becuri de maximum 60W.', 60),
    ('Sursa de lumina: E14 | Putere maxima: 7W', None), ('max. 60W/dulie E27', 60),
    ('Sursa de lumina: 4 x GU10 | Putere maxima: 40W', None), ('Soclu E27, putere maxima totala 120W', None),
    ('Soclu E27, LED integrat, maxim 30W', None), ('Soclu E27, echivalent maxim 100W', None), ('E27/15W', None),
])
def test_max_watts_forms(desc, want):
    assert one('Plafoniera', 'socket_luminaire', desc=desc).get('lamp_max_w') == want, desc


@pytest.mark.parametrize('desc,want', [
    ('Dimensiunea de taiere: 150mm', 150), ('Gaura de montare: Ø100 [mm]', 100), ('Gaura montaj: 68mm', 68),
    ('Diametru de montaj: 75 mm', 75), ('Gaura montaj: 175x90mm', None),
])
def test_cutout_words(desc, want):
    assert one('Spot incastrat', 'recessed_spot', desc=desc).get('cutout_mm') == want, desc


@pytest.mark.parametrize('desc,lo,hi', [
    ('Dimensiune montare: Ø 50 - 110 [mm] (reglabila)', 50, 110), ('Diametru de taiere flexibil intre 70 mm si 180 mm', 70, 180),
])
def test_cutout_ranges(desc, lo, hi):
    sp = one('Spot incastrat', 'recessed_spot', desc=desc)
    assert 'cutout_mm' not in sp and (sp['cutout_range']['lo'], sp['cutout_range']['hi']) == (lo, hi), sp


def test_a_spot_with_a_mounting_hole_line_is_recessed():
    assert role_of('Spot LED patrat 18W alb', desc='Gaura de montaj: 200 mm') == 'recessed_spot'
    assert role_of('Spot LED aparent patrat 18W', desc='Gaura de montaj: 20 mm') != 'recessed_spot'


def test_an_included_bulb_does_not_remove_a_holder_lamp():
    d = 'Tip bec: GU10 | Bec inclus: Da'
    assert role_of('Veioza AYLES GU10-LED 1X3W', desc=d) == 'socket_luminaire'
    assert role_of('Lampa suspendata RING LED 50W', desc='Putere: 50W | Bec inclus: Da') != 'socket_luminaire'


def test_an_aluminium_track_is_a_track_part():
    assert role_of('Sina magnetica aplicata din aluminiu, 2 metri') == 'track_part'


def test_track_systems_of_42_and_48_volts():
    assert one('Spot pentru sina magnetica, seria 5mm', 'track_spot').get('track_sys') == 'magnetic42'
    assert one('Proiector sina magnetica 12W 42V', 'track_spot').get('track_sys') == 'magnetic42'
    d = 'Proiector cu prindere magnetica. Culoare neagra. Material aluminiu. Voltaj: 48V'
    assert one('Proiector liniar', 'track_spot', desc=d).get('track_sys') == 'magnetic48'
    assert one('Conector T magnetic', 'track_part', desc='Culoare: alb mat | Voltaj: 48V | IP 20').get('track_sys') == 'magnetic48'
    d = 'Sistem cu prindere magnetica, se monteaza doar pe sinele 48V GBIN40.'
    assert 'track_sys' not in one('Proiector pe sina Eurostandard 30W', 'track_spot', desc=d)


@pytest.mark.parametrize('title,desc', [
    ('Sursa LED 100W', 'Tensiune de iesire: 24-30V DC | Reglaj tensiune: 11,4 ~ 13,2V'),
    ('Sursa 5V/3A, 9V/3A, 12V/3A', ''),
    ('Sursa LED 100W 12V', 'Tensiune de iesire reglabila: 12-24V'),
])
def test_two_output_voltages_are_unknown(title, desc):
    assert 'drv_volt' not in one(title, 'led_driver', desc=desc), title


def test_a_small_adjustment_range_keeps_the_voltage():
    assert one('Sursa LED 12V 100W', 'led_driver', desc='Domeniul de reglare a tensiunii: 11,4 ~ 13,2V')['drv_volt'] == '12'
    assert one('Sursa 5V 10A', 'led_driver')['drv_volt'] == '5'
    assert one('Sursa 42V 200W', 'led_driver')['drv_volt'] == '42'


def test_new_bases():
    assert one('Bec LED G5,3 12V', 'bulb')['lamp_base'] == 'GU5.3'
    assert one('Bec filament', 'bulb', desc='Fasung: E12')['lamp_base'] == 'E12'
    assert 'lamp_base' not in one('Bec R7s 10W', 'bulb')


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_a_42_volt_part_never_fits_a_48_volt_track(pack):
    from portmatch.engine import bundle, run
    rows = [R(0, 'Spot pentru sina magnetica, seria 5mm'), R(1, 'Sursa 42V 200W')]
    roles = {'0': 'track_spot', '1': 'led_driver'}
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, {r['id']: 'title' for r in rows})
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        url = [r['url'][len(shop['url_base']):] for r in rows]
        res = run.evaluate(p, [{'u': url[0], 'host': {'track_sys': 'magnetic48'}}, {'u': url[1], 'host': {'dc_volt': '24', 'need_w': 72}}])
    assert [x['lvl'] for x in res] == ['warn', 'block']


# ---------------------------------------------------------------- review round 1
@pytest.mark.parametrize('title,desc', [
    ('DRIVER 105W 12V AC IP68', ''),
    ('Sursa de alimentare 100W 12V IP67 piscina', 'Intrare 220-240V AC si iesirea de 12V AC.'),
    ('Sursa 100W', 'Tensiune iesire: AC 24V'),
])
def test_an_ac_output_is_not_a_dc_voltage(title, desc):
    assert 'drv_volt' not in one(title, 'led_driver', desc=desc), title


def test_the_ac_input_is_not_an_ac_output():
    for d in ('Intrare 220-240V AC, iesire 12V DC.', 'Intrare: AC 230V. Iesire: DC 12V.', 'Intrare 100-240V AC. Iesire 12V DC.'):
        assert one('Sursa LED 100W', 'led_driver', desc=d).get('drv_volt') == '12', d


def test_two_maximum_widths_are_unknown():
    for desc, spec in (('Pentru banda LED cu latimea maxima de 10mm. | pentru banda LED max 12mm', None),
                       ('pentru banda LED max 12mm', {'Latime maxima banda LED': '10 mm'}),
                       ('Compatibil cu benzi LED de pana la 10 mm latime. | Compatibil cu benzi LED pana la 12mm', None)):
        assert 'channel_w_mm' not in one('Profil aluminiu 2m', 'strip_profile', spec, desc), desc


@pytest.mark.parametrize('desc,spec,want', [
    ('Pentru benzi LED cu o lățime de până la 10 mm.', None, 10),
    ('Pentru benzi LED cu o lățime maximă de 14 mm.', None, 14),
    ('Pentru bandă LED până la 12.5 mm', None, 12.5),
    ('Pentru banda LED max. 20 mm.', None, 20),
    ('Ideal pentru benzi LED (max. 12 mm).', None, 12),
    ('benzi LED latime ≤ 10 mm', None, 10),
    ('', {'Latime maxima LED': '24 mm'}, 24),
    ('', {'Latime maxima banda LED': '10 mm'}, 10),
    ('Compatibil cu 2 benzi LED de pana la 12.5 mm sau 3 de 8 mm', None, None),
    ('Lățime profil: 30 mm, lățime interioară de 10,2 mm', None, None),
])
def test_channel_width_forms(desc, spec, want):
    assert one('Profil aluminiu 2m', 'strip_profile', spec, desc).get('channel_w_mm') == want, desc


@pytest.mark.parametrize('desc,want', [
    ('max. 5×40W (becuri neincluse) E27', 40), ('2xGU10 LED max. 8W', 8), ('1xG9 Max 25W', 25), ('1xR7s max 200W Halogen', 200),
    ('Soclu: E27 | Putere maxima bec: 40W', 40), ('Soclu: GU10 | Puterea maximă a becului: 35W', 35),
    ('Dulie E27, un bec LED de maximum 12W', 12), ('E27 | Bec – 7x max 7w', 7), ('E27 | Bec – max 12w A60', 12),
    ('Socluri E27, fiecare suportând o putere maximă de 60W.', 60), ('E27, de pana la 60W fiecare', 60),
    ('4 x GU10 | Putere maximă: 40W', None), ('Soclu E27, bec LED maxim 30W in total', None),
])
def test_max_watts_review_forms(desc, want):
    assert one('Plafoniera', 'socket_luminaire', desc=desc).get('lamp_max_w') == want, desc


@pytest.mark.parametrize('title,want', [
    ('DRIVER LED 0-60W 24V SLIM', 60), ('DRIVER LED 15-150W 24V', 150), ('Sursa de alimentare LED 24V/72W 3A', 72),
])
def test_supply_watts_forms(title, want):
    assert one(title, 'led_driver').get('driver_w') == want, title


def test_dissipated_power_is_not_the_supply_power():
    assert one('Sursa 24V 240W', 'led_driver', {'Putere disipata': '25 W'}).get('driver_w') == 240


def test_strip_volt_forms():
    assert one('Banda LED digitala WS2812B', 'led_strip', {'Tensiune': '5V DC'}).get('strip_volt') == '5'
    d = 'Tensiune de iesire a transformatorului: DC 12V, intrare 220V.'
    assert one('Banda LED 9.6W', 'led_strip', {'Tensiune intrare': '12V'}, d).get('strip_volt') == '12'
    assert one('Banda LED COB 220V', 'led_strip').get('strip_volt') == '230'


@pytest.mark.parametrize('title', ['Transformator de curent 50/5A', 'KIT BANDA LED RGB 14.4W IP65 12V'])
def test_review_role_faults(title):
    assert role_of(title) in ('drop', 'uncertain'), title


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review_false_fits_stay_stopped(pack):
    from portmatch.engine import bundle, run
    cases = [   # (role, title, host, level)
        ('bulb', 'Bec LED E27 12W 12V', {'lamp_base': 'E27'}, 'warn'),
        ('bulb', 'Bec LED E27 8W 24V', {'lamp_base': 'E27', 'lamp_w': 10}, 'warn'),
        ('bulb', 'Bec LED E27 9W 230V', {'lamp_base': 'E27'}, 'fits'),
        ('bulb', 'Bec LED MR16 12V GU5.3 5W', {'lamp_base': 'GU5.3'}, 'fits'),
        ('bulb', 'Bec G4 12V 2W', {'lamp_base': 'G4'}, 'fits'),
        ('bulb', 'Bec LED E27 12W 12V', {'lamp_base': 'E27', 'lamp_volt': '12'}, 'fits'),
        ('led_driver', 'Sursa 5V 40A 200W', {'need_w': 30}, 'warn'),
        ('led_driver', 'Sursa 48V 200W', {'need_w': 30}, 'warn'),
        ('led_driver', 'Sursa 12V 200W', {'need_w': 30}, 'warn'),
        ('led_driver', 'Sursa LED 200W', {'need_w': 30}, 'unknown'),
        ('led_driver', 'DRIVER 105W 12V AC IP68', {'dc_volt': '12', 'need_w': 30}, 'unknown'),
    ]
    rows = [R(i, c[1]) for i, c in enumerate(cases)]
    roles = {str(i): c[0] for i, c in enumerate(cases)}
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, {r['id']: 'title' for r in rows})
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': r['url'][len(shop['url_base']):], 'host': c[2]} for r, c in zip(rows, cases)])
    wrong = [(c, r.get('lvl'), r.get('parts')) for c, r in zip(cases, res) if r.get('lvl') != c[3]]
    assert not wrong, '\n'.join(map(str, wrong))


def test_channel_width_written_in_cm_is_read_in_mm():
    """an inner width in cm was dropped: the port had no target unit, so the spec value and the AI answer were not converted"""
    assert one('Profil aluminiu 2m', 'strip_profile', {'Latime interioara': '1.3 cm'}).get('channel_w_mm') == 13
    assert one('Profil aluminiu 2m', 'strip_profile', {'Latime interioara': '12 mm'}).get('channel_w_mm') == 12
    assert 'channel_w_mm' not in one('Profil aluminiu 2m', 'strip_profile', {'Latime interioara': '12'})


def test_a_lamp_with_a_built_in_led_has_no_socket():
    """«Soclu: none», «Soclu: LED», «Becuri incluse: Da» with no base on the page: nothing to screw in"""
    for d in ('Putere: 24W. Soclu: none. Dimabil: nu.', 'Soclu: LED. Putere: 64 W.', 'Tip sursa: 1xLED. Becuri incluse: Da. Driver inclus: DA.', 'Bec inclus: LED. Tip alimentare tip soclu: la retea.',
              'Becuri incluse: da. Becuri schimbabile: Nu.', 'Sursa COB; nu există bec de schimbat. Soclu fix.'):
        assert role_of('Aplica perete 2W exterior', desc=d) in ('drop', 'uncertain'), d
    for t, d in (('Lustra moderna', 'Soclu: E27. Becuri incluse: Da.'), ('Spot aplicat GU10', 'Becuri incluse: Da.'), ('Pendul sticla', 'Dulie E14, bec LED max 10W. Becuri incluse: Nu.'),
                 ('Aplica G9', 'Soclu: LED G9. Bec inclus: LED.')):
        assert role_of(t, desc=d) == 'socket_luminaire', (t, d)


def test_soclu_bec_led_a_ufo_lamp_and_a_stair_controller():
    assert role_of('Aplica Led Slim 18W patrata', desc='Soclu bec: LED. Putere Led Maxim: 18W.') in ('drop', 'uncertain')
    assert role_of('Lampa cu leduri tip UFO 50 W', desc='Lampa LED tip UFO E27, alternativa la lampile traditionale.') in ('drop', 'uncertain')
    assert role_of('Driver LED pentru scări/coridor cu detectoare PIR - pentru benzi LED digitale - 15A 5-24V', desc='Controler LED. Tensiune de intrare 24V DC.') in ('drop', 'uncertain')
    assert role_of('Aplica perete', desc='Soclu bec: E27.') == 'socket_luminaire'
