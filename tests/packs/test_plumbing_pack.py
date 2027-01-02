"""The plumbing market pack (knowledge/plumbing: threaded and pipe fittings, pipes, water valves and hoses, radiator valves and heads,
circulation pumps, drain parts, round 1): it loads and validates, every rule has a v3 kind, a basis and evidence; a rule that can block
cites two independent domains; the shop words map to ports; the number traps of the design give no value; the engine gives the expected
verdicts on invented rows and the false fits stay stopped."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import jsonschema
import pytest

from portmatch import paths
from portmatch.build import classify_role, make_config, map_attrs
from portmatch.market.gap import fit_ports
from portmatch.packs import attr_labels, in_scope, load_pack, load_roles

MARKET = 'plumbing'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
ROLES = {'threaded_fitting', 'pipe_fitting', 'pipe', 'ball_valve', 'flex_hose', 'radiator_valve', 'thermo_head', 'circ_pump', 'drain_part'}
# makers, standards bodies and reference pages of the evidence file (no shop)
SOURCES = {'committee.iso.org', 'www.gardena.com', 'gardena.com', 'en.wikipedia.org', 'www.parker.com', 'parker.com', 'plasticpipe.org',
           'www.plasticpipe.org', 'uponor.com', 'www.uponor.com', 'brandportal.uponor.com', 'mediahub.wavin.com', 'henco.be', 'www.henco.be',
           'wieland.com', 'www.wieland.com', 'assets.imi-hydronic.com', 'assets.danfoss.com', 'herzvalves.com', 'www.herzvalves.com',
           'wilo.com', 'www.wilo.com', 'cms.media.wilo.com', 'digitalassets.reecegroup.com.au', 'marley.de', 'www.marley.de', 'dibt.de',
           'www.dibt.de', 'ostendorf-kunststoffe.com', 'www.ostendorf-kunststoffe.com'}


@pytest.fixture(scope='module')
def pack():
    return load_pack(MARKET)


def jl(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def rules_of(pack):
    return pack['engine']['rules']


def type_roles(pack):
    return {t['id'].split('.', 1)[1] for t in pack['types']}


def evidence():
    return {q['id']: q for q in jl(KDIR / 'evidence' / (MARKET + '.json'))['quotes']}


HOST_RE = re.compile(r'\bh\.([a-z_][a-z0-9_]*)')
SP_RE = re.compile(r'\bsp\.([a-z_][a-z0-9_]*)')


def host_slots(pack):
    return set(HOST_RE.findall(json.dumps(rules_of(pack), ensure_ascii=False)))


# ---------------------------------------------------------------- loads and validates
def test_loads_and_index_schema(pack):
    jsonschema.validate(jl(paths.pack_dir(MARKET) / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    assert pack['domain'] == MARKET
    for k in ('attr_synonyms', 'role_rules', 'types', 'roles', 'ports', 'groups', 'name_ro', 'scope', 'open_questions', 'known_gaps'):
        assert pack.get(k), k
    assert set(pack['engine']['msgs']) >= {'empty_host', 'nothing_related'}
    assert pack['blocked_sites'] == [] and pack['readable_sites'] == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'fact_cues.json'), jl(paths.SCHEMA / 'pack_fact_cues.schema.json'))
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
    for f in KDIR.rglob('*'):
        if f.is_file():
            for host in re.findall(r'https?://([^/"\s)]+)', f.read_text(encoding='utf-8')):
                assert host.endswith('.example.test') or host in SOURCES, (f.name, host)


# ---------------------------------------------------------------- rules
def _can_block(r):
    return r['basis'] in CAN_BLOCK and any(c['lvl'] == 'block' for c in r['cases'])


def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids)) and len(ids) >= 8
    for r in rules_of(pack):
        assert r['kind'] in KINDS and r.get('basis') in BASES and r.get('slot'), r['id']
        assert set(r.get('roles') or []) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}
    assert len(fit_ports(pack)) >= 4


def test_only_these_rules_can_block(pack):
    """pipe system, wall and pump length never block: no maker or standard says they do"""
    assert {r['id'] for r in rules_of(pack) if _can_block(r)} == {'thread_size', 'thread_gender', 'pipe_od', 'head_mount',
                                                                  'pump_thread', 'drain_mm'}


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


def test_block_rules_cite_two_domains_one_maker_or_standard(pack):
    ev = evidence()
    for r in rules_of(pack):
        if _can_block(r):
            domains = {urlparse(ev[i]['url']).netloc.split('.')[-2] for i in r['evidence_ids']}
            assert len(domains) >= 2, (r['id'], domains)
            assert any(ev[i]['source_kind'] in ('maker', 'standard') for i in r['evidence_ids']), r['id']
            assert (r.get('src') or {}).get('text'), r['id']


def test_messages_follow_the_label_words(pack):
    for r in rules_of(pack):
        for c in r['cases']:
            want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}[c['lvl']]
            assert c['msg'].startswith(want), (r['id'], c['msg'])


# ---------------------------------------------------------------- ports and labels
def test_ports_have_labels_and_units(pack):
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
        assert p['kind'] in ('numeric', 'enum') and (p['kind'] != 'numeric' or p.get('unit')), p['key']
        assert p.get('label_ro') and p.get('label_product_ro'), p['key']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))):
        assert a in syn and a in ports, a
    for s in host_slots(pack):
        assert s in ports, s
    for product in (False, True):
        lab = attr_labels(pack, product=product)
        assert sorted(k for k in set(ports) | set(syn) if not lab.get(k)) == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'attr_labels.json'), jl(paths.SCHEMA / 'pack_attr_labels.schema.json'))


def test_buyer_slots(pack):
    slots = make_config.infer_slots(pack)
    assert set(slots) == host_slots(pack) == {'thread', 'pipe_system', 'pipe_od_mm', 'pipe_wall_mm', 'head_mount', 'pump_len_mm', 'pump_thread', 'drain_mm'}
    assert slots['thread']['type'] == 'select' and slots['pipe_wall_mm']['type'] == 'number'
    for n, s in slots.items():
        assert not s['label'].lower().startswith(n.replace('_', ' ')), n


def test_fit_ports_join_the_thread_readers(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'thread', 'pipe_system', 'pipe_od_mm', 'head_mount', 'pump_len_mm', 'pump_thread', 'drain_mm'} <= set(fp)
    assert not set(fp) & set(pack['port_optional'])


# ---------------------------------------------------------------- roles
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    assert ROLES <= cat
    assert in_scope(pack) == type_roles(pack) == ROLES
    assert {r for _, rs in pack['groups'] for r in rs} == ROLES


def role_of(title, desc=''):
    return classify_role.classify_row({'id': '1', 'title': title, 'categories': [], 'desc': desc}, load_pack(MARKET)['role_rules'])[0]


ROLE_TITLES = [
    ('Niplu alama 1/2" FE-FE', 'threaded_fitting'), ('Mufa redusa 3/4 x 1/2', 'threaded_fitting'), ('Teu alama 1/2 FI', 'threaded_fitting'),
    ('Dop alama 1 1/4"', 'threaded_fitting'), ('Racord olandez alama 3/4', 'threaded_fitting'),
    ('Cot PPR 20x1/2 FI', 'pipe_fitting'), ('Teu cupru 22', 'pipe_fitting'), ('Mufa sertizare 16x16', 'pipe_fitting'),
    ('Racord eurocon 3/4 pentru teava PEX 16x2', 'pipe_fitting'), ('Teu multistrat press 20-16-20', 'pipe_fitting'),
    ('Teava PEX 16x2 colac 100 m', 'pipe'), ('Teava multistrat 20x2,0', 'pipe'), ('Teava cupru bara 22x1', 'pipe'),
    ('Robinet cu bila FI-FE 1/2', 'ball_valve'), ('Robinet sferic 3/4', 'ball_valve'),
    ('Racord flexibil apa 1/2 x 1/2 40 cm', 'flex_hose'), ('Robinet tur calorifer 1/2 coltar', 'radiator_valve'),
    ('Set robineti tur-retur radiator 1/2', 'radiator_valve'), ('Cap termostatic M30x1,5', 'thermo_head'),
    ('Robinet apa sfera cu fluture 1/2', 'ball_valve'), ('Robinet bila 1/2 FI-FE fluture', 'ball_valve'),
    ('Pompa de circulatie 25/60-180', 'circ_pump'), ('Teava PP canalizare interioara 110 x 2.7 mm', 'drain_part'), ('Cot HT 50 45 grade', 'drain_part'),
]


@pytest.mark.parametrize('title,role', ROLE_TITLES)
def test_role_of_title(title, role):
    assert role_of(title) == role


NO_ROLE = {
    'gas': ['Robinet gaz 1/2 FI-FE', 'Furtun flexibil gaz 1/2 100 cm', 'Niplu alama pentru butelie aragaz 1/2', 'Regulator GPL 30 mbar'],
    'tap cartridge and aerator': ['Cartus baterie ceramic 40 mm', 'Aerator M24x1 baterie', 'Perlator baterie 1/2'],
    'pressure reducer': ['Reductor presiune 1/2', 'Regulator de presiune apa 3/4'],
    'siphon': ['Sifon chiuveta 1 1/2 McAlpine', 'Sifon pardoseala DN 50'],
    'manifold': ['Distribuitor 1" x 3/4" x 5 cai', 'Set de distribuitoare incalzire 8 cai'],
    'angle valve with 10 mm tube': ['Robinet coltar 1/2 x 10'],
    'water mains': ['Teava PEHD PE100 apa 32 x 3.0', 'Mufa electrofuziune 63', 'Racord compresiune PEHD 25'],
    'compressed air, hydraulic, car': ['Racord aer comprimat 1/4', 'Niplu hidraulic M14', 'Racord auto 1/2'],
    'pressure washer and irrigation': ['Racord aparat de spalat cu presiune 1/4', 'Cot irigatii 1/2', 'Aspersor impuls 1/2'],
    'tools': ['Cleste de sertizare 16-32', 'Falci de sertizare 20 mm', 'Bac pentru sertizare 40 mm', 'Calibrator teava 16'],
    'seals and clips': ['Garnitura cauciuc 1/2', 'Oring 16 mm', 'Colier teava 3/4', 'Clips prindere teava 20', 'Banda teflon 12 mm'],
    'insulation, screws, gutters': ['Izolatie teava 22 mm', 'Surub cu diblu 8x40', 'Jgheab 125 mm', 'Cot burlan 100'],
    'solar vessel, controller': ['Vas expansiune solar 24 l', 'Controler pompa circulatie', 'Automatizare pompa', 'Presostat pompa 1/4'],
    'butterfly valve': ['Robinet fluture tip wafer PN10-16 / DN50', 'Robinet fluture DN 80'],
    'basin waste with a flexible pipe': ['Racord flexibil cu ventil 6/4 x 40/50'],
    'ventilation': ['Teu profi-air DN 75', 'Mufa ventilatie 100'],
}


@pytest.mark.parametrize('what,titles', sorted(NO_ROLE.items()))
def test_no_role(what, titles):
    for t in titles:
        assert role_of(t) in ('drop', 'uncertain'), (what, t, role_of(t))


def test_gas_in_the_page_text_gives_no_role():
    assert role_of('Niplu alama 1/2 FE-FE', 'Pentru instalatii de gaz si aragaz.') == 'drop'


def test_a_water_and_gas_menu_category_does_not_drop_the_products():
    rr = load_pack(MARKET)['role_rules']
    row = {'id': '1', 'title': 'Teava cupru 22x1', 'categories': ['Instalatii apa/gaz/canalizare'], 'desc': ''}
    assert classify_role.classify_row(row, rr)[0] == 'pipe'
    assert classify_role.classify_row(dict(row, categories=['Instalatii gaz']), rr)[0] == 'drop'
    assert classify_role.classify_row(dict(row, title='Robinet gaz 1/2'), rr)[0] == 'drop'


# ---------------------------------------------------------------- values
def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


def R(i, t, spec=None, desc=''):
    return {'id': str(i), 'title': t, 'categories': [], 'spec': spec or {}, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


def one(title, role, spec=None, desc=''):
    mapped, _ = map_attrs.map_all([R(1, title, spec, desc)], load_pack(MARKET), {'1': role})
    return {a: _val(v) for a, v in mapped['1']['sp'].items() if not a.endswith('_q')}


def thread(title, role='threaded_fitting'):
    sp = one(title, role)
    return (sorted(sp.get('th_mates') or []), sorted({t[:-3] for t in sp.get('th_halves') or []}), sp.get('th_done') == 'yes')


def test_a_mate_token_is_the_buyer_end():
    assert thread('Niplu 1/2 FE') == (['1/2_fi'], [], False)       # one end read, the other not
    assert thread('Niplu 1/2 FE-FE') == (['1/2_fi'], [], True)
    assert thread('Mufa 3/4 FI-FI') == (['3/4_fe'], [], True)
    assert thread('Racord 1/2 FI-FE') == (['1/2_fe', '1/2_fi'], [], True)
    assert thread('Dop alama 1/2 FE') == (['1/2_fi'], [], True)    # a plug has one end
    assert thread('Teu 1/2 FI') == (['1/2_fe'], [], False)
    assert thread('Niplu redus 3/4 - 1/2')[1] == ['1/2', '3/4']
    assert thread('Cot 1/2 FI')[2] is False
    m, h, done = thread('Reductie 3/4x1/2 FE-FI')                    # which size has which gender is not written
    assert m == [] and h == ['1/2', '3/4']


def test_a_gender_is_never_derived_from_the_product_word():
    for t in ('Niplu alama 1/2', 'Mufa alama 3/4', 'Cot alama 1', 'Niplu G1/2', 'Mufa Rp1/2 alama', 'Niplu R1/2'):
        assert thread(t)[0] == [], t


def test_euroconus_and_npt_are_not_a_plain_thread():
    for t in ('Adaptor eurocon 3/4 FI', 'Niplu 1/2 NPT FE'):
        assert thread(t, 'pipe_fitting')[0] == [], t


SIZES = [
    ('Niplu 5/4 FE-FE', '1 1/4'), ('Niplu 6/4 FE-FE', '1 1/2'), ('Niplu 1.1/4 FE-FE', '1 1/4'), ('Niplu 11/4 FE-FE', '1 1/4'),
    ('Niplu ½ FE-FE', '1/2'), ('Niplu 1\'\' FE-FE', '1'), ('Niplu 1 tol FE-FE', '1'), ('Niplu 2 toli FE-FE', '2'), ('Niplu G1/2 FE-FE', '1/2'),
]


@pytest.mark.parametrize('title,size', SIZES)
def test_size_spellings(title, size):
    assert thread(title)[0] == [size + '_fi'], title


def test_alias_next_to_another_size_is_not_read():
    assert thread('Reductie 5/4 x 1/2 FE') == ([], [], False)


NOT_A_SIZE = [
    'Robinet 1/4 tura', 'Robinet 2 cai', 'Set 2 buc niplu', 'Cot SDR11 2 bar', 'Niplu 16 bar PN20 95°C', 'Teu 32x1', 'Mufa 20x2',
    'Cot 45 grade', 'Racord 40 cm', 'Racord L=50', 'Cot M30x1', 'Niplu Fe zincat', 'Teava 2 m capilar',
]


@pytest.mark.parametrize('title', NOT_A_SIZE)
def test_number_traps_give_no_thread(title):
    m, h, _ = thread(title)
    assert m == [] and h == [], (title, m, h)


def test_a_16x_length_is_not_a_thread_size():
    assert thread('Adaptor 1/2 x 16')[1] == ['1/2']


OD = [
    ('Teava PEX 16x2', ['16']), ('Teava PEX 17x2', ['17']), ('Teava multistrat 20/2', ['20']), ('Cot PPR 20x1/2 FI', ['20']),
    ('Teu PPR 32-20-32', ['20', '32']), ('Cot PPR 25 90 grade', ['25']), ('Teava cupru Ø22', ['22']), ('Teava cupru 22x1', ['22']),
    ('Teava PPR PN 20 DN 40', None), ('Teava PPR PN 25 DN 32', None), ('Teava cupru 21.3', None), ('Cot PPR 90 grade', None),
    ('Cot PPR 45 grade', None),
]


@pytest.mark.parametrize('title,want', OD)
def test_pipe_od(title, want):
    assert one(title, 'pipe_fitting').get('pipe_od_mm') == want, title


def test_wall_is_the_decimal_after_the_diameter():
    assert one('Teava multistrat 16x2,0', 'pipe')['pipe_wall_mm'] == 2.0
    assert one('Teava PEX 25x2.3', 'pipe')['pipe_wall_mm'] == 2.3
    assert 'pipe_wall_mm' not in one('Cot PPR 20x1/2 FI', 'pipe_fitting')
    assert 'pipe_wall_mm' not in one('Teu 16x16', 'pipe_fitting')
    assert 'pipe_wall_mm' not in one('Teu PPR 32x1 FEx32', 'pipe_fitting')
    assert one('Racord multistrat 16x2.25', 'pipe_fitting')['pipe_wall_mm'] == 2.25


# found in the sample reading of the real rows
def test_values_the_samples_got_wrong():
    assert one('Teava PPR PN FARA INSERTIE 20 DN 40', 'pipe').get('pipe_od_mm') != ['20']
    assert one('Teava PEX Multistrat 26x3', 'pipe')['pipe_system'] == ['multilayer']
    assert one('Teava cupru PEX 16x2', 'pipe')['pipe_system'] != ['pex', 'copper']
    assert one('Racord flexibil 1/2 xM10x1', 'flex_hose')['flex_family'] == ['m10']
    assert 'pipe_wall_mm' in one('Teava PPR 63x4,5', 'pipe')
    assert one('Cot PP 40 x 90*', 'drain_part')['drain_mm'] == ['40']


SYSTEMS = [
    ('Teava PEX 16x2', ['pex']), ('Teava PE-X 16x2', ['pex']), ('Teava PE-RT 16x2', ['pe_rt']), ('Teava PEX-AL-PEX 20x2', ['multilayer']),
    ('Teava multistrat PE-Xa 20x2', None), ('Teava multistrat PE-Xc/Al/PE-RT 20x2', ['multilayer']), ('Teava PEX Multistrat 26x3', ['multilayer']), ('Cot PPR 20', ['ppr']),
    ('Teava cupru Ecu PEX 15x1', ['copper']), ('Cot PVC 50', None), ('Teava PE100 32', None),
]


@pytest.mark.parametrize('title,want', SYSTEMS)
def test_pipe_system(title, want):
    assert one(title, 'pipe').get('pipe_system') == want, title


def test_a_size_list_variant_text_is_not_a_value():
    sp = one('Cap motocoasa', 'thermo_head')
    assert 'head_mount' not in sp
    assert one('Cap termostatic M30 x 1,5', 'thermo_head')['head_mount'] == 'm30x1.5'
    assert one('Cap termostatic M 28 x 1,5', 'thermo_head')['head_mount'] == 'm28x1.5'
    assert 'head_mount' not in one('Cap termostatic M30x1', 'thermo_head')
    assert 'head_mount' not in one('Cap termostatic RA 2000', 'thermo_head')
    assert 'head_mount' not in one('Cap termostatic RTD', 'thermo_head')
    assert 'head_mount' not in one('Cap termostatic cu tub capilar 2 m', 'thermo_head')
    assert one('Cap termostatic conexiune RA', 'thermo_head')['head_mount'] == 'danfoss_ra'
    assert 'head_mount' not in one('Cap termostatic M30x1,5 cu adaptor Danfoss RA', 'thermo_head')


def test_pump_length_and_thread():
    assert one('Pompa de circulatie 25-40 180', 'circ_pump')['pump_len_mm'] == 180
    assert one('Pompa de circulatie 25/6-130', 'circ_pump')['pump_len_mm'] == 130
    assert one('Pompa recirculare FERRO 32/60x180', 'circ_pump')['pump_len_mm'] == 180
    assert 'pump_len_mm' not in one('Pompa de circulatie 25/6', 'circ_pump')
    for t in ('Pompa de circulatie DN25', 'Pompa de circulatie 25-60 180', 'Pompa circulatie cu racorduri olandeze 1"'):
        assert 'pump_thread' not in one(t, 'circ_pump'), t
    assert one('Pompa de circulatie', 'circ_pump', desc='Filet de racord: G 1 1/2"')['pump_thread'] == '1 1/2'
    assert 'pump_thread' not in one('Pompa de circulatie', 'circ_pump', {'Dimensiune racord': '1"'})   # the pipe side of the unions
    assert 'pump_thread' not in one('Pompa de circulatie', 'circ_pump', desc='Racorduri DN 25')


DRAINS = [
    ('Teava PP canalizare 50 x 1.8 mm', ['50']), ('Teava PVC SN4 110 x 3.2 mm', ['110']), ('Cot PP 40 x 90*', ['40']),
    ('Cot 110, 15 grade PP', ['110']), ('Mufa 50 PP', ['50']), ('Reductie PP 110/50', ['110', '50']), ('Cot HT 50 45 grade', ['50']),
    ('Teu PVC 110/50/45°', ['110', '50']), ('Teava PP 50x250', ['50']), ('Geberit Silent-PP 110/0.5 teava PP', ['110']),
    ('Cot PVC 90 grade', None), ('Teava PVC 315 x 7.7 mm', ['315']),
]


@pytest.mark.parametrize('title,want', DRAINS)
def test_drain_sizes(title, want):
    got = one(title, 'drain_part').get('drain_mm')
    assert (sorted(got) if got else got) == (sorted(want) if want else want), title


def test_a_flexible_hose_with_a_tap_end():
    assert one('Racord flexibil 3/8"xM10x1 40 cm', 'flex_hose')['flex_family'] == ['m10']
    assert 'flex_family' not in one('Racord flexibil 1/2 x 1/2 L=50', 'flex_hose')


# found in the sample reading of the nine later shops
LATER = [
    ('Robinet cu olandez filet 1 1/4', ('uncertain', 'ball_valve')), ('Robinet olandez 1 FI-FE fluture', ('ball_valve',)),
    ('Racord apa monocomanda 3/8 500MM', ('flex_hose',)), ('Robinet PVC D. 20x1/2 mufa', ('uncertain', 'drop', 'ball_valve')),
    ('Teu PE 50 egal compresiune teava polietilena pn16', ('drop',)), ('Cot PE 32 x 1 filet exterior compresiune', ('drop',)),
    ('Unitate reglare temperatura, fara pompa recirculare', ('drop',)), ('Mufa polietilena compresiune 32 x 1 filet interior', ('drop',)),
    ('Teu compresiune D.63', ('drop',)), ('Racord de compresie Eurocon 3/4 pentru teava PEX 16x2', ('pipe_fitting',)),
    ('Rozeta de reglaj manual pentru ventil termostatic M30x1,5', ('drop', 'uncertain')), ('Teava polietilena reticulata PEX 16x2', ('pipe',)),
]


@pytest.mark.parametrize('title,roles', LATER)
def test_roles_from_the_later_shops(title, roles):
    assert role_of(title) in roles, title


def test_a_set_with_a_head_gives_no_head_value_and_an_angle_is_no_diameter():
    assert 'head_mount' not in one('Set robineti radiator axiali cu cap GT31 termostatic', 'radiator_valve', desc='Filet M30x1,5')
    assert one('Cot ppr 25 x 90', 'pipe_fitting')['pipe_od_mm'] == ['25']
    assert one('Cot PPR 90 x 90', 'pipe_fitting')['pipe_od_mm'] == ['90']
    assert one('Teava PEX D.16 x 2,0 mm', 'pipe')['pipe_od_mm'] == ['16']


@pytest.mark.parametrize('title', ['Racord 26 x 1 interior presare multistrat', 'Olandez PPR 32 x 1 filet interior', 'Cot PPR 32X1 F'])
def test_a_one_inch_end_is_no_wall(title):
    assert 'pipe_wall_mm' not in one(title, 'pipe_fitting')


# ---------------------------------------------------------------- engine verdicts
def _parts(pack, cases):
    """[(role, title, sp, host)] -> the parts the whole pack writes (through portmatch/engine/rule_kinds_harness.js)"""
    prods = [{'r': role, 't': t, 'sp': sp, 'p': 10.0, 'u': 'u', 's': True} for role, t, sp, _ in cases]
    g = {'name': MARKET, 'engine': pack['engine'], 'pack': pack, 'data': {'P': prods},
         'cases': [{'id': str(i), 'pi': i, 'host': h} for i, (_, _, _, h) in enumerate(cases)]}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / 'in.json'
        f.write_text(json.dumps({'groups': [g]}, ensure_ascii=False), encoding='utf-8')
        res = subprocess.run(['node', str(paths.ROOT / 'portmatch' / 'engine' / 'rule_kinds_harness.js'), str(f)],
                             capture_output=True, text=True, encoding='utf-8')
    assert res.returncode == 0, res.stderr[:800]
    out = json.loads(res.stdout)['groups'][0]
    assert not out.get('error'), out.get('error')
    return [{(x['slot'], x['lvl']) for x in c['parts']} for c in out['cases']]


def T(t):
    return {'thread': t}


PIPE16 = {'pipe_system': 'pex', 'pipe_od_mm': '16', 'pipe_wall_mm': 2}
ENGINE = [   # (role, title, buyer, parts that must be there)
    ('threaded_fitting', 'Niplu 1/2 FE-FE', T('1/2_fi'), {('thread', 'fits')}),
    ('threaded_fitting', 'Niplu 1/2 FE-FE', T('1/2_fe'), {('thread', 'block')}),          # two male ends
    ('threaded_fitting', 'Mufa 3/4 FI-FI', T('3/4_fi'), {('thread', 'block')}),
    ('threaded_fitting', 'Niplu 3/4 FE-FE', T('1/2_fi'), {('thread', 'block')}),          # no end of that size
    ('threaded_fitting', 'Niplu redus 3/4-1/2', T('1/2_fi'), {('thread', 'unknown')}),     # gender not written
    ('threaded_fitting', 'Cot 1/2 FI', T('1/2_fi'), {('thread', 'unknown')}),              # the second end may mate: never a block
    ('threaded_fitting', 'Cot 1/2 FI', T('3/4_fe'), {('thread', 'unknown')}),
    ('threaded_fitting', 'Niplu 6/4 FE-FE', T('1 1/4_fe'), {('thread', 'unknown')}),       # an assumed spelling never blocks
    ('threaded_fitting', 'Niplu R 1/2', T('1/2_fe'), {('thread', 'unknown')}),
    ('flex_hose', 'Racord flexibil 3/8"xM10x1', T('3/8_fe'), {('thread', 'unknown')}),
    ('flex_hose', 'Racord flexibil 3/8"xM10x1', T('1/2_fe'), {('thread', 'unknown')}),
    ('pipe', 'Teava PEX 16x2', PIPE16, {('system', 'fits'), ('od', 'fits'), ('wall', 'fits')}),
    ('pipe', 'Teava PEX 20x2', PIPE16, {('od', 'block')}),
    ('pipe_fitting', 'Cot PPR 16', PIPE16, {('system', 'warn'), ('od', 'fits')}),
    ('pipe_fitting', 'Teu multistrat 16x2', PIPE16, {('system', 'warn'), ('wall', 'fits')}),
    ('pipe_fitting', 'Racord multistrat 16x2.25', PIPE16, {('wall', 'warn')}),
    ('pipe_fitting', 'Cot press 16', PIPE16, {('system', 'unknown'), ('od', 'unknown')}),
    ('pipe_fitting', 'Reductie PPR redusa 20', {'pipe_od_mm': '32'}, {('od', 'unknown')}),
    ('thermo_head', 'Cap termostatic M30x1,5', {'head_mount': 'm30x1.5'}, {('head', 'fits')}),
    ('thermo_head', 'Cap termostatic M30x1,5', {'head_mount': 'danfoss_ra'}, {('head', 'block')}),
    ('thermo_head', 'Cap termostatic M30x1,5', {'head_mount': 'rav'}, {('head', 'warn')}),
    ('thermo_head', 'Cap termostatic M28x1,5', {'head_mount': 'm28x1.5'}, {('head', 'unknown')}),
    ('thermo_head', 'Cap termostatic Danfoss', {'head_mount': 'm30x1.5'}, {('head', 'unknown')}),
    ('circ_pump', 'Pompa de circulatie 25-60 180', {'pump_len_mm': '180'}, {('pump_len', 'fits')}),
    ('circ_pump', 'Pompa de circulatie 25-60 130', {'pump_len_mm': '180'}, {('pump_len', 'warn')}),
    ('circ_pump', 'Pompa de circulatie 25-60 180', {'pump_len_mm': '130'}, {('pump_len', 'warn')}),
    ('circ_pump', 'Pompa de circulatie 25-60 180', {'pump_thread': '1 1/2'}, {('pump_thread', 'unknown')}),
    ('drain_part', 'Teava HT 50', {'drain_mm': '110'}, {('drain', 'block')}),
    ('drain_part', 'Teava KG PVC 110 x 3.2 mm', {'drain_mm': '110'}, {('drain', 'fits')}),
    ('drain_part', 'Reductie PP 110/50', {'drain_mm': '50'}, {('drain', 'fits')}),
    ('drain_part', 'Teu PP 110', {'drain_mm': '50'}, {('drain', 'unknown')}),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts(pack):
    cases = [(role, t, one(t, role), host) for role, t, host, _ in ENGINE]
    for (role, t, host, want), got in zip(ENGINE, _parts(pack, cases)):
        assert want <= got, (role, t, host, got)
        if not any(l == 'block' for _, l in want):
            assert not any(l == 'block' for _, l in got), (role, t, host, got)


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_a_list_in_a_table_case_is_read_by_includes(pack):
    sp = {'th_mates': ['3/4_fe', '1/2_fi']}
    got = _parts(pack, [('threaded_fitting', 'x', sp, T(t)) for t in ('1/2_fi', '3/4_fe', '1_fi')])
    assert got[0] == got[1] == {('thread', 'fits')}
    assert got[2] == {('thread', 'unknown')}       # not every end is read: no block


# ---------------------------------------------------------------- research files
def test_hosts_rounds_and_research_files(pack):
    h = jl(KDIR / 'hosts.json')
    assert set(h['slots_of_the_market']) == host_slots(pack)
    for name, vals in h['hosts'].items():
        assert set(vals) <= host_slots(pack), name
        for k, v in vals.items():
            labs = pack['engine']['labels'].get(k)
            assert labs is None or v in labs, (name, k, v)
    assert jl(KDIR / 'rounds.json')['market'] == MARKET
    assert jl(KDIR / 'pair_slots.json')['market'] == MARKET
    assert len(re.findall(r'^\| [^|\n-]', (KDIR / 'terms.md').read_text(encoding='utf-8'), re.M)) - 1 >= 40
    assert (KDIR / 'decisions.md').read_text(encoding='utf-8').count('|') > 20


def test_the_thread_the_buyer_must_have_is_never_read_by_ai(pack):
    """`th_mates` holds the thread of the buyer (the opposite of the word on the page): a reader would turn it around"""
    assert pack['attr_synonyms']['th_mates']['no_ai'] and pack['attr_synonyms']['th_halves']['no_ai']


def test_a_port_that_a_piece_does_not_have_is_not_counted_as_missing(pack):
    no = {'th_na': 'no'}
    assert pack['port_applies'] == {'th_mates': {'pipe_fitting': no, 'threaded_fitting': no, 'ball_valve': no}, 'pipe_od_mm': {'ball_valve': {'od_na': 'no'}},
                                    'pipe_system': {'ball_valve': {'od_na': 'no'}, 'pipe_fitting': {'sys_na': 'no'}},
                                    'pump_thread': {'circ_pump': {'pt_na': 'no'}}}


NO_THREAD = [('Cot Cupru D.28/90', 'pipe_fitting', ''), ('Teu sertizare 32/3 x 20/2 x 32/3', 'pipe_fitting', ''),
             ('Mufa redusa PP-R 40/20', 'pipe_fitting', ''), ('Cot PPR 32/45', 'pipe_fitting', ''), ('Robinet PPR ALB 50', 'ball_valve', ''),
             ('Robinet sferic PPR 25 mm', 'ball_valve', ''), ('Cot Cupru D.28/90 IE', 'pipe_fitting', ''), ('Mufa M-M cupru D 15 mm', 'pipe_fitting', ''), ('Robinet fluture disc inox, DN250, PN16', 'ball_valve', ''),
             ('Reductie excentrica PVC 110/50', 'threaded_fitting', ''), ('Cot Cupru D.28/90 IE', 'pipe_fitting', ''),
             ('Cot cupru D.18/45 II', 'pipe_fitting', '')]     # a copper elbow with «diameter/angle»: II and IE name the solder ends
MAY_HAVE_THREAD = [('Cot PPR adaptor 32x1/1" FE', 'pipe_fitting', ''), ('TEU PPR 32-1-32', 'pipe_fitting', ''), ('Teu PPR 32x1x32', 'pipe_fitting', ''),
                   ('Conector PEX 16/2 - M24', 'pipe_fitting', ''), ('Racord compresie Eurocon PE-X', 'pipe_fitting', ''),
                   ('Cot PPR 25 II', 'pipe_fitting', ''), ('Mufa PPR 32 cu insert metalic', 'pipe_fitting', ''),
                   ('Mufa PPR 32', 'pipe_fitting', 'Mufa cu filet pentru teava PPR.'), ('Mufa PPR 32', 'pipe_fitting', 'Iesire 1" pentru contor.'),
                   ('Mufa PPR 32', 'pipe_fitting', 'Capat 3/4 la robinet.'), ('Robinet PPR 25', 'ball_valve', 'Capete FI-FE.'),
                   ('Robinet sfera 2', 'ball_valve', ''), ('Robinet cu bila, maneta fluture, DN25', 'ball_valve', ''), ('Cot 90', 'threaded_fitting', '')]


@pytest.mark.parametrize('title,role,desc', NO_THREAD)
def test_a_piece_with_pipe_ends_only_has_no_thread(title, role, desc):
    assert one(title, role, desc=desc).get('th_na') == 'yes'


@pytest.mark.parametrize('title,role,desc', MAY_HAVE_THREAD)
def test_any_sign_of_a_thread_leaves_it_unknown(title, role, desc):
    assert 'th_na' not in one(title, role, desc=desc)


@pytest.mark.parametrize('title,mates', [('Niplu 1/2" II', ['1/2_fe']), ('Cot 3/4 EE', ['3/4_fi']), ('Racord 1/2" IE', ['1/2_fe', '1/2_fi']),
                                         ('Cot 1/2 I-E', ['1/2_fe', '1/2_fi']), ('Robinet sferic apa 1 II', ['1_fe']), ('Robinet cu maner 2" FF', ['2_fe']),
                                         ('Racord FE-FE 1/2', ['1/2_fi'])])
def test_gender_codes_next_to_a_thread_size(title, mates):
    assert thread(title)[0] == mates


@pytest.mark.parametrize('title', ['Cot Cupru D.28/90 IE', 'Cot cupru D.18/90 II', 'Racord compresie ALAMA - FF-THERM 1/2', 'Cot IE 28'])
def test_a_code_away_from_a_thread_size_is_not_read(title):
    assert thread(title)[0] == []


@pytest.mark.parametrize('title,od', [('Cot Cupru D.15/90', '15'), ('Cot Cupru D.22/45 II', '22'), ('Cot 20 90grd PPR', '20'), ('Cot PPR V 18x45°', '18')])
def test_the_angle_is_not_the_diameter(title, od):
    assert [str(x) for x in one(title, 'pipe_fitting').get('pipe_od_mm') or []] == [od]


@pytest.mark.parametrize('title', ['Teava PPR D25x35MM', 'Cot RX 25-1', 'Cot PPR DN20'])
def test_a_doubtful_diameter_is_unknown(title):
    assert not one(title, 'pipe_fitting').get('pipe_od_mm')


@pytest.mark.parametrize('title', ['Teu Cupru D.15', 'Cot sertizare PEX 32x3', 'Teu sertizare 32x3 x 16x2 x 32x3'])
def test_a_wall_thickness_is_not_an_inch_thread(title):
    assert one(title, 'pipe_fitting').get('th_na') == 'yes'


@pytest.mark.parametrize('title', ['Adaptor PPR 63X2 M', 'Racord PPR 75 x 2'])
def test_a_pipe_size_by_a_small_inch_is_unknown(title):
    assert 'th_na' not in one(title, 'pipe_fitting')


@pytest.mark.parametrize('title', ['Conector pex 16 X EK', 'Conector PEX 16x2 mm, M22x1,5', 'Set racorduri DN 25 pentru teava cupru 22 mm', 'Cot M-T PPR 25'])
def test_more_signs_of_a_thread(title):
    assert 'th_na' not in one(title, 'pipe_fitting')


def test_a_gender_word_on_pipe_ends_is_not_a_thread():
    assert one('Cot cupru 22 mm 45 grade interior-exterior', 'pipe_fitting').get('th_na') == 'yes'


@pytest.mark.parametrize('title', ['Robinet sfera 1-1/2" FF', 'Robinet sfera 1-1/4"FF', 'Robinet sfera 2-1/2"FF', 'Robinet 1-1/2 FF'])
def test_a_size_written_with_a_dash_is_unknown(title):
    assert thread(title, 'ball_valve')[0] == []


def test_a_reducer_with_a_dash_still_has_both_sizes():
    assert thread('Niplu redus 1-3/4')[1] == ['1', '3/4']
    assert thread('Reductie 1-1/2 FE-FI')[1] == ['1', '1/2']


# ---------------------------------------------------------------- faults of review round 1
@pytest.mark.parametrize('title,big,small', [('Olandez 3/4 FI x 1 tol 1/4 filet interior', '1 1/4', '1/4'),
                                             ("Reductie D. 40 x 1''1/4 FE", '1 1/4', '1/4'), ('Reductie D. 50 x 1’’1/2 FE', '1 1/2', '1/2'),
                                             ('Mufa DN 32 11/4" FI', '1 1/4', '1/4'), ('Mufa 1.1/4" FI', '1 1/4', '1/4')])
def test_a_mixed_size_is_never_the_bare_fraction_too(title, big, small):
    sp = one(title, 'threaded_fitting')
    sizes = {t[:-3] for k in ('th_mates', 'th_halves') for t in sp.get(k) or []}
    assert big in sizes and small not in sizes, sizes


def test_the_pump_thread_is_not_asked_of_an_ai_reader(pack):
    assert pack['attr_synonyms']['pump_thread']['no_ai']
    assert 'pump_thread' not in one('Pompa de circulatie 25/60-130', 'circ_pump', spec={'Dimensiune racord': '1"'})


@pytest.mark.parametrize('title,want', [('Reductie excentrica PP D. 110/ 75', ['110', '75']), ('Ramificatie PP D 50/ 40/ 32', ['32', '40', '50']),
                                        ('Mufa KG DN 200', ['200']), ('Teava PVC KG Ø 315', ['315']), ('Cot PP DN 80', ['80']),
                                        ('Teava KG 110 x 500 mm', ['110'])])
def test_drain_sizes_of_the_pages(title, want):
    assert sorted(one(title, 'drain_part').get('drain_mm') or [], key=int) == sorted(want, key=int)


@pytest.mark.parametrize('title,spec,want', [('Teava Racordare L Calorifer Presare 16x2-15-1100 mm', None, ['15', '16']),
                                             ('Cot cupru 76 mm', None, ['76']), ('Teu cupru Ø108', None, ['108']),
                                             ('Racord PPR', {'Diametru racord': '32.00'}, ['32'])])
def test_more_pipe_ends_and_sizes(title, spec, want):
    assert sorted(one(title, 'pipe_fitting', spec=spec).get('pipe_od_mm') or [], key=int) == want


@pytest.mark.parametrize('title,desc', [('Cap termostatic RF - set 4 bucati', 'Adaptor Danfoss RA inclus in set.'),
                                        ('Cap termostatic M30x1,5', 'Se livreaza cu adaptor Danfoss RA.')])
def test_an_included_adapter_leaves_the_head_mount_unknown(pack, title, desc):
    assert 'head_mount' not in one(title, 'thermo_head', desc=desc)
    assert pack['attr_synonyms']['head_mount']['veto'][0]['final']


@pytest.mark.parametrize('title,wrong', [('Ventil termostatic de amestec 3/4" FI', 'radiator_valve'),
                                         ('Placa de montaj pentru cot 16 pex', 'pipe_fitting'),
                                         ('Kit absorbtie zgomot pentru cot dublu PEX 16 si 20 - 1/2 - 35 mm', 'pipe_fitting'),
                                         ('Dop de schimb chiuveta 1 1/2"', 'threaded_fitting'),
                                         ('Supapa de sens cu clapeta, cu racord 1/2" FI', 'threaded_fitting'),
                                         ('Manson izolatie teava cupru 22', 'pipe_fitting')])
def test_a_piece_that_is_not_of_the_role(title, wrong):
    assert role_of(title, '') != wrong


@pytest.mark.parametrize('title,role', [('ZED RACORD FLEXIBIL INOX 1/2 FI-FI 40 CM', 'flex_hose'),
                                        ('ROBINET 1 FI-FI MANETA ARCO', 'ball_valve'), ('ROBINET APA PVC 1 HOL-HOL', 'ball_valve'),
                                        ('Mufa redusa M-M D 22x18', 'pipe_fitting'), ('Manson sertizare ALPEX-DUO 16', 'pipe_fitting'),
                                        ('Set robinet NOVA cu cap termostatic tur si retur', 'radiator_valve'),
                                        ('Cot cu placa de montaj PEX 16 x 1/2', 'pipe_fitting')])
def test_missed_pieces(title, role):
    assert role_of(title, '') == role


@pytest.mark.parametrize('title', ['Geberit Mapress otel-carbon teu 22', 'Cot press otel inox V 18x45'])
def test_a_steel_press_fitting_has_no_pipe_system(title):
    assert one(title, 'pipe_fitting').get('sys_na') == 'yes'


def test_a_pipe_fitting_with_a_steel_sleeve_keeps_the_port():
    assert 'sys_na' not in one('Cot sertizare PEX cu manson inox 16', 'pipe_fitting')


@pytest.mark.parametrize('title', ['Pompa de circulatie DN 65 cu flanse', 'Pompa de circulatie MAGNA 40-80 F 220'])
def test_a_flanged_pump_has_no_thread(title):
    assert one(title, 'circ_pump').get('pt_na') == 'yes'
    assert 'pt_na' not in one('Pompa de circulatie 25-60 180', 'circ_pump')


def test_the_new_conditions_of_the_missing_count(pack):
    assert pack['port_applies']['pipe_system']['pipe_fitting'] == {'sys_na': 'no'}
    assert pack['port_applies']['pump_thread'] == {'circ_pump': {'pt_na': 'no'}}
    assert {'sys_na', 'pt_na'} <= set(pack['port_optional'])


def test_a_union_size_in_a_description_is_not_the_pump_thread(pack):
    """«Dimensiune racord» is the pipe side of the unions; a final veto also blocks a cached AI reading."""
    final = [v for v in pack['attr_synonyms']['pump_thread'].get('veto') or [] if v.get('final')]
    for t in ('Debit 3 mc/h; Dimensiune racord: 1"; Lungime 130 mm', 'Diametru racord 1 1/4"'):
        assert any(re.search(v['re'], t, re.I) for v in final), t
    for t in ('Pompa de circulatie cu filet G 1 1/2', 'diametru racord aspiratie / refulare: 2"', 'diametru racorduri aspiratie / refulare: G1"'):
        assert not any(re.search(v['re'], t, re.I) for v in final), t


# ---------------------------------------------------------------- faults of review round 2
@pytest.mark.parametrize('title,want', [
    ('Cot pp 40-90 easykit', ['40']), ('COT PVC 250-90 portocaliu', ['250']), ('Cot PP 110/90', ['110']), ('Cot PP 90/110', ['110']),
    ('Cot PP 90-90', ['90']), ('Cot redus PP 90/50', ['50', '90']), ('Ramificatie PP 110/90', ['90', '110']),
    ('Reductie 200-160 PVC', ['160', '200']), ('Reductie 250-160 PVC', ['160', '250']), ('Reductie PVC 200-110', ['110', '200']),
    ('Reductie canal PVC d500x400', ['400', '500']), ('Reductie canal PVC d250x200', ['200', '250']), ('Reductie PVC 400 - 315', ['315', '400']),
    ('Reductie PVC 160x200', ['160', '200']), ('Teava PVC D. 200 x 4.9mm', ['200']), ('Mufa KGM 315', ['315']),
    ('Teava PVC 110 x 250', ['110']), ('Teava PVC 160 x 500 mm', ['160']), ('Reductie PP 110/50 L=250 mm', ['50', '110'])])
def test_large_drain_sizes_and_elbow_angles(title, want):
    assert sorted(one(title, 'drain_part').get('drain_mm') or [], key=int) == want


@pytest.mark.parametrize('title,od', [('COT 42-90 MF CUPRU', '42'), ('COT 28-90 FF CUPRU', '28'), ('Cot ppr 110 x 90', '110'), ('Cot ppr 63 x 90', '63'), ('Cot ppr 20 x 90', '20'),
                                      ('Cot PPR 25x90 IE culoare alb', '25'), ('Cot compresiune 40/90', '40'), ('Cot ppr 90 x 90', '90'), ('Cot ppr 90 mm', '90')])
def test_ninety_after_the_size_of_an_elbow_is_its_angle(title, od):
    """an elbow «42-90» is 42 mm with an angle of 90 degrees, never a 90 mm end (review round 3)"""
    assert [str(x) for x in one(title, 'pipe_fitting').get('pipe_od_mm') or []] in ([od], []), title


def test_the_elbow_sizes_are_still_read():
    assert [str(x) for x in one('COT 42-90 MF CUPRU', 'pipe_fitting')['pipe_od_mm']] == ['42']
    assert [str(x) for x in one('Cot ppr 110 x 90', 'pipe_fitting')['pipe_od_mm']] == ['110']
    assert sorted(str(x) for x in one('Reductie PPR 110 x 90', 'pipe_fitting')['pipe_od_mm']) == ['110', '90']


def test_a_mixed_size_written_with_a_dot_and_a_space_is_one_size():
    assert thread('Teu PE, 40 mm x 1. 1/4" - FE', 'pipe_fitting')[:2] == (['1 1/4_fi'], [])
    assert thread('Teu PE, 50 mm x 1. 1/2" - FE', 'pipe_fitting')[:2] == (['1 1/2_fi'], [])
    assert thread('Niplu 1. 1/4 FE-FE') == (['1 1/4_fi'], [], True)


def test_a_size_written_one_over_one_is_not_lost_in_silence():
    """«1/1"» is one end of the part; to read only the other end would be a half truth"""
    assert thread('Niplu redus 1/1"*3/4"')[:2] == ([], [])


def test_a_quick_coupling_for_plain_pipe_has_no_thread():
    assert thread('Mufa rapida pentru metal, 1.1/4', 'pipe_fitting')[:2] == ([], [])
    assert thread('Mufa rapida pentru metal, 1.1/4 FI', 'pipe_fitting')[:2] != ([], [])


def test_a_pressure_range_is_not_a_pipe_size():
    for t in ('Robinet sfera PN10-16 / DN50', 'Robinet sfera PN 10-16, DN 50', 'Robinet sfera PN10/16 DN50', 'Robinet sfera PN10 - 16 DN50'):
        assert one(t, 'ball_valve').get('pipe_od_mm') in (None, []), t
