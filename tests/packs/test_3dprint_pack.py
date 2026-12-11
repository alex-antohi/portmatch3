"""The 3dprint market pack (knowledge/3dprint: FDM 3D printing, ported from the v1 pack `3dprint` plus new research): it loads, it
validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two independent domains (one a printer or
filament maker); every port has a unit or an enum and a Romanian label; every role is in the catalogue and in the scope; the shop
words map to ports; and the engine gives the expected verdicts on invented rows."""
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

MARKET = '3dprint'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
V1_RULES = ['tech', 'model', 'thr', 'fil', 'excl_page', 'nozd_excl', 'kit_model', 'nozmat', 'nozd', 'encl', 'mstd_nozzle', 'req_nozzle',
            'req_bed', 'req_chamber', 'encl_parts', 'size_plate', 'size_volume']   # the 17 engine rules of the v1 pack
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'help.prusa3d.com', 'ultimaker.com', 'iso.org', 'www.iso.org'}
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
    assert slots['hotend_max_c']['type'] == 'number' and slots['filament_dia_mm']['type'] == 'select' and slots['nozzle_family']['type'] == 'select'


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'filament_dia_mm', 'nozzle_family', 'print_temp_c', 'bed_temp_c', 'resin_nm', 'material', 'abrasive'} <= set(fp)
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
    R(1, 'Filament PLA 1.75mm 1kg negru', ['Filamente 3D'], {'Temperatura duzei': '190-220 °C', 'Temperatura patului': '50-60 °C'}),
    R(2, 'Filament PETG 2.85mm 750g', ['Filamente 3D'], {}),
    R(3, 'Filament ABS 1.75 mm', [], {'Temperatura de printare': '230-250 °C', 'Temperatura pat': '90-110 °C'}),
    R(4, 'Filament PETG-CF 1.75mm', [], {}, 'Duza din oțel călit este obligatorie pentru acest filament.'),
    R(5, 'Rășină standard 405nm 1kg gri', ['Rasini'], {}),
    R(6, 'Duză E3D V6 0.4mm alamă', [], {}),
    R(7, 'Duză MK8 0.4 mm', [], {}),
    R(8, 'Hotend complet Revo Six', [], {}),
    R(9, 'Placă PEI texturată 235x235 mm', [], {}),
    R(10, 'Ventilator hotend 4010 24V', [], {}),
    R(11, 'Uscător filament dublu', [], {}),
    R(12, 'Imprimantă 3D FDM 220x220x250', [], {}),
    R(13, 'Filament PLA Glow 1.75mm', [], {}),
    R(14, 'Filament PLA Wood 1.75mm', [], {}, 'Recomandăm o duză de minim 0,6 mm.'),
    R(15, 'Filament Nylon PA12 1.75mm', [], {}),
    R(16, 'Filament PLA', ['Filamente 3D'], {}),
]
WANT_ROLES = ['filament', 'filament', 'filament', 'filament', 'print_resin', 'print_nozzle', 'print_nozzle', 'hotend', 'build_plate',
              'printer_part', 'filament_dryer', 'printer_3d', 'filament', 'filament', 'filament', 'filament']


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
    assert sp['1']['filament_dia_mm'] == '1.75' and sp['1']['material'] == 'PLA' and sp['1']['spool_g'] == 1000
    assert sp['1']['print_temp_c']['lo'] == 190 and sp['1']['bed_temp_c']['lo'] == 50   # the bed line is never read as the print temperature
    assert sp['2'] == {'filament_dia_mm': '2.85', 'material': 'PETG', 'spool_g': 750}
    assert sp['3']['print_temp_c']['lo'] == 230 and sp['3']['bed_temp_c']['lo'] == 90 and sp['3']['material'] == 'ABS'
    assert sp['4']['abrasive'] == 'yes' and sp['4']['hardened_required']['k'] == 'yes' and sp['4']['material'] == 'PETG'
    assert sp['5']['resin_nm'] == '405'
    assert sp['6'] == {'nozzle_family': 'e3d_v6', 'nozzle_mm': 0.4} and sp['7']['nozzle_family'] == 'mk8'
    assert sp['8'] == {} and sp['9'] == {}
    assert sp['13']['abrasive'] == 'yes' and 'hardened_required' not in sp['13']   # glow wears brass; the page did not say «obligatoriu»
    assert sp['14']['min_nozzle_mm'] == 0.6
    assert sp['15']['material'] == 'PA'
    assert sp['16'] == {'material': 'PLA'}   # never a value the page does not give


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
V6, UM, NX = ('Imprimantă FDM 1,75 mm, duză V6 din alamă de 0,4 mm, fără incintă', 'Imprimantă FDM 2,85 mm, duză până la 280 °C',
              'Imprimantă FDM 1,75 mm cu Nextruder, duză din oțel călit, cu incintă')
SMALL, HOT, RESIN = ('Imprimantă FDM 1,75 mm, duză de 0,25 mm până la 240 °C, pat până la 60 °C',
                     'Imprimantă FDM 1,75 mm, duză până la 300 °C, pat până la 110 °C', 'Imprimantă cu rășină 405 nm')
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', V6, {}, 'fits', None),
    ('1', UM, {}, 'block', 'filament'),                 # 1,75 mm filament on a 2,85 mm printer
    ('1', HOT, {}, 'fits', None),
    ('1', RESIN, {}, 'block', 'tech'),                  # filament on a resin printer
    ('2', UM, {}, 'fits', None),
    ('2', V6, {}, 'block', 'filament'),
    ('3', V6, {}, 'warn', 'enclosure'),                 # ABS without an enclosure: a warning, never a block
    ('3', NX, {}, 'fits', None),
    ('3', SMALL, {}, 'block', 'bed_temp'),              # the page asks 90-110 °C, the bed reaches 60 °C
    ('3', {}, {'print_tech': 'fdm', 'filament_dia_mm': '1.75', 'hotend_max_c': 220}, 'block', 'hotend_temp'),
    ('4', V6, {}, 'block', 'nozzle_wear'),              # the page says the hardened nozzle is required, the nozzle is brass
    ('4', NX, {}, 'fits', None),
    ('4', HOT, {}, 'unknown', 'nozzle_wear'),           # nozzle material not given
    ('5', RESIN, {}, 'fits', None),
    ('5', V6, {}, 'block', 'tech'),
    ('5', {}, {'print_tech': 'resin', 'resin_nm': '385'}, 'warn', 'wavelength'),
    ('6', V6, {}, 'fits', None),
    ('6', NX, {}, 'warn', 'nozzle'),                    # one maker source: a warning until a second one is read
    ('7', V6, {}, 'warn', 'nozzle'),
    ('8', V6, {}, 'unknown', 'model'),
    ('9', V6, {}, 'unknown', 'model'),
    ('10', V6, {}, 'unknown', 'model'),
    ('13', V6, {}, 'warn', 'nozzle_wear'),              # abrasive filament on a brass nozzle: warning
    ('13', NX, {}, 'fits', None),
    ('14', V6, {}, 'block', 'nozzle_size'),             # the page asks a 0,6 mm nozzle at least
    ('14', NX, {}, 'fits', None),
    ('16', V6, {}, 'unknown', 'filament'),              # no diameter on the page: never «nu se potrivește»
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
