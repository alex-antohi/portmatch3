"""The carbulbs market pack (knowledge/carbulbs: car light bulbs, the bulb part of the v1 pack `auto` plus new research): it loads, it
validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two independent domains (one a lamp maker
or a standard body); every port has a unit or an enum and a Romanian label; every role is in the catalogue and in the scope; the shop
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

MARKET = 'carbulbs'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'www.hella.com', 'osram.com', 'osram.co.uk', 'unece.org', 'www.unece.org', 'iec.ch', 'www.iec.ch'}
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
    """a link is a lamp maker, a standard body or Wikipedia; a shop page would be an invented *.example.test host"""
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
    assert slots['power_w']['type'] == 'number' and slots['bulb_category']['type'] == 'select' and slots['voltage_v']['type'] == 'select'


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'bulb_category', 'voltage_v', 'power_w', 'canbus'} <= set(fp)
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
    for rid in [r['id'] for r in rules_of(load_pack(MARKET))] + ['bulb_base']:   # bulb_base: the one v1 bulb rule
        assert '`%s`' % rid in dec, rid


# ---------------------------------------------------------------- shop rows (invented)
def R(i, t, cats, spec, desc=''):
    return {'id': str(i), 'title': t, 'categories': cats, 'spec': spec, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


ROWS = [
    R(1, 'Bec auto H7 12V 55W PX26d', ['Becuri auto'], {}),
    R(2, 'Bec H4 12V 60/55W P43t', ['Becuri auto'], {}),
    R(3, 'Bec H7 24V 70W', ['Becuri auto'], {}),
    R(4, 'Set 2 becuri LED H7 CANBUS 6000K 20W', ['Becuri LED'], {'Tensiune': '12V/24V'}),
    R(5, 'Bec LED W5W T10 fara canbus', [], {'Tensiune': '12 V'}),
    R(6, 'Bec xenon D2S 35W', ['Becuri xenon'], {}),
    R(7, 'Kit xenon H7 6000K 35W', [], {}),
    R(8, 'Bec PY21W 12V 21W portocaliu', [], {}),
    R(9, 'Decodor CANBUS pentru LED H7', [], {}),
    R(10, 'Adaptor bec LED H7 pentru Golf 7', [], {}),
    R(11, 'Bec H11 12V 100W off-road', ['Becuri auto'], {}),
    R(12, 'Bec W5W 12V 5W', ['Becuri auto'], {}),
    R(13, 'Bec D3S 35W', [], {}),
    R(14, 'Bec auto halogen', ['Becuri auto'], {}),
]
WANT_ROLES = ['car_bulb', 'car_bulb', 'car_bulb', 'led_car_bulb', 'led_car_bulb', 'xenon_bulb', 'hid_kit', 'car_bulb', 'canbus_decoder',
              'car_part', 'car_bulb', 'car_bulb', 'xenon_bulb', 'car_bulb']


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
    assert sp['1'] == {'bulb_category': 'H7', 'voltage_v': '12', 'power_w': 55}
    assert sp['2'] == {'bulb_category': 'H4', 'voltage_v': '12', 'power_w': 60}
    assert sp['3']['voltage_v'] == '24'
    assert sp['4'] == {'bulb_category': 'H7', 'voltage_v': 'both', 'power_w': 20, 'canbus': 'yes'}
    assert sp['5']['canbus'] == 'no' and sp['5']['bulb_category'] == 'W5W'
    assert sp['6'] == {'bulb_category': 'D2S'}
    assert sp['8']['bulb_category'] == 'PY21W'
    assert sp['11']['road_use'] == 'offroad'
    assert sp['14'] == {}   # never a value the page does not give


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
H7, H4, TRUCK = 'Far cu halogen H7, 12 V, 55 W', 'Far cu halogen H4, 12 V, 60/55 W', 'Camion: far H7, 24 V, 70 W'
D2S, D3S = 'Far xenon D2S', 'Far xenon D3S'
PY, W5, STOP = 'Semnalizare PY21W, 12 V, mașină cu CAN-bus', 'Lumini de poziție W5W, 12 V, mașină cu CAN-bus', 'Stop P21/5W, 12 V, fără CAN-bus'
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', H7, {}, 'fits', None),
    ('1', H4, {}, 'block', 'category'),
    ('1', TRUCK, {}, 'block', 'voltage'),              # a 12 V bulb in a 24 V truck
    ('3', H7, {}, 'block', 'voltage'),                 # the v1 tester case: a 24 V bulb in a 12 V car
    ('3', TRUCK, {}, 'fits', None),
    ('3', {}, {'bulb_category': 'H7'}, 'warn', 'voltage'),   # voltage not given: a 24 V bulb is a warning
    ('2', H4, {}, 'fits', None),
    ('4', H7, {'canbus': 'yes'}, 'warn', 'approval'),  # LED in a halogen headlamp: legal only per car model
    ('4', TRUCK, {}, 'warn', 'approval'),              # 12/24 V fits the truck; the approval warning stays
    ('5', W5, {}, 'warn', 'canbus'),                   # the page says «fără canbus», the car checks its bulbs
    ('5', STOP, {}, 'block', 'category'),
    ('6', D2S, {}, 'fits', None),
    ('6', D3S, {}, 'block', 'category'),               # D2 and D3 are not interchangeable
    ('6', H7, {}, 'block', 'category'),
    ('6', {}, {'bulb_category': 'D2S', 'light_source': 'halogen'}, 'block', 'light_source'),
    ('7', H7, {}, 'warn', 'approval'),
    ('8', PY, {}, 'fits', None),
    ('8', STOP, {}, 'block', 'category'),
    ('9', W5, {}, 'unknown', 'canbus'),
    ('9', STOP, {}, 'warn', 'canbus'),
    ('10', H7, {}, 'unknown', 'model'),
    ('11', {}, {'bulb_category': 'H11', 'voltage_v': '12', 'power_w': 55}, 'warn', 'road'),
    ('12', W5, {}, 'fits', None),
    ('14', H7, {}, 'unknown', 'category'),             # no category on the page: never «nu se potrivește»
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
        assert not [x for x in empty if x['lvl'] == 'block']   # an empty host never blocks a bulb


# ---------------------------------------------------------------- round 2 (the AI answers of 11 real shops, 2026-12-11): invented rows
def _read(title, spec=None, desc='', role='led_car_bulb', pack=None):
    pack = pack or load_pack(MARKET)
    row = R(900, title, [], spec or {}, desc)
    sp, _, _, _ = map_attrs.map_row(row, role, pack['attr_synonyms'], pack.get('other_nouns'))
    return {a: _val(v) for a, v in sp.items() if not a.endswith('_q')}


@pytest.mark.parametrize('title,want', [
    ('Bec LED W5W/T10/501 alb', 'W5W'),           # the code next to a slash; T10 and 501 are no ECE category
    ('Bec LED T10/W5W alb', 'W5W'),
    ('Bec PY21W/BAU15S portocaliu', 'PY21W'),
    ('Bec LED C5W/Sofit 36mm', 'C5W'),
    ('Bec W21W/5W alb', 'W21/5W'),                # «W21W/5W» is the two-filament W21/5W, never W21W
    ('Bec P21W/5W stop', 'P21/5W'),               # «P21W/5W» is P21/5W, never P21W
    ('Bec P21/5W BAY15d', 'P21/5W'),
    ('Bec WY16W portocaliu', 'WY16W'),
    ('Bec W16W marsarier', 'W16W'),
    ('Bec PW24W semnalizare', 'PW24W'),
    ('Bec PWY24W semnalizare', 'PWY24W'),
    ('Bec PY24W semnalizare', 'PY24W'),
])
def test_round2_category_codes(pack, title, want):
    assert _read(title, role='car_bulb', pack=pack).get('bulb_category') == want


@pytest.mark.parametrize('title', [
    'Kit LED H4/H7 universal',      # two categories = unknown (N4), never the first one
    'Bec LED T10 alb',              # a shape (N2)
    'Bec H10W 10W BA9s',            # H10W: a maker writes BA9s, ECE H10W/1 is BAU9s (decisions N5): unknown
    'Bec P21W/4W',                  # P21/4W is not in the enum: unknown, never P21W
])
def test_round2_category_stays_unknown(pack, title):
    assert 'bulb_category' not in _read(title, role='car_bulb', pack=pack)


@pytest.mark.parametrize('text,want', [
    ('12V - 32V', 'both'), ('8-48V', 'both'), ('9-36V', 'both'), ('9-60V', 'both'), ('12-28V', 'both'), ('12-38 V', 'both'),
    ('DC 9-36V', 'both'), ('9V-32V', 'both'), ('12V/24V', 'both'), ('10-30V', 'both'),
    ('9-16V', '12'), ('9-18V', '12'), ('9-22 V', '12'), ('12-18V', '12'), ('DC 12V', '12'), ('12V DC', '12'), ('12VDC', '12'),
    ('12 V', '12'), ('24V', '24'), ('24V DC', '24'),
])
def test_round2_voltage_forms(pack, text, want):
    assert _read('Bec LED H7', {'Tensiune': text}, pack=pack).get('voltage_v') == want
    assert _read('Bec LED H7 %s' % text, pack=pack).get('voltage_v') == want


@pytest.mark.parametrize('text', ['9-16', '12-28', '8-48'])
def test_round2_voltage_bare_spec_range(pack, text):
    want = '12' if text == '9-16' else 'both'
    assert _read('Bec LED H7', {'Tensiune': text}, pack=pack).get('voltage_v') == want


@pytest.mark.parametrize('title', [
    'Bec H7 12V/55W',               # «/55W» is the power: still 12 V
    'Bec H7 12V 55W',
])
def test_round2_voltage_not_lost(pack, title):
    assert _read(title, role='car_bulb', pack=pack).get('voltage_v') == '12'


@pytest.mark.parametrize('title', [
    'Bec LED H7 18-32V',            # covers 24, not 12: not read (unknown), never «24» alone and never «both»
    'Bec LED H7 9-80V',             # an upper bound past 60 V: not read
])
def test_round2_voltage_odd_ranges_unknown(pack, title):
    assert 'voltage_v' not in _read(title, pack=pack)


@pytest.mark.parametrize('title,spec,want', [
    ('Bec LED H7 55W/bec', {}, 55),
    ('Bec P21W 10W / 24V', {}, 10),                 # watts, then the voltage: not a ratio
    ('Bec H4 60/55W', {}, 60),
    ('Bec H4 60W/55W', {}, 60),
    ('Bec LED H7', {'Putere': '25W/bec'}, 25),
])
def test_round2_power_forms(pack, title, spec, want):
    assert _read(title, spec, role='car_bulb', pack=pack).get('power_w') == want


@pytest.mark.parametrize('title', [
    'Set becuri LED H7 100W/set',      # a set total is never a power per bulb
    'Kit LED H7 80W / pereche',
    'Kit LED H4 72W total',
    'Kit LED H7 putere totala 90W',
])
def test_round2_power_set_total_not_read(pack, title):
    assert 'power_w' not in _read(title, role='led_car_bulb', pack=pack)


@pytest.mark.parametrize('title,role,want', [
    ('Set Doua Becuri LED H7 380W', 'led_car_bulb', None),     # the total of the set, or a marketing number
    ('Set 2 becuri LED H4 200 W 6000K', 'led_car_bulb', None),
    ('Set doua becuri H7 12V 55W', 'car_bulb', 55),            # the watts of one bulb: kept
    ('Bec LED H7 110W', 'led_car_bulb', 110),                  # one bulb: kept
])
def test_set_of_two_three_digit_watts_unknown(pack, title, role, want):
    """New bulb shop of 2026-12-31: «set of two» titles carry the watts of the whole set."""
    assert _read(title, role=role, pack=pack).get('power_w') == want


@pytest.mark.parametrize('text', [
    'Bec LED W5W fara eroare de bec ars', 'Bec LED W5W fără erori', 'Bec LED W5W fara eroare in bord', 'Bec LED W5W fare eroare',
])
def test_round2_canbus_words(pack, text):
    assert _read(text, pack=pack).get('canbus') == 'yes'


def test_round2_light_source_not_read(pack):
    """decisions.md R2-5: the shop keys «Sursa lumina» / «Tehnologie» are not read (the role carries it; light_source is the headlamp)"""
    assert 'light_source' not in pack['attr_synonyms'] and 'light_source' not in pack['port_optional']
    assert 'light_source' not in _read('Bec LED H7', {'Sursa lumina': 'Halogen', 'Tehnologie': 'LED'}, pack=pack)


ROWS2 = [
    R(201, 'Bec LED H7 CANBUS', ['Becuri LED'], {'Tensiune': '12V - 32V'}),
    R(202, 'Bec LED H7 CANBUS 9-16V', ['Becuri LED'], {}),
    R(203, 'Bec LED H7 CANBUS DC 12V', ['Becuri LED'], {}),
    R(204, 'Bec LED H7 CANBUS 8-48V', ['Becuri LED'], {}),
    R(205, 'Bec LED H7 CANBUS 18-32V', ['Becuri LED'], {}),
    R(206, 'Bec P21W/5W 12V', ['Becuri auto'], {}),
    R(207, 'Bec LED W5W fara eroare de bec ars 12V', ['Becuri LED'], {}),
]
EXPECT2 = [
    ('201', TRUCK, {}, 'warn', 'approval'),           # «12V - 32V» covers 24 V: no voltage block in a truck (only the LED approval warning)
    ('201', H7, {'canbus': 'yes'}, 'warn', 'approval'),
    ('202', H7, {'canbus': 'yes'}, 'warn', 'approval'),
    ('202', TRUCK, {}, 'block', 'voltage'),           # 9-16 V is a 12 V bulb
    ('203', TRUCK, {}, 'block', 'voltage'),
    ('204', TRUCK, {}, 'warn', 'approval'),
    ('205', H7, {'canbus': 'yes'}, 'unknown', 'voltage'),   # 18-32 V not read: unknown voltage, never a block
    ('205', TRUCK, {}, 'unknown', 'voltage'),
    ('206', STOP, {}, 'fits', None),
    ('206', {}, {'bulb_category': 'P21W', 'voltage_v': '12'}, 'block', 'category'),
    ('207', W5, {}, 'warn', 'approval'),              # CAN-bus words + W5W + 12 V: an LED retrofit in an outside lamp has no ECE approval (review round 1, fix 4)
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_round2_engine_verdicts(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(ROWS2, pack)
    mapped, _ = map_attrs.map_all(ROWS2, pack, roles)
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
            if rid in ('201', '204', '205'):
                assert not any(x['slot'] == 'voltage' and x['lvl'] == 'block' for x in r['parts']), (rid, h, r)


# ---------------------------------------------------------------- before the review (2026-12-11): wrong roles and false fits seen on the real builds
def _role(title, cats=()):
    roles, _, _, _ = classify_role.classify_all([R(950, title, list(cats), {})], load_pack(MARKET))
    return roles['950']


@pytest.mark.parametrize('title,cats', [
    ('Bec LED FILAMENT E27/4W/230V 2700K', ()),            # household caps and mains voltage: never a car bulb
    ('Bec industrial C35 E14/25W/230V 2700K', ()),
    ('Bec LED dimabil G9/4W/230V 2000-3000K', ()),
    ('Bec LED dimabil R7s/12W/230V 6500K', ()),
    ('Bec LED GU10, 2,5 W, 230 V, 2700 K', ()),
    ('Bec LED A60 10W 220-240V lumina calda', ()),
    ('Bec infrarosu pentru pui 250W, R125 E27', ('Becuri',)),
    ('Bec LED E14 5W', ('Becuri LED',)),
    ('Bec LED GU5.3 MR16 12V 5W', ()),
    ('Set 2 semnalizari dinamice LED aripa BMW E46 E90 CANBUS', ('Becuri LED',)),   # lamp assemblies and accessories: not bulbs
    ('Bagheta acrilica led RGB lumina ambientala 110 cm', ('Becuri LED',)),
    ('Set de 2 lampi led semnalizare dinamica oglinda BMW X3', ('Becuri LED',)),
    ('Set 2 Lampi LED Plafoniera Fata si Spate dedicate BMW E90 + 4 Becuri LED', ('Becuri auto',)),
    ('Plafoniera Auto LED 25cm Universala 12V-24V', ('Becuri auto',)),
    ('Lupe pentru far Bixenon D2S 3"', ()),
    ('Set 2 Lupe Bi-LED Laser 3 Inch', ('Becuri auto',)),
    ('Kit 4 Lampi LED Stroboscopice pentru Grila', ('Becuri LED',)),
    ('Kit plafon cer instelat 300 buc fibra optica RGB', ('Becuri LED',)),
    ('Kit reparatie modul LED DRL / Semnalizare Far BMW G30', ('Becuri LED',)),
    ('Bara leduri auto - moto 90 w', ('Becuri LED',)),
    ('Kit de 6 benzi flexibile RGB iluminat sub masina 12V', ('Becuri LED',)),
    ('Dispersor lampa stop compatibil Citroen Jumper', ('Becuri auto',)),
    ('Pasta Termoconductoare 3g - Racire Module DRL Auto, LED-uri', ('Becuri LED',)),
    ('Girofar LED Avertizare Stroboscop cu Baza Magnetica 12V/24V', ('Becuri LED',)),
    ('Far LED 7" pt motociclete si off-road, 85W, conector H4, 12V', ('Becuri LED',)),
    ('Faruri auto LED Devil Eyes cu control Wi-Fi si lupa de 3 inch', ('Becuri LED',)),
    ('Set 2 Proiectoare cu logo dedicate Skoda Superb', ('Becuri auto',)),
])
def test_not_a_car_bulb(title, cats):
    assert _role(title, cats) == 'uncertain'


@pytest.mark.parametrize('title,cats,want', [
    ('Set 2 Anulatoare eroare Led T10 (W5W) 12V', ('Becuri auto',), 'canbus_decoder'),
    ('Kit 2 Becuri Xenon H7 35W 4300k si 2 Balasturi 12V', ('Becuri H7',), 'hid_kit'),
    ('Kit Instalatie Xenon H4 Slim Premium 6000K', ('Becuri H4',), 'hid_kit'),
    ('Kit Xenon H7 55W, HID, 6000K, balast slim, 12V', ('Becuri, Leduri, Xenon',), 'hid_kit'),
    ('Set leduri H4 BGRJ20, lumina alb-rece, 6500k', ('Becuri, Leduri, Xenon',), 'led_car_bulb'),
    ('Set 2 becuri auto, P21 W/5 W, 28 SMD, stop frana, 12-24 V, CANBUS', (), 'led_car_bulb'),
    ('Set Becuri T10 W5W Premium Canbus Pozitie Plafoniera', ('Becuri T10 (W5W)',), 'led_car_bulb'),
    ('Set 2 Becuri LED Auto M17 D2S CANBUS 150W', (), 'led_car_bulb'),
    ('Sistem anulare avertizare bec ars CANBUS LEDriving 5W 2 buc/set', ('Becuri auto',), 'canbus_decoder'),
    ('LEDriving Smart CANBUS H7 - Resistor, 12 W, anti-eroare', ('Becuri auto',), 'canbus_decoder'),
    ('Set 2 adaptoare bec led, xenon pentru Audi, Skoda, VW', ('Xenon auto',), 'car_part'),
    ('Set 2 Becuri LED Auto D3S 110W Compatibile Balast HID, Canbus', ('Becuri auto',), 'led_car_bulb'),
    ('Set Becuri Auto LED Angel Eyes pentru BMW E90, Faruri Xenon, Kit Complet cu Cabluri', ('Becuri auto',), 'led_car_bulb'),
    ('Kit becuri led cree p6 D1s, led D2s, D3s', ('Xenon auto',), 'led_car_bulb'),
    ('Set 2 Lampi LED Numar Inmatriculare pentru Skoda Octavia II', ('Becuri LED',), 'uncertain'),
    ('Ballast 89089352 D3R/S-35W D4R/S-35W compatibil Valeo', ('Xenon auto',), 'car_part'),
    ('Flansa/inel de prindere bec xenon D1S D3S', ('Xenon auto',), 'car_part'),
    ('Kit led CSP leduri canbus soclu tip H4 cu proiector ( Lupe ) integrat', ('Becuri LED',), 'led_car_bulb'),
    ('OSRAM Motorcycle H7 Night Breaker LED GEN2 6000 K - Bec moto H7, 19 W', ('Becuri LED',), 'led_car_bulb'),
    # stay car bulbs
    ('Set 2 Becuri LED cu lupa T10 w5w Canbus pentru Pozitii', ('Becuri auto',), 'led_car_bulb'),
    ('Bec led CANBUS plafoniera Sofit Feston C5W 31 mm', ('Becuri Led Auto',), 'led_car_bulb'),
    ('Set de 2 becuri LED G13 conversie Xenon D-Series', ('Becuri Led Auto',), 'led_car_bulb'),
    ('Bec auto, T8.4, 12v, 1 SMD, Lumina Galbena', (), 'led_car_bulb'),
    ('Set 2 becuri Pegasus H4 Skyline Xenon Look halogen, putere 55W', ('Becuri H4',), 'car_bulb'),
    ('Bec halogen H7 12V 55W', ('Becuri auto',), 'car_bulb'),
    ('Bec xenon D2S 35W', ('Becuri xenon',), 'xenon_bulb'),
    ('Set 2 Becuri Auto Xenon D3S, Bi-Xenon, 35W', ('Becuri auto',), 'xenon_bulb'),
])
def test_role_fixes_before_review(title, cats, want):
    assert _role(title, cats) == want


ROWS3 = [
    R(301, 'Bec LED CANBUS 12V alb', ['Becuri LED'], {}),                   # no category on the page
    R(302, 'Bec xenon 35W 6000K', ['Becuri xenon'], {}),                    # no category on the page
    R(303, 'Bec halogen W1.2W T5 W2x4.6d 1.2W 12V pentru bord', ['Becuri auto'], {}, 'Inlocuieste W5W.'),   # another code in the title, W5W read from the text
    R(304, 'Bec auto H7 12V 55W', ['Becuri auto'], {}),
    R(305, 'Set 2 Becuri LED D2S Canbus Plug & Play 35W', ['Becuri LED'], {}),
]
EXPECT3 = [   # a fit needs the category on both sides: the check that matters most is never skipped
    ('301', W5, {}, 'unknown', 'category'),
    ('301', {}, {'voltage_v': '12', 'canbus': 'yes'}, 'unknown', None),
    ('302', D2S, {}, 'unknown', 'category'),
    ('303', W5, {}, 'unknown', 'category'),
    ('304', {}, {'voltage_v': '12', 'power_w': 55}, 'unknown', 'category'),   # the buyer gave no category: never a fit on voltage alone
    ('304', {}, {'voltage_v': '12', 'light_source': 'halogen'}, 'unknown', 'category'),
    ('305', D2S, {}, 'warn', 'approval'),   # an LED in place of a gas-discharge bulb: approval per car model, never a plain fit
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_no_fit_without_the_category(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(ROWS3, pack)
    mapped, _ = map_attrs.map_all(ROWS3, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS3, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS3}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': _host(h, extra)} for rid, h, extra, _, _ in EXPECT3])
        for (rid, h, extra, lvl, slot), r in zip(EXPECT3, res):
            assert r['lvl'] == lvl, (rid, h, extra, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)



# ---------------------------------------------------------------- review round 1 (2026-12-11) fixes 1-6: invented rows, tests first
ROWS4 = [
    R(401, 'Becuri LED T10 W5W 5 SMD 12V', ['Becuri LED'], {}),                       # no CAN-bus word
    R(402, 'Bec W5W 12V 5W rosu', ['Becuri auto'], {}),                               # a coloured position bulb
    R(403, 'Bec W5W 12V 5W', ['Becuri auto'], {}),
    R(404, 'Bec PY21W 12V 21W portocaliu', ['Becuri auto'], {}),                      # amber is the colour of PY21W
    R(405, 'Set 2 becuri LED H7 6000K 50W CANBUS', ['Becuri LED'], {}, 'Instalare posibilă în mașini cu instalație de 12V și 24V (camioane). | 2000mA (12V)'),
    R(406, 'Set Becuri LED Super Canbus T10 W5W, 12v 6W, Alb', ['Becuri LED'], {'Volti': '12-24V'}),
]
EXPECT4 = [
    ('401', W5, {}, 'unknown', 'canbus'),             # fix 1: the car checks its bulbs, the page says nothing: never a fit
    ('401', {}, {'bulb_category': 'W5W', 'voltage_v': '12'}, 'warn', 'approval'),   # no CAN-bus asked: only the LED approval warning
    ('402', W5, {}, 'warn', 'colour'),                # fix 4: a red W5W for a position light (white light)
    ('403', W5, {}, 'fits', None),
    ('404', PY, {}, 'fits', None),                    # amber PY21W: no colour warning
    ('405', TRUCK, {}, 'warn', 'approval'),           # fix 3: «12V și 24V» is both: never a voltage block for the truck
    ('406', W5, {}, 'warn', 'approval'),              # fix 3: title «12v» and spec «12-24V»: both, the 12 V car fits the voltage
]


def test_review1_voltage_reads(pack):
    """fix 3: «12V și 24V» in the text is both; a title «12v» never wins over a spec range «12-24V»"""
    assert _read('Set 2 becuri LED H7 6000K 50W', {}, 'Instalare posibilă în mașini cu instalație de 12V și 24V (camioane). | 2000mA (12V)', pack=pack).get('voltage_v') in (None, 'both')
    assert _read('Set Becuri LED T10 W5W, 12v 6W', {'Volti': '12-24V'}, pack=pack).get('voltage_v') == 'both'
    assert _read('Bec LED W5W', {}, 'Funcționează la 12V / 24V.', pack=pack).get('voltage_v') == 'both'
    assert _read('Bec LED W5W 12V', {}, 'Curent 200mA (12V).', pack=pack).get('voltage_v') == '12'


@pytest.mark.parametrize('title,cats,want', [
    ('Suport telefon auto magnetic pentru grila de ventilatie', (), 'uncertain'),         # fix 2: no light word
    ('Suport Auto Telefon Ventilatie Rotire 360, Negru', ('Suporturi',), 'uncertain'),
    ('Cablu date si incarcare USB-C la Lightning 1m', (), 'uncertain'),
    ('Cablu HDMI tata - HDMI tata 8K 1.5m', (), 'uncertain'),
    ('Cablu spiralat cu mufe tata-tata, 7 pini, 12V, 3m, remorca', (), 'uncertain'),
    ('Mufa baioneta 5 pini verde, cu cablu 1m', (), 'uncertain'),
    ('Suport motor 300 221 1114', (), 'uncertain'),
    ('Adaptor Micro-USB la Type-C, incarcare si transfer de date', (), 'uncertain'),
    ('Cablu alimentare ISO navigatie auto android 16 pini + canbus', (), 'uncertain'),
    ('Suport pentru prosoape de perete 60 cm, crom', ('Adaptoare',), 'uncertain'),
    ('Set de 2 adaptoare prindere becuri led H7 Audi, Mercedes', (), 'car_part'),          # light parts stay
    ('Mufa conectoare ceramica H11', (), 'car_part'),
    ('Cablu conversie bec H1 la Led si HID', (), 'car_part'),
    ('Soclu becuri T10 w5w cu fir', (), 'car_part'),
    ('Adaptor bec Xenon, H7, Ford Fiesta', (), 'car_part'),
    ('Cablu conector D3S D3R D3C bec xenon', ('Kituri xenon',), 'car_part'),             # fix 5: xenon cables are parts, not kits
    ('Cablu Adaptor Kit Xenon D2S/D2R/D2C', (), 'car_part'),
    ('Becuri xenon H11 6000K cu 2 balastri metalici 35W Plug & Play 12V', ('Becuri xenon',), 'hid_kit'),   # fix 5: an HID retrofit with ballasts
    ('Bec xenon H7 35W - 55W', ('Becuri xenon',), 'hid_kit'),                             # an H-code xenon bulb is an HID retrofit
    ('Set 2 leduri H1, Canbus, 6500k, 25W, 6000 Lm, 12V-24V', (), 'led_car_bulb'),       # «leduri» names LED bulbs
    ('Led auto Canbus ALB T20 7443 144 SMD 3014 12V cu dubla intensitate', (), 'led_car_bulb'),
    ('Led auto 16 SMD sofit 42mm', (), 'led_car_bulb'),
    ('Set de 2 Led Marker cree BMW E90 Non Lci 6 watti', (), 'car_part'),               # an angel-eyes marker for one car model
    ('Set de 2 rezistente pentru anulare eroare bec ars led cu mufe rapide', (), 'canbus_decoder'),
    ('Anulator de eroare bec led', (), 'canbus_decoder'),
    ('Modul DRL Skoda Octavia 3 Facelift (2017-2019) - 5E0941645', (), 'car_part'),        # headlamp modules and wiring: light parts for one car model
    ('Cablaj Far Dreapta BMW Seria 5 F10 F07 - Xenon Fara Adaptiv', (), 'car_part'),
    ('Modul Carplay Android auto Wireless compatibil BMW', (), 'uncertain'),
    ('Modulator FM Bluetooth MP3 USB Handsfree', (), 'uncertain'),
    ('Modul principal pentru kit 18 in 1 lumini ambientale auto RGB acrilic', (), 'uncertain'),
    ('Bec xenon D2S 35W', ('Becuri xenon',), 'xenon_bulb'),
    ('Set de 2 becuri Xenon D1S D2S D3S 35w 85V soclu metalic 6000k', ('Becuri xenon',), 'xenon_bulb'),
])
def test_review1_roles(title, cats, want):
    assert _role(title, cats) == want


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review1_engine_verdicts(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(ROWS4, pack)
    mapped, _ = map_attrs.map_all(ROWS4, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS4, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS4}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': _host(h, extra)} for rid, h, extra, _, _ in EXPECT4])
        for (rid, h, extra, lvl, slot), r in zip(EXPECT4, res):
            assert r['lvl'] == lvl, (rid, h, extra, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)
            assert not any(x['slot'] == 'voltage' and x['lvl'] == 'block' for x in r['parts']), (rid, h, r)


# ---------------------------------------------------------------- lost answers (2026-12-31): one bulb named in several ways, shared-base pairs, text about other bulbs
@pytest.mark.parametrize('title,desc,want', [
    ('Bec LED PY21W / BAU15S / 1156 portocaliu', '', 'PY21W'),     # «1156» is sold for P21W and PY21W: it decides nothing
    ('Bec LED P21W 1156 alb', '', 'P21W'),
    ('Bec LED 1156 BA15S alb', '', 'P21W'),
    ('Bec LED P21/5W 1157 BAY15D', '', 'P21/5W'),
    ('Set 2 becuri LED H8 / H11', '', 'H8/H11'),
    ('Set 2 becuri LED H11/H8', '', 'H8/H11'),
    ('Bec LED H7 6000K', 'becuri halogen h4 cu lumina alba', 'H7'),   # a line about another bulb does not beat the title
    ('Bec auto W1.2W 12V', 'w5w led 24v - set de 2 becuri led', None),   # free prose never names the bulb
    ('Bec auto soclu mic', 'Tip soclu: W5W', 'W5W'),              # a labelled line of the description is read
    ('Bec LED H7', 'Tip soclu: H4', None),                        # a labelled line that disagrees = unknown
])
def test_lost_answers_category(pack, title, desc, want):
    assert _read(title, desc=desc, pack=pack).get('bulb_category') == want


@pytest.mark.parametrize('title', [
    'Bec LED 1156 alb',                  # P21W or PY21W
    'Set LED H8/H9/H11',
    'Set LED H4 H8 H11',
    'Bec LED R5W / R10W',
    'Bec LED C5W / C10W sofit 41mm',
    'Bec LED PY21W / P21W',
    'Set LED D2S/R',                     # short forms name two categories
    'Set LED HB3/4',
    'Set LED H8/9/11',
    'Set LED H9/11',
])
def test_lost_answers_stay_unknown(pack, title):
    assert 'bulb_category' not in _read(title, pack=pack)


def test_halogen_pair_is_not_read(pack):
    assert 'bulb_category' not in _read('Bec halogen H8/H11', role='car_bulb', pack=pack)


@pytest.mark.parametrize('text,want', [('12V 24V', 'both'), ('12V, 24V', 'both'), ('12v sau 24v', 'both'), ('12 V 24 V', 'both')])
def test_lost_answers_voltage(pack, text, want):
    assert _read('Bec LED H7 ' + text, pack=pack).get('voltage_v') == want


def test_current_line_is_not_a_voltage(pack):
    assert _read('Bec LED H7', {'Tensiune': '9-32V'}, 'curent la 24v: 1.10a', pack=pack).get('voltage_v') == 'both'


PAIRS = [
    R(21, 'Set 2 becuri LED H8 / H11 12V', ['Becuri LED'], {}),
    R(22, 'Bec PY21W BAU15S 1156 12V', ['Becuri auto'], {}),
    R(23, 'Bec C5W sofit 12V', ['Becuri auto'], {}),
]
PAIR_EXPECT = [
    ('21', {'bulb_category': 'H8'}, 'warn', 'approval'), ('21', {'bulb_category': 'H11'}, 'warn', 'approval'),
    ('21', {'bulb_category': 'H7'}, 'block', 'category'), ('21', {}, 'unknown', 'category'),
    ('22', {'bulb_category': 'PY21W', 'voltage_v': '12'}, 'fits', None),
    ('22', {'bulb_category': 'P21/5W', 'voltage_v': '12'}, 'block', 'category'),
    ('23', {'bulb_category': 'W5W', 'voltage_v': '12'}, 'block', 'category'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts_on_pair_rows(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(PAIRS, pack)
    mapped, _ = map_attrs.map_all(PAIRS, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(PAIRS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in PAIRS}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': h} for rid, h, _, _ in PAIR_EXPECT])
        for (rid, h, lvl, slot), r in zip(PAIR_EXPECT, res):
            assert r['lvl'] == lvl, (rid, h, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)


def _role(title, cats=(), desc=''):
    return classify_role.classify_row(R(1, title, list(cats), {}, desc), load_pack(MARKET)['role_rules'])[0]


def test_a_bulb_in_a_xenon_category_is_a_xenon_bulb():
    assert _role('Bec auto xenon, pentru far faza lunga', ['Bec Xenon'], 'D2S. 35 W.') == 'xenon_bulb'
    assert _role('Bec auto H7 efect xenon', ['Becuri auto'], '55 W') == 'car_bulb'


def test_a_bulb_whose_page_calls_it_led_is_an_led_bulb():
    d = 'Plug & Play - inlocuiesc direct becurile halogen ale masinii. Becurile LED ce sunt montate pe exteriorul masinii nu sunt omologate.'
    assert _role('W5W T10 Aluminium Series V2', desc=d) == 'led_car_bulb'
    assert _role('Bec auto H7 55W', desc='Spre deosebire de becurile LED, becul halogen este omologat.') == 'car_bulb'


def test_off_road_or_by_law_is_not_off_road_only():
    def use(d):
        m, _ = map_attrs.map_all([R(1, 'Becuri LED auto H8', [], {}, d)], load_pack(MARKET), {'1': 'led_car_bulb'})
        return (m['1']['sp'].get('road_use') or None)
    assert not use('Utilizare off-road sau conform legislatiei in vigoare.')
    assert use('Doar pentru uz off-road.') == 'offroad'
