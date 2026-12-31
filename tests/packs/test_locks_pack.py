"""The locks market pack (knowledge/locks: cylinders, lock cases, plate handles, furniture pulls, drawer slides, round 1): it loads, it validates,
every rule has a kind, a basis and an evidence id; a rule that can block cites two independent domains (a maker among them); every port has a unit
or an enum and a Romanian label; the shop words map to ports; the engine gives the expected verdicts on invented rows."""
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

MARKET = 'locks'
KDIR = paths.KNOWLEDGE / MARKET
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
ROLES = {'cylinder', 'mortise_lock', 'plate_handle', 'rosette_handle', 'furniture_pull', 'drawer_slide'}
MAKERS = {'abus.com', 'www.abus.com', 'www.winkhaus.com', 'yalehome.co.uk', 'my.dormakaba.com', 'mpc.assaabloy.com', 'dach.assaabloy.com', 'shop.hettich.com',
          'www.libertyhardware.com', 's3.amazonaws.com', 'www.grass.eu', 'www.fuhr.de', 'cantonlock.com'}
OTHER_SOURCES = {'locksandhardware.co.uk', 'www.lockandkey.co.uk', 'www.handlesandhinges.co.uk', 'www.antwort.net', 'www.lockshop-warehouse.co.uk', 'lockshop-warehouse.co.uk',
                 'www.wayfair.com', 'en.wikipedia.org', 'de.wikipedia.org', 'www.tonitec.com', 'www.baunetzwissen.de', 'www.emdesignhandel.de'}
HOST_RE = re.compile(r'\bh\.([a-z_][a-z0-9_]*)')
SP_RE = re.compile(r'\bsp\.([a-z_][a-z0-9_]*)')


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
    assert rules_of(pack) and set(pack['engine']['msgs']) >= {'empty_host', 'nothing_related'}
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
                assert host.endswith('.example.test') or host in MAKERS | OTHER_SOURCES, (f.name, host)


def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids)) == 9
    for r in rules_of(pack):
        assert r['kind'] == 'table' and r['basis'] in BASES and r.get('slot'), r['id']
        assert set(r['roles']) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}


def _can_block(r):
    return any(c['lvl'] == 'block' for c in r['cases'])


def test_only_the_design_blocks(pack):
    assert {r['id'] for r in rules_of(pack) if _can_block(r)} == {'cyl_kind', 'interax', 'key_hole', 'pull_cc'}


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
        assert e['url'].startswith('https://') or e['url'].startswith('http://'), e['id']


def test_block_rules_cite_two_domains_and_a_maker(pack):
    ev = evidence()
    for r in rules_of(pack):
        if _can_block(r):
            hosts = {urlparse(ev[i]['url']).netloc for i in r['evidence_ids']}
            assert len(hosts) >= 2 and hosts & MAKERS, (r['id'], hosts)
            assert r['src']['text'], r['id']


def test_messages_follow_the_label_words(pack):
    for r in rules_of(pack):
        for c in r['cases']:
            want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}[c['lvl']]
            assert c['msg'].startswith(want), (r['id'], c['msg'])


def test_no_port_without_a_unit_or_an_enum(pack):
    syn = pack['attr_synonyms']
    for a, e in syn.items():
        assert e['type'] in ('number', 'enum'), a
        assert set(e['roles']) <= type_roles(pack), a
        for rx in (e.get('re') or []) + [x for v in (e.get('enum') or {}).values() for x in v]:
            re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro') and (p['side'] == 'buyer' or p.get('label_product_ro')), p['key']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))):
        a = a[:-2] if a.endswith('_q') else a
        assert a in syn and a in ports, a
    for s in set(HOST_RE.findall(json.dumps(rules_of(pack)))):
        assert s in ports, s
        assert ports[s]['kind'] != 'enum' or s in pack['engine']['labels'], s


def test_every_attr_has_a_romanian_label(pack):
    keys = {p['key'] for p in pack['ports']} | set(pack['attr_synonyms'])
    for product in (False, True):
        lab = attr_labels(pack, product=product)
        assert sorted(k for k in keys if not lab.get(k)) == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'attr_labels.json'), jl(paths.SCHEMA / 'pack_attr_labels.schema.json'))


def test_buyer_slots_get_romanian_labels(pack):
    slots = make_config.infer_slots(pack)
    assert set(slots) == set(HOST_RE.findall(json.dumps(rules_of(pack))))
    for n, s in slots.items():
        assert not s['label'].lower().startswith(n.replace('_', ' ')), n
    assert slots['key_hole']['type'] == 'select' and slots['interax_mm']['type'] == 'number' and slots['cyl_out_mm']['type'] == 'number'


def test_fit_ports(pack):
    fp = {p['id'] for p in fit_ports(pack)}
    assert fp == {'cyl_size', 'interax_mm', 'backset_mm', 'key_hole', 'pull_cc_mm', 'slide_len_mm'}


def test_roles_are_in_the_catalogue_and_the_scope(pack):
    used = {x['role'] for x in pack['role_rules']['title']} | type_roles(pack) | set(pack['role_labels'])
    assert used <= set(load_roles())
    assert in_scope(pack) == type_roles(pack) == ROLES
    assert {r for _, rs in pack['groups'] for r in rs} == ROLES


def role_of(title, spec=None, desc=''):
    return classify_role.classify_row({'id': '1', 'title': title, 'categories': [], 'spec': spec or {}, 'desc': desc}, load_pack(MARKET)['role_rules'])[0]


ROLE_TITLES = [
    ('Cilindru de siguranta 30/40 mm, 5 chei', 'cylinder'), ('Butuc usa 35x35', 'cylinder'), ('Semicilindru 30/10', 'cylinder'),
    ('Set 3 cilindri cu cheie comuna 30/30', 'cylinder'), ('Cilindru cu buton 30/40', 'cylinder'),
    ('Broasca usa lemn 45/85', 'mortise_lock'), ('Broasca ingropata metal 40 mm', 'mortise_lock'), ('Broasca cu cilindru 45/85', 'mortise_lock'),
    ('Maner usa cu sild 85 mm', 'plate_handle'), ('Set maner clanta interax 72 PZ', 'plate_handle'), ('Sild cu clanta BB', 'plate_handle'),
    ('Maner usa cu rozeta rotunda', 'rosette_handle'),
    ('Maner mobila 128 mm crom', 'furniture_pull'), ('Maner sertar negru', 'furniture_pull'),
    ('Glisiera sertar cu bile 450 mm', 'drawer_slide'), ('Set glisiere 400x45', 'drawer_slide'),
]


@pytest.mark.parametrize('title,role', ROLE_TITLES)
def test_role_of_title(title, role):
    assert role_of(title) == role


NO_ROLE = {
    'door closer': ['Amortizor usa 80 kg', 'Amortizor hidraulic pentru usa', 'Brat hidraulic usa EN 2-4', 'Inchizator automat de usa'],
    'padlock': ['Lacat 50 mm', 'Lacat cu cifru'],
    'window handle': ['Maner fereastra termopan', 'Maner geam PVC alb', 'Cremona fereastra'],
    'hinge': ['Balama usa 100 mm', 'Set 2 balamale mobila'],
    'rim lock': ['Broasca aplicata cu 3 chei', 'Yala aplicata'],
    'furniture lock and cylinder': ['Broasca mobila 20 mm', 'Cilindru mobilier 25 mm', 'Incuietoare sertar', 'Butuc dulap metalic'],
    'letterbox lock': ['Incuietoare cutie postala', 'Yala pentru cutie de scrisori'],
    'multipoint strip': ['Broasca multipunct 35/92', 'Feronerie multipunct usa'],
    'smart lock': ['Yala smart cu amprenta', 'Yala inteligenta WiFi', 'Cilindru smart'],
    'electric strike': ['Yala electromagnetica', 'Contraplaca electrica 12V', 'Incuietoare electrica'],
    'key blank': ['Cheie bruta', 'Semifabricat cheie'],
    'furniture knob': ['Buton mobila crom', 'Buton sertar', 'Buton de mobilier ceramic'],
    'car lock': ['Contact pornire auto', 'Butuc portiera auto'],
    'hydraulic and compactor cylinder': ['Cilindru hidraulic 40x25', 'Cilindru compactor'],
    'rosette or cover alone': ['Rozeta cilindru inox', 'Set rozete PZ', 'Capac cilindru', 'Sild pentru cilindru de siguranta'],
    'spindle alone': ['Ax patrat maner 8x100 mm', 'Tija patrata maner'],
    'cam lock': ['Yala cu came 16 mm', 'Incuietoare cu came'],
    'tools and glue': ['Extractor cilindru', 'Sablon montaj broasca', 'Aracet lemn 1 kg', 'Trusa montaj yala'],
    'gate opener': ['Kit automatizare poarta', 'Motor poarta culisanta', 'Deschizator poarta'],
    'oval or round cylinder': ['Cilindru oval 30/30', 'Cilindru rotund'],
}


@pytest.mark.parametrize('what,titles', sorted(NO_ROLE.items()))
def test_drop_list_gets_no_role(what, titles):
    for t in titles:
        assert role_of(t) in ('drop', 'uncertain'), (what, t, role_of(t))


def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


def R(i, t, spec=None, desc='', variants=None):
    return {'id': str(i), 'title': t, 'categories': [], 'spec': spec or {}, 'desc': desc, 'variants': variants or {},
            'url': 'https://shop.example.test/produs/p%d/' % i}


def one(title, role, spec=None, desc='', variants=None):
    mapped, _ = map_attrs.map_all([R(1, title, spec, desc, variants)], load_pack(MARKET), {'1': role})
    return {a: _val(v) for a, v in mapped['1']['sp'].items() if not a.endswith('_q')}


@pytest.mark.parametrize('title,a,b', [
    ('Cilindru 30x40', 30, 40), ('Cilindru 30/40 mm', 30, 40), ('Cilindru 30-40', 30, 40), ('Cilindru 30+40', 30, 40),
    ('Cilindru 35x35 mm', 35, 35), ('Cilindru 70 mm (30/40)', 30, 40), ('Cilindru 30x10x40', 30, 40), ('Cilindru 31/36', 31, 36),
    ('Cilindru B 30/40 cu buton', 30, 40), ('Semicilindru 30/10', 30, 10), ('Cilindru 45/60 5 chei', 45, 60), ('Cilindru 30/K40', 30, 40),
    ('Cilindru 40 mm', None, None), ('Set 5 cilindri cu cheie comuna', None, None), ('Cilindru 10 bucati', None, None),
    ('Cilindru 30/30 sau 35/35', None, None), ('Cilindru 30/40, 35/45', None, None),
])
def test_cylinder_sides(title, a, b):
    sp = one(title, 'cylinder')
    assert (sp.get('cyl_a_mm'), sp.get('cyl_b_mm')) == (a, b), title


def test_size_variants_give_no_cylinder_size():
    sp = one('Cilindru 30/30', 'cylinder', variants={'Dimensiune': ['30/30', '30/40']})
    assert 'cyl_b_mm' not in sp  # the side that differs between the variants has no single value


def test_a_cylinder_size_is_never_read_from_the_description():
    assert 'cyl_a_mm' not in one('Cilindru de siguranta', 'cylinder', desc='Disponibil si in 30/30.')


def test_cylinder_kind_knob_side_and_cam():
    sp = one('Cilindru cu buton 30/K40', 'cylinder')
    assert (sp['cyl_kind'], sp['cyl_knob_mm']) == ('key_knob', 40)
    assert one('Cilindru 40K/30 cu buton', 'cylinder')['cyl_knob_mm'] == 40
    assert one('Semicilindru 30/10', 'cylinder')['cyl_kind'] == 'half'
    assert one('Cilindru cheie-cheie 30/40', 'cylinder')['cyl_kind'] == 'key_key'
    assert 'cyl_kind' not in one('Cilindru 30/40, 5 chei', 'cylinder')
    assert one('Cilindru 30/30 cu roata dintata', 'cylinder')['cyl_cam'] == 'gear'
    assert 'cyl_cam' not in one('Cilindru FZG 30/30', 'cylinder')
    assert 'cyl_cam' not in one('Cilindru 30/30', 'cylinder', desc='Model fara roata dintata.')
    assert one('Cilindru 30/40 cu protectie pe o parte', 'cylinder')['cyl_sided'] == 'yes'


def test_lock_numbers():
    sp = one('Broasca usa 45/85', 'mortise_lock')
    assert (sp['backset_mm'], sp['interax_mm']) == (45, 85)
    sp = one('Broasca 45x85x22 PZ', 'mortise_lock')
    assert (sp['backset_mm'], sp['interax_mm'], sp['key_hole']) == (45, 85, 'pz')
    sp = one('Broasca axa 45, interax 85', 'mortise_lock')
    assert (sp['backset_mm'], sp['interax_mm']) == (45, 85)
    sp = one('Broasca WC 50 mm', 'mortise_lock', {'Interax': '90 mm'})
    assert (sp['interax_mm'], sp['key_hole']) == (90, 'wc')
    sp = one('Broasca 92 mm interax', 'mortise_lock')
    assert sp['interax_mm'] == 92 and 'backset_mm' not in sp
    assert 'interax_mm' not in one('Broasca usa', 'mortise_lock', variants={'Interax': ['72 mm', '90 mm']})
    assert 'backset_mm' not in one('Broasca cu ax patrat 8 mm', 'mortise_lock')
    assert one('Broasca cu ax patrat 8 mm', 'mortise_lock')['spindle_mm'] == 8
    assert 'key_hole' not in one('Broasca usa', 'mortise_lock', desc='Se livreaza si varianta BB.')


def test_handle_numbers():
    sp = one('Maner usa cu sild PZ 85', 'plate_handle')
    assert (sp['interax_mm'], sp['key_hole']) == (85, 'pz')
    assert one('Maner usa sild 72 BB', 'plate_handle')['key_hole'] == 'bb'
    assert 'interax_mm' not in one('Maner usa cu sild 130 mm', 'plate_handle')
    assert 'key_hole' not in one('Maner usa sild PZ/BB', 'plate_handle')


@pytest.mark.parametrize('title,want', [
    ('Maner mobila interax 128 mm', 128), ('Maner mobila, distanta intre gauri 128', 128), ('Maner sertar 96 mm intre gauri', 96),
    ('Maner mobila c.c. 160 mm', 160), ('Maner mobila 160 mm', None), ('Maner mobila L 160 mm', None), ('Maner mobila 96/128 mm', None),
    ('Maner mobila interax 96/128 mm', None), ('Maner mobila interax 96 mm sau 128 mm', None),
])
def test_pull_distance(title, want):
    assert one(title, 'furniture_pull').get('pull_cc_mm') == want, title


def test_pull_distance_from_the_shop_key_and_variants():
    assert one('Maner mobila 160 mm', 'furniture_pull', {'Distanta intre gauri': '128 mm'})['pull_cc_mm'] == 128
    assert 'pull_cc_mm' not in one('Maner mobila', 'furniture_pull', {'Distanta intre gauri': '128 mm'}, variants={'Marime': ['128 mm', '160 mm']})


@pytest.mark.parametrize('title,want', [
    ('Glisiera sertar L 450 mm', 450), ('Glisiere 450x45 mm', 450), ('Glisiera H45 450 mm', 450), ('Glisiera 45 cm', 450),
    ('Glisiera 45 kg/pereche', None), ('Glisiera H45', None), ('Glisiera 400/450 mm', 450),
])
def test_slide_length(title, want):
    got = one(title, 'drawer_slide').get('slide_len_mm')
    if title.startswith('Glisiera 400/450'):
        assert got is None, got
    else:
        assert got == want, title


def test_undermount_slide():
    assert one('Glisiera sub sertar 450 mm', 'drawer_slide')['slide_mount'] == 'undermount'


# ---------------------------------------------------------------- engine verdicts
ROWS = [
    ('c3030', 'cylinder', 'Cilindru 30/30 mm'), ('c3040', 'cylinder', 'Cilindru 30/40 mm'), ('c3040kk', 'cylinder', 'Cilindru cheie-cheie 30/40'),
    ('c3040knob', 'cylinder', 'Cilindru cu buton 30/K40'), ('c3040knob_q', 'cylinder', 'Cilindru cu buton 30/40'),
    ('c3040armed', 'cylinder', 'Cilindru cheie-cheie 30/40 cu protectie pe o parte'), ('c3535', 'cylinder', 'Cilindru 35x35'),
    ('c_total', 'cylinder', 'Cilindru 70 mm'), ('c_gear', 'cylinder', 'Cilindru 30/30 cu roata dintata'),
    ('l_4585', 'mortise_lock', 'Broasca usa 45/85 PZ'), ('l_bb', 'mortise_lock', 'Broasca usa 50/72 BB'), ('l_none', 'mortise_lock', 'Broasca usa'),
    ('h_85pz', 'plate_handle', 'Maner usa sild PZ 85'), ('h_72bb', 'plate_handle', 'Maner usa sild BB 72'), ('h_72wc', 'plate_handle', 'Maner usa sild WC 72'),
    ('h_none', 'plate_handle', 'Maner usa cu sild'), ('r_8', 'rosette_handle', 'Maner usa rozeta ax patrat 8 mm'),
    ('p_128', 'furniture_pull', 'Maner mobila interax 128 mm'), ('p_none', 'furniture_pull', 'Maner mobila 128 mm'),
    ('s_450', 'drawer_slide', 'Glisiera sertar 450 mm'), ('s_400', 'drawer_slide', 'Glisiera sertar 400 mm'),
    ('s_under', 'drawer_slide', 'Glisiera sub sertar 450 mm'), ('s_none', 'drawer_slide', 'Glisiera sertar'),
]
C3040 = {'cyl_out_mm': 30, 'cyl_in_mm': 40}
C4030 = {'cyl_out_mm': 40, 'cyl_in_mm': 30}
LOCK = {'backset_mm': 45, 'interax_mm': 85, 'key_hole': 'pz'}
H85 = {'interax_mm': 85, 'key_hole': 'pz'}
EXPECT = [   # (row, host, level, deciding slot or None)
    ('c3030', {'cyl_out_mm': 30, 'cyl_in_mm': 30}, 'fits', None),
    ('c3040kk', C3040, 'fits', None), ('c3040kk', C4030, 'fits', None),
    ('c3040', C3040, 'unknown', 'size'), ('c3040', C4030, 'unknown', 'size'),
    ('c3040knob', C3040, 'fits', None), ('c3040knob', C4030, 'unknown', 'size'),
    ('c3040knob_q', C3040, 'unknown', 'size'), ('c3040armed', C3040, 'unknown', 'size'),
    ('c3535', C3040, 'warn', 'size'), ('c_total', {'cyl_out_mm': 35, 'cyl_in_mm': 35}, 'unknown', 'size'),
    ('c3030', {'cyl_out_mm': 30}, 'unknown', 'size'),
    ('c3030', {'cyl_out_mm': 30, 'cyl_in_mm': 30, 'cyl_cam': 'gear'}, 'unknown', 'cam'),
    ('c_gear', {'cyl_out_mm': 30, 'cyl_in_mm': 30}, 'warn', 'cam'),
    ('c_gear', {'cyl_out_mm': 30, 'cyl_in_mm': 30, 'cyl_cam': 'standard'}, 'warn', 'cam'),
    ('c3040kk', dict(C3040, cyl_kind='key_knob'), 'warn', 'kind'),
    ('l_4585', LOCK, 'warn', 'backset'), ('l_4585', dict(LOCK, interax_mm=72), 'block', 'interax'),
    ('l_bb', LOCK, 'block', 'key_hole'), ('l_none', LOCK, 'unknown', 'interax'),
    ('l_4585', {'interax_mm': 85, 'key_hole': 'pz'}, 'unknown', 'backset'),
    ('h_85pz', H85, 'fits', None), ('h_85pz', {'interax_mm': 72, 'key_hole': 'pz'}, 'block', 'interax'),
    ('h_72bb', {'interax_mm': 72, 'key_hole': 'pz'}, 'block', 'key_hole'), ('h_72wc', {'interax_mm': 72, 'key_hole': 'pz'}, 'warn', 'key_hole'),
    ('h_none', H85, 'unknown', 'interax'), ('h_85pz', {'interax_mm': 85}, 'unknown', 'key_hole'),
    ('h_85pz', {'spindle_mm': 8}, 'unknown', 'interax'),
    ('r_8', {'spindle_mm': 8}, 'warn', 'spindle'),
    ('p_128', {'pull_cc_mm': 128}, 'fits', None), ('p_128', {'pull_cc_mm': 96}, 'block', 'pull_cc'), ('p_none', {'pull_cc_mm': 128}, 'unknown', 'pull_cc'),
    ('s_450', {'slide_len_mm': 450}, 'fits', None), ('s_400', {'slide_len_mm': 450}, 'warn', 'slide_len'),
    ('s_under', {'slide_len_mm': 450}, 'unknown', 'slide_len'), ('s_none', {'slide_len_mm': 450}, 'unknown', 'slide_len'),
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
        if r.get('lvl') != lvl or (slot and (slot, lvl) not in parts):
            wrong.append((n, h, lvl, slot, r.get('lvl'), parts, r.get('err')))
    assert not wrong, '\n'.join(map(str, wrong))


# ---------------------------------------------------------------- market files
def test_hosts_use_rule_slots(pack):
    h = jl(KDIR / 'hosts.json')
    slots = set(HOST_RE.findall(json.dumps(rules_of(pack))))
    assert set(h['slots_of_the_market']) == slots
    for name, host in h['hosts'].items():
        assert host and set(host) <= slots, name
        assert len(h['host_sources'].get(name) or []) >= 2, name
        for s, v in host.items():
            if s in pack['engine']['labels']:
                assert v in pack['engine']['labels'][s], (name, s, v)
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
    for rid in [x['id'] for x in rules_of(pack)]:
        assert '`%s`' % rid in dec, rid


# ---------------------------------------------------------------- classes seen on shop titles (invented rows)
def test_a_size_before_cu_buton_does_not_name_the_knob_side():
    sp = one('Cilindru 30 x 45 mm cu buton', 'cylinder')
    assert (sp['cyl_a_mm'], sp['cyl_b_mm'], sp['cyl_kind']) == (30, 45, 'key_knob') and 'cyl_knob_mm' not in sp


@pytest.mark.parametrize('title', ['Maner asimetric cu rozeta pentru ferestre', 'Cilindru de siguranta pentru broaste aplicate'])
def test_window_handle_and_rim_cylinder_get_no_role(title):
    assert role_of(title) in ('drop', 'uncertain')


def test_a_distance_written_with_diacritics_in_the_description_is_read():
    sp = one('MANER ALFA 128', 'furniture_pull', desc='Mâner pentru mobilier, distanță între găuri 128 mm.')
    assert sp['pull_cc_mm'] == 128


def test_the_multiplication_sign_and_the_a_b_sheet_keys_are_read():
    sp = one('Butuc 31×41 mm', 'cylinder')
    assert (sp['cyl_a_mm'], sp['cyl_b_mm']) == (31, 41)
    sp = one('Butuc usa', 'cylinder', spec={'Dimensiune A': '31', 'Dimensiune B': '51'})
    assert (sp.get('cyl_a_mm'), sp.get('cyl_b_mm')) == (31, 51)
    sp = one('Butuc 90 mm inegal (35 x 10 x 45 mm)', 'cylinder')
    assert (sp.get('cyl_a_mm'), sp.get('cyl_b_mm')) == (35, 45)


def test_a_cam_lock_is_not_a_mortise_lock():
    assert role_of('Broasca cu cilindru si cama, lungime filetata 30 mm, 2 chei') == 'drop'


def test_dimple_keys_are_not_a_fingerprint_lock_and_a_slide_with_couplings_is_a_slide():
    assert role_of('Cilindru cu amprenta 45x55') == 'cylinder'
    assert role_of('Butuc usa 30x30, 5 chei amprenta') == 'cylinder'
    assert role_of('Yala cu amprenta digitala') == 'drop'
    assert role_of('GLISIERA EXT.TOTALA CU PUSH OPEN +CUPLAJE L400') == 'drawer_slide'
    assert role_of('CUPLAJ GLISIERA DREAPTA') in ('drop', 'uncertain')


# ---------------------------------------------------------------- round 2 (invented rows)
def judge(pack, role, title, host, spec=None, desc=''):
    """(overall level, {slot: level}) of one invented product for one buyer"""
    from portmatch.engine import bundle, run
    rows, roles = [R(1, title, spec, desc)], {'1': role}
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, {'1': 'title'})
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(bundle.bundle(data, pack, make_config.build_config(data, pack, shop)), encoding='utf-8')
        r = run.evaluate(p, [{'u': rows[0]['url'][len(shop['url_base']):], 'host': host}])[0]
    return r.get('lvl'), {x['slot']: x['lvl'] for x in r.get('parts') or []}


HALF = {'cyl_out_mm': 30, 'cyl_in_mm': 10, 'cyl_kind': 'half'}
FULL = {'cyl_out_mm': 30, 'cyl_in_mm': 40, 'cyl_kind': 'key_key'}


@pytest.mark.parametrize('title', ['Semicilindru 10x30 mm', 'Jumatate de cilindru 10x30 mm', 'Half cylinder 10x30 mm'])
def test_a_half_cylinder_word_names_the_kind_and_the_blind_side_gives_no_open_order(pack, title):
    assert one(title, 'cylinder')['cyl_kind'] == 'half'
    lvl, parts = judge(pack, 'cylinder', title, HALF)
    assert (lvl, parts['size']) == ('fits', 'fits')


def test_a_half_cylinder_never_replaces_a_full_one(pack):
    assert judge(pack, 'cylinder', 'Semicilindru 10x30 mm', FULL)[0] == 'block'
    assert judge(pack, 'cylinder', 'Semicilindru 10x30 mm', {'cyl_out_mm': 30, 'cyl_in_mm': 40})[0] == 'warn'


@pytest.mark.parametrize('title', ['Cilindru 30/30 mm', 'Cilindru cu buton 30/40 mm'])
def test_a_cylinder_with_two_real_sides_is_not_offered_as_a_half_one(pack, title):
    assert judge(pack, 'cylinder', title, HALF) == ('warn', {'size': 'warn', **({'kind': 'warn'} if 'buton' in title else {})})


@pytest.mark.parametrize('title,spec,want', [
    ('Broasca (yala) ingropata', None, None),
    ('Broasca Yale cu rola', None, None),
    ('Broasca (yala) ingropata, cheie', {'Tipul de cheie': 'Cheie'}, 'bb'),
    ('Broasca (yala) ingropata', {'Funcție': 'Cheie'}, 'bb'),
    ('Broasca (yala) ingropata', {'Funcție': 'Cilindru'}, 'pz'),
    ('Broasca (yala) ingropata', {'Funcție': 'Baie (WC)'}, 'wc'),
    ('Broasca (yala) ingropata', {'Tipul de cheie': 'Butuc'}, 'pz'),
    ('Broasca (yala) ingropata', {'Tipul de cheie': 'Cheie tip seif'}, None),
    ('Broasca ingropata', {'Keyhole': 'cheie'}, 'bb'),
    ('Broasca ingropata', {'Keyhole': 'cilindru'}, 'pz'),
    ('Broasca ingropata', {'Keyhole': 'baie'}, 'wc'),
])
def test_the_keyhole_comes_from_the_sheet_never_from_the_word_yala(title, spec, want):
    assert one(title, 'mortise_lock', spec=spec).get('key_hole') == want


def test_the_dormas_sheet_key_is_the_backset():
    assert one('Broasca ingropata', 'mortise_lock', spec={'Dormas (distanta)': '40 mm'})['backset_mm'] == 40


def test_the_warded_key_rule_is_reached(pack):
    host = {'key_hole': 'pz'}
    assert judge(pack, 'mortise_lock', 'Broasca ingropata', host, spec={'Keyhole': 'cheie'})[1]['key_hole'] == 'block'
    assert judge(pack, 'mortise_lock', 'Broasca ingropata', {'key_hole': 'bb'}, spec={'Keyhole': 'cilindru'})[1]['key_hole'] == 'warn'
    assert judge(pack, 'plate_handle', 'Maner cu sild cilindru', {'key_hole': 'wc'})[1]['key_hole'] == 'warn'


def test_a_surface_lock_said_by_the_sheet_gets_no_role():
    assert role_of('Broasca usa sticla', spec={'Tip broască': 'Aplicată'}) == 'drop'


@pytest.mark.parametrize('desc', ['Distanța dintre găurile de prindere: 128 mm.', 'Cu o distanță între găurile de montaj de 128 mm.', 'Distanța între găuri este de 128 mm.', 'O distanță între centrele de montaj de 128 mm.'])
def test_more_ways_to_state_the_hole_distance(desc):
    assert one('MANER ALFA', 'furniture_pull', desc=desc)['pull_cc_mm'] == 128


def test_a_recessed_pull_is_never_better_than_warn_and_blocks_on_another_distance(pack):
    desc = 'Distanta intre gauri 128 mm.'
    assert role_of('Maner ingropat mobila', desc=desc) == 'furniture_pull'
    assert judge(pack, 'furniture_pull', 'Maner ingropat mobila', {'pull_cc_mm': 128}, desc=desc)[0] == 'warn'
    assert judge(pack, 'furniture_pull', 'Maner ingropat mobila', {'pull_cc_mm': 96}, desc=desc)[0] == 'block'
    assert role_of('Maner ingropat usa culisanta', desc=desc) != 'furniture_pull'


def test_a_sheet_saying_there_is_a_knob_names_the_kind():
    assert one('Cilindru 31x41', 'cylinder', spec={'Buton': 'Da'})['cyl_kind'] == 'key_knob'


def test_a_butterfly_key_is_not_a_warded_key():
    assert one('Broasca suplimentara, cheie fluture', 'mortise_lock', spec={'Funcție': 'Cheie'}).get('key_hole') is None


@pytest.mark.parametrize('title,sheet,want', [('Maner usa Toulon 90/30 sild cilindru', '92 mm', None),
                                              ('Maner usa Lima 92/30 sild cilindru', '92 mm', 92)])
def test_an_interax_slash_plate_width_title_that_fights_the_sheet_gives_unknown(title, sheet, want):
    assert one(title, 'plate_handle', spec={'Interax': sheet}).get('interax_mm') == want


def test_a_full_30_30_cylinder_without_a_kind_word_is_unknown_for_a_buyer_with_a_kind(pack):
    assert judge(pack, 'cylinder', 'Cilindru 30/30 mm', {'cyl_out_mm': 30, 'cyl_in_mm': 30, 'cyl_kind': 'key_key'}) == ('unknown', {'size': 'fits', 'kind': 'unknown'})


# ---------------------------------------------------------------- round 3 (invented rows)
@pytest.mark.parametrize('spec,want', [({'Tip butuc': 'Standard'}, 'key_key'), ({'Buton': 'Nu'}, 'key_key'), ({'Tip cama': 'Standard'}, None),
                                       ({'Tip produs': 'Standard'}, None), ({'Tipul cheii': 'Standard'}, None)])
def test_the_sheet_kind_standard_or_no_knob_means_a_key_on_both_sides(spec, want):
    assert one('Butuc usa 30x30', 'cylinder', spec=spec).get('cyl_kind') == want


@pytest.mark.parametrize('kind', ['key_key', 'key_knob'])
def test_a_buyer_with_a_kind_never_gets_fits_on_a_page_without_one(pack, kind):
    host = {'cyl_out_mm': 40, 'cyl_in_mm': 40, 'cyl_kind': kind}
    assert judge(pack, 'cylinder', 'Cilindru 40/40 mm', host) == ('unknown', {'size': 'fits', 'kind': 'unknown'})


def test_a_butterfly_knob_names_the_kind_but_a_butterfly_key_does_not():
    assert one('Butuc cu fluture 90 mm (40 x 10 x 40)', 'cylinder')['cyl_kind'] == 'key_knob'
    assert 'cyl_kind' not in one('Butuc 40x40 cu cheie fluture', 'cylinder')


@pytest.mark.parametrize('title,knob', [('Cilindru 33Bx33mm', 33), ('Cilindru T2 30Bx40mm', 30), ('Cilindru 40x30B', 30)])
def test_the_letter_b_marks_the_knob_side(title, knob):
    sp = one(title, 'cylinder')
    assert (sp.get('cyl_knob_mm'), sp.get('cyl_kind')) == (knob, 'key_knob')


@pytest.mark.parametrize('sizes,host', [('33Bx33', (33, 33)), ('30Bx40', (40, 30))])
def test_a_double_entry_title_against_a_knob_sheet_is_unknown(pack, sizes, host):
    title, spec = 'Cilindru cu dubla intrare, %smm' % sizes, {'Tip butuc': 'Cu buton'}
    assert 'cyl_kind' not in one(title, 'cylinder', spec=spec)
    for kind in ('key_key', 'key_knob'):
        assert judge(pack, 'cylinder', title, {'cyl_out_mm': host[0], 'cyl_in_mm': host[1], 'cyl_kind': kind}, spec=spec)[0] == 'unknown'


@pytest.mark.parametrize('title', ['GLISIERA EXT.TOTALA CU REGLAJ 3D +CUPLAJE L400', 'Modern Slide cu reglaj 3D 450 mm',
                                   'Glisiera Tandembox Antaro 450 mm', 'Glisiera Metabox 450 mm', 'Glisiera sertar Legrabox 450 mm'])
def test_a_hidden_slide_or_a_drawer_system_never_fits_a_side_slide_buyer(pack, title):
    assert one(title, 'drawer_slide')['slide_mount'] == 'undermount'
    assert judge(pack, 'drawer_slide', title, {'slide_len_mm': 450})[0] == 'unknown'


@pytest.mark.parametrize('title,a,b', [('Maner 160-192mm XY 71-0160-0192', 160, 192), ('Maner 288-320mm XY', 288, 320),
                                       ('Maner mobila ALFA 160/ 192 mm', 160, 192), ('Maner mobila ALFA 288/320 mm', 288, 320)])
def test_a_pull_page_with_two_distances_holds_both_and_never_one(pack, title, a, b):
    spec = {'Dimensiune': '%d mm' % b, 'Distanta intre gauri': '%d mm' % b}
    sp = one(title, 'furniture_pull', spec=spec)
    assert (sp.get('pull_cc_a_mm'), sp.get('pull_cc_b_mm'), sp.get('pull_cc_mm')) == (a, b, None)
    for buyer in (a, b, 96):
        assert judge(pack, 'furniture_pull', title, {'pull_cc_mm': buyer}, spec=spec)[0] == 'unknown', buyer


def test_an_adjustable_backset_holds_both_values_and_no_interax(pack):
    title, desc = 'Broasca tubulara usa baie, ax reglabil', 'Ax reglabil 60/70 mm.'
    sp = one(title, 'mortise_lock', desc=desc)
    assert (sp.get('backset_lo_mm'), sp.get('backset_hi_mm'), sp.get('backset_mm'), sp.get('interax_mm')) == (60, 70, None, None)
    assert judge(pack, 'mortise_lock', title, {'backset_mm': 60, 'interax_mm': 72}, desc=desc)[1]['backset'] == 'warn'


@pytest.mark.parametrize('spec', [{'Montaj': 'Broască aplicată'}, {'Montaj': 'Aplicată'}])
def test_a_surface_lock_said_by_the_mounting_key_gets_no_role(spec):
    assert role_of('Broasca antipanica un punct', spec=spec) == 'drop'


@pytest.mark.parametrize('title,size', [('Maner MD 02 40 mm', '40 mm'), ('Maner MD 03 50x50 mm', '50x50 mm'), ('Maner 128mm XY', '128 mm')])
def test_the_dimension_of_a_pull_is_never_its_hole_distance(pack, title, size):
    assert 'pull_cc_mm' not in one(title, 'furniture_pull', spec={'Dimensiune': size})
    assert map_attrs.keymatch('Dimensiune', pack['attr_synonyms']['pull_cc_mm']['keys'])   # so the learner of shop keys leaves it alone


def test_the_nominal_length_of_a_slide_is_not_mixed_with_the_drawer_and_profile_lengths():
    spec = {'Lungime nominală': '550 mm', 'Lungime sertar': '540 mm', 'lungime profil de corp': '533.5 mm', 'adâncime interioară min. corp': '553 mm'}
    assert one('GLISIERA TOTALA 560F5500', 'drawer_slide', spec=spec)['slide_len_mm'] == 550
