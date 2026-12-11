"""The irrigation market pack (knowledge/irrigation: garden watering and irrigation, ported from the v1 packs `irigatii` and `gardening`
plus new research): it loads, it validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two
independent domains (one a standard body or a maker sheet); every port has a unit or an enum and a Romanian label; every role is in the
catalogue and in the scope; the shop words map to ports; and the engine gives the expected verdicts on invented rows."""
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

MARKET = 'irrigation'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
V1_RULES = ['thread', 'bridge', 'hose', 'tube', 'tubek', 'sys', 'flow', 'pres', 'roll',   # the 9 engine rules of the v1 pack `irigatii`
            'hose_connector', 'blade_model', 'chain_pitch', 'chain_gauge', 'chain_links', 'drip_connector', 'drip_pressure', 'reducer_thread',
            'seed_zone', 'fert_plant', 'trimmer_line', 'saucer']   # the 12 engine rules of the v1 pack `gardening`
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'committee.iso.org', 'www.iso.org', 'www.gardena.com', 'www.rainbird.com', 'rainbird.com', 'www.kaercher.com', 'www.metabo.com'}
REFERENCE_HOSTS = MAKERS_OR_STANDARDS | {'en.wikipedia.org'}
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
    """a link is an irrigation or pump maker, a standard body or Wikipedia; a shop page would be an invented *.example.test host"""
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
            assert r.get('out_lvl') in (None, 'warn') and all(c['lvl'] != 'block' for c in r.get('cases') or []), r['id']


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
                start = 'Atenție:' if r['basis'] in ('practice', 'premise') or r.get('out_lvl') == 'warn' else 'Nu se potrivește:'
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
    assert slots['supply_bar']['type'] == 'number' and slots['pipe_od_mm']['type'] == 'select' and slots['valve_v']['type'] == 'select'
    assert slots['thread_in']['type'] == 'select' and slots['hose_in']['type'] == 'select' and slots['water_depth_m']['type'] == 'number'


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'pipe_od_mm', 'thread_in', 'thread_gender', 'thread_std', 'hose_in', 'valve_v', 'max_bar', 'work_bar', 'suction_m', 'head_m'} <= set(fp)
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
    R(1, 'Tub picurare 16 mm, 30 cm, 2 l/h, rola 100 m', ['Irigatii', 'Tub picurare'], {'Presiune de lucru': '0,5-2,5 bar', 'Presiune maxima': '2,5 bar'}),
    R(2, 'Teu tub picurare 16 mm', [], {}),
    R(3, 'Teu picurare 20 mm', [], {}),
    R(4, 'Teava PEHD 32 mm PN6 rola 100 m', [], {}),
    R(5, 'Cot compresiune 32 mm x 1" FE', [], {}),
    R(6, 'Mufa compresiune 25 mm x 3/4" FI', [], {}),
    R(7, 'Niplu alama 3/4" FE-FE', [], {}),
    R(8, 'Reductie 1" x 3/4" FE-FI', [], {}),
    R(9, 'Furtun gradina 1/2" 20 m', ['Furtunuri'], {'Diametru interior': '12,5 mm', 'Diametru exterior': '16,9 mm', 'Presiune maxima': '9 bar'}),
    R(10, 'Conector furtun 13 mm (1/2") - 15 mm (5/8")', [], {}),
    R(11, 'Conector rapid furtun 3/4"', [], {}),
    R(12, 'Adaptor robinet 3/4" filet interior', [], {}),
    R(13, 'Electrovana 1" 24V', [], {}),
    R(14, 'Electrovana 1" 9V latching', [], {}),
    R(15, 'Programator irigatii 4 zone 24V AC', [], {}),
    R(16, 'Programator robinet cu baterie', [], {}),
    R(17, 'Pompa de suprafata 1000W', [], {'Inaltime maxima de aspiratie': '8 m', 'Inaltime de refulare': '45 m', 'Racord': '1"'}),
    R(18, 'Pompa submersibila 750W', [], {'Inaltime maxima de refulare': '35 m'}),
    R(19, 'Picurator autocompensant 4 l/h', [], {'Presiune de lucru': '1-4 bar'}),
    R(20, 'Aspersor rotativ 1/2" FE', [], {'Debit': '600 l/h', 'Presiune de lucru': '2-4 bar'}),
    R(21, 'Filtru disc 1" 120 mesh', [], {}),
    R(22, 'Reductor de presiune 3/4" BSP', [], {}),
    R(23, 'Pistol stropit 7 functii', [], {}),
    R(24, 'Tambur furtun 50 m', [], {}),
    R(25, 'Kit irigare prin picurare 20 plante', [], {}),
    R(26, 'Mufa 1/2" NPT', [], {}),
    R(27, 'Banda picurare 16mm 20cm', [], {}),
    R(28, 'Minivana banda picurare', [], {}),
    R(29, 'Furtun gradina 3/4" 25 m', [], {}),
    R(30, 'Racord 1 1/4" FI', [], {}),
    R(31, 'Teu tub picurare 17 mm', [], {}),
    R(32, 'Conector furtun 19 mm (3/4") - 16 mm (5/8")', [], {}),   # N1: the second Gardena connector class (5/8" = 16 mm here)
    R(33, 'Conector furtun 5/8"', [], {}),                            # N1: a bare 5/8" (15 or 16 mm)
    R(34, 'Electrovana 3/4" 24V DC', [], {}),                         # N2: an explicit DC coil
    R(35, 'Electrovana 3/4" 24 V AC', [], {}),                        # N2: an explicit AC coil
]
WANT_ROLES = ['drip_line', 'drip_fitting', 'drip_fitting', 'pe_pipe', 'pe_fitting', 'pe_fitting', 'threaded_fitting', 'threaded_fitting', 'garden_hose',
              'hose_connector', 'hose_connector', 'tap_connector', 'irrigation_valve', 'irrigation_valve', 'irrigation_controller', 'irrigation_controller',
              'garden_pump', 'garden_pump', 'dripper', 'sprinkler', 'irrigation_filter', 'pressure_reducer', 'spray_gun', 'hose_reel', 'irrigation_kit',
              'threaded_fitting', 'drip_line', 'drip_fitting', 'garden_hose', 'threaded_fitting', 'drip_fitting', 'hose_connector', 'hose_connector',
              'irrigation_valve', 'irrigation_valve']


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
    assert sp['1']['pipe_od_mm'] == '16' and sp['1']['max_bar'] == 2.5 and sp['1']['flow_lph'] == 2
    assert (sp['1']['work_bar']['lo'], sp['1']['work_bar']['hi']) == (0.5, 2.5)
    assert sp['4'] == {'pipe_od_mm': '32', 'max_bar': 6}
    assert sp['5'] == {'pipe_od_mm': '32', 'thread_in': '1', 'thread_gender': 'male'}
    assert sp['6'] == {'pipe_od_mm': '25', 'thread_in': '3/4', 'thread_gender': 'female'}
    assert sp['7'] == {'thread_in': '3/4', 'thread_gender': 'male'}
    assert sp['8'] == {}   # a reducer «1" x 3/4" FE-FI» names two sizes and two genders: conflict = unknown, never a guess
    assert sp['9'] == {'hose_in': ['1/2'], 'max_bar': 9}   # the outer diameter 16,9 mm is never read as a 5/8" hose
    assert set(sp['10']['hose_in']) == {'1/2', '15', '5/8'} and sp['11'] == {'hose_in': ['3/4']}   # N1: 15 mm and 16 mm are read apart
    assert set(sp['32']['hose_in']) == {'3/4', '16', '5/8'} and sp['33'] == {'hose_in': ['5/8']}
    assert sp['12'] == {'thread_in': '3/4', 'thread_gender': 'female'}
    assert sp['13'] == {'thread_in': '1', 'valve_v': '24v'} and sp['14']['valve_v'] == '9vdc' and sp['15'] == {'valve_v': '24vac'}   # N2: a bare «24V» names no current
    assert sp['34']['valve_v'] == '24vdc' and sp['35']['valve_v'] == '24vac'
    assert sp['16'] == {}
    assert sp['17'] == {'thread_in': '1', 'suction_m': 8, 'head_m': 45}   # the suction line is never read as the head
    assert sp['18'] == {'head_m': 35}
    assert sp['20']['thread_in'] == '1/2' and sp['20']['flow_lph'] == 600 and sp['20']['work_bar']['lo'] == 2
    assert sp['22'] == {'thread_in': '3/4', 'thread_std': 'bsp'} and sp['26'] == {'thread_in': '1/2', 'thread_std': 'npt'}
    assert sp['30'] == {'thread_in': '1 1/4', 'thread_gender': 'female'}   # «1 1/4"» is never read as 1/4 or 1
    assert sp['23'] == {} and sp['24'] == {} and sp['31'] == {}   # 17 mm is outside the enum


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
DRIP = 'Picurare pe tub de 16 mm, robinet cu filet exterior 3/4", apă de la rețea 4 bar, 1200 l/h, 100 de picurătoare'
HOSE12, HOSE34 = 'Furtun de 1/2" la robinet cu filet exterior 3/4", apă 3 bar', 'Furtun de 3/4"'
PE25, BAT, AC = 'Conductă PE de 25 mm, capăt cu filet interior 1"', 'Programator cu baterie 9 V (electrovalve latching)', 'Programator la priză, electrovalve 24 V AC'
WELL, NPT = 'Fântână: apa la 10 m adâncime, ridicare 30 m', 'Fitinguri americane NPT de 3/4"'
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', DRIP, {}, 'warn', 'pressure_max'),         # 4 bar on a 2,5 bar line: a warning (a reducer solves it), never a block
    ('1', {}, {'pipe_od_mm': '16', 'supply_bar': 2}, 'fits', None),
    ('1', PE25, {}, 'block', 'pipe'),
    ('2', DRIP, {}, 'fits', None),
    ('2', PE25, {}, 'block', 'pipe'),
    ('3', DRIP, {}, 'block', 'pipe'),                # a 20 mm tee on a 16 mm line
    ('31', DRIP, {}, 'unknown', 'pipe'),             # «17 mm» (the insert class of the 16 mm line): unknown, never a block
    ('4', PE25, {}, 'block', 'pipe'),
    ('4', {}, {'pipe_od_mm': '32', 'supply_bar': 8}, 'warn', 'pressure_max'),
    ('5', {}, {'pipe_od_mm': '32', 'thread_in': '1', 'thread_gender': 'female'}, 'fits', None),
    ('5', {}, {'pipe_od_mm': '32', 'thread_in': '1', 'thread_gender': 'male'}, 'block', 'gender'),   # two male threads
    ('6', DRIP, {}, 'block', 'pipe'),
    ('6', {}, {'pipe_od_mm': '25', 'thread_in': '3/4', 'thread_gender': 'male'}, 'fits', None),
    ('6', PE25, {}, 'block', 'thread'),
    ('7', DRIP, {}, 'block', 'gender'),
    ('7', PE25, {}, 'block', 'thread'),
    ('7', {}, {'thread_in': '3/4', 'thread_gender': 'female'}, 'fits', None),
    ('8', {}, {'thread_in': '3/4'}, 'unknown', 'thread'),
    ('9', HOSE12, {}, 'fits', None),
    ('9', HOSE34, {}, 'block', 'hose'),
    ('10', HOSE12, {}, 'fits', None),
    ('10', HOSE34, {}, 'block', 'hose'),
    ('10', {}, {'hose_in': '5/8'}, 'unknown', 'hose'),   # N1: a 5/8" hose may be 16 mm, the connector names 13-15 mm: never a fit
    ('10', {}, {'hose_in': '15'}, 'fits', None),
    ('10', {}, {'hose_in': '16'}, 'unknown', 'hose'),    # N1: the false fit of a 16 mm hose on a 13-15 mm connector
    ('32', {}, {'hose_in': '16'}, 'fits', None),
    ('32', {}, {'hose_in': '15'}, 'unknown', 'hose'),
    ('32', {}, {'hose_in': '5/8'}, 'unknown', 'hose'),
    ('32', HOSE34, {}, 'fits', None),
    ('32', HOSE12, {}, 'block', 'hose'),
    ('33', {}, {'hose_in': '5/8'}, 'unknown', 'hose'),   # N1: bare 5/8" on both sides is not proven
    ('33', {}, {'hose_in': '16'}, 'unknown', 'hose'),
    ('33', HOSE34, {}, 'block', 'hose'),
    ('11', HOSE12, {}, 'block', 'hose'),
    ('11', HOSE34, {}, 'fits', None),
    ('12', HOSE12, {}, 'fits', None),                # a 3/4" female tap connector on a 3/4" male tap
    ('12', {}, {'thread_in': '1', 'thread_gender': 'male'}, 'block', 'thread'),
    ('13', AC, {}, 'unknown', 'coil'),               # N2: «24V» may be a DC coil: never a fit on a 24 V AC controller
    ('13', {}, {'valve_v': '24vdc'}, 'unknown', 'coil'),
    ('34', AC, {}, 'block', 'coil'),                 # N2: an explicit 24 V DC valve on a 24 V AC controller
    ('34', {}, {'valve_v': '24vdc'}, 'fits', None),
    ('34', BAT, {}, 'block', 'coil'),
    ('35', AC, {}, 'fits', None),
    ('35', {}, {'valve_v': '24vdc'}, 'block', 'coil'),
    ('35', {}, {'valve_v': '24v'}, 'unknown', 'coil'),   # the buyer does not know his current
    ('13', BAT, {}, 'block', 'coil'),                # a 24 V valve with a 9 V battery controller
    ('14', BAT, {}, 'fits', None),
    ('14', AC, {}, 'block', 'coil'),
    ('15', AC, {}, 'fits', None),
    ('15', BAT, {}, 'block', 'coil'),
    ('17', WELL, {}, 'block', 'suction'),            # water at 10 m, the page says 8 m suction
    ('17', {}, {'water_depth_m': 6, 'lift_m': 30}, 'fits', None),
    ('17', {}, {'water_depth_m': 6, 'lift_m': 50}, 'block', 'head'),
    ('18', WELL, {}, 'fits', None),
    ('19', DRIP, {}, 'fits', None),
    ('19', {}, {'supply_bar': 4, 'source_lph': 300, 'emitter_count': 100}, 'warn', 'flow'),   # 400 l/h on a 300 l/h source: practice, a warning
    ('20', DRIP, {}, 'block', 'thread'),
    ('20', {}, {'thread_in': '1/2', 'thread_gender': 'female', 'supply_bar': 1.5}, 'warn', 'pressure'),
    ('21', DRIP, {}, 'block', 'thread'),
    ('22', NPT, {}, 'block', 'thread_std'),
    ('22', DRIP, {}, 'fits', None),
    ('26', {}, {'thread_std': 'bsp', 'thread_in': '1/2'}, 'block', 'thread_std'),
    ('26', NPT, {}, 'block', 'thread'),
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
        empty = run.evaluate(p, [{'u': url[r['id']], 'host': {}} for r in ROWS])
        assert not [x for x in empty if x['lvl'] == 'block']   # an empty host never blocks
