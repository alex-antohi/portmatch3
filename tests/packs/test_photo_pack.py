"""The photo market pack (knowledge/photo: filters, caps, step rings, mount adapters, lenses, batteries, tripods, light modifiers, cards, round 1):
the pack loads, the shop words map to roles and ports, and the number and mount traps of the design give no value instead of a wrong one."""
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

MARKET = 'photo'
KDIR = paths.KNOWLEDGE / MARKET
ROLES = {'lens_filter', 'lens_cap', 'step_ring', 'lens_hood', 'mount_adapter', 'camera_lens', 'camera_battery', 'battery_charger',
         'tripod', 'tripod_head', 'light_modifier', 'memory_card'}


@pytest.fixture(scope='module')
def pack():
    return load_pack(MARKET)


def jl(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def type_roles(pack):
    return {t['id'].split('.', 1)[1] for t in pack['types']}


def test_loads_and_index_schema(pack):
    jsonschema.validate(jl(paths.pack_dir(MARKET) / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    assert pack['domain'] == MARKET
    for k in ('attr_synonyms', 'role_rules', 'types', 'roles', 'ports', 'groups', 'name_ro', 'scope', 'open_questions', 'known_gaps'):
        assert pack.get(k), k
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


def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k]} | type_roles(pack) | set(pack['type_roles'].values()) | set(pack['role_labels'])
    assert used <= cat, sorted(used - cat)
    assert in_scope(pack) == type_roles(pack) == ROLES
    assert {r for _, rs in pack['groups'] for r in rs} == ROLES


def test_ports_have_units_labels_and_compile(pack):
    for a, e in pack['attr_synonyms'].items():
        assert e['type'] in ('number', 'enum'), a
        assert set(e.get('roles') or []) <= type_roles(pack), a
        for rx in (e.get('re') or []) + (e.get('title_re') or []) + (e.get('spec_re') or []):
            re.compile(rx)
        for rxs in (e.get('enum') or {}).values():
            for rx in rxs:
                re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro') and (p.get('side') == 'buyer' or p.get('label_product_ro')), p['key']
    keys = set(ports) | set(pack['attr_synonyms'])
    for product in (False, True):
        lab = attr_labels(pack, product=product)
        assert sorted(k for k in keys if not lab.get(k)) == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'attr_labels.json'), jl(paths.SCHEMA / 'pack_attr_labels.schema.json'))


def test_fit_ports(pack):
    fp = fit_ports(pack)
    assert len(fp) >= 4
    assert not {p['id'] for p in fp} & set(pack['port_optional'])


def role_of(pack, t):
    return classify_role.classify_row({'id': '1', 'title': t, 'categories': []}, pack['role_rules'])[0]


ROLE_TITLES = [
    ('Filtru UV 67mm', 'lens_filter'), ('Filtru ND variabil 77mm ND2-ND400', 'lens_filter'), ('Filtru CPL polarizare circulara 58mm', 'lens_filter'),
    ('Capac obiectiv 67mm', 'lens_cap'), ('Inel reductie step-up 58-67mm', 'step_ring'), ('Parasolar EW-73B 67mm', 'lens_hood'),
    ('Adaptor Montura M42 - Nikon Z', 'mount_adapter'), ('Obiectiv foto 35mm F1.8 Sony E', 'camera_lens'),
    ('Acumulator Canon LP-E6NH', 'camera_battery'), ('Incarcator pentru Sony NP-FZ100', 'battery_charger'),
    ('Trepied foto din aluminiu', 'tripod'), ('Cap trepied foto cu bila', 'tripod_head'), ('Softbox 60x90cm montura Bowens', 'light_modifier'),
    ('Card de memorie SDXC 128GB UHS-I', 'memory_card'),
]


@pytest.mark.parametrize('title,role', ROLE_TITLES)
def test_role_of_title(pack, title, role):
    assert role_of(pack, title) == role


NO_ROLE = {
    'camera body and kit': ['Aparat foto mirrorless Sony A7 IV body', 'Sony A6100 kit 16-50mm + 55-210mm', 'Panasonic S5 II X kit cu obiectiv 20-60mm'],
    'flash and lamp': ['Blit Godox V860III pentru Canon', 'Lampa LED studio 200W'],
    'square, magnetic, drop-in, clip-in filter system': ['Suport filtre 100mm sistem', 'Filtru magnetic 82mm', 'Filtru drop-in ND 4x5.65', 'Filtru clip-in pentru Fujifilm'],
    'drone, action camera and phone filter': ['Filtru ND pentru DJI Mini 4', 'Filtre ND GoPro HERO13', 'Filtru pentru telefon 37mm'],
    'appliance filter': ['Filtru HEPA aspirator', 'Filtru purificator de aer Xiaomi', 'Filtru Philips FC8009 SpeedPro'],
    'teleconverter and extension tube': ['Teleconvertor Canon 1.4x', 'Inele macro pentru Canon', 'Tub de extensie Sony'],
    'reverse and male-male ring': ['Inel inversor macro 58mm', 'Inel adaptor tata-tata macro 58-52mm'],
    'battery grip and tripod collar': ['Grip pentru Canon EOS R6', 'Colier trepied pentru obiectiv'],
    'light adapter between mounts': ['Adaptor Bowens la montura Profoto'],
    'laser level tripod and light stand': ['Trepied nivela laser 5/8', 'Stativ lumini 280cm', 'Stativ microfon de birou'],
    'phone tripod and microphone': ['Trepied telefon cu telecomanda', 'Microfon Rode VideoMic'],
    'set of step rings without size, 5-in-1 reflector': ['Blenda 5 in 1 80cm', 'Reflector pliabil 5-in-1 110cm'],
    'card reader and SD adapter': ['Cititor de carduri USB 3.0', 'Adaptor microSD la SD'],
    'dummy battery and tool batteries': ['Acumulator dummy LP-E6', 'Acumulator Dremel 8200', 'Acumulator Festool 12V', 'Acumulator Stihl AS2'],
    'cctv lens': ['Obiectiv CCTV C/CS mount 8mm'],
    'other': ['Geanta foto', 'Rucsac foto', 'Fundal studio', 'Binoclu 10x42', 'Telescop', 'Power bank 20000 mAh', 'Acumulator V-mount 150Wh',
              'Acumulatori AA Eneloop', 'Kit de curatare senzor', 'Capac body Canon', 'Gimbal stabilizator', 'Cage pentru Sony', 'Picior trepied de schimb'],
}


@pytest.mark.parametrize('what,titles', sorted(NO_ROLE.items()))
def test_no_role_list(pack, what, titles):
    for t in titles:
        assert role_of(pack, t) in ('drop', 'uncertain'), (what, t, role_of(pack, t))


# ---------------------------------------------------------------- values
def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


def one(title, role, spec=None, desc=''):
    r = {'id': '1', 'title': title, 'categories': [], 'spec': spec or {}, 'desc': desc, 'url': 'https://shop.example.test/produs/p1/'}
    mapped, _ = map_attrs.map_all([r], load_pack(MARKET), {'1': role})
    return {a: _val(v) for a, v in mapped['1']['sp'].items() if not a.endswith('_q')}


FILTERS = [
    ('Filtru UV 67mm', 67), ('Filtru UV 40.5mm', 40.5), ('Filtru ND2-400 67mm', 67), ('Filtru ND1000 77mm', 77), ('Filtru slim 3mm 58mm', 58),
    ('Filtru UV ø77', 77), ('Filtru UV E67', 67), ('Filtru UV KnightX 52mm', 52), ('Filtru pentru Sony 24-70mm 82mm', 82),
    ('Filtru pentru obiectiv 85mm f/1.8', None), ('Filtru ND 4x5.65', None), ('Filtru magnetic 82mm', None), ('Filtru UV slim 3mm', None),
    ('Filtru UV pentru Canon RF 24-105', None), ('Filtru UV 49mm si 52mm', None),
]


@pytest.mark.parametrize('title,want', FILTERS)
def test_filter_thread(title, want):
    assert one(title, 'lens_filter').get('filter_mm') == want, title


def test_filter_thread_from_labels_and_never_from_a_lens_list():
    assert one('Filtru UV', 'lens_filter', {'Diametru filtru': '72mm'})['filter_mm'] == 72
    assert one('Filtru UV', 'lens_filter', {}, 'Diametru filet: 62 mm')['filter_mm'] == 62
    assert 'filter_mm' not in one('Filtru UV', 'lens_filter', {}, 'Se potriveste pe Canon RF 24-105mm, Sigma 56mm f/1.4 si altele.')
    assert 'filter_mm' not in one('Filtru ND', 'lens_filter', {'Dimensiune': '100x100mm'})


def test_lens_filter_and_cap_own_no_lens_mount():
    sp = one('Filtru UV 67mm pentru obiective Canon RF si Sony E', 'lens_filter')
    assert not {'lens_mount', 'adapt_lens', 'adapt_camera'} & set(sp)
    assert one('Parasolar EW-73B 67mm', 'lens_hood')['filter_mm'] == 67
    assert one('Capac obiectiv 58mm', 'lens_cap')['cap_mm'] == 58


STEPS = [('Inel reductie step-up 58-67', (58, 67, 'up')), ('Inel reductie step-down 67-58mm', (67, 58, 'down')),
         ('Inel reductie step up 49 la 52', (49, 52, 'up')), ('Inel step-up 40.5-46mm', (40.5, 46, 'up')),
         ('Inel Step-Up 114mm pentru 12mm si zoom 25-100mm T2.9', (None, None, 'up'))]


@pytest.mark.parametrize('title,want', STEPS)
def test_step_ring_ends(title, want):
    sp = one(title, 'step_ring')
    assert (sp.get('ring_lens_mm'), sp.get('ring_filter_mm'), sp.get('ring_dir')) == want, title


MOUNTS = [
    ('Obiectiv 35mm F1.8 Canon RF-S', ['canon_rf'], 'apsc'), ('Obiectiv 50mm Canon EF', ['canon_ef'], None),
    ('Obiectiv 10-18mm Canon EF-S', ['canon_efs'], 'apsc'), ('Obiectiv 50mm Sony FE', ['sony_e'], 'full_frame'),
    ('Obiectiv 35mm Nikon Z DX', ['nikon_z'], 'apsc'), ('Obiectiv 24mm Micro Four Thirds', ['mft'], 'mft'),
    ('Obiectiv 18-55mm Fujifilm XF', ['fuji_x'], None), ('Obiectiv 50mm (Leica M)', ['leica_m'], None),
    ('Obiectiv 50mm pentru Canon', None, None), ('Obiectiv 50mm Sony', None, None), ('Obiectiv 50mm Nikon', None, None),
    ('Obiectiv 50mm Canon EOS', None, None), ('Obiectiv 50mm Sony Alpha', None, None), ('Obiectiv 50mm Leica L', None, None),
    ('Obiectiv 50mm f/2.8 Nikon', None, None),
]


@pytest.mark.parametrize('title,mounts,image', MOUNTS)
def test_lens_mount_aliases(title, mounts, image):
    sp = one(title, 'camera_lens')
    assert sp.get('lens_mount') == mounts and sp.get('lens_image') == image, (title, sp)


def test_adapter_ends_only_when_labelled():
    sp = one('Adaptor obiective Nikon F pentru body Nikon Z', 'mount_adapter')
    assert (sp['adapt_lens'], sp['adapt_camera']) == (['nikon_f'], ['nikon_z'])
    sp = one('Adaptor Canon EF la Panasonic L', 'mount_adapter')
    assert (sp['adapt_lens'], sp['adapt_camera']) == (['canon_ef'], ['l_mount'])
    assert not {'adapt_lens', 'adapt_camera'} & set(one('Adaptor Montura M42 - Nikon Z', 'mount_adapter'))


BATTERIES = [('Acumulator Canon LP-E6NH', ['lp-e6nh']), ('Acumulator LP-E6 LPE6', ['lp-e6']), ('Acumulator LP-E6 / E6N', ['lp-e6', 'lp-e6n']),
             ('Acumulator Sony NP-FZ100', ['np-fz100']), ('Acumulator Nikon EN-EL15c', ['en-el15c']), ('Acumulator NP-W126S', ['np-w126s']),
             ('Acumulator Panasonic DMW-BLG10', ['dmw-blg10']), ('Acumulator pentru Canon', None)]


@pytest.mark.parametrize('title,want', BATTERIES)
def test_battery_code(title, want):
    assert one(title, 'camera_battery').get('battery_code') == want, title


def test_camera_models_are_no_battery_code():
    assert 'battery_code' not in one('Incarcator pentru Canon EOS R6, Sony A7 IV', 'battery_charger')


LOADS = [('Sarcina maxima 8 kg', 8), ('Sustine pana la 16kg', 16), ('Capacitate de incarcare: 4kg', 4), ('Sarcină maximă 5 kg (recomandat 3 kg)', 3),
         ('Duce 13 kg (recomandat 8 kg)', 8), ('Sarcina suportata 13 kg (recomandat 8 kg)', 8),
         ('Greutate proprie: 1.5kg', None), ('Sarcina maxima 8 kg, sarcina maxima 6 kg', None), ('Contrabalans 2 kg', None)]


@pytest.mark.parametrize('text,want', LOADS)
def test_load(text, want):
    assert one('Trepied foto', 'tripod', desc=text).get('load_kg') == want, text


def test_own_weight_in_a_title_is_no_load():
    assert 'load_kg' not in one('Trepied din carbon, 2,8 kg', 'tripod')
    assert 'load_kg' not in one('Trepied foto', 'tripod', {'Greutate': '1.2 kg'})


CARDS = [('Card SDXC 128GB UHS-I', 'sd'), ('Card microSDXC 64GB cu adaptor SD', 'microsd'), ('Card CompactFlash 64GB', 'cf'), ('Card CFast 2.0 128GB', 'cfast'),
         ('Card XQD 64GB', 'xqd'), ('Card CFexpress Type A 80GB', 'cfexpress_a'), ('Card CFexpress Type B 256GB', 'cfexpress_b'),
         ('Card CFexpress (XQD) Type B 128GB', 'cfexpress_b'), ('Card CFexpress Gold (Type A) 80GB', 'cfexpress_a'), ('Card CFexpress 256GB', None),
         ('Card de memorie 64GB 170MB/s', None)]


@pytest.mark.parametrize('title,want', CARDS)
def test_card_type(title, want):
    assert one(title, 'memory_card').get('card_type') == want, title


LIGHTS = [('Softbox montura Bowens', ['bowens']), ('Inel adaptor Profoto 135', ['profoto']), ('Softbox octogonal Montura FM', ['fm']),
          ('Softbox universal 60x60', None)]


@pytest.mark.parametrize('title,want', LIGHTS)
def test_light_mount(title, want):
    assert one(title, 'light_modifier').get('light_mount') == want, title


def test_a_size_list_of_variants_gives_no_single_value():
    assert 'filter_mm' not in one('Filtru UV', 'lens_filter', {'Diametru filet': '40.5 mm | 46 mm | 49 mm'})


# ---------------------------------------------------------------- traps found in the real rows
TRAPS_NO_ROLE = ['Reparatie Sony Alpha capac baterie', 'Acumulator gamepad PS4 1000 mAh', 'Baterie 4LR44 6V', 'Set capace montura Sony E',
                 'Husa filtre 82mm', 'SmallRig CFexpress Docking Station Type B', 'Kondor Blue CFexpress B Recording Module', 'OWC Dock cu CFexpress si SD', 'Acumulator UPS 12V 9Ah', 'Tilta L Series Battery Plate', 'Sony A7 III + Obiectiv Samyang 24-60mm, bonus card si incarcator', 'Godox V860IIIN TTL Blitz pentru Nikon cu acumulator si incarcator', 'Placuta quick release pentru trepied', 'Sony A7 III + Obiectiv 28-70mm', 'Maner acumulator F570']


@pytest.mark.parametrize('title', TRAPS_NO_ROLE)
def test_trap_titles_get_no_part_role(pack, title):
    assert role_of(pack, title) not in ('camera_lens', 'camera_battery', 'battery_charger', 'lens_cap', 'memory_card'), (title, role_of(pack, title))


@pytest.mark.parametrize('title', ['Obiectiv Aureus 85mm T1.4 Canon EF', 'Obiectiv cine 35mm T2.9 Sony E'])
def test_t_stop_is_no_size_and_no_t2_mount(title):
    sp = one(title, 'camera_lens')
    assert 't2' not in (sp.get('lens_mount') or [])


def test_two_mount_names_in_one_line_give_no_mount():
    assert 'lens_mount' not in one('Obiectiv Lensbaby Canon EF Canon EF-M', 'camera_lens')


# ---------------------------------------------------------------- rules: evidence, levels, messages
KINDS = {'table'}
BASES = {'physical', 'standard', 'safety', 'identity', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity'}
MAKERS = {'benrousa.com', 'cam.start.canon', 'cdn.manfrotto.com', 'compactflash.org', 'documents.sandisk.com', 'en.nisioptics.com', 'en.wikipedia.org', 'eww.pavc.panasonic.co.jp', 'flysteadicam.tiffen.com', 'fujifilm-dsc.com', 'help.na.panasonic.com', 'helpguide.sony.net', 'imaging.nikon.com', 'onlinemanual.nikonimglib.com', 'sigmaphoto.com.au', 'support.jp.omsystem.com', 'support.profoto.com', 'urth.co', 'www.canon-europe.com', 'www.canon.co.uk', 'www.fjwestcott.com', 'www.four-thirds.org', 'www.godox.com', 'www.kfconcept.com', 'www.kingston.com', 'www.nikonusa.com', 'www.sdcard.org', 'www.sigma-global.com', 'www.smallrig.com', 'www.tamron.com'}
HOST_RE = re.compile(r'\bh\.([a-z_][a-z0-9_]*)')


def rules_of(pack):
    return pack['engine']['rules']


def host_slots(pack):
    return set(HOST_RE.findall(json.dumps(rules_of(pack), ensure_ascii=False)))


def evidence():
    return {q['id']: q for q in jl(KDIR / 'evidence' / 'photo.json')['quotes']}


def _can_block(r):
    return r['basis'] in CAN_BLOCK and any(c['lvl'] == 'block' for c in r['cases'])


def test_only_reference_sources_or_test_domains():
    for f in KDIR.rglob('*'):
        if f.is_file():
            for host in re.findall(r'https?://([^/"\s)]+)', f.read_text(encoding='utf-8')):
                assert host.endswith('.example.test') or host in MAKERS, (f.name, host)


def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids)) >= 8
    for r in rules_of(pack):
        assert r['kind'] in KINDS and r['basis'] in BASES and r['slot'], r['id']
        assert set(r['roles']) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}


def test_only_the_design_blocks(pack):
    assert {r['id'] for r in rules_of(pack) if _can_block(r)} == {'filter_thread', 'cap_size', 'step_ring_lens', 'step_ring_filter', 'lens_mount',
                                                                 'adapter_camera', 'adapter_lens', 'battery_code', 'load_max', 'card_type'}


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
            domains = {urlparse(ev[i]['url']).netloc.split('.')[-2] for i in r['evidence_ids']}
            assert len(domains) >= 2, (r['id'], domains)
            assert r['src']['text'], r['id']


def test_messages_follow_the_label_words(pack):
    for r in rules_of(pack):
        for c in r['cases']:
            want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}[c['lvl']]
            assert c['msg'].startswith(want), (r['id'], c['msg'])


def test_buyer_slots_and_hosts(pack):
    slots = make_config.infer_slots(pack)
    assert set(slots) == host_slots(pack)
    for n, sl in slots.items():
        assert not sl['label'].lower().startswith(n.replace('_', ' ')), n
    h = jl(KDIR / 'hosts.json')
    labels = pack['engine']['labels']
    assert set(h['slots_of_the_market']) == host_slots(pack)
    for name, host in h['hosts'].items():
        assert host and set(host) <= host_slots(pack), name
        for s, v in host.items():
            if s in labels:
                assert str(v) in labels[s], (name, s, v)
            else:
                assert isinstance(v, (int, float)) and v > 0, (name, s)


# ---------------------------------------------------------------- engine verdicts
ROWS = [   # (name, role, title, spec)
    ('f67', 'lens_filter', 'Filtru UV 67mm', None), ('f72', 'lens_filter', 'Filtru UV 72mm', None), ('f58', 'lens_filter', 'Filtru UV 58mm', None),
    ('f_two', 'lens_filter', 'Filtru UV', {'Diametru filet': '67 mm | 72 mm'}),
    ('cap67', 'lens_cap', 'Capac obiectiv 67mm', None), ('cap58', 'lens_cap', 'Capac obiectiv 58mm', None),
    ('ring', 'step_ring', 'Inel reductie step-up 58-67', None), ('ring_bad', 'step_ring', 'Inel reductie step-down 58-67', None),
    ('rf', 'camera_lens', 'Obiectiv Canon RF 50mm f/1.8', None), ('ef', 'camera_lens', 'Obiectiv Canon EF 50mm f/1.8', None),
    ('efs', 'camera_lens', 'Obiectiv Canon EF-S 18-55mm', None), ('nz', 'camera_lens', 'Obiectiv Nikon Z 40mm f/2', None),
    ('noname', 'camera_lens', 'Obiectiv 35mm f/1.8', None),
    ('bat', 'camera_battery', 'Acumulator Canon LP-E6NH', None), ('bat_e6', 'camera_battery', 'Acumulator LP-E6', None),
    ('bat_fz', 'camera_battery', 'Acumulator Sony NP-FZ100', None), ('bat_14', 'camera_battery', 'Acumulator Nikon EN-EL14', None),
    ('bat_none', 'camera_battery', 'Acumulator foto 2000 mAh', None),
    ('tri8', 'tripod', 'Trepied foto sarcina maxima 8 kg', None), ('tri_none', 'tripod', 'Trepied foto aluminiu', None),
    ('soft', 'light_modifier', 'Softbox 60x90cm montura Bowens', None),
    ('sd', 'memory_card', 'Card SDXC 128GB UHS-I', None), ('micro', 'memory_card', 'Card microSDXC 64GB', None),
    ('cfa', 'memory_card', 'Card CFexpress Type A 80GB', None), ('cfb', 'memory_card', 'Card CFexpress Type B 128GB', None),
    ('xqd', 'memory_card', 'Card XQD 64GB', None),
]
CANON_EFS = {'camera_mount': 'canon_efs', 'sensor': 'apsc'}
CANON_EF = {'camera_mount': 'canon_ef', 'sensor': 'full_frame'}
EXPECT = [   # (row, host, level)
    ('f67', {'lens_thread_mm': 67}, 'fits'), ('f72', {'lens_thread_mm': 67}, 'warn'), ('f58', {'lens_thread_mm': 67}, 'block'),
    ('f_two', {'lens_thread_mm': 67}, 'unknown'),
    ('cap67', {'lens_thread_mm': 67}, 'fits'), ('cap58', {'lens_thread_mm': 67}, 'block'),
    ('ring', {'lens_thread_mm': 58, 'filter_have_mm': 67}, 'fits'), ('ring', {'lens_thread_mm': 62, 'filter_have_mm': 67}, 'block'),
    ('ring_bad', {'lens_thread_mm': 58, 'filter_have_mm': 67}, 'unknown'),
    ('rf', {'camera_mount': 'canon_rf'}, 'fits'), ('ef', {'camera_mount': 'canon_rf'}, 'warn'), ('ef', CANON_EFS, 'fits'),
    ('efs', CANON_EF, 'block'), ('efs', CANON_EFS, 'fits'), ('nz', {'camera_mount': 'sony_e'}, 'block'),
    ('noname', {'camera_mount': 'sony_e'}, 'unknown'),
    ('bat', {'battery_code': 'lp-e6nh'}, 'fits'), ('bat_e6', {'battery_code': 'lp-e6nh'}, 'warn'), ('bat_fz', {'battery_code': 'lp-e6'}, 'block'),
    ('bat_14', {'battery_code': 'en-el14a'}, 'unknown'), ('bat_none', {'battery_code': 'lp-e6'}, 'unknown'),
    ('tri8', {'gear_kg': 3}, 'fits'), ('tri8', {'gear_kg': 9}, 'block'), ('tri_none', {'gear_kg': 3}, 'unknown'),
    ('soft', {'light_mount': 'bowens'}, 'fits'), ('soft', {'light_mount': 'profoto'}, 'warn'),
    ('sd', {'card_slot': 'sd'}, 'fits'), ('micro', {'card_slot': 'sd'}, 'warn'), ('cfa', {'card_slot': 'cfexpress_b'}, 'block'),
    ('sd', {'card_slot': 'cfexpress_b'}, 'block'), ('cfb', {'card_slot': 'xqd'}, 'unknown'), ('xqd', {'card_slot': 'cfexpress_b'}, 'unknown'),
    ('micro', {'card_slot': 'cfexpress_b'}, 'warn'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts(pack):
    check_verdicts(pack, ROWS, EXPECT)


def check_verdicts(pack, ROWS, EXPECT):
    from portmatch.engine import bundle, run
    rows = [{'id': str(i), 'title': t, 'categories': [], 'spec': sp or {}, 'desc': '', 'url': 'https://shop.example.test/produs/p%d/' % i}
            for i, (_, _, t, sp) in enumerate(ROWS)]
    roles = {str(i): role for i, (_, role, _, _) in enumerate(ROWS)}
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, {r['id']: 'title' for r in rows})
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {name: rows[i]['url'][len(shop['url_base']):] for i, (name, _, _, _) in enumerate(ROWS)}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[n], 'host': h} for n, h, _ in EXPECT])
    wrong = [(n, h, lvl, r.get('lvl'), r.get('parts'), r.get('err')) for (n, h, lvl), r in zip(EXPECT, res) if r.get('lvl') != lvl]
    assert not wrong, '\n'.join(map(str, wrong))
    return res


# the two ends of an adapter: «de la X la Y» = X is the lens side, Y the camera side (a real false fit of round 1)
ENDS = [('Adaptor montura de la Leica M la Canon R-mount', ['leica_m'], ['canon_rf']), ('Adaptor montura de la Canon EF la Sony E', ['canon_ef'], ['sony_e']),
        ('Adaptor de la obiective M42 (Zenit, Helios) la Camere Mirrorless Canon EOS M', ['m42'], ['canon_efm']),
        ('Adaptor Montura Canon EF/EF-S la Fuji FX', ['canon_ef', 'canon_efs'], ['fuji_x']), ('Adaptor Nikon montura F la montura Z', ['nikon_f'], ['nikon_z'])]


@pytest.mark.parametrize('title,lens,camera', ENDS)
def test_adapter_ends_of_de_la_titles(title, lens, camera):
    sp = one(title, 'mount_adapter')
    assert (sorted(sp.get('adapt_lens') or []), sp.get('adapt_camera')) == (lens, camera)


@pytest.mark.parametrize('title', ['Tilta Canon RF Mount to PL Mount Adapter', 'Adaptor montura Yongnuo EF-EOSM II Canon EF Lenses to M-Mount'])
def test_adapter_ends_unknown_when_the_order_or_name_is_ambiguous(title):
    sp = one(title, 'mount_adapter')
    assert 'leica_m' not in (sp.get('adapt_camera') or []) and ('PL' not in title or not sp)


def test_a_set_of_step_rings_gives_no_ends():
    sp = one('Kit Inele Step-Up 37-82mm - Set 9 Adaptoare Filtre Foto', 'step_ring')
    assert 'ring_lens_mm' not in sp and 'ring_filter_mm' not in sp


@pytest.mark.parametrize('title,want', [('Sony Tough CFexpress 160GB Card de Memorie Type A', 'cfexpress_a'), ('Angelbird AV PRO CFexpress v4 Type B 2TB', 'cfexpress_b'),
                                        ('Card CFexpress Type B cu cititor USB Type A', 'cfexpress_b')])
def test_cfexpress_type_after_size_words(title, want):
    assert one(title, 'memory_card').get('card_type') == want


# ---------------------------------------------------------------- round 2
# C: a real part is not dropped as out of market because its title also names something that is
KEPT = [
    ('Capac obiectiv 67mm cu prindere centrala si snur, din plastic ABS', 'lens_cap'), ('Capac frontal obiectiv cu șnur, 43mm', 'lens_cap'),
    ('Incarcator dublu pentru Canon LP-E6/E8/E17 + AA si USB', 'battery_charger'),
    ('Canon LP-E6NH Acumulator Original pentru EOS R5, R6', 'camera_battery'),
    ('Filtru Polarizator Circular CPL 49mm, Rama Ultra-Subtire, Rezistent la Apa', 'lens_filter'),
    ('Set Filtre Foto 62mm, UV, CPL, ND8 + Husa si Laveta Cadou', 'lens_filter'),
    ('Kit Filtre 52mm MCUV+CPL, Capace Metalice, Geanta Depozitare', 'lens_filter'),
    ('Inel Adaptor Filtru Step-Up 58-82mm, 3 Carpe de Curatare Incluse', 'step_ring'),
    ('Softbox 90 cm, Montura Bowens, Include Geanta', 'light_modifier'),
    ('Trepied foto din aluminiu cu geanta', 'tripod'), ('Metal Tabletop Tripod with Quick Release Plate and Ball Head', 'tripod'),
    ('Obiectiv foto 85mm f 1.8 montura L (cutie alba)', 'camera_lens'),
    ('Obiectiv Manual 14mm f/4 + Suport filtru magnetic 100mm', 'camera_lens'),
    ('Acumulator tip FUJI NP-W126S XPro 1 XT2 Grip VPB-XT2', 'camera_battery'),
    ('Acumulator Sony NP-F990 13850mAh cu carcasa rezistenta la caldura', 'camera_battery'),
    ('Acumulator replace Canon BP-A65 pentru EOS C200 D-Tap USB-Output', 'camera_battery'),
]


@pytest.mark.parametrize('title,role', KEPT)
def test_a_real_part_is_not_dropped(pack, title, role):
    assert role_of(pack, title) == role


@pytest.mark.parametrize('title', ['Snur prindere capac obiectiv', 'Husa pentru obiectiv', 'Toc obiectiv Lens Case', 'Kit de curatare obiectiv',
                                   'Set 4 Acumulatori AA 2450mAh + Cutie', 'Adaptor D-TAP Sony NP-FZ100', 'Filtru de apa pentru purificator',
                                   'Grip baterie pentru Canon EOS 90D LP-E6', 'Cutie protectie acumulatori Sony NP-F970'])
def test_accessories_stay_out(pack, title):
    assert role_of(pack, title) in ('drop', 'uncertain'), role_of(pack, title)


MORE_ROLES = [
    ('Heliopan 62mm ND 0.9 (8x, –3EV) – Filtru ND profesional slim', 'lens_filter'), ('B+W Filtru foto 702 MRC ND Gradual 25%', 'lens_filter'),
    ('NiSi IRND64 Pro Nano Huc 77mm, Filtru ND, 6 Stopuri', 'lens_filter'), ('K&F Concept 82mm Filtru MCUV, Rama Ultra-Fina', 'lens_filter'),
    ('K&F Concept inel adaptor 49-52mm', 'step_ring'), ('K&F 52-67mm Inel Adaptor Filtru din Alama', 'step_ring'),
    ('Adaptor montura K&F Concept OM-P/Q de la Olympus OM la Pentax Q-Mount cu adaptor pentru trepied', 'mount_adapter'),
    ('Commlite EF/EFS lens to M4/3 Camera Mount Adapter', 'mount_adapter'),
]


@pytest.mark.parametrize('title,role', MORE_ROLES)
def test_more_role_titles(pack, title, role):
    assert role_of(pack, title) == role


# round 2, D: a real code of another group is compared; only a proven pair blocks
def test_round2_code_verdicts(pack):
    rows = [('f960', 'camera_battery', 'Acumulator Sony NP-F960', None), ('g100', 'camera_battery', 'Acumulator Panasonic DMW-BLG10', None),
            ('blh', 'camera_battery', 'Acumulator Olympus BLH-1', None)]
    expect = [('f960', {'battery_code': 'np-f960'}, 'fits'), ('f960', {'battery_code': 'np-f970'}, 'warn'), ('f960', {'battery_code': 'lp-e6nh'}, 'block'),
              ('g100', {'battery_code': 'lp-e6nh'}, 'block'), ('g100', {'battery_code': 'dmw-blc12'}, 'unknown'),
              ('blh', {'battery_code': 'lp-e17'}, 'block'), ('blh', {'battery_code': 'dmw-blj31'}, 'block')]
    check_verdicts(pack, rows, expect)


# round 2, E: a charger names its codes in a fact line or without the «NP-» prefix
@pytest.mark.parametrize('title,desc,want', [
    ('Hahnel Pro Cube 2 Incarcator Dublu pentru Sony', 'Sony NP-BX1/NP-FW50/NP-FZ100 + AA si USB 2.4A', ['np-bx1', 'np-fw50', 'np-fz100']),
    ('ProCube 3 Twin Charger Fujifilm', 'Compatibilitate baterii: Fujifilm NP-W126 si NP-W235 | Numar porturi: 2', ['np-w126', 'np-w235']),
    ('Incarcator Twin Sony F550 F750 F970 FM50 FM500H Patona', '', ['np-f550', 'np-f750', 'np-f970', 'np-fm50', 'np-fm500h']),
])
def test_round2_charger_list(title, desc, want):
    assert sorted(one(title, 'battery_charger', desc=desc).get('battery_code') or []) == want, title


def test_round2_finepix_model_is_no_sony_battery():
    assert 'battery_code' not in one('Incarcator pentru Fujifilm FinePix F550', 'battery_charger')


# round 2, A: the two ends of an adapter (or a ring) live side by side; one read end never hides the other
def test_round2_two_ends_are_two_ports(pack):
    from portmatch.build import export_data
    pv = {a: {'value': None, 'source': 'missing'} for a in ('adapt_lens', 'adapt_camera', 'ring_lens_mm', 'ring_filter_mm')}
    pv['adapt_camera'] = {'value': ['sony_e'], 'source': 'ai_read'}
    pv['ring_lens_mm'] = {'value': 58, 'source': 'ai_read'}
    export_data.port_values_one_port(pv, pack)
    assert pv['adapt_lens']['source'] == 'missing' and pv['ring_filter_mm']['source'] == 'missing', pv


# round 2, A: the generic build drops every list value before the engine sees it (portmatch/build/views.py final_value).
def test_round2_ai_list_value_reaches_the_engine():
    from portmatch.build import views
    assert views.final_value({'value': ['sony_e'], 'source': 'ai_read'}) == ['sony_e']


# round 2, B: labelled lines, «baioneta X => obiectiv Y», «pentru obiective X pe aparate Y», «X - Y» titles
@pytest.mark.parametrize('title,desc,spec,camera,lens', [
    ('Adaptor de montura Voigtlander', 'Montură obiectiv: Nikon F | Montură aparat: Micro 4/3', None, ['mft'], ['nikon_f']),
    ('Adaptor de montura', '', {'Montură Obiectiv': 'Canon EF sau EF-S', 'Montură Cameră': 'Nikon Z'}, ['nikon_z'], ['canon_ef', 'canon_efs']),
    ('Adaptor montura 7Artisans', 'Compatibilitate montură obiectiv: Canon EF sau EF-S | Compatibilitate montură cameră: Nikon Z', None, ['nikon_z'], ['canon_ef', 'canon_efs']),
    ('Phottix Adaptor baioneta Sony E (NEX) => obiectiv Olympus OM', '', None, ['sony_e'], ['olympus_om']),
    ('FHS - Adaptor baioneta micro 4/3 (Olympus / Panasonic , MFT) => obiectiv Sony Minolta AF', '', None, ['mft'], ['sony_a']),
    ('Voigtlander F - adaptor pentru obiective Nikon F pe aparate Micro 4/3 (MFT)', '', None, ['mft'], ['nikon_f']),
    ('Adaptor pentru obiective Canon EF pe camere Panasonic Micro 4/3', '', None, ['mft'], ['canon_ef']),
    ('K&F Concept Adaptor montura de la Nikon AI la Canon EOS R', '', None, ['canon_rf'], ['nikon_f']),
    ('K&F Concept Adaptor montura de la Nikon AI-M4/3 KF06.078', '', None, ['mft'], ['nikon_f']),
])
def test_round2_adapter_ends(title, desc, spec, camera, lens):
    got = one(title, 'mount_adapter', spec=spec, desc=desc)
    assert (sorted(got.get('adapt_camera') or []), sorted(got.get('adapt_lens') or [])) == (camera, lens), (title, got)


# round 2, K: «M mount» alone is ambiguous (EF-M next to Canon, Leica M next to Leica/Voigtlander/Zeiss ZM)
@pytest.mark.parametrize('title,want', [
    ('Obiectiv 35mm M mount', None), ('Obiectiv 35mm montura M', None),
    ('Obiectiv Voigtlander 35mm VM', ['leica_m']), ('Obiectiv Zeiss Biogon 35mm ZM', ['leica_m']), ('Obiectiv 50mm Leica M', ['leica_m']),
    ('Obiectiv Canon EF-M 22mm', ['canon_efm']), ('Obiectiv 22mm pentru Canon EOS M', ['canon_efm']),
])
def test_round2_m_mount(title, want):
    assert one(title, 'camera_lens').get('lens_mount') == want, title


def test_round2_m_mount_adapter_end():
    assert 'adapt_camera' not in one('Adaptor obiectiv M42 la M mount', 'mount_adapter')


# round 2, F: a written mount that is not Bowens is read
@pytest.mark.parametrize('title,spec,want', [
    ('Multiblitz Reflector 33cm ingust - montura V', None, ['multiblitz_v']),
    ('Softbox Parabolic 65cm', {'Montura': 'White Godox AD400 PRO/AD300PRO'}, ['godox']),
    ('Softbox cu montura Godox 65cm', None, ['godox']),
    ('Softbox 60x90 montura Godox Bowens', None, ['bowens']),
    ('Softbox Godox 60x90 montura Bowens', None, ['bowens']),
])
def test_round2_light_mount(title, spec, want):
    assert one(title, 'light_modifier', spec=spec).get('light_mount') == want, title


def test_round2_light_brand_is_no_mount():
    assert 'light_mount' not in one('Godox Softbox 60x90cm', 'light_modifier')


# round 2, G: a kit carries what its weaker part carries; a page that names a load of the head too gives no single load
@pytest.mark.parametrize('desc,want', [
    ('Pe scurt Sarcină maximă: 25 kg (cap T5S Mark II: 30 kg) | Se desface intr-unul: trepied si monopied de 186 cm, sarcina 15 kg. | Sarcina de 25 kg acopera corpuri full-frame', None),
    ('Capacitate de încărcare a trepiedului: 12,0 kg | Capacitate de încărcare a capului: 5,0 kg', None),
    ('Sarcina cap: 1 kg | Sarcina trepied: 3 kg', None),
    ('Sarcina maxima: 8 kg | Sarcina maxima: 5 kg', None),
    ('Sarcina 8 kg. | Sarcina 5 kg.', None),
])
def test_round2_tripod_load(desc, want):
    assert one('Trepied video carbon', 'tripod', desc=desc).get('load_kg') == want, desc


# round 2, H: a message never shows a raw key of a list value
def test_round2_messages_use_labels(pack):
    import re
    rows = [('nz', 'camera_lens', 'Obiectiv Nikon Z 40mm f/2', None), ('efx', 'camera_lens', 'Obiectiv Canon EF / EF-S 50mm', None),
            ('ad', 'mount_adapter', 'Adaptor obiective Canon EF pentru body Sony E', None), ('soft', 'light_modifier', 'Softbox montura Bowens', None),
            ('bat', 'camera_battery', 'Acumulator Sony NP-FZ100', None)]
    expect = [('nz', {'camera_mount': 'sony_e'}, 'block'), ('efx', {'camera_mount': 'mft'}, 'block'), ('ad', {'camera_mount': 'canon_rf'}, 'block'),
              ('ad', {'lens_mount': 'nikon_f'}, 'block'), ('soft', {'light_mount': 'profoto'}, 'warn'), ('bat', {'battery_code': 'lp-e6'}, 'block')]
    res = check_verdicts(pack, rows, expect)
    for r in res:
        assert not re.search(r'\b[a-z0-9]+_[a-z]+\b|\bmft\b|np-fz|\bbowens\b', r['msg']), r['msg']


# round 2, I: a plate, a button cell, an old motor drive and a battery adapter are no camera battery
@pytest.mark.parametrize('title,want', [
    ('Hähnel ProCube Placă de Încărcare pentru Acumulatori', 'battery_charger'),
    ('Camelion PX625A - baterie 1.5V', None), ('Zeiss Ikon Contarex motor cu baterie (S.H.)', None),
    ('SmallRig 4806 Placă pentru Acumulatori NP-F pentru RC 100B / RC 100C', None),
    ('Adaptor Rotativ BD3 pentru Acumulator Negru', None), ('Adaptor pentru Acumulator BD1 cu 2 Fete Comutabila DC 7-16.8V', None),
    ('Dedolight DLOBML-BS - Adaptor baterie Sony NP-F', None),
])
def test_round2_no_camera_battery(pack, title, want):
    got = role_of(pack, title)
    assert got == want if want else got != 'camera_battery' and got != 'battery_charger', (title, got)


def test_filter_kit_with_a_cap_is_a_filter(pack):
    assert role_of(pack, 'Kit Filtre 72mm, UV, CPL, Capac Obiectiv, 3 Lavete Curatare') == 'lens_filter'


def test_a_charger_model_is_no_battery_code(pack):
    v = one('Incarcator DMW-BTC15 pentru acumulator DMW-BLK22', 'battery_charger')
    assert v.get('battery_code') == ['dmw-blk22']


def test_mini_bowens_is_not_bowens(pack):
    v = one('Mini Softbox 60 cm, Montura Mini Bowens', 'light_modifier', {'Tip montura': 'Mini Bowens'})
    assert v.get('light_mount') == ['mini_bowens']
    v = one('Softbox 60 cm, montura Bowens', 'light_modifier')
    assert v.get('light_mount') == ['bowens']


@pytest.mark.parametrize('title,lens,camera', [
    ('Adaptor montura de la Contax Yashica la Sony E-Mount (NEX)', ['contax_yashica'], ['sony_e']),
    ('Adaptor montura de la Pentax K la Nikon Z6 Z7', ['pentax_k'], ['nikon_z']),
    ('Adaptor montura de la Pentax K la Fuji GFX', ['pentax_k'], ['fuji_g']),
    ('Adaptor montura M42 la M43 MFT', ['m42'], ['mft']),
    ('Adaptor montura de la Leica R la Leica M-Mount', ['leica_r'], ['leica_m']),
    ('Adaptor montura de la C Mount la Pentax Q', ['c_mount'], ['pentax_q']),
    ('Adaptor montura de la Hasselblad la Nikon1', None, ['nikon_1']),
    ('Adaptor montura de la Contax G la Micro 4/3', ['contax_g'], ['mft']),
    ('Adaptor montura de la Konica AR la L-mount', ['konica_ar'], ['l_mount']),
])
def test_adapter_ends_of_de_la_titles(title, lens, camera):
    v = one(title, 'mount_adapter')
    assert (v.get('adapt_lens'), v.get('adapt_camera')) == (lens, camera)


@pytest.mark.parametrize('title,lens,camera', [
    ('Adaptor montura C-EOS M de la C Mount la EOS M-Mount', ['c_mount'], ['canon_efm']),
    ('Adaptor M39-M4/3 de la M39 Mount-Micro 4/3 (MFT)', ['m39'], ['mft']),
    ('Adaptor FD-M4/3 de la Canon FD FL-Micro 4/3 (MFT)', ['canon_fd'], ['mft']),
])
def test_adapter_ends_with_a_dash_before_micro_four_thirds(title, lens, camera):
    v = one(title, 'mount_adapter')
    assert (v.get('adapt_lens'), v.get('adapt_camera')) == (lens, camera)


def test_t2_is_the_lens_side():
    assert one('Adaptor Montura T2 - Pentax PK, K', 'mount_adapter').get('adapt_lens') == ['t2']


def test_a_labelled_mount_line_in_the_description_is_read():
    v = one('Softbox parabolic 65cm', 'light_modifier', desc='Forma: Parabolic | Montura: White Godox AD400 PRO/AD300PRO | Husa inclusa')
    assert v.get('light_mount') == ['godox']
    v = one('Softbox 65cm', 'light_modifier', desc='Merge si cu lampi Bowens | Husa inclusa')
    assert not v.get('light_mount')


@pytest.mark.parametrize('desc', ['Picioare 15 kg, cap 8 kg', 'picioare din carbon | picioarele duc 15 kg, capul 6 kg.'])
def test_legs_load_of_a_kit_with_a_weaker_head_is_not_the_load(desc):
    assert one('Trepied foto 200 cm cu cap', 'tripod', desc=desc).get('load_kg') is None


@pytest.mark.parametrize('title,mount', [
    ('Pentax HD DA 35mm f/2.8 Macro Limited Obiectiv Foto APS-C', ['pentax_k']),
    ('Pentax smc FA 50mm f/1.4 Classic Obiectiv Foto Full Frame', ['pentax_k']),
    ('Obiectiv Laowa 15mm f/4.5R Zero-D Shift - Hasselblad XCD', ['hasselblad_x']),
    ('Obiectiv Cinematic 7Artisans 57mm T2.9 Arri PL', ['pl']),
])
def test_more_lens_mounts(title, mount):
    assert one(title, 'camera_lens').get('lens_mount') == mount


def test_pentax_645_is_not_k_mount():
    assert not one('Obiectiv Pentax smc FA 645 75mm f/2.8', 'camera_lens').get('lens_mount')


@pytest.mark.parametrize('spec', [{'Sarcină': 'Trepied: 10 kg; cap: 3 kg'}, {'Sarcina cap': '1 kg', 'Sarcina trepied': '3 kg'}])
def test_a_kit_with_a_weaker_head_never_shows_the_leg_load(spec):
    assert one('Trepied foto cu cap', 'tripod', spec).get('load_kg') not in (10.0, 3.0 if 'Sarcina trepied' in spec else 10.0)


def test_a_page_that_names_a_head_load_gives_no_single_load():
    assert 'load_kg' not in one('Trepied foto cu cap', 'tripod', {'Sarcină maximă': '25 kg (cap foto: 8 kg)'})
    assert 'load_kg' not in one('Trepied foto', 'tripod', {'Sarcina maxima': '3 kg'}, 'Capul bila sustine 1 kg.')
    assert one('Trepied foto', 'tripod', {'Sarcina maxima': '3 kg'}, 'Cap bila inclus. Inaltime 150 cm.')['load_kg'] == 3
    assert one('Cap foto bila', 'tripod_head', desc='Sarcina maxima: 8 kg. Cap de 8 kg.')['load_kg'] == 8


# ---------------------------------------------------------------- after the independent review
@pytest.mark.parametrize('title,role,desc', [
    ('Monopied foto carbon cu cap cu bila', 'tripod', 'Structura sustine pana la 15 kg. | Sarcina maxima suportata: 15 kg (structura) / 5 kg (cap cu bila)'),
    ('Trepied video cu picioare duble si cap fluid', 'tripod', '18 kg sarcina pe picioare. | Kit cu cap fluid (0 - 5 kg) sau contrabalans (0 - 10 kg).'),
    ('Trepied video rapid cu cap fluid', 'tripod', 'Duce 25 kg. | Capul fluid are contrabalans in 7 trepte, 4 - 15 kg. | sarcina picioare 25 kg'),
    ('Trepied video aluminiu sau carbon cu cap fluid', 'tripod', 'sarcina sigura 6,4 kg (aluminiu) / 8 kg (carbon).'),
    ('Monopod with ball head', 'tripod_head', 'Sarcina (infipt in sol): 90 kg'),
])
def test_review_no_load_when_head_and_legs_or_variants(title, role, desc):
    assert 'load_kg' not in one(title, role, {}, desc), title


def test_review_load_in_ground_spec_is_never_read():
    assert 'load_kg' not in one('Monopod with ball head', 'tripod_head', {'Sarcina (infipt in sol)': '90 kg'})
    assert one('Cap cu bila', 'tripod_head', {}, 'Sarcina maxima: 8 kg')['load_kg'] == 8


@pytest.mark.parametrize('title', [
    'Filter Holder S6 Adapter pentru obiectiv 14-24mm, montura Sony E', 'Universal Threaded Filter Adapter 67mm', '100mm Handheld Trailing Filter',
    'Filtru dreptunghiular GoldMorphic BaseCamp', 'Filtru 6.6x6.6 inci FSND 0.3', 'Filtru 4X5.650 polarizator', 'Cinema 4x5.65 Variable ND Filter',
    'Explorer Reverse GND8 100x150mm Filtru Gradat', 'Swift System Black Mist 1/4 Filtru Foto Diametru 95mm', 'Filtru gradual albastru tip Cokin',
    'Capac pentru filtre True Color VND', 'Organizator 6 Filtre', 'V5-Pro Filter Kit II 100mm'])
def test_review_no_screw_filter_no_role(pack, title):
    assert role_of(pack, title) == 'drop', title


@pytest.mark.parametrize('title,role', [('Filtru UV 67mm', 'lens_filter'), ('Kit Filtru ND Variabil 67mm cu adaptor 58 si 52mm', 'lens_filter'),
                                        ('Acumulator BP-A60 D-Tap USB', 'camera_battery'), ('Acumulator Sony BP-U cu 2x D-Tap', 'camera_battery'), ('Incarcator dual NP-F550 cu iesire D-Tap', 'battery_charger'),
                                        ('Softbox 60x90cm montura Bowens pentru blit pe patina', 'light_modifier')])
def test_review_stays(pack, title, role):
    assert role_of(pack, title) == role, title


@pytest.mark.parametrize('title', ['Acumulator V-Mount 98Wh', 'Acumulator V-lock BP-95W', 'Incarcator D-Tap', 'Baterie drona 4S', 'Acumulator 22650 3.7V',
                                   'Incarcator power station', 'Bounce card pentru blit', 'Softbox pentru Speedlite 20x30cm', 'Softbox E27 50x70cm cu lampa'])
def test_review_out_of_battery_and_light_roles(pack, title):
    assert role_of(pack, title) in ('drop', 'uncertain'), title


def test_review_hasselblad_v_and_x_are_two_codes():
    assert one('Adaptor obiectiv de la Hasselblad V la Sony E', 'mount_adapter')['adapt_lens'] == ['hasselblad_v']
    assert one('Adaptor obiectiv de la Leica M la Hasselblad XCD', 'mount_adapter')['adapt_camera'] == ['hasselblad_x']
    assert 'adapt_lens' not in one('Adaptor obiectiv de la Hasselblad la Sony E', 'mount_adapter')


@pytest.mark.parametrize('title,desc,lens,camera', [
    ('Adaptor montura EF - Fuji FX cu AF', 'Foloseste obiective Canon EF/EF-S la camere Fujifilm X-mount', ['canon_ef', 'canon_efs'], ['fuji_x']),
    ('Adaptor Montura M42 - Nikon Z', 'Obiective clasice M42 pe aparatele Nikon Z', ['m42'], ['nikon_z']),
    ('Mount Adapter EF-EOS R', 'Foloseste obiective Canon EF si EF-S pe camere din seria EOS R', ['canon_ef'], ['canon_rf']),
    ('Speed Booster de la Canon EF la Nikon-Z', '', ['canon_ef'], ['nikon_z'])])
def test_review_adapter_ends_confirmed(title, desc, lens, camera):
    sp = one(title, 'mount_adapter', {}, desc)
    assert (sorted(sp.get('adapt_lens') or []), sp.get('adapt_camera')) == (lens, camera), title


def test_review_dash_without_page_order_stays_unknown():
    assert not {'adapt_lens', 'adapt_camera'} & set(one('Adaptor Montura M42 - Nikon Z', 'mount_adapter'))


@pytest.mark.parametrize('title,want', [('Incarcator dublu LP-E6/E8/E17', ['lp-e17', 'lp-e6', 'lp-e8']),
                                        ('Incarcator F550/750/970', ['np-f550', 'np-f750', 'np-f970'])])
def test_review_slash_lists(title, want):
    assert sorted(one(title, 'battery_charger')['battery_code']) == want


@pytest.mark.parametrize('title,want', [('Card memorie SxS Pro+ 64GB', 'sxs'), ('Card memorie AxS 512GB', 'axs'), ('Card de memorie SR 1TB', 'sr_memory')])
def test_review_cinema_cards(title, want):
    assert one(title, 'memory_card')['card_type'] == want


def test_review_a_head_alone_keeps_its_load():
    assert one('Cap cu bila', 'tripod_head', {}, 'Capul duce 8 kg. | Duce 8 kg. | Sarcina maxima: 8 kg')['load_kg'] == 8


@pytest.mark.parametrize('title', ['Panasonic DMW-BG1 Grip cu Acumulator pentru Lumix', 'Battery Grip cu Acumulator PANASONIC LUMIX DMW-BGS5', 'Battery Grip pentru Molus X100, Maner cu Baterie'])
def test_review2_a_battery_grip_is_no_battery(pack, title):
    assert role_of(pack, title) == 'drop', title


@pytest.mark.parametrize('title,role', [('Incarcator 2 in 1 pentru Acumulatori NP-F, Functie Power Bank', 'battery_charger'),
                                        ('Acumulator tip FUJI NP-W126 S XPro 1 XT2 Grip VPB-XT2', 'camera_battery')])
def test_review2_stays(pack, title, role):
    assert role_of(pack, title) == role, title


def test_a_load_of_one_of_two_models_in_the_title_is_unknown():
    """the title sells two heads and the page gives the load of one of them (review round 3)"""
    text = 'S3 revine singur pana la 2,5 kg de echipament. S5 are frictiune reglabila, sarcina de 5 kg.'
    assert 'load_kg' not in one('Sirui S3 / S5 Cap Video Fluid', 'tripod_head', desc=text)
    assert one('Sirui S5 Cap Video Fluid', 'tripod_head', desc='Sarcina de 5 kg').get('load_kg') == 5
    assert one('Cap video fluid cu filet 1/4 / 3/8', 'tripod_head', desc='Sarcina maxima 5 kg').get('load_kg') == 5


def test_a_binocular_cap_is_no_lens_cap(pack):
    r = {'id': '1', 'title': 'Capace pentru Obiective, 2 buc., 36-65 mm', 'categories': ['Accesoriu binoclu'], 'desc': 'Doua capace pentru lentilele frontale ale binoclului.'}
    assert classify_role.classify_row(r, pack['role_rules'])[0] in ('drop', 'uncertain')
    assert role_of(pack, 'Capac obiectiv binoclu 42 mm') in ('drop', 'uncertain')


@pytest.mark.parametrize('title', ['Kit alimentator AC pentru Canon LP-E17', 'Canon Kit alimentator LP-E10 pentru 1100D, 1200D'])
def test_a_mains_adapter_is_no_charger(pack, title):
    assert role_of(pack, title) in ('drop', 'uncertain')
    r = {'id': '1', 'title': title, 'categories': ['Accesorii aparate foto>Acumulatori si incarcatoare>Incarcatoare dedicate']}
    assert classify_role.classify_row(r, pack['role_rules'])[0] in ('drop', 'uncertain')


def test_a_wheel_centre_cap_is_not_a_lens_cap(pack):
    for t in ('Set 4 capacele roti 75mm, Negru pentru jante aliaj Mercedes', 'Set capace jante Mercedes, Diametru 75mm', 'Capac roata 68 mm'):
        assert classify_role.classify_row({'id': '1', 'title': t, 'categories': [], 'desc': ''}, pack['role_rules'])[0] in ('drop', 'uncertain'), t
    assert classify_role.classify_row({'id': '1', 'title': 'Capac obiectiv 77mm', 'categories': [], 'desc': ''}, pack['role_rules'])[0] == 'lens_cap'


def test_a_battery_of_a_phone_a_laptop_or_a_speaker_is_not_a_camera_battery(pack):
    for t in ('Acumulator tip Nokia BL-5C', 'Acumulator tip Samsung EB-B500BE Galaxy S4 Mini', 'Acumulator pentru JBL Flip 4 3000mAh', 'Acumulator pentru Apple Watch Serie 4',
              'Acumulator pentru HP Pavilion 15-CC', 'Acumulator pentru Zebra TC51 BTRY-TC51', 'Acumulator pentru consola X-Box One', 'Acumulator pentru Ecovacs Deebot N79S',
              'Acumulator NB-CPL 1300mAh pentru Canon Selphy CP1500', 'Incarcator Telefoane mobile Samsung ETA-U90EWE 2.0A'):
        assert role_of(pack, t) in ('drop', 'uncertain'), t
    for t in ('Acumulator tip Samsung SLB-70A 700mAh', 'Acumulator tip Panasonic DMW-BCN10 800mAh', 'Acumulator pentru Rollei Actioncam 425', 'Acumulator Canon LP-E6NH'):
        assert role_of(pack, t) == 'camera_battery', t
