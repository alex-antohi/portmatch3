"""The chainsaw market pack (knowledge/chainsaw: saw chains, guide bars, files, trimmer line, trimmer heads, brush discs, round 1): it loads,
it validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two independent domains (a maker among them);
every port has a unit or an enum and a Romanian label; every role is in the catalogue and in the scope; the shop words map to ports; the engine
gives the expected verdicts on invented rows, and the false fits of the design stay stopped."""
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

MARKET = 'chainsaw'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
ROLES = {'saw_chain', 'guide_bar', 'chain_file', 'trimmer_line', 'trimmer_head', 'brush_disc'}
MAKERS = {'ssc.stihl.com', 'www.stihl.co.uk', 'www.husqvarna.com', 'www-static-nw.husqvarna.com', 'oregonproducts.com',
          'www.oregonproducts.com', 'www.echo-usa.com', 'www.echo-latinamerica.com',
          'www.stihlusa.com', 'cdn.makitatools.com', 'www.greenworkstools.com',
          # thread standards and fastener makers (head_thread)
          'www.parktool.com', 'www.trojansf.co.uk', 'nvlpubs.nist.gov'}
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
                assert host.endswith('.example.test') or host in MAKERS, (f.name, host)


# ---------------------------------------------------------------- rules: kind, basis, evidence
def test_enough_rules_and_ports(pack):
    assert len(rules_of(pack)) >= 8
    assert len(fit_ports(pack)) >= 4


def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids))
    for r in rules_of(pack):
        assert r['kind'] in KINDS and r.get('basis') in BASES and r.get('slot'), r['id']
        assert set(r.get('roles') or []) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}


def _can_block(r):
    return r['basis'] in CAN_BLOCK and any(c['lvl'] == 'block' for c in r['cases'])


def test_only_the_design_blocks(pack):
    """pitch, a chain thicker than the groove, a hole smaller than the shaft; after the first blind set also 2+ drive links,
    a line thicker than the head's maximum, a disc above the machine's maximum, a metal disc on a machine that takes none and a head with another
    thread diameter or pitch"""
    assert {r['id'] for r in rules_of(pack) if _can_block(r)} == {'chain_pitch', 'bar_pitch', 'chain_gauge', 'bar_gauge', 'disc_bore',
                                                                  'chain_links', 'line_max', 'disc_max', 'metal_disc', 'head_thread'}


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


def test_block_rules_cite_two_independent_makers(pack):
    ev = evidence()
    for r in rules_of(pack):
        if _can_block(r):
            makers = {urlparse(ev[i]['url']).netloc.split('.')[-2] for i in r['evidence_ids']}
            assert len(makers) >= 2, (r['id'], makers)
            assert (r.get('src') or {}).get('text'), r['id']


def test_messages_follow_the_label_words(pack):
    for r in rules_of(pack):
        for c in r['cases']:
            want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}[c['lvl']]
            assert c['msg'].startswith(want), (r['id'], c['msg'])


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
        assert a in syn and a in ports, a
    for s in host_slots(pack):
        assert s in ports, s
        assert ports[s]['kind'] != 'enum' or s in labels, s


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
    assert slots['saw_pitch']['type'] == 'select' and slots['saw_links']['type'] == 'number' and slots['saw_gauge']['type'] == 'select'
    assert 'saw_bar_cm' not in slots   # a bar length never decides a fit


def test_fit_ports(pack):
    fp = {p['id'] for p in fit_ports(pack)}
    assert {'saw_pitch', 'saw_gauge', 'saw_links', 'file_mm', 'line_mm', 'disc_mm', 'bore_mm', 'head_thread'} <= fp
    assert not fp & set(pack['port_optional'])


# ---------------------------------------------------------------- roles
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k]} | type_roles(pack) | set(pack['type_roles'].values()) | set(pack['role_labels'])
    assert used <= cat, sorted(used - cat)
    assert in_scope(pack) == type_roles(pack) == ROLES
    assert {r for _, rs in pack['groups'] for r in rs} == ROLES
    assert 'sprocket' not in ROLES and 'mower_blade' not in used


def test_role_rules_compile(pack):
    rr = pack['role_rules']
    re.compile(rr['drop'])
    for part in ('categories', 'title', 'veto', 'suspect'):
        for x in rr[part]:
            re.compile(x['re'])
            for k in ('page_re', 'unless'):
                if x.get(k):
                    re.compile(x[k])


ROLE_TITLES = [
    ('Lanț drujbă 3/8 LP 1.3 mm 50 zale', 'saw_chain'), ('Lant motofierastrau .325 1,5 mm 64 dinti 32', 'saw_chain'),
    ('Set 2 lanturi drujba 40 cm', 'saw_chain'), ('Lant Oregon 91PX056E', 'saw_chain'),
    ('Sina drujba 40 cm 3/8 LP 1.3', 'guide_bar'), ('Lama de ghidaj 16 inch .325', 'guide_bar'),
    ('Pila rotunda 4.8 mm pentru lant', 'chain_file'), ('Set 3 pile rotunde drujba 4 mm', 'chain_file'),
    ('Fir trimmer 2.4mm x 15m', 'trimmer_line'), ('FIR TAMBUR (ROTUND) 2mm x 15m', 'trimmer_line'), ('Fir motocoasa patrat 3 mm', 'trimmer_line'),
    ('Cap motocoasa cu fir M10x1.25 stanga', 'trimmer_head'), ('Mosor cu fir motocoasa', 'trimmer_head'), ('Tambur cu fir trimmer pe benzina', 'trimmer_head'),
    ('Disc motocoasa 255x25.4 40T', 'brush_disc'), ('Cutit motocoasa 305x25.4x2T', 'brush_disc'),
]


@pytest.mark.parametrize('title,role', ROLE_TITLES)
def test_role_of_title(pack, title, role):
    assert classify_role.classify_row({'id': '1', 'title': title, 'categories': []}, pack['role_rules'])[0] == role


# the drop list of the design (and the noise of real shops): every one gets no role
NO_ROLE = {
    'flat file, guard blade, gearbox head, garden tie wire': ['Cutit taietor pentru fir motocoasa, B8442', 'Cutit Carcasa Motocoasa STIHL', 'Cap inferior motocoasa 26mm cu 9 caneluri', 'Set 2 Pile Late pentru Ascutit Lant Drujba', 'Pila plata 150 x 2.7 mm', 'FIR GRADINA MULTIFUNCTIONAL DIN PLASTIC 1.0MM / 100M'],
    'sprocket': ['Pinion drujba 3/8 7 pinteni', 'Roata de lant pentru motofierastrau .325'],
    'mower blade': ['Cutit masina de tuns iarba 46 cm', 'Lama masina de tuns gazonul 40 cm'],
    'complete saws and brush cutters': ['Drujba pe benzina 52 cc cu lant si sina', 'Motocoasa pe benzina 43 cc cu disc si cap cu fir', 'Motofierastrau electric 2000 W'],
    'electric chainsaw attachment': ['Cap accesoriu tip drujba pentru motocoasa', 'Accesoriu drujba pentru flex'],
    'chain oil': ['Ulei de lant drujba 1 L'],
    'spark plug': ['Bujie drujba', 'Bujie motocoasa'],
    'carburettor': ['Carburator motocoasa', 'Carburator drujba 45/52 cc'],
    'belt': ['Curea motocoasa'],
    'cylinder': ['Set motor cilindru drujba 45 mm'],
    'clutch': ['Ambreiaj motocoasa', 'Ambreiaj drujba'],
    'air filter': ['Filtru de aer drujba'],
    'starter part': ['Demaror drujba', 'Maner demaror motocoasa cu fir'],
    'chain breaker and rivet tool': ['Presa de nituit lant drujba', 'Dispozitiv de rupt lant'],
    'flat file': ['Pila lata pentru ascutit lant drujba', 'Pila triunghiulara 150 mm'],
    'grinder disc for sharpening': ['Disc pentru ascutire lant drujba 145x3.2x22.2', 'Disc abraziv pentru aparat de ascutit lant'],
    'helmet and clothes': ['Casca forestiera drujba', 'Pantaloni de protectie drujba'],
    'chain-brake part': ['Frana de lant drujba', 'Capac frana lant'],
    'bicycle and motorcycle chain': ['Lant bicicleta 116 zale', 'Lant transmisie 428H 118 zale', 'Lanturi antiderapante 205/55'],
    'hoist chain': ['Lant palan 2 tone', 'Lant de tractare 3 m'],
    'hedge-trimmer blade': ['Lama foarfeca de gard viu 56 cm'],
    'wood saw blade': ['Disc circular pentru lemn 254x30x40T', 'Panza fierastrau circular 184 mm'],
    'chain and bar kit': ['Set sina si lant drujba 40 cm', 'Sina + 2 lanturi drujba 3/8'],
    'electric trimmer spool': ['Mosor cu fir trimmer electrica 250 W', 'Tambur motocoasa electrica Black & Decker'],
    'earthing, animal and bicycle chain': ['Lant impamantare antistatic auto', 'Lant cal plus caine nr.4', 'Lant KMC X10 SL silver'],
    'carburettor nozzle files': ['Set pile rotunde duze carburator, set-12 buc 0.6-1.9mm'],
    'other hardware': ['Fir sudura 0.8 mm', 'Fir zidarie 50 m', 'Sina mini 385mm pentru panouri solare', 'Disc taiere metal 230 mm'],
}


@pytest.mark.parametrize('what,titles', sorted(NO_ROLE.items()))
def test_drop_list_gets_no_role(pack, what, titles):
    for t in titles:
        role = classify_role.classify_row({'id': '1', 'title': t, 'categories': []}, pack['role_rules'])[0]
        assert role in ('drop', 'uncertain'), (what, t, role)


# ---------------------------------------------------------------- values
def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


def R(i, t, spec=None, desc=''):
    return {'id': str(i), 'title': t, 'categories': [], 'spec': spec or {}, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


def read(rows, role):
    mapped, _ = map_attrs.map_all(rows, load_pack(MARKET), {r['id']: role for r in rows})
    return [{a: _val(v) for a, v in mapped[r['id']]['sp'].items() if not a.endswith('_q')} for r in rows]


def one(title, role, spec=None, desc=''):
    return read([R(1, title, spec, desc)], role)[0]


PITCHES = [
    ('Lant drujba 3/8 LP', '3/8LP'), ('Lant drujba 3/8" Low Profile', '3/8LP'), ('Lant drujba 3/8P', '3/8LP'), ('Lant 3/8 Picco', '3/8LP'),
    ('Lant Oregon 91PX056E', '3/8LP'), ('Lant Stihl 63 PM3 50', '3/8LP'), ('Lant drujba pas mare 3/8', '3/8std'), ('Lant Oregon 75LPX', '3/8std'),
    ('Lant drujba 3/8 1.6 mm', '3/8'), ('Lant drujba .325', '.325'), ('Lant drujba 325" 1.5', '.325'), ('Lant drujba 0,325', '.325'),
    ('Lant drujba 1/4 P', '1/4P'), ('Lant drujba 1/4', '1/4'), ('Lant drujba .404', '.404'), ('Lant drujba 16 inch 3/8', '3/8'),
    ('Lant drujba 40 cm', None), ('Lant drujba 3/8 sau .325', None),
]


@pytest.mark.parametrize('title,want', PITCHES)
def test_pitch(title, want):
    assert one(title, 'saw_chain').get('saw_pitch') == want, title


GAUGES = [
    ('Lant 3/8 1.3 mm', '1.3'), ('Lant .325 .058', '1.5'), ('Lant .325 .063"', '1.6'), ('Lant 3/8 LP .050" 1,3 mm', '1.3'), ('Lant 3/8 .043', '1.1'),
    ('Lant drujba 0.325 1.5', '1.5'), ('Sina 50 cm, 0.325 1.5', '1.5'), ('Lant drujba .325', None), ('Lant drujba 3/8', None),
]


@pytest.mark.parametrize('title,want', GAUGES)
def test_gauge_and_325_is_never_a_gauge(title, want):
    assert one(title, 'saw_chain').get('saw_gauge') == want, title


def test_gauge_from_labelled_lines_and_not_from_boilerplate_lists():
    assert one('Lant drujba', 'saw_chain', {'Latimea canalului de glisare': "1,6 mm (063'')"})['saw_gauge'] == '1.6'
    assert one('Lant drujba', 'saw_chain', {'Grosime canal': '1.5 mm'})['saw_gauge'] == '1.5'
    assert 'saw_gauge' not in one('Lant drujba', 'saw_chain', {}, 'Verificati grosimea canalului (1,3, 1,5 sau 1,6 mm) inainte de comanda.')


LINKS = [
    ('Lant 3/8 LP 1.3 50 zale', 50), ('Lant 3/8 LP 56 DL', 56), ('Lant drujba 60dl', 60), ('Lant .325 64 eclise', 64),
    ('Lant 28 dinti 56 eclise', 56), ('Lant 56 pinteni, 28 dinti', 56), ('Lant Oregon 91PX056E', 56),
    ('Lant drujba 28 dinti', None), ('Lant drujba 40 cm 62T', None), ('Lant drujba 32D', None), ('Pinteni 7', None),
    ('Lant drujba 50 zale sau 55 zale', None), ('Rola lant 3/8 1640 zale', None), ('Rola lant drujba 30.5m 50 zale', None), ('Lant 100R 3/8 50 zale', None),
]


@pytest.mark.parametrize('title,want', LINKS)
def test_links(title, want):
    assert one(title, 'saw_chain').get('saw_links') == want, title


# after the first blind set: a count written «53E», «72x», or bare after pitch and gauge, only in a title that has both
COMPACT = [
    ('Lant drujba 325 1.5 64 Brand', 64), ('Lant drujba 3/8LP 1.3 45, Marca', 45), ('LANT 325  1,5 64E LP 15 INCH 38CM', 64),
    ('Lant drujba 3/8 1.3 mm 53E', 53), ('Sina lant 3/8 40cm 1.3mm  55x  Marca', 55), ('Lant drujba .325" 1.5 mm, 72x', 72),
    ('Lant drujba 64E', None), ('Lant drujba 325 64E', None), ('Lant drujba 325 1.5 38 cm', None), ('Lant drujba 3/8 1.3 35cm', None),
    ('Lant drujba 325 1.5 45 dinti', None), ('Lant drujba 325 1.5 25', None), ('Lant drujba 325 1.5 150', None),
    ('Lant drujba 325 1.5 40 x 2', None), ('Lant drujba 325 1.5 56E / 64E', None), ('Rola lant 325 1.5 100E', None),
    ('Lant drujba 325 1.5, cod AB-074E', None),
    ('Lant drujba 3/8, 1.6 mm, 75LPX072E', 72), ('Lant drujba 3/8 1.3 mm, 91VXL056E', 56),
]


@pytest.mark.parametrize('title,want', COMPACT)
def test_compact_link_counts_of_a_title(title, want):
    assert one(title, 'saw_chain').get('saw_links') == want, title


def test_compact_link_counts_are_never_read_from_the_text():
    assert 'saw_links' not in one('Lant drujba', 'saw_chain', desc='Pas 325 1.5 mm 64E')


def test_the_same_number_for_teeth_and_links_gives_none():
    d = 'Pas: 3/8 | Nr dinti taietori: 33 | Nr pinteni: 33'
    assert 'saw_links' not in one('Lant drujba 33 dinti pas 3/8', 'saw_chain', desc=d)
    assert one('Lant drujba', 'saw_chain', desc='Nr dinti taietori: 33 | Nr pinteni: 66')['saw_links'] == 66


def test_picolo_is_low_profile():
    for t in ('Rola lant drujba 3/8 Picolo', 'Lant drujba pas 3/8 piccolo', 'Lant drujba picolo 3/8'):
        assert one(t, 'saw_chain').get('saw_pitch') == '3/8LP', t


def test_a_title_and_a_text_with_two_bores_give_none():
    sp = one('Disc motocoasa (22T x 22.4mm x 200mm)', 'brush_disc', desc='Interior 25.4mm')
    assert 'bore_mm' not in sp
    assert one('Disc motocoasa 200 x 22.4 mm', 'brush_disc')['bore_mm'] == '22.4'


def test_a_disc_is_metal_only_when_the_page_says_so():
    for t, want in [('Disc motocoasa 255x25.4x3T', 'yes'), ('Disc motocoasa vidia 230 mm', 'yes'), ('Cutit motocoasa otel 255 mm', 'yes'),
                    ('Disc motocoasa 40 dinti', 'yes'), ('Disc motocoasa cu cutite din plastic 3T', None), ('Disc motocoasa nylon', None),
                    ('Disc motocoasa 255 mm', None)]:
        assert one(t, 'brush_disc').get('disc_metal') == want, t


def test_false_fit_3_a_saw_list_gives_no_link_count():
    d = 'Potrivit pentru: Stihl MS 170 (50 zale), MS 180 (50 zale), MS 250 (55 zale).'
    assert 'saw_links' not in one('Lant drujba 3/8 LP 1.3', 'saw_chain', {}, d)


def test_links_spec_keys_and_teeth_keys():
    assert one('Lant drujba', 'saw_chain', {'Nr. Zale': '116'})['saw_links'] == 116
    assert 'saw_links' not in one('Lant drujba', 'saw_chain', {'Numar dinti lant': '28'})


def test_file_diameters():
    for t, want in [('Pila rotunda 4.8 mm', '4.8'), ('Pila rotunda drujba 4mm', '4.0'), ('Pila lant 5/32', '4.0'), ('Pila (4.50mm) lant', '4.5'),
                    ('Pila rotunda 7/32 drujba', '5.5'), ('Set 3 pile 4.8mm pentru lant', '4.8'), ('Pila rotunda lant', None)]:
        assert one(t, 'chain_file').get('file_mm') == want, t


def test_false_fit_7_line_length_is_not_the_diameter():
    for t, want in [('Fir trimmer 2.4 mm x 15 m', 2.4), ('Fir motocoasa 2,4x15m', 2.4), ('Fir patrat 3mm x 169m', 3.0),
                    ('Fir trimmer 15 m', None), ('Fir motocoasa 3 mm sau 2.4 mm', None)]:
        assert one(t, 'trimmer_line').get('line_mm') == want, t


def test_false_fit_8_disc_outer_bore_teeth():
    sp = one('Disc motocoasa 255x25.4x3T', 'brush_disc')
    assert sp['disc_mm'] == 255 and sp['bore_mm'] == '25.4'
    sp = one('Disc motocoasa 230x40Tx25.4mm', 'brush_disc')
    assert sp['disc_mm'] == 230 and sp['bore_mm'] == '25.4'
    assert one('Disc motocoasa 255 mm reductie 20 mm', 'brush_disc').get('bore_mm') is None
    assert one('Disc motocoasa 255 mm, gaura 20 mm', 'brush_disc')['bore_mm'] == '20'


def test_head_thread():
    sp = one('Cap motocoasa M10x1.25 stanga, piulita', 'trimmer_head')
    assert (sp['head_thread'], sp['head_dir'], sp['head_gender']) == ('M10x1.25', 'L', 'F')
    assert one('Cap motocoasa M10x1,0', 'trimmer_head')['head_thread'] == 'M10x1.0'
    assert 'head_thread' not in one('Cap motocoasa M10', 'trimmer_head')
    for t in ('Mosor motocoasa (piulita 10mm x 1)', 'Mosor motocoasa (piulita 10mm x pas metric 1)'):
        assert one(t, 'trimmer_head').get('head_thread') == 'M10x1.0', t
    assert one('Mosor motocoasa piulita 12mm x 1,75', 'trimmer_head')['head_thread'] == 'M12x1.75'
    assert 'head_thread' not in one('Mosor motocoasa, surub 10 mm x 15 mm', 'trimmer_head')
    assert 'head_dir' not in one('Cap motocoasa pentru tija dreapta M10x1.25', 'trimmer_head')


# ---------------------------------------------------------------- engine verdicts
ROWS = [
    ('c_lp', 'saw_chain', 'Lant drujba 3/8 LP 1.3 mm 50 zale'), ('c_std', 'saw_chain', 'Lant drujba pas mare 3/8 1.3 mm 50 zale'),
    ('c_38', 'saw_chain', 'Lant drujba 3/8 1.3 mm 50 zale'), ('c_nolinks', 'saw_chain', 'Lant drujba 3/8 LP 1.3 mm'),
    ('c_nogauge', 'saw_chain', 'Lant drujba 3/8 LP 50 zale'), ('c_55', 'saw_chain', 'Lant drujba 3/8 LP 1.3 mm 55 zale'),
    ('c_thick', 'saw_chain', 'Lant drujba 3/8 LP 1.6 mm 50 zale'), ('c_thin', 'saw_chain', 'Lant drujba 3/8 LP 1.1 mm 50 zale'),
    ('c_325', 'saw_chain', 'Lant drujba .325 1.5 mm 64 zale'), ('c_brand', 'saw_chain', 'Lant drujba compatibil Stihl Husqvarna'),
    ('c_roll', 'saw_chain', 'Rola lant drujba 3/8 LP 1.3 mm 100 ft'), ('c_14', 'saw_chain', 'Lant drujba 1/4 1.3 mm 50 zale'),
    ('b_ok', 'guide_bar', 'Sina drujba 3/8 LP 1.3 mm 50 zale'), ('b_solid', 'guide_bar', 'Sina drujba fara pinion 3/8 LP 1.3 mm 50 zale'),
    ('b_325', 'guide_bar', 'Sina drujba .325 1.5 mm 64 zale'), ('b_narrow', 'guide_bar', 'Sina drujba 3/8 LP 1.1 mm 50 zale'),
    ('f_48', 'chain_file', 'Pila rotunda 4.8 mm lant'), ('f_40', 'chain_file', 'Pila rotunda 4.0 mm lant'), ('f_55', 'chain_file', 'Pila rotunda 5.5 mm lant'),
    ('l_24', 'trimmer_line', 'Fir trimmer 2.4 mm x 15 m'), ('l_30', 'trimmer_line', 'Fir trimmer 3 mm x 15 m'), ('l_none', 'trimmer_line', 'Fir trimmer patrat 15 m'),
    ('d_ok', 'brush_disc', 'Disc motocoasa 255x25.4x3T'), ('d_20', 'brush_disc', 'Disc motocoasa 230 mm, gaura 20 mm'),
    ('d_25', 'brush_disc', 'Disc motocoasa 255 mm, gaura 25 mm'), ('d_big', 'brush_disc', 'Disc motocoasa 305x25.4x2T'),
    ('d_chain', 'brush_disc', 'Disc motocoasa cu lant 255x25.4'), ('d_none', 'brush_disc', 'Disc motocoasa 3T'),
    ('c_51', 'saw_chain', 'Lant drujba 3/8 LP 1.3 mm 51 zale'), ('c_49', 'saw_chain', 'Lant drujba 3/8 LP 1.3 mm 49 zale'),
    ('c_48', 'saw_chain', 'Lant drujba 3/8 LP 1.3 mm 48 zale'), ('c_52', 'saw_chain', 'Lant drujba 3/8 LP 1.3 mm 52 zale'),
    ('d_plastic', 'brush_disc', 'Disc motocoasa cu cutite din plastic 255x25.4'),
    ('h_ok', 'trimmer_head', 'Cap motocoasa M10x1.25 stanga piulita'), ('h_right', 'trimmer_head', 'Cap motocoasa M10x1.25 filet dreapta piulita'),
    ('h_m8', 'trimmer_head', 'Cap motocoasa M8x1.25 stanga piulita'), ('h_uni', 'trimmer_head', 'Cap motocoasa universal M10x1.25 stanga piulita'),
    ('h_nodir', 'trimmer_head', 'Cap motocoasa M10x1.25 piulita'), ('h_nothread', 'trimmer_head', 'Cap motocoasa cu fir'),
]
LP = {'saw_pitch': '3/8LP', 'saw_gauge': '1.3', 'saw_links': 50}
FULL = {'saw_pitch': '3/8', 'saw_gauge': '1.3', 'saw_links': 50}
CUT = {'cutter_bore_mm': '25.4', 'cutter_disc_max_mm': 255}
THR = {'head_thread': 'M10x1.25', 'head_dir': 'L', 'head_gender': 'F'}
EXPECT = [   # (row, host, level, deciding slot or None)
    ('c_lp', LP, 'fits', None),
    ('c_lp', FULL, 'block', 'pitch'),                              # false fit 1: 3/8 LP against full 3/8
    ('c_std', LP, 'block', 'pitch'),
    ('c_38', LP, 'unknown', 'pitch'), ('c_38', FULL, 'unknown', 'pitch'),
    ('c_14', {'saw_pitch': '1/4', 'saw_gauge': '1.3', 'saw_links': 50}, 'unknown', 'pitch'),
    ('c_14', {'saw_pitch': '1/4P', 'saw_gauge': '1.3', 'saw_links': 50}, 'unknown', 'pitch'),
    ('c_nolinks', LP, 'unknown', 'links'), ('c_nogauge', LP, 'unknown', 'gauge'),
    ('c_lp', {'saw_pitch': '3/8LP', 'saw_gauge': '1.3'}, 'unknown', 'links'),          # one of the three not given: never a fit
    ('c_lp', {'saw_gauge': '1.3', 'saw_links': 50}, 'unknown', 'pitch'),
    ('c_55', LP, 'block', 'links'), ('c_51', LP, 'warn', 'links'), ('c_49', LP, 'warn', 'links'),
    ('c_48', LP, 'block', 'links'), ('c_52', LP, 'block', 'links'),
    ('c_thick', LP, 'block', 'gauge'), ('c_thin', LP, 'warn', 'gauge'),
    ('c_325', LP, 'block', 'pitch'),
    ('c_brand', LP, 'unknown', 'pitch'),                            # false fit 6: a brand never gives a fit
    ('c_roll', LP, 'unknown', 'links'),                             # false fit 5
    ('b_ok', LP, 'unknown', 'pitch'),                               # the mount decides: never a fit
    ('b_solid', LP, 'unknown', 'pitch'), ('b_325', LP, 'block', 'pitch'), ('b_narrow', LP, 'block', 'gauge'),
    ('f_48', {'saw_pitch': '.325'}, 'fits', None), ('f_40', {'saw_pitch': '.325'}, 'warn', 'file'), ('f_48', LP, 'warn', 'file'),
    ('f_55', {'saw_pitch': '3/8'}, 'fits', None), ('f_40', LP, 'fits', None),
    ('l_24', {'head_line_max_mm': 2.4}, 'fits', None), ('l_30', {'head_line_max_mm': 2.4}, 'block', 'line'),
    ('l_none', {'head_line_max_mm': 2.4}, 'unknown', 'line'),
    ('d_ok', CUT, 'fits', None), ('d_20', CUT, 'block', 'bore'), ('d_25', CUT, 'unknown', 'bore'), ('d_big', CUT, 'block', 'disc'),
    ('d_chain', CUT, 'unknown', 'bore'), ('d_none', CUT, 'unknown', 'bore'),
    ('d_ok', dict(CUT, takes_metal_disc='no'), 'block', 'metal'),
    ('d_plastic', dict(CUT, takes_metal_disc='no'), 'warn', 'metal'),
    ('d_ok', {'cutter_bore_mm': '25.4'}, 'unknown', 'disc'),
    ('h_ok', THR, 'fits', None),
    ('h_right', THR, 'warn', 'thread'), ('h_m8', THR, 'block', 'thread'),   # false fit 9
    ('h_uni', THR, 'unknown', 'thread'), ('h_nodir', THR, 'unknown', 'thread'), ('h_nothread', THR, 'unknown', 'thread'),
    ('h_ok', {'head_thread': 'M10x1.25'}, 'unknown', 'thread'),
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
        assert len(h['host_sources'].get(name) or []) >= 2, name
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
    for rid in [x['id'] for x in rules_of(pack)] + ['sprocket_pitch', 'mower_len']:
        assert '`%s`' % rid in dec, rid


def test_bar_links_are_not_the_number_of_teeth():
    assert one('Lama drujba', 'guide_bar', desc='Dinti taietori: 34 Eclise : 68').get('saw_links') == 68


def test_a_file_size_list_states_no_pitch():
    d = 'Pila de 4,8 mm pentru .325 si 5,2 mm pentru 3/8 pas mare.'
    assert one('Lant drujba 1/4 1.3 mm 52 zale', 'saw_chain', desc=d).get('saw_pitch') == '1/4'
    assert one('Lant drujba 325 1.5 72 zale', 'saw_chain').get('saw_pitch') == '.325'


def test_a_list_of_other_sizes_does_not_hide_the_line_diameter():
    d = ('Grosime (diametru): 3,5 mm | 1,6 mm | 2 mm | 2,4 mm | Tot de 3,5 mm, alt tip: | '
         'Orientativ: 1,6–2 mm la trimmerele electrice, 2,4–3 mm la motocoasele obisnuite.')
    assert one('Fir motocoasa patrat 3.5 mm x 12 m', 'trimmer_line', desc=d).get('line_mm') == 3.5


def test_the_other_file_set_of_the_text_does_not_hide_the_size():
    assert one('Set 3 pile, diametru 5.5 mm', 'chain_file', desc='Vezi si setul de pile de 5,2 mm.').get('file_mm') == '5.5'


def test_the_disc_the_text_points_to_is_not_the_diameter():
    for d in ('Pentru iarba: discul cu 3 dinti de 255 mm.', 'Discul drept de 255 mm.', 'Cutit pentru carcasele de protectii de 380mm.'):
        assert one('Disc motocoasa vidia, 230 x 25.4 mm', 'brush_disc', desc=d).get('disc_mm') == 230, d


@pytest.mark.parametrize('title,role', [
    ('Pila ascutit lant drujba 4.5mm x 200mm Stihl', 'chain_file'),
    ('Set 3 pile ascutit lant drujba 4.8mm 200mm pentru lant 3/8 si 1/4', 'chain_file'),
    ('Pila pentru ascutit lant drujba, maner lemn', 'chain_file'),
    ('Disc motocoasa pentru tuns iarba cu cutite pliabile, 255x25,4mm', 'brush_disc'),
])
def test_role_of_title_seen_on_rows(pack, title, role):
    test_role_of_title(pack, title, role)


def test_a_metal_file_is_not_a_chain_file(pack):
    test_drop_list_gets_no_role(pack, 'metal file', ['PILA METAL CU MANER BIMATERIAL / ROTUNDA 150MM'])


def test_a_title_count_against_another_count_in_the_text_is_unknown():
    assert 'saw_links' not in one('Lant drujba .325 6"37E', 'saw_chain', desc='Lant cu 28 pinteni, pas .325, grosime 1.3 mm')
    assert one('Lant drujba .325 1.3mm 56E', 'saw_chain', desc='Lant cu 56 zale, pas .325, grosime 1.3 mm')['saw_links'] == 56


# ---------------------------------------------------------------- review findings (invented rows, titles seen as a class)
def role_of(title, desc=''):
    return classify_role.classify_row(R(1, title, desc=desc), load_pack(MARKET)['role_rules'])[0]


def test_a_title_that_starts_with_sina_lant_is_a_guide_bar():
    for t in ('sina lant 08S 3/8 40cm 1.3mm 55x  al Alpina 210-335', 'SINA LANT AL-KO 13 1,5.325  A095.33CM', 'sina lant 03S 3/8  20cm 1.3mm  33x'):
        assert role_of(t) == 'guide_bar', t
    assert role_of('Sina Oregon Kit 158PXBK095 + 2 Lanturi 21BPX064E') in ('drop', 'uncertain')


def test_a_chain_that_names_the_file_for_it_is_a_chain():
    t = 'lant drujba pas .325 latime 1.5mm 72 pinteni 36 dinti, la sina 45cm, se ascute cu pila 4.5mm'
    assert role_of(t) == 'saw_chain'
    assert one(t, 'saw_chain')['saw_pitch'] == '.325'
    assert role_of('Pila ascutit lant drujba 4.5mm') == 'chain_file'


D255 = 'Diametru: 255 mm/25.4 mm'


@pytest.mark.parametrize('other', ['Pentru 230 mm: alt disc.', 'Varianta de 255 mm este mai mare.', 'Acelasi tip de disc, de 180 mm.',
                                   'Cuțitul cu 2 dinți de 255 mm.', 'Prin ce diferă de discul cu lanț de drujbă de 235 mm?', '230 mm sau 255 mm?',
                                   'Discul cu 3 lame de 260 mm.'])
def test_another_disc_of_the_text_does_not_kill_the_title_size(other):
    assert one('Disc motocoasa vidia 40 dinti, 305 mm', 'brush_disc', spec={'Diametru disc': '305 mm'}, desc=other).get('disc_mm') == 305


def test_a_real_disc_contradiction_stays_unknown():
    assert 'disc_mm' not in one('Disc Nakamura Vidia, 255 x 25,4 mm x 40T', 'brush_disc', spec={'Diametru disc': '230 mm'}, desc=D255)
    assert 'disc_mm' not in one('Disc motocoasa 3 laturi 255 x 25.4mm', 'brush_disc', desc='Dimensiuni 254mm x 25.4mm x 1.4mm')
    assert 'disc_mm' not in one('Disc motocoasa 230 x 25.4mm', 'brush_disc', desc='Diametru: 255 mm')
    assert one('Disc motocoasa vidia', 'brush_disc', desc=D255).get('disc_mm') == 255
    assert one('Disc motocoasa vidia 255 mm', 'brush_disc').get('disc_mm') == 255


def test_a_reel_of_chain_takes_no_link_count_from_any_reading():
    syn = load_pack(MARKET)['attr_synonyms']['saw_links']
    for t, d in (('Lant la rola 30,5 m cu 1848 eclise', ''), ('Rola lant Oregon 20LPX-100R', ''), ('rola lant 3/8 1.3mm 100feet-1640zale', ''),
                 ('Lant Oregon 21BPX', '1637 DL')):
        assert map_attrs.final_veto(syn, R(1, t, desc=d)), t
    assert not map_attrs.final_veto(syn, R(1, 'Lant drujba 3/8 LP 1.3 mm 50 zale', desc='Lant taiat din rola.'))


def test_a_line_reel_is_line_not_a_head():
    for t in ('Tambur fir motocoasa RURIS, 3 mm, 100 m', 'Tambur fir 2.4mm rotund 100m', 'Tambur fir 2.4 mm (patrat) 225m', 'Tambur fir 3.0mm (aluminiu) 105m'):
        assert role_of(t) == 'trimmer_line', t
    for t in ('Cap damil motocoasa M10x1.25 d2.4mm-5m', 'Tambur cu fir motocoasa 2.4mm x 15 m', 'tambur fir nylon trimer 2x4m/1.6mm motocoasa'):
        assert role_of(t) == 'trimmer_head', t


def test_a_drum_for_electric_fence_wire_has_no_role():
    assert role_of('Tambur pentru fir, cu maner', 'Folosit pentru a stoca firul de gard electric.') in ('drop', 'uncertain')
    assert role_of('Tambur pentru fir motocoasa', 'Nu se foloseste langa un gard electric.') == 'trimmer_head'


def test_a_sharpening_kit_is_not_a_file():
    for t in ("Kit Oregon pentru ascutire 325'' - pila 4,8 mm", 'set ascutire lant 3/8 (pila rotunda 5.6mm,maner lemn,sablon)'):
        assert role_of(t) in ('drop', 'uncertain'), t
    assert role_of('Set 3 pile ascutit lant drujba, diametru 4 mm') == 'chain_file'
    assert role_of('Set 3 Pile Ascutire Lant Drujba, 3.5mm') == 'chain_file'


def test_a_head_for_a_named_electric_tool_has_no_thread_port(pack):
    for t, d in (('Mosor trimmer electric 6mm', 'Mosor trimmer electric NAC, N1E, SPK-500, TE50-SP gaura 6 mm.'),
                 ('CAP CU FIR 1,6MM UR3000', 'Compatibilitate: trimmer electric Makita UR3000'), ('Cap de trimmer A15B - pentru modelul 110iL', '')):
        assert one(t, 'trimmer_head', desc=d).get('head_no_thread') == 'yes', t
    for t, d in (('Cap fir trimmy motocoasa electrica MODEL 1', ''), ('Tambur cu fir motocoasa electrica interior 8mm', ''),
                 ('Cap motocoasa cu fir', 'Pentru motocoasa pe benzina FS 55.')):
        assert 'head_no_thread' not in one(t, 'trimmer_head', desc=d), t
    for port in ('head_thread', 'head_dir', 'head_gender'):
        assert pack['port_applies'][port] == {'trimmer_head': {'head_no_thread': 'no'}}


@pytest.mark.parametrize('desc,want', [('perie sarma pentru motocoasa de umar 150mm (6), model X.', 150), ('motocositoare cu videa, dublu sens, 230mm.', 230),
                                       ('Ø gaurii centrale (ax) = 1” = 25,4 mm / Ø exterior = 9 “ = 225 mm / Dinți = 8', 225)])
def test_a_disc_size_of_the_text_is_still_read_when_the_title_has_none(desc, want):
    assert one('Disc circular cu vidia pentru motocoasa', 'brush_disc', desc=desc).get('disc_mm') == want


def test_a_long_saw_chain_is_not_a_reel(pack):
    syn = pack['attr_synonyms']['saw_links']
    final = dict(syn, veto=[v for v in syn['veto'] if v.get('final')])
    for n in (104, 110):
        assert not map_attrs.final_veto(final, R(1, 'Lant drujba %d dinti 3/8' % n, desc='zale: %d | se monteaza cu %d zale' % (n, n)))


def test_the_head_without_thread_is_a_port_of_the_heads(pack):
    from portmatch.build.ports import market_ports, port_attrs
    assert 'head_no_thread' in port_attrs(market_ports(pack), 'trimmer_head')


# ---------------------------------------------------------------- review round 2 (invented rows)
def test_a_bare_gauge_against_the_maker_code_of_another_gauge_is_unknown():
    assert 'saw_gauge' not in one('Lant drujba 3/8 SPECIAL 1,1 60E 91PX 40CM', 'saw_chain')
    assert one('Lant drujba 3/8 LP 91PX 56E', 'saw_chain')['saw_gauge'] == '1.3'


def test_a_title_count_against_a_labelled_count_is_unknown():
    assert 'saw_links' not in one('Lant drujba 1/4 6"37E', 'saw_chain', {'Pinteni': '28'})
    assert 'saw_links' not in one('Lant drujba 1/4 6"37E', 'saw_chain', desc='Dinti: 14 | Pinteni: 28')
    assert one('Lant drujba 1/4 6"28E', 'saw_chain', desc='Dinti: 14 | Pinteni: 28')['saw_links'] == 28


def test_a_page_without_a_gender_is_said_of_the_page(pack):
    cases = next(r for r in pack['engine']['rules'] if r['id'] == 'head_thread')['cases']
    page = [c for c in cases if c['when'] == {'p': 'sp.head_gender', 'empty': True}]
    assert page and page[0]['lvl'] == 'unknown' and 'pagina nu spune' in page[0]['msg']
    assert [c for c in cases if c['when'] == {'p': 'h.head_gender', 'empty': True}]


def test_a_thread_size_that_is_no_known_size_gives_no_thread():
    assert not one('Tambur motocoasa automat M10x1.75', 'trimmer_head', desc='M10 x 1,25 mm. Filet stanga M10 x 1,25.').get('head_thread')
    assert one('Tambur motocoasa automat M10x1.25', 'trimmer_head').get('head_thread') == 'M10x1.25'


def test_an_optional_adapter_does_not_make_a_head_universal():
    assert not one('Mosor cu fir M10x1.25', 'trimmer_head', desc='(Optional) 1 x adaptor de montaj universal (daca este inclus in varianta aleasa)').get('head_universal')
    assert one('Cap motocoasa universal', 'trimmer_head').get('head_universal') == 'yes'


def test_a_universal_guard_does_not_make_a_head_universal():
    assert not one('Cap de cosit cu fir TrimCut 42-2', 'trimmer_head', desc='Folositi capetele doar cu o aparatoare universala pentru capete de cosit.').get('head_universal')
