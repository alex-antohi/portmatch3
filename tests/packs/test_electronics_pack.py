"""The electronics market pack (knowledge/electronics: PC parts, round 1): it loads, it validates, every rule has a v3 kind, a basis and
an evidence id; a rule that can block cites two independent domains; every port has a unit or an enum and a Romanian label; every role is
in the catalogue and in the scope; the shop words map to ports; and the engine gives the expected verdicts on invented rows. The second
half holds one test for each false fit in the design list."""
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

MARKET = 'electronics'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'www.corsair.com', 'www.intel.com', 'www.msi.com', 'www.noctua.at', 'rog.asus.com', 'www.asus.com', 'nzxt.com',
                       'support.nzxt.com', 'support.fractal-design.com',
                       'download.asrock.com', 'www.hpe.com', 'docs.amd.com', 'www.amd.com', 'download.gigabyte.com', 'www.gigabyte.com',
                       'www.supermicro.com'}
REFERENCE_HOSTS = MAKERS_OR_STANDARDS | {'en.wikipedia.org', 'computercompatibility.com', 'www.howtogeek.com', 'www.pcworld.com',
                                         'www.techoverwrite.com', 'www.servethehome.com'}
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
    """a link is a printer or filament maker, a standard body or Wikipedia; a shop page would be an invented *.example.test host"""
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
        assert a.endswith("_q") or (a in syn and a in ports), a   # sp.<x>_q is the page quote of a list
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
    assert slots['gpu_max_mm']['type'] == 'number' and slots['cpu_socket']['type'] == 'select' and slots['board_form']['type'] == 'select'


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'ram_type', 'ram_form', 'cpu_socket', 'ssd_form', 'case_boards', 'psu_form'} <= set(fp)
    assert all(p['label_ro'] and p['label_product_ro'] for p in fp.values())
    assert not set(fp) & set(pack['port_optional'])


# ---------------------------------------------------------------- roles: catalogue, scope, groups
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    sc = in_scope(pack)
    jsonschema.validate(pack['scope'], jl(paths.SCHEMA / 'pack_scope.schema.json'))
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k]} | {x['to'] for x in rr['veto'] if x['to'] != 'uncertain'} | {x['role'] for x in rr['veto']}
    used |= type_roles(pack) | set(pack['type_roles'].values()) | set(pack['role_labels'])
    assert used - {'drop'} <= cat, sorted(used - cat)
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
    for rid in [r['id'] for r in rules_of(load_pack(MARKET))]:
        assert '`%s`' % rid in dec, rid


# ---------------------------------------------------------------- shop rows (invented)
def R(i, t, spec=None, desc='', cats=()):
    return {'id': str(i), 'title': t, 'categories': list(cats), 'spec': spec or {}, 'desc': desc,
            'url': 'https://shop.example.test/produs/p%d/' % i}


def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


def _build(pack, rows):
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    return roles, {r['id']: {k: _val(v) for k, v in (mapped.get(r['id'], {}).get('sp') or {}).items()} for r in rows}


def _one(pack, title, spec=None, desc=''):
    roles, sp = _build(pack, [R(1, title, spec, desc)])
    return roles['1'], sp['1']


def _verdicts(pack, rows, _roles, cases):
    from portmatch.engine import bundle, run
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    why = {r['id']: 'title' for r in rows}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in rows}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        return run.evaluate(p, [{'u': url[rid], 'host': h} for rid, h in cases])


def lvls(pack, row, *hosts):
    if not shutil.which('node'):
        pytest.skip('node is not installed')
    return [x['lvl'] for x in _verdicts(pack, [row], None, [(row['id'], h) for h in hosts])]


ROLES = [
    ('Memorie RAM DDR5 16GB 6000MHz DIMM', 'ram'),
    ('SSD Kingston 1TB M.2 NVMe 2280', 'ssd'),
    ('Procesor AMD Ryzen 7 7800X3D, 8C/16T, AM5', 'cpu'),
    ('Placa de baza ASUS PRIME B650M-A, AM5, DDR5, mATX', 'motherboard'),
    ('Cooler procesor cu pasta termica inclusa, AM5, LGA1700', 'cpu_cooler'),
    ('Cooler lichid AIO 240mm AM5', 'aio_cooler'),
    ('Carcasa PC Middle Tower ATX', 'pc_case'),
    ('Carcasa PC cu cablu riser PCIe inclus', 'pc_case'),
    ('Sursa PC 650W ATX 80 Plus Gold', 'psu'),
    ('Placa video GeForce RTX 4070 12GB GDDR6X', 'gpu'),
]
DROPS = [  # false fit 1: a whole machine lists DDR5, a socket and M.2 and must get no role
    'Calculator Gaming AMD Ryzen 7 7800X3D, 32GB DDR5, SSD 1TB M.2',
    'Sistem PC office Intel i5-12400, LGA1700, 16GB DDR4, 512GB SSD',
    'Laptop 15.6 inch, 16GB DDR5, SSD 512GB M.2 NVMe',
    'Mini PC Intel N100, 16GB, 512GB SSD',
    'Server Dell PowerEdge T40, Xeon, 16GB DDR4',
    'Workstation HP Z2, Xeon, 64GB DDR5',
    'All-in-One 24 inch, 16GB DDR4',
    'Cooler laptop cu 4 ventilatoare si RGB',
    'Incarcator laptop 65W USB-C',
    'HDD Seagate 4TB SATA 7200rpm',
    'SSD extern portabil 1TB USB 3.2',
    'Ventilatoare carcasa 120mm ARGB',
    'Stick USB 64GB',
    'Card microSD 128GB',
    'Placa de retea Ethernet 2.5G PCIe',
    '2.5inch to 3.5inch Brackets and Screws for SSD',
]


def test_roles(pack):
    for t, want in ROLES:
        assert _one(pack, t)[0] == want, t


@pytest.mark.parametrize('title', DROPS)
def test_fit1_whole_machines_and_other_things_get_no_role(pack, title):
    assert _one(pack, title)[0] in ('drop', 'system', None), title


def test_ram_values(pack):
    _, sp = _one(pack, 'Memorie DDR5 2x16GB 6000MHz CL16 1.35V DIMM')
    assert sp.get('ram_type') == 'DDR5' and sp.get('ram_form') == 'dimm'
    assert 'm2_length_mm' not in sp and 'cpu_socket' not in sp


def test_fit7_video_memory_is_not_ram_type(pack):
    for t in ('Placa video RTX 5080 16GB GDDR7', 'Placa video RX 7600 8GB GDDR6'):
        assert 'ram_type' not in _one(pack, t)[1], t


def test_4x_prefixed_memory_type_conflicts_with_the_spec(pack):
    _, sp = _one(pack, 'Placa de baza B760M, 4xDDR5, Micro-ATX', {'Tip memorie': 'DDR4'})
    assert 'ram_type' not in sp


def test_fit8_board_with_both_types_is_one_unknown_value(pack):
    _, sp = _one(pack, 'Placa de baza test mATX', {'Tip memorie': 'DDR4 / DDR5'})
    assert 'ram_type' not in sp
    row = R(1, 'Placa de baza test mATX', {'Tip memorie': 'DDR4 / DDR5', 'Format': 'mATX'})
    assert lvls(pack, row, {'ram_type': 'DDR4', 'ram_form': 'dimm'}) == ['unknown']


def test_ram_type_and_form_block_and_fit(pack):
    row = R(1, 'Memorie DDR4 8GB SO-DIMM 3200MHz')
    assert lvls(pack, row, {'ram_type': 'DDR4', 'ram_form': 'sodimm'}, {'ram_type': 'DDR5', 'ram_form': 'sodimm'},
                {'ram_type': 'DDR4', 'ram_form': 'dimm'}) == ['fits', 'block', 'block']


def test_fit3_registered_memory_never_fits_a_normal_pc(pack):
    host = {'ram_type': 'DDR4', 'ram_form': 'dimm', 'cpu_socket': 'AM4'}
    for t in ('Memorie server 32GB DDR4 ECC Registered RDIMM', 'Memorie 64GB DDR4 LRDIMM', 'Memorie server 16GB DDR4 3200 DIMM',
              'Memorie 16GB DDR4 ECC REG DIMM'):
        row = R(1, t)
        assert lvls(pack, row, host)[0] != 'fits', t


def test_on_die_ecc_text_is_not_server_memory(pack):
    _, sp = _one(pack, 'Memorie DDR5 16GB DIMM', desc='On-die ECC pentru corectarea erorilor: ECC integrat in cip.')
    assert sp.get('ram_buffer') in (None, 'unbuffered')


@pytest.mark.parametrize('title', ['Procesor AMD Ryzen 7 7800X3D AM5', 'Placa de baza B650, AM5, DDR5, ATX'])
def test_fit2_same_socket_is_never_a_fit(pack, title):
    row = R(1, title)
    assert lvls(pack, row, {'cpu_socket': 'AM5'}, {'cpu_socket': 'LGA1700'}) == ['warn', 'block']


def test_fit4_m2_sata_in_an_nvme_slot_is_not_a_fit(pack):
    row = R(1, 'SSD SATA M.2 500GB 2280')
    assert _one(pack, row['title'])[1].get('ssd_form') == 'm2'
    assert lvls(pack, row, {'ssd_slot': 'm2_nvme', 'm2_max_len_mm': 80}) == ['warn']
    old = R(1, 'SSD 500GB SATA 2.5 inch')
    assert lvls(pack, old, {'ssd_slot': 'm2_nvme', 'm2_max_len_mm': 80}) == ['block']


def test_ssd_length_and_form(pack):
    row = R(1, 'SSD 2TB M.2 NVMe 22110')
    assert lvls(pack, row, {'ssd_slot': 'm2_nvme', 'm2_max_len_mm': 80}) == ['block']
    row = R(1, 'SSD 1TB M.2 NVMe 2280')
    assert lvls(pack, row, {'ssd_slot': 'm2_nvme', 'm2_max_len_mm': 80}, {'ssd_slot': 'sata_25'}) == ['fits', 'block']
    assert lvls(pack, R(1, 'SSD 1TB PCIe U.2'), {'ssd_slot': 'sata_25'})[0] != 'fits'


@pytest.mark.parametrize('text,want,never', [
    ('LGA115x', None, ('LGA1700', 'LGA1851')),
    ('Intel LGA 1700/1851, AMD AM4/AM5', ('LGA1700', 'LGA1851', 'AM4', 'AM5'), ()),
    ('LGA 1200/115X/1700', ('LGA1200', 'LGA1700'), ()),
])
def test_fit5_cooler_socket_lists(pack, text, want, never):
    _, sp = _one(pack, 'Cooler procesor test', {'Socket': text})
    got = sp.get('cooler_sockets') or []
    for w in want or ():
        assert w in got, (text, got)
    for n in never:
        assert n not in got, (text, got)


def test_fit5_a_model_number_is_not_a_socket(pack):
    _, sp = _one(pack, 'Cooler procesor Model 1700 Plus')
    assert not sp.get('cooler_sockets')


def test_cooler_socket_never_blocks(pack):
    row = R(1, 'Cooler procesor test', {'Socket': 'AM5'})
    assert lvls(pack, row, {'cpu_socket': 'AM5'}, {'cpu_socket': 'LGA1700'}) == ['fits', 'unknown']


@pytest.mark.parametrize('spec,cooler_bad', [
    ({'Inaltime maxima cooler': '160 mm (145 mm cu ventilator frontal)'}, 150),
    ({'Lungime maxima placa video': 'max. 330 mm (280 mm cu radiator)'}, None),
])
def test_fit6_case_maximum_with_two_limits_takes_the_smaller_or_is_unknown(pack, spec, cooler_bad):
    _, sp = _one(pack, 'Carcasa PC test', spec)
    k = 'case_cooler_max_mm' if cooler_bad else 'case_gpu_max_mm'
    assert sp.get(k) in (None, 145 if cooler_bad else 280), sp


def test_fit6_radiator_wording_is_a_conflict_not_the_bigger_value(pack):
    _, sp = _one(pack, 'Carcasa PC test', desc='Lungime maxima placa video: 360mm (cu radiator) sau 390mm.')
    assert sp.get('case_gpu_max_mm') != 390


@pytest.mark.parametrize('key,text,want', [
    ('Maximum CPU cooler height', '16.5 cm', 165), ('Înălțime Maximum CPU cooler', '17 cm', 170), ('Maximum CPU cooler height', '165 mm', 165),
    ('Maximum graphics card length', '36 cm', 360), ('Maximum graphics card length', '33.5 cm', 335),
])
def test_case_maximum_in_centimetres(pack, key, text, want):
    _, sp = _one(pack, 'Carcasa PC test', {key: text})
    assert sp.get('case_gpu_max_mm' if 'graphics' in key else 'case_cooler_max_mm') == want


@pytest.mark.parametrize('title', ['Memorie MICRO SDXC 64GB', 'Memorie microSD 128GB cu adaptor', 'Memorie SDHC 32GB clasa 10', 'Cooler Procesor CORSAIR XTM60'])
def test_a_memory_card_or_a_thermal_paste_has_no_part_role(pack, title):
    r, _ = _one(pack, title)
    assert r not in ('ram', 'cpu_cooler', 'aio_cooler')


def test_an_external_graphics_box_is_not_a_card_and_a_liquid_cooler_titled_air_is_not_an_air_cooler(pack):
    assert _one(pack, 'Placa video RTX 5060 Ti AI BOX 16GB')[0] != 'gpu'
    assert _one(pack, 'Cooler Procesor Model Trinity, Aer, 12 cm, 3 ventilatoare', {'Type': 'All-in-one liquid cooler', 'Pump motor speed': '3200 RPM'})[0] == 'aio_cooler'


def test_gpu_length_from_dimensions_is_not_the_height(pack):
    _, sp = _one(pack, 'Placa video RTX 4060 8GB', {'Dimensiuni': '126.3 x 242 x 40 mm'})
    assert sp.get('gpu_length_mm') != 126


def test_gpu_over_the_case_maximum_blocks(pack):
    row = R(1, 'Placa video RTX 4070', {'Lungime placa video': '336 mm'})
    assert lvls(pack, row, {'gpu_max_mm': 330}, {'gpu_max_mm': 336}) == ['block', 'fits']
    case = R(1, 'Carcasa PC test ATX', {'Lungime maxima placa video': '330 mm'})
    assert lvls(pack, case, {'gpu_length_mm': 331}, {'gpu_length_mm': 330}) == ['block', 'fits']


def test_cooler_height_blocks(pack):
    row = R(1, 'Cooler procesor AM5', {'Inaltime': '165 mm', 'Socket': 'AM5'})
    assert lvls(pack, row, {'cooler_max_mm': 160, 'cpu_socket': 'AM5'}, {'cooler_max_mm': 165, 'cpu_socket': 'AM5'}) == ['block', 'fits']


def test_case_board_list_with_eatx_keeps_atx(pack):
    row = R(1, 'Carcasa PC test', {'ATX': 'Da', 'E-ATX': 'Da', 'Placi de baza compatibile': 'E-ATX, ATX, Micro-ATX, Mini-ITX'})
    _, sp = _one(pack, row['title'], row['spec'])
    assert {'atx', 'eatx'} <= set(sp.get('case_boards') or [])
    assert lvls(pack, row, {'board_form': 'atx'}) == ['fits']


def test_case_board_form_blocks_only_an_explicit_small_list(pack):
    small = R(1, 'Carcasa PC test', {'Placi de baza compatibile': 'Mini-ITX'})
    assert lvls(pack, small, {'board_form': 'atx'}, {'board_form': 'itx'}) == ['block', 'fits']
    big = R(1, 'Carcasa PC test', {'Placi de baza compatibile': 'ATX, E-ATX'})
    assert lvls(pack, big, {'board_form': 'itx'}, {'board_form': 'matx'}) == ['unknown', 'unknown']
    assert lvls(pack, R(1, 'Carcasa PC test'), {'board_form': 'itx'}) == ['unknown']


def test_psu_form(pack):
    atx = R(1, 'Sursa PC 750W ATX')
    sfx = R(1, 'Sursa PC 750W SFX')
    assert lvls(pack, atx, {'psu_form': 'sfx'}, {'psu_form': 'atx'}) == ['block', 'fits']
    assert lvls(pack, sfx, {'psu_form': 'atx'}, {'psu_form': 'sfx'}) == ['warn', 'fits']


def test_missing_value_is_unknown_never_block(pack):
    for t, host in [('Memorie 8GB', {'ram_type': 'DDR4', 'ram_form': 'dimm'}), ('Procesor test', {'cpu_socket': 'AM5'}),
                    ('Placa video test', {'gpu_max_mm': 300}), ('Sursa PC 500W', {'psu_form': 'sfx'})]:
        assert lvls(pack, R(1, t), host) == ['unknown'], t


# ---------------------------------------------------------------- round 2: read more, stay safe
@pytest.mark.parametrize('spec,desc,want', [
    ({'AMD AM4': 'Da', 'AMD AM5': 'Da', 'Intel LGA 1700': 'Da', 'Intel LGA 1200': 'Nu'}, '', {'AM4', 'AM5', 'LGA1700'}),
    ({'Socket AM5': 'Da', 'LGA1851': 'Da'}, '', {'AM5', 'LGA1851'}),
    (None, 'Coolerul este compatibil cu Intel și AMD, pe socketurile AM4 și AM5.', {'AM4', 'AM5'}),
    (None, 'Cooler compatibil cu socketurile Intel și AMD 115X, 1200, 1700, 1851, AM4 și AM5.',
     {'LGA1151', 'LGA1150', 'LGA1155', 'LGA1156', 'LGA1200', 'LGA1700', 'LGA1851', 'AM4', 'AM5'}),
    (None, 'Compatibil Intel LGA1851/1700, dimensiuni mici.', {'LGA1851', 'LGA1700'}),
])
def test_r2_cooler_sockets_from_flags_and_sentences(pack, spec, desc, want):
    _, sp = _one(pack, 'Cooler procesor test', spec, desc)
    assert set(sp.get('cooler_sockets') or []) == want, sp


@pytest.mark.parametrize('desc', ['Pentru socket AM5 este necesar un kit de montare separat.',
                                  'Acest cooler nu este compatibil cu socket AM5.',
                                  'Compatibil cu LGA1700, dar nu și cu AM5.'])
def test_r2_a_socket_that_needs_a_kit_or_is_refused_is_not_listed(pack, desc):
    _, sp = _one(pack, 'Cooler procesor test', desc=desc)
    assert 'AM5' not in (sp.get('cooler_sockets') or []), sp


def test_r2_a_full_list_is_read_as_a_list(pack):
    """the reader must give the whole list, because the build takes the reader before an AI answer (which holds one value)"""
    _, sp = _one(pack, 'Carcasa PC test', desc='Placi de baza compatibile: E-ATX, ATX, Micro-ATX, Mini-ITX.')
    assert set(sp['case_boards']) == {'eatx', 'atx', 'matx', 'itx'}


@pytest.mark.parametrize('text,want', [
    ('Dimensiunile sunt 155 mm înălțime, 135 mm lățime și 120 mm adâncime.', 155),
    ('Inaltime=135 mm', 135),
    ('Înălțime cooler 158 mm', 158),
    ('dimensiuni cu ventilator: 133 (W) x 91 (L) x 158.5 (H) mm', 158.5),
    ('dimensiuni cu ventilator: 158mm(L) x 125mm(W) x 112mm(H)', None),
    ('dimensiuni cu ventilator: 165mm(L) x 161mm(W) x 150mm(H)', None),
    ('dimensiuni: 120 x 120 x 66 mm', None),
    ('Permite module RAM cu 42 mm înălțime.', None),
])
def test_r2_cooler_height_in_free_text(pack, text, want):
    _, sp = _one(pack, 'Cooler procesor test', desc=text)
    assert sp.get('cooler_height_mm') == want, sp


@pytest.mark.parametrize('title,spec,desc,want', [
    ('Memorie RAM test 16GB DDR3', None, 'Două module în format DIMM, 240 de pini.', 'dimm'),
    ('Memorie RAM test 16GB DDR5', None, 'Modelul folosește formatul 288-pin DIMM.', 'dimm'),
    ('Memorie RAM test 8GB DDR4', None, 'Memorie RAM desktop TEST - caracteristici principale', 'dimm'),
    ('Memorie RAM test 8GB DDR4', None, 'Alegerea potrivită pentru sisteme desktop de gaming.', 'dimm'),
    ('Memorie RAM test 8GB DDR4', None, 'Modul SO DIMM pentru calculatoare compacte.', 'sodimm'),
    ('Memorie RAM test 8GB DDR4', None, 'Format SO-DIMM, 260 pini.', 'sodimm'),
])
def test_r2_ram_form_from_the_description(pack, title, spec, desc, want):
    _, sp = _one(pack, title, spec, desc)
    assert sp.get('ram_form') == want, sp


@pytest.mark.parametrize('desc', ['Memorie ECC cu funcționare registrată.', 'Modul ECC REG pentru platforme dedicate.'])
def test_r2_registered_wording_is_read(pack, desc):
    _, sp = _one(pack, 'Memorie RAM test 16GB DDR4', desc=desc)
    assert sp.get('ram_buffer') == 'registered', sp


@pytest.mark.parametrize('spec,desc,want', [
    ({'Dimensiuni': '167.64 x 68.58 mm'}, '', 167.64),
    ({'Dimensiuni': '68.58 x 167.64 mm'}, '', None),
    (None, 'Lungime 304 mm', 304),
    (None, 'Placa are L=30.4 cm.', 304),
    (None, 'Card size L=170 W=121.3 H=36.4 mm', 170),
    (None, 'Board Size 168x122x40 mm', 168),
    (None, 'Package Dimensions: 340 x 200 x 80 mm', None),
    ({'Lungime': '420 mm'}, '', None),
    (None, 'Lungime 120 mm', None),
])
def test_r2_gpu_length_forms(pack, spec, desc, want):
    _, sp = _one(pack, 'Placa video RTX 4060 8GB', spec, desc)
    assert sp.get('gpu_length_mm') == want, sp


def test_r2_tfx_supply_against_an_atx_bay_is_unknown(pack):
    row = R(1, 'Sursa PC 300W', {'Tip': 'TFX'})
    _, sp = _one(pack, row['title'], row['spec'])
    assert sp.get('psu_form') == 'tfx' and lvls(pack, row, {'psu_form': 'atx'}) == ['unknown']


@pytest.mark.parametrize('title,not_role', [
    ('Cooler CPU low profile TEST AXP120 X67 ARGB 120 mm', ('aio_cooler',)),
    ('Cooler procesor low profile TEST 240', ('aio_cooler',)),
    ('Sursa industriala 24V 10A 240W', ('psu',)),
    ('Sursa de alimentare pe sina DIN 24V 120W', ('psu',)),
    ('TEST NVIDIA DGX Spark GB10 128GB AI Compute, 128 GB memory, 4TB storage', ('ram', 'ssd', 'gpu', 'cpu', 'motherboard')),
])
def test_r2_roles(pack, title, not_role):
    for cats in ((), ('Memorii',)):   # a shop category must not give a whole system a part role
        roles, _, _, _ = classify_role.classify_all([R(1, title, cats=cats)], pack)
        assert roles['1'] not in not_role, roles


def test_r2_m2_sata_iii_without_nvme_is_sata(pack):
    _, sp = _one(pack, 'SSD TEST 480GB M.2 SATA III 6Gb/s')
    assert sp.get('ssd_interface') == 'sata', sp


@pytest.mark.parametrize('title', ['SSD TEST Q5, 1TB, M2.2280', 'SSD TEST 1TB M.2.2280'])
def test_r2_m2_length_after_a_dot(pack, title):
    _, sp = _one(pack, title)
    assert sp.get('m2_length_mm') == 2280 or sp.get('m2_length_mm') == 80, sp


@pytest.mark.parametrize('key,value,want', [
    ('Lungime maximă a plăcii grafice', '410 mm', 410),
    ('Lungimea max. a plăcii grafice', '350 mm', 350),
    ('Placă VGA', '330 mm', 330),
    ('Lungimea maximă a plăcii grafice', 'Montare orizontală: 425 mm', 425),
    ('Lungimea maximă a plăcii grafice', 'Montare orizontală: 410 mm; montare verticală: 390 mm;', None),
    ('Detalii Lungime GPU', '40 cm', 400),
])
def test_r2_case_gpu_maximum_keys(pack, key, value, want):
    _, sp = _one(pack, 'Carcasa PC test', {key: value})
    assert sp.get('case_gpu_max_mm') == want, sp


@pytest.mark.parametrize('desc,want', [
    ('Suportă plăci grafice de înaltă performanță, de până la 425mm lungime.', 425),
    ('Card VGA (Lungime): 310 mm', 310),
    ('max. card VGA (lungime): 400 mm', 400),
    ('VGA support: 330 mm maximum length', 330),
    ('Placa video poate măsura până la 420 mm în lungime.', 420),
    ('GPU 420mm, PSU 225mm, CPU Cooler 170mm', 420),
    ('Suportă plăci video mari și radiatoare de până la 360 mm.', None),
    ('Suportă plăci video și surse de până la 200 mm lungime.', None),
])
def test_r2_case_gpu_maximum_in_text(pack, desc, want):
    _, sp = _one(pack, 'Carcasa PC test', desc=desc)
    assert sp.get('case_gpu_max_mm') == want, sp


@pytest.mark.parametrize('key', ['Înălțime maximă a coolerului pentru procesor', 'Înălțime maximă de răcire a procesorului',
                                 'Înălțime maximă răcire CPU', 'Înălțime maximă răcitor CPU', 'Max. Înălțimea de răcire CPU',
                                 'Înălțimea maximă a răcitorului procesorului', 'Înălțimea maximă a coolerului procesorului',
                                 'Înălțimea maximă a sistemului de răcire pentru procesor'])
def test_r2_case_cooler_maximum_keys(pack, key):
    _, sp = _one(pack, 'Carcasa PC test', {key: '160 mm'})
    assert sp.get('case_cooler_max_mm') == 160, sp


def test_r2_case_comma_list_gives_the_cooler_maximum(pack):
    _, sp = _one(pack, 'Carcasa PC test', desc='GPU 420mm, PSU 225mm, CPU Cooler 170mm')
    assert sp.get('case_cooler_max_mm') == 170, sp


@pytest.mark.parametrize('desc,want', [
    ('ABS M/B support: Mini-ITX, Micro-ATX, ATX PSU support: ATX', {'itx', 'matx', 'atx'}),
    ('Compatibilitate: Micro ATX, Mini ITX', {'matx', 'itx'}),
    ('SECC steel body, compatibila cu ATX/Micro-ATX, external SATA', {'atx', 'matx'}),
    ('compatibila cu Micro-ATX , 2 drive bay', {'matx'}),
    ('Format: ATX, Micro ATX, Extended ATX, Mini ITX', {'atx', 'matx', 'eatx', 'itx'}),
    ('Compatibilă cu surse ATX.', set()),
    ('Compatibilă cu ATX PSU.', set()),
    ('SECC Steel ATX Mid Tower, fara sursa', set()),
])
def test_r2_case_board_list_wordings(pack, desc, want):
    _, sp = _one(pack, 'Carcasa PC test', desc=desc)
    assert set(sp.get('case_boards') or []) == want, sp


def test_r2_a_long_socket_list_is_read_whole(pack):
    desc = 'Supported CPU Sockets: ' + ' '.join('Socket %s' % n for n in
           ('AM2', '1366', 'AM3', '1156', '1155', '2011', 'FM1', 'AM2+', 'AM3+', 'FM2', '1150', '1151', 'AM4', '2066', '1200', '1700', 'AM5', '1851'))
    _, sp = _one(pack, 'Cooler procesor test', desc=desc)
    assert {'AM4', 'AM5', 'LGA1700', 'LGA1851', 'LGA1200'} <= set(sp.get('cooler_sockets') or []), sp


def test_r2_a_refusal_before_the_list_drops_the_list(pack):
    _, sp = _one(pack, 'Cooler procesor test', desc='Nu este compatibil cu AM4. Socket: LGA1700, AM5.')
    assert not sp.get('cooler_sockets'), sp


def test_r2_a_psu_type_after_the_board_word_is_not_a_board(pack):
    _, sp = _one(pack, 'Carcasa PC test', desc='Compatibila cu placi de baza Micro-ATX si Mini-ITX. Sursa compatibila este de tip ATX.')
    assert set(sp.get('case_boards') or []) == {'matx', 'itx'}, sp


def test_r2_a_board_of_the_type_atx_is_still_a_board(pack):
    _, sp = _one(pack, 'Carcasa PC test', {'Placi de baza compatibile': 'Mini-ITX, Micro-ATX, de tip ATX'})
    assert 'atx' in (sp.get('case_boards') or []), sp


# ---------------------------------------------------------------- review round 1 fixes
UDIMM = 'Memorie 16GB DDR5 5600MHz DIMM unbuffered'
UNSTATED = 'Memorie 16GB DDR5 5600MHz DIMM'


def ram_hosts(*socks):
    return [{'cpu_socket': s, 'ram_type': 'DDR5', 'ram_form': 'dimm'} for s in socks]


def test_v1_unbuffered_memory_is_blocked_where_two_sources_say_so(pack):
    hosts = ram_hosts('sTR5', 'SP5', 'SP6', 'SP3', 'LGA4677')
    assert lvls(pack, R(1, UDIMM), *hosts) == ['block'] * 5
    assert lvls(pack, R(1, 'Memorie 16GB DDR5 ECC UDIMM'), *hosts) == ['block'] * 5


def test_v1_unbuffered_memory_is_a_warning_with_one_maker_source(pack):
    assert lvls(pack, R(1, UDIMM), *ram_hosts('LGA3647', 'LGA4189', 'LGA4710')) == ['warn'] * 3


def test_v1_unstated_memory_is_unknown_for_a_registered_socket(pack):
    hosts = ram_hosts('sTR5', 'SP5', 'SP6', 'SP3', 'LGA3647', 'LGA4189', 'LGA4677', 'LGA4710')
    assert lvls(pack, R(1, UNSTATED), *hosts) == ['unknown'] * 8


def test_v1_older_threadripper_and_desktop_keep_unbuffered_memory(pack):
    hosts = ram_hosts('TR4', 'sTRX4', 'sWRX8', 'AM5')
    assert lvls(pack, R(1, UDIMM), *hosts) == ['fits'] * 4
    assert lvls(pack, R(1, UNSTATED), *hosts) == ['fits'] * 4


def test_v1_registered_memory_has_no_desktop_warning_on_a_server_socket(pack):
    hosts = ram_hosts('sTR5', 'sWRX8', 'SP3', 'SP5', 'SP6', 'LGA3647', 'LGA4189', 'LGA4677', 'LGA4710')
    assert lvls(pack, R(1, 'Memorie 32GB DDR5 RDIMM ECC Registered'), *hosts) == ['fits'] * len(hosts)


@pytest.mark.parametrize('title,sock', [('Procesor AMD EPYC 8124P SP6', 'SP6'), ('Procesor Intel Xeon 6 6505P LGA4710', 'LGA4710')])
def test_v1_server_sockets_are_read(pack, title, sock):
    _, sp = _one(pack, title)
    assert sp.get('cpu_socket') == sock, sp


@pytest.mark.parametrize('title', ['Sursa PC Inter-Tech externa 120W ITX pentru seriile Q/E', 'Sursa externa 90W pentru mini PC',
                                   'PSU external power brick 120W', 'Sursa (alimentator extern) 19V 90W'])
def test_v2_an_external_brick_is_not_a_pc_supply(pack, title):
    role, _ = _one(pack, title, {'Tip': 'ATX'})
    assert role != 'psu', role


def test_v2_a_pc_supply_stays_a_supply(pack):
    assert _one(pack, 'Sursa PC 650W ATX cu comutator extern pentru ventilator')[0] == 'psu'


@pytest.mark.parametrize('spec,desc', [
    ({'Tip': 'SFX', 'Dimensiuni': '140(L) x 150(W) x 86(H)mm'}, ''),
    ({'Tip': 'SFX'}, 'Cu dimensiuni de 140 x 150 x 86 mm, sursa se potriveste in carcase.'),
    ({'Tip': 'ATX', 'Dimensiuni': '125 x 63.5 x 100 mm'}, ''),
    ({'Tip': 'SFX', 'Dimensiuni (mm)': '150 x 140 x 86'}, ''),
])
def test_v3_a_size_against_the_form_word_is_unknown(pack, spec, desc):
    _, sp = _one(pack, 'Sursa PC 800W', spec, desc)
    assert not sp.get('psu_form'), sp


@pytest.mark.parametrize('spec,want', [
    ({'Tip': 'ATX', 'Dimensiuni': '150 x 86 x 140 mm'}, 'atx'),
    ({'Tip': 'SFX', 'Dimensiuni': '100 x 125 x 63,5 mm'}, 'sfx'),
    ({'Tip': 'SFX-L', 'Dimensiuni': '130 x 125 x 63.5 mm'}, 'sfx-l'),
    ({'Tip': 'ATX', 'Dimensiuni': '150 x 140 x 85 mm'}, 'atx'),
])
def test_v3_a_size_that_agrees_keeps_the_form(pack, spec, want):
    _, sp = _one(pack, 'Sursa PC 800W', spec)
    assert sp.get('psu_form') == want, sp


EATX = {'board_form': 'eatx'}


@pytest.mark.parametrize('boards', ['eATX (pana la 285 mm), ATX, Micro-ATX', 'E-ATX (pana la 280mm fara GPU bracket), ATX, ITX',
                                    'E-ATX (max 285 mm)/ ATX/ Micro ATX', 'E-ATX (305 x 277 mm), ATX'])
def test_v4_e_atx_with_a_width_limit_is_a_warning(pack, boards):
    row = R(1, 'Carcasa PC test', {'Placi de baza compatibile': boards})
    assert lvls(pack, row, EATX) == ['warn']


@pytest.mark.parametrize('boards', ['E-ATX, ATX, Micro-ATX', 'E-ATX (305 x 330 mm), ATX', 'E-ATX, Lungime Maxima Placa Video: 280mm'])
def test_v4_plain_e_atx_still_fits(pack, boards):
    row = R(1, 'Carcasa PC test', {'Placi de baza compatibile': boards})
    assert lvls(pack, row, EATX) == ['fits']


def test_v4_a_smaller_board_under_a_limited_e_atx_is_not_blocked(pack):
    row = R(1, 'Carcasa PC test', {'Placi de baza compatibile': 'E-ATX (pana la 285 mm)'})
    assert lvls(pack, row, {'board_form': 'atx'}) == ['unknown']


def test_v4_e_atx_in_the_title_is_never_blocked(pack):
    row = R(1, 'Carcasa HAVN HS 420 Midi-Tower E-ATX', {'Placi de baza compatibile': 'ATX, Micro-ATX, Mini-ITX'})
    assert lvls(pack, row, EATX) == ['unknown']


def gpu_hosts(*mm):
    return [{'gpu_length_mm': x} for x in mm]


@pytest.mark.parametrize('spec,desc,lo,hi', [
    ({}, 'lungime maxima placa video: 230mm (cu hard disk instalat) sau 330mm (fara hard disk instalat)', 230, 330),
    ({}, 'lungime maxima placa video: 310mm (cu cusca rezervor) sau 410mm (fara cusca rezervor)', 310, 410),
    ({'Lungime video GPU': '400 mm (fara capac de alimentare)'}, 'Poate gazdui placi grafice de pana la 280mm (sau 400mm fara capacul sursei).', 280, 400),
    ({'Lungime video GPU': '270 mm (Max)', 'Detalii Lungime GPU': '410mm (fara HDD Cage)'}, '', 270, 410),
])
def test_v5_two_gpu_limits(pack, spec, desc, lo, hi):
    row = R(1, 'Carcasa PC test', spec, desc)
    assert lvls(pack, row, *gpu_hosts(lo, lo + 10, hi, hi + 1)) == ['fits', 'warn', 'warn', 'block']


def test_v5_one_gpu_limit_is_unchanged(pack):
    row = R(1, 'Carcasa PC test', {'Lungime video GPU': '270 mm (Max)'})
    assert lvls(pack, row, *gpu_hosts(270, 271)) == ['fits', 'block']


def test_v6_a_socket_against_the_processor_family_is_unknown(pack):
    _, sp = _one(pack, 'Procesor server Intel Xeon 6, 6505P (12C/24T) 2.2GHz, Socket LGA1700, Tray')
    assert not sp.get('cpu_socket'), sp


@pytest.mark.parametrize('title,sock', [('Procesor server Intel Xeon 6, 6505P, Socket LGA4710', 'LGA4710'),
                                        ('Procesor Intel Xeon 6369P, LGA1700', 'LGA1700'), ('Procesor Intel Xeon E-2434 LGA1700', 'LGA1700')])
def test_v6_an_agreeing_socket_is_kept(pack, title, sock):
    _, sp = _one(pack, title)
    assert sp.get('cpu_socket') == sock, sp


def test_v7_a_number_slot_names_its_unit_once(pack):
    slots = make_config.infer_slots(pack)
    for n, s in slots.items():
        assert s['label'].count('(mm)') <= 1, (n, s['label'])


def test_v7_a_select_slot_keeps_no_lowercased_acronym_list(pack):
    assert 'ATX' not in make_config.infer_slots(pack)['psu_form']['label']   # the options carry the names; `say` lowercases the label


def test_v7_interface_warnings_claim_no_more_than_the_source(pack):
    text = json.dumps(rules_of(pack), ensure_ascii=False)
    assert 'Nu va fi văzut' not in text


# ---------------------------------------------------------------- review round 2 fixes
def cooler_hosts(*mm):
    return [{'cooler_height_mm': n} for n in mm]


@pytest.mark.parametrize('spec,desc,lo,hi', [
    # the limit and its condition in two cells
    ({'Lungime video GPU': '440 mm (Max)', 'Detalii Lungime GPU': '300(with Water Pump)'}, '', 300, 440),
    ({'Lungime video GPU': '360 mm (Max)', 'Detalii Lungime GPU': '330mm (with front fan)'}, '', 330, 360),
    # the larger limit written first
    ({'Lungimea maximă a plăcii grafice': 'Montare orizontală: 410 mm; montare verticală: 390 mm;'}, '', 390, 410),
    ({'Lungime video GPU': '390 mm (Max)', 'Detalii Lungime GPU': '390mm (fara radiator) sau 360mm (cu radiator)'}, '', 360, 390),
])
def test_w1_a_second_gpu_limit_in_any_place_warns_between(pack, spec, desc, lo, hi):
    row = R(1, 'Carcasa PC Nume ZX460', spec, desc)
    assert lvls(pack, row, *gpu_hosts(lo, lo + 4, hi, hi + 1)) == ['fits', 'warn', 'warn', 'block']


@pytest.mark.parametrize('desc,lo', [
    ('GPU maxim 320 mm (cu radiator).', 320),
    ('Carcasa Nume ZX460 primește plăci video de maxim 345 mm (cu ventilatoare frontale).', 345),
])
def test_w1_a_conditional_limit_in_the_text_holds_back_a_longer_card(pack, desc, lo):
    row = R(1, 'Carcasa PC Nume ZX460', {'Lungime video GPU': '420 mm (Max)'}, desc)
    got = lvls(pack, row, *gpu_hosts(lo, lo + 4, 420))
    assert got[0] != 'block' and got[1:] == ['warn', 'warn'], got


def test_w1_the_larger_limit_first_in_the_text_never_passes_a_longer_card(pack):
    # the second sentence names two things, so the text reader drops it: no warning is possible, but no plain fit either
    desc = ('Carcasa Nume ZX460 găzduiește o placă grafică cu o lungime de până la 400 mm. | Carcasa Nume ZX460 vă permite să instalați '
            'o placă grafică de până la 400 mm pe orizontală sau până la 385 mm pe verticală.')
    got = lvls(pack, R(1, 'Carcasa PC Nume ZX460', {}, desc), *gpu_hosts(389, 399))
    assert 'fits' not in got and 'block' not in got, got


def test_w2_a_conditional_limit_alone_never_passes_a_longer_card(pack):
    row = R(1, 'Carcasa PC test', {'Detalii Lungime GPU': '300(with Water Pump)'})
    assert lvls(pack, row, *gpu_hosts(304))[0] != 'fits'


@pytest.mark.parametrize('spec,desc', [
    ({'Inaltime cooler CPU': '170 mm (cu ventilator lateral: 150 mm)'}, 'Înălțimea maximă a coolerului: 150 mm (cu radiator) sau 170 mm (fără radiator).'),
    ({'Inaltime cooler CPU': '170 mm (fără radiator) sau 150 mm (cu radiator)'}, ''),
])
def test_w3_two_cooler_maxima_warn_between(pack, spec, desc):
    row = R(1, 'Carcasa PC Nume ZX460', spec, desc)
    assert lvls(pack, row, *cooler_hosts(150, 160, 170, 171)) == ['fits', 'warn', 'warn', 'block']


def test_w3_two_cooler_maxima_larger_first_in_the_text_never_fit_between(pack):
    row = R(1, 'Carcasa PC Nume ZX460', {}, 'Înălțime cooler CPU 170 mm sau 150 mm (cu ventilator lateral).')
    assert lvls(pack, row, *cooler_hosts(160))[0] != 'fits'


def test_w4_the_case_takes_boards_not_the_page(pack):
    msgs = [c['msg'] for r in rules_of(pack) for c in r.get('cases') or []]
    assert not [m for m in msgs if 'pagina primește' in m]


def test_w5_udimm_with_262_pins_has_an_unknown_form(pack):
    _, sp = _one(pack, 'Memorie Lexar 16GB DDR5 5600MHz UDIMM 262 PIN')
    assert not sp.get('ram_form'), sp


def test_x1_a_case_of_another_thing_is_not_a_pc_case(pack):
    """shops write «carcasă» for a display, a camera, an earphone or a detector housing, «procesor» for a sound or a TV chip"""
    other = ['Carcasa LCD de Interior, 43", max.25 kg, alb', 'Carcasa de exterior de perete M5, diagonala 46', 'Carcasa Totem de Interior, 55", negru',
             'Carcasa transponder pentru montajul aparent', 'Carcasă suspendată pentru display 49″', 'Carcasa AirPods Pro 3, Fibra de Aramida',
             'Carcasa Point-and-Shoot GoPro', 'Carcasa Scufundari, Waterproof', 'Carcasa protectie anti-ploaie pentru camera Dome', 'Carcasa Aplicabila Pentru Panou LED 60x60cm',
             'Carcasă LaserPecker Class 1 Safety', 'Procesor TV STV2216', 'Procesor Audio HDMI2.0 4K@60Hz', 'Placa video Gigabyte Z890 D PLUS']
    keep = {'Carcasa Deepcool CC560 Mesh V2, LCD, Negru': 'pc_case', 'Carcasa Middle Tower cu ecran LCD, geam lateral': 'pc_case', 'Procesor AMD Ryzen 5 9600X': 'cpu',
            'Placa video ACER Nitro INTEL B570 10G OC': 'gpu', 'Placa video ASUS PRIME RX9070': 'gpu'}
    roles, _, _, _ = classify_role.classify_all([R(i, t) for i, t in enumerate(other + list(keep))], pack)
    got = {t: roles[str(i)] for i, t in enumerate(other + list(keep))}
    assert {t: got[t] for t in other if got[t] not in ('uncertain', 'drop')} == {}
    assert {t: got[t] for t in keep if got[t] != keep[t]} == {}


def test_x2_compatible_boards_key_without_de(pack):
    rows = [R(1, 'Carcasa Middle Tower Alfa', {'Placi baza compatibile': 'ATX, mATX, mITX'})]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    assert sorted(_val(mapped['1']['sp']['case_boards'])) == ['atx', 'itx', 'matx']


# ---------------------------------------------------------------- review round 3 fixes
def test_h2_a_drive_that_is_not_m2_has_no_missing_m2_length(pack, tmp_path):
    """a 2.5 inch, mSATA or U.2 drive has no M.2 length: the port is not applicable; a drive of unknown form stays counted"""
    from portmatch.build import export_data, run_auto
    from portmatch.market import gap
    titles = ['SSD 480GB SATA-III 2.5 inch', 'SSD 64GB mSATA', 'SSD 2TB PCIe U.2', 'SSD Nume 1TB', 'SSD 1TB M.2 NVMe']
    raw = tmp_path / 'raw_in'
    raw.mkdir()
    (raw / 'products.jsonl').write_text(''.join(json.dumps(dict(R(i, t), price=100, img='https://shop.example.test/a.jpg')) + '\n'
                                                for i, t in enumerate(titles)), encoding='utf-8', newline='\n')
    run_auto.run(raw, tmp_path / 'out', MARKET, allow_missing_img=True)
    out = export_data.build(tmp_path / 'out', write=False)
    got = {p['title']: p['ports']['m2_length_mm']['source'] for p in out['products']['products']}
    assert got == dict(zip(titles, ['not_applicable'] * 3 + ['missing'] * 2))
    assert gap.shop_counts(out['products']['products'], fit_ports(pack))['m2_length_mm'] == [2, 2]


@pytest.mark.parametrize('desc,lo,hi', [
    ('Supports graphic card up to 350mm in length with one HDD mountedSupports graphic card up to 210mm in length with two/three HDD mounted', 210, 350),
    ('Placa video: 350 mm (cu 1 HDD)210 mm (cu 2-3 HDD)', 210, 350),
    ('lungime maxima placa video: 294mm (cu cusca hard disk montata) sau 406.5mm (fara cusca hard disk montata)', 294, 406.5),
    ('lungime maxima placa video: 305mm (fara ventilator intern instalat) sau 280mm (cu ventilator intern instalat)', 280, 305),
    ('lungime maxima placa video: 364mm (fara radiator intern instalat) sau 334mm (cu radiator intern instalat)', 334, 364),
])
def test_h3_h4_m2_two_gpu_limits_in_the_text(pack, desc, lo, hi):
    row = R(1, 'Carcasa PC Nume ZX460', {}, desc)
    assert lvls(pack, row, *gpu_hosts(lo, lo + 4, hi, hi + 1)) == ['fits', 'warn', 'warn', 'block']


def test_m2_two_cooler_maxima_larger_first_in_the_text(pack):
    row = R(1, 'Carcasa PC Nume ZX460', {}, 'inaltime maxima cooler procesor: 170mm (fara ventilator) sau 150mm (cu ventilator)')
    assert lvls(pack, row, *cooler_hosts(150, 160, 171)) == ['fits', 'warn', 'block']


@pytest.mark.parametrize('title', ['Tub rigid racire apa Nume 13mm', 'Conector racire lichida Nume 0R40', 'Fiting racire lichida Nume CL-W097',
                                   'Fitting water cooling Nume G1/4', 'Furtun racire lichida Nume 10/16'])
def test_m1_custom_loop_parts_are_no_cooler(pack, title):
    assert _one(pack, title)[0] not in ('aio_cooler', 'cpu_cooler'), title


def test_l2_a_supply_rated_in_amperes_is_no_pc_supply(pack):
    for t in ('SURSA ALIMENTARE 5A CARCASA METAL', 'Sursa alimentare 12v - 5a'):
        assert _one(pack, t)[0] != 'psu', t
    assert _one(pack, 'Sursa alimentare 750W Nume ATX')[0] == 'psu'


def test_l3_serial_ata_is_sata(pack):
    assert _one(pack, 'SSD 2TB 2.5 inch', {'Interface': 'Serial ATA III'})[1].get('ssd_interface') == 'sata'


def test_l3_nvme_answered_no_is_not_nvme(pack):
    _, sp = _one(pack, 'SSD 4TB SATA III', {'Interface': 'Serial ATA III'}, 'Interfata SATA-III. Suport NVMe Nu. Capacitate 4 TB.')
    assert sp.get('ssd_interface') == 'sata', sp


def test_a_part_of_a_phone_a_console_or_a_macbook_is_not_a_pc_part(pack):
    other = ['Carcasa Mijloc Mid-Frame Samsung Galaxy S23 Plus 5G (Phantom Black)', 'Carcasa Mijloc Google Pixel 9 Pro XL Original', 'Carcasa Spate Sticla Motorola Moto G50',
             'Carcasa Samsung  Galaxy Watch 6 Classic (43mm)', 'Carcasa Laterala PS5 Top & Bottom', 'Carcasa Consola (Shell) PlayStation 5 Slim (Blue)', 'Carcasa Superioara Cu Tastatura MacBook 12" A1534',
             'Sursa alimentare ADP-160ER Playstation 4 Slim (PS4)', 'Sursa Alimentare Xbox One S N15-120P1A OEM', 'SSD Apollo S1 NVMe PCIe 512GB pentru MacBook Air 11" A1370']
    keep = {'SSD Seagate Game Drive pentru PS5, 2TB, M.2 2280': 'ssd', 'SSD Apollo 2.5" SATA III 128GB 3D TLC NAND pentru Laptop si PC': 'ssd', 'Sursa Corsair RM750x 750W ATX': 'psu',
            'Carcasa Deepcool CC560 Mesh V2, Negru': 'pc_case'}
    roles, _, _, _ = classify_role.classify_all([R(i, t) for i, t in enumerate(other + list(keep))], pack)
    got = {t: roles[str(i)] for i, t in enumerate(other + list(keep))}
    assert {t: got[t] for t in other if got[t] not in ('uncertain', 'drop')} == {}
    assert {t: got[t] for t in keep if got[t] != keep[t]} == {}


def test_the_sockets_of_both_makers_are_read_from_the_spec_table(pack):
    """a table with one row for Intel and one for AMD is newer than an old sentence in the description"""
    _, sp = _one(pack, 'Cooler CPU Aer X15', {'Soket Intel': 'LGA 1200, LGA 1700, LGA1851', 'Soket AMD': 'AM4, AM5'}, 'Compatibil cu socket AM2, LGA775.')
    assert {'AM4', 'AM5', 'LGA1200', 'LGA1700', 'LGA1851'} <= set(sp['cooler_sockets']), sp
