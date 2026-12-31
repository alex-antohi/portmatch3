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
