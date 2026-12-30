"""The aquarium market pack (knowledge/aquarium: filters, hoses, heaters, lights, CO2, water care; ported from the v1 pack `aquarium`
plus new research): it loads, it validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two
independent domains (one a maker or a standard); every port has a unit or an enum and a Romanian label; every role is in the catalogue
and in the scope; the shop words map to ports; and the engine gives the expected verdicts on invented rows."""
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

MARKET = 'aquarium'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
V1_RULES = ['water', 'water_cat', 'vol', 'flow', 'heat', 'len_range', 'len_one', 'hose', 'cyl', 'cyl_both', 'spare', 'spare_family',
            'filter_model', 'hose_len']   # the 14 engine rules of the v1 pack
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'www.jbl.de', 'eheim.com', 'www.aquael.com', 'seachem.zendesk.com', 'www.din.de', 'www.iso.org'}
REFERENCE_HOSTS = MAKERS_OR_STANDARDS | {'en.wikipedia.org', 'de.wikipedia.org'}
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
    """a link is an aquarium equipment maker, a standard body or Wikipedia; a shop page would be an invented *.example.test host"""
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
    assert slots['tank_l']['type'] == 'number' and slots['tank_len_cm']['type'] == 'number'
    assert all(slots[s]['type'] == 'select' for s in ('water_type', 'hose_mm', 'co2_thread'))


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'co2_thread', 'hose_mm', 'rated_tank_l', 'rated_tank_max_l', 'heater_w', 'light_tank_cm', 'water_type'} <= set(fp)
    assert all(p['label_ro'] and p['label_product_ro'] for p in fp.values())
    assert not set(fp) & set(pack['port_optional'])


# ---------------------------------------------------------------- roles: catalogue, scope, groups
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    sc = in_scope(pack)
    jsonschema.validate(pack['scope'], jl(paths.SCHEMA / 'pack_scope.schema.json'))
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k] if x['role'] != 'drop'} | {x['to'] for x in rr['veto'] if x['to'] not in ('uncertain', 'drop')} | {x['role'] for x in rr['veto']}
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
    R(1, 'Reductor CO2 pentru butelii reîncărcabile W21.8', [], {}),
    R(2, 'Reductor de presiune CO2 M10x1 pentru butelii de unică folosință', [], {}),
    R(3, 'Butelie CO2 reîncărcabilă 500 g', [], {'Filet': 'W 21,8 x 1/14'}),
    R(4, 'Adaptor CO2 M10x1 la W21.8', [], {}),
    R(5, 'Furtun transparent 12/16 mm 3 m', [], {}),
    R(6, 'Furtun 16/22 mm pentru filtre externe', ['Furtunuri'], {}),
    R(7, 'Filtru extern pentru acvarii 90-300 l', [], {'Debit': '900 l/h'}),
    R(8, 'Filtru intern pentru acvarii de până la 100 l', [], {}),
    R(9, 'Încălzitor acvariu 50 W', [], {}),
    R(10, 'Încălzitor 300 W pentru acvarii 600-1000 l', [], {}),
    R(11, 'Lampă LED pentru acvarii 60-80 cm', [], {}),
    R(12, 'Sare marină pentru recif 4 kg', [], {}),
    R(13, 'Îngrășământ lichid pentru plante, apă dulce', [], {}),
    R(14, 'Condiționer de apă pentru apă dulce și sărată', [], {}),
    R(15, 'Burete de schimb pentru filtru intern', [], {}),
    R(16, 'Acvariu 60x30x35 cm 63 l', [], {}),
    R(17, 'Pompă de aer pentru acvariu', [], {}),
    R(18, 'Lampă LED marin pentru acvarii 20-30 cm', [], {}),
    R(19, 'Furtun pentru filtru', [], {}),
    R(20, 'Test pH pentru acvariu', [], {}),
]
WANT_ROLES = ['co2_regulator', 'co2_regulator', 'co2_cylinder', 'co2_accessory', 'aquarium_hose', 'aquarium_hose', 'canister_filter',
              'internal_filter', 'aquarium_heater', 'aquarium_heater', 'aquarium_light', 'marine_salt', 'plant_fertilizer', 'water_conditioner',
              'filter_media', 'aquarium_tank', 'air_pump', 'aquarium_light', 'aquarium_hose', 'water_test']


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
    assert sp['1'] == {'co2_thread': 'w21_8'} and sp['2'] == {'co2_thread': 'm10x1'} and sp['3'] == {'co2_thread': 'w21_8'}
    assert sp['4'] == {} and 'co2_thread' in built[2]['4']['conflicts']   # an adapter names two threads: unknown, never one end only
    assert sp['5'] == {'hose_mm': '12/16'} and sp['6'] == {'hose_mm': '16/22'} and sp['19'] == {}
    assert sp['7']['rated_tank_l']['lo'] == 90 and sp['7']['rated_tank_l']['hi'] == 300 and sp['7']['flow_lph'] == 900
    assert sp['8'] == {'rated_tank_max_l': 100}
    assert sp['9'] == {'heater_w': 50} and sp['10']['heater_w'] == 300 and sp['10']['rated_tank_l']['hi'] == 1000
    assert sp['11']['light_tank_cm']['lo'] == 60 and sp['11']['light_tank_cm']['hi'] == 80 and 'water_type' not in sp['11']
    assert sp['12']['water_type']['k'] == 'marine' and sp['13']['water_type']['k'] == 'fresh' and sp['14']['water_type']['k'] == 'both'
    assert sp['16'] == {'tank_l': 63, 'tank_len_cm': 60}
    assert sp['18']['water_type']['k'] == 'marine'
    assert sp['15'] == {} and sp['17'] == {} and sp['20'] == {}   # never a value the page does not give


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
FR60, FR240, FR112 = ('Acvariu de 60 l, apă dulce, 60 cm, filtru cu furtun 12/16 mm', 'Acvariu de 240 l, apă dulce, 120 cm, CO2 reîncărcabil W21,8',
                      'Acvariu de 112 l, apă dulce, 80 cm, CO2 de unică folosință M10x1')
MAR25, FR400 = 'Acvariu marin de 25 l, 30 cm', 'Acvariu de 400 l, apă dulce, 150 cm, filtru cu furtun 12/16 mm'
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', FR240, {}, 'fits', None),
    ('1', FR112, {}, 'block', 'co2'),                   # a W21,8 reducer on an M10x1 disposable cylinder
    ('2', FR112, {}, 'fits', None),
    ('2', FR240, {}, 'block', 'co2'),
    ('2', {}, {'co2_thread': 'm10x1_25'}, 'block', 'co2'),   # M10x1 reducer on a Dennerle M10x1,25 cylinder
    ('3', FR240, {}, 'fits', None),
    ('4', FR240, {}, 'unknown', 'co2'),                 # an adapter: two threads on the page, never fits on one end only
    ('5', FR60, {}, 'fits', None),
    ('6', FR60, {}, 'block', 'hose'),                   # 16/22 hose on a 12/16 filter
    ('19', FR60, {}, 'unknown', 'hose'),                # no pair on the page: never «nu se potrivește»
    ('7', FR240, {}, 'fits', None),
    ('7', FR400, {}, 'block', 'volume'),                # the page says 90-300 l, the tank has 400 l
    ('7', FR60, {}, 'warn', 'volume_low'),              # below the lower bound: a warning only
    ('8', FR60, {}, 'fits', None),
    ('8', FR112, {}, 'block', 'volume'),                # «până la 100 l», the tank has 112 l
    ('9', FR60, {}, 'unknown', 'volume'),                # 50 W on 60 l = 0,83 W/l, but the page gives no rated volume: power alone never «se potrivește» (twins round 2026-12-11)
    ('9', FR400, {}, 'unknown', 'volume'),              # 50 W on 400 l = 0,125 W/l: the heat warning stays a part; no rated volume = unknown (twins round)
    ('10', FR400, {}, 'warn', 'volume_low'),            # a 600-1000 l heater on 400 l
    ('11', FR112, {}, 'fits', None),
    ('11', FR240, {}, 'warn', 'light'),                 # a lamp for 60-80 cm on a 120 cm tank: a warning
    ('12', MAR25, {}, 'fits', None),
    ('12', FR60, {}, 'block', 'water'),                 # marine salt in a freshwater tank, the page quote decides
    ('13', MAR25, {}, 'block', 'water'),
    ('14', MAR25, {}, 'fits', None),
    ('14', FR60, {}, 'fits', None),
    ('18', MAR25, {}, 'fits', None),
    ('18', FR112, {}, 'warn', 'light'),                 # a sea lamp for 20-30 cm on an 80 cm freshwater tank: warnings, never a block
    ('15', FR60, {}, 'unknown', 'model'),               # a filter medium is made for some filter models
    ('13', {}, {}, 'unknown', None),                    # empty host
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


# ---------------------------------------------------------------- round 2 (AI answers of 13 shops): invented rows
def _sp(rows, role):
    mapped, _ = map_attrs.map_all(rows, load_pack(MARKET), {r['id']: role for r in rows})
    return {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in mapped.items()}


WATER_ROWS = [   # (title, spec, the water type the page says)
    ('Condiționer pentru apă dulce și apă sărată', {}, 'both'),
    ('Bacterii pentru acvarii de apă dulce și marine', {}, 'both'),
    ('Test NO2 pentru apa dulce si marin', {}, 'both'),
    ('Bacterii nitrificatoare', {'Utilizare': 'atât pentru apă dulce, cât și pentru apă sărată'}, 'both'),
    ('Bacterii nitrificatoare', {'Utilizare': 'apa dulce cat si sarata'}, 'both'),
    ('Bacterii nitrificatoare', {'Tip apa': 'pentru apa dulce dar si marina'}, 'both'),
    ('Anticlor pentru apă dulce sau marină', {}, 'both'),
    ('Anticlor pentru acvarii marine sau de apă dulce', {}, 'both'),
    ('Anticlor pentru acvariu cu apă dulce și de mare', {}, 'both'),
    ('Anticlor pentru apă sărată și dulce', {}, 'both'),
    ('Anticlor', {'Utilizare': 'apă dulce, apă sărată'}, 'both'),
    ('Anticlor pentru apă dulce', {}, 'fresh'),
    ('Anticlor pentru acvarii marine', {}, 'marine'),
    ('Sare marină pentru recif 4 kg', {}, 'marine'),
    ('Anticlor pentru apă sărată', {}, 'marine'),
]


def test_round2_water_type_both(pack):
    rows = [R(300 + i, t, [], s) for i, (t, s, _) in enumerate(WATER_ROWS)]
    sp = _sp(rows, 'water_conditioner')
    got = [(r['title'], (sp[r['id']].get('water_type') or {}).get('k')) for r in rows]
    assert got == [(t, k) for t, _, k in WATER_ROWS]


def test_round2_water_patterns_with_and_without_diacritics(pack):
    """the patterns read the page text folded (map_attrs) and as written (a reader's quote): «dulce și marin...» is never marine or fresh"""
    enum = pack['attr_synonyms']['water_type']['enum']
    for t, s, k in WATER_ROWS:
        text = (' '.join(s.values()) or t)
        for x in (text.lower(), map_attrs.fold(text)):
            hits = {v for v, rxs in enum.items() if any(re.search(rx, x, re.I) for rx in rxs)}
            assert hits == {k}, (x, hits)


WATER_BOTH_FIX3 = [   # fix round 3: AI quotes for «both» that the patterns read as fresh, marine or both one-sided (the answer was dropped)
    'apă dulce și sărată', 'apă sărată și dulce', 'acvariu marin și dulce', 'fresh and marine', 'freshwater & saltwater',
    'marine and freshwater', 'saltwater or freshwater aquariums',
    'Fabricat pentru mediile marine și mediile de apă dulce.', 'foarte eficient în toate apele dulci și sisteme marine',
    'atât la acvariile de apă dulce cât și la cele marine', 'este un filtru pentru acvarii de apă dulce și recif',
    'apă dulce | apă sărată', 'acvariile de apă dulce | apă sărată', 'Pot fi folosite în acvarii cu apă dulce și pe acvariile marine',
    'din apă dulce sau din apă sărată', 'Poate fi utilizat în apă dulce, salmastră și sărată', 'din acvariile cu apă dule și apă marină',
    'potrivit pentru orice acvariu de apă dulce (plantat sau doar cu pești) și de apă sărată', 'Se poate folosi atât la apă dulce cât și la apă sărată',
]
WATER_ONE_FIX3 = [   # the same words with one water only stay one-sided
    ('foarte eficient în apele dulci', 'fresh'), ('pentru acvarii de recif', 'marine'), ('apă dulce, nu pentru apă sărată', None),
]


def test_fix3_water_both_in_every_order(pack):
    enum = pack['attr_synonyms']['water_type']['enum']
    for t in WATER_BOTH_FIX3:
        for x in (t, t.lower(), map_attrs.fold(t)):
            hits = {v for v, rxs in enum.items() if any(re.search(rx, x, re.I) for rx in rxs)}
            assert hits == {'both'}, (x, hits)
    for t, k in WATER_ONE_FIX3:
        hits = {v for v, rxs in enum.items() if any(re.search(rx, map_attrs.fold(t), re.I) for rx in rxs)}
        assert ('both' not in hits) and (k is None or hits == {k}), (t, hits)
    rows = [R(500 + i, 'Anticlor', [], {'Utilizare': t}) for i, t in enumerate(WATER_BOTH_FIX3)]
    sp = _sp(rows, 'water_conditioner')
    assert [(sp[r['id']].get('water_type') or {}).get('k') for r in rows] == ['both'] * len(rows)


def test_fix3_ai_both_answer_is_kept(pack):
    """the code check of an AI answer (claude_read.verify) keeps «both» when the quote names both waters"""
    from portmatch.ai.claude_read import verify
    fields = [{'attr': 'water_type', 'kind': 'enum', 'allowed': ['both', 'fresh', 'marine']}]
    for q in WATER_BOTH_FIX3:
        ok, drop = verify({'ports': [{'attr': 'water_type', 'value': 'both', 'quote': q}]}, fields, 'Descriere: ' + q, pack)
        assert ok.get('water_type', {}).get('value') == 'both' and not drop, (q, drop)


def test_round2_hose_pairs(pack):
    pairs = ['2/4', '4/5.6', '6/9', '8/11', '8/12', '11/13', '13/17', '15/20', '16/20', '16/25', '18/26', '20/26']
    rows = [R(400 + i, 'Furtun %s mm pentru acvariu' % p.replace('.', ','), [], {}) for i, p in enumerate(pairs)]
    rows += [R(450, 'Furtun pentru filtru', [], {'Diametru': '16/20'}), R(451, 'Furtun 12 mm', [], {}), R(452, 'Furtun iaz 32/40 mm', [], {}),
             R(453, 'Furtun 16/22 mm', [], {}), R(454, 'Furtun aer 4/6 mm', [], {})]
    sp = _sp(rows, 'aquarium_hose')
    assert [sp[r['id']].get('hose_mm') for r in rows] == pairs + ['16/20', None, None, '16/22', '4/6']
    assert set(pairs) <= set(pack['attr_synonyms']['hose_mm']['enum'])
    rule = next(r for r in rules_of(pack) if r['id'] == 'hose_size')
    assert not set(pairs) & set(rule['enum']) and set(rule['enum']) == set(pack['engine']['labels']['hose_mm'])   # read and shown, never judged


def test_round2_heater_kw(pack):
    rows = [R(500, 'Încălzitor acvariu 1 kW', [], {}), R(501, 'Încălzitor titan 1,5 kW', [], {}), R(502, 'Încălzitor', [], {'Putere': '1 kW'}),
            R(503, 'Încălzitor acvariu 300 W', [], {})]
    sp = _sp(rows, 'aquarium_heater')
    assert [sp[r['id']].get('heater_w') for r in rows] == [1000, 1500, 1000, 300]


def test_round2_light_range(pack):
    rows = [R(600, 'Lampă LED pentru acvarii 30-45 cm', [], {}), R(601, 'Lampă LED', [], {'Lungime acvariu': '30 - 45 cm'})]
    sp = _sp(rows, 'aquarium_light')
    for r in rows:
        assert (sp[r['id']]['light_tank_cm']['lo'], sp[r['id']]['light_tank_cm']['hi']) == (30, 45), r


ROLE_ROWS = [   # (title, categories, role); the new roles are outside the scope (no fit rule): no ports, «nu știm»
    ('Deltec 600i Protein Skimmer', [], 'protein_skimmer'),
    ('Skimmer de proteine pentru acvarii marine 300 l', [], 'protein_skimmer'),
    ('Sterilizator UV-C pentru acvariu 3W', [], 'uv_sterilizer'),
    ('Lampa UVC 11W pentru acvariu sau iaz', ['Filtre externe'], 'uv_sterilizer'),
    ('Tub sticla lampa UV HW-402B', [], 'filter_media'),
    ('Filtru extern cu UV 9W', [], 'canister_filter'),
    ('Pompa de dozare 4 canale pentru acvariu', [], 'dosing_pump'),
    ('Dozator lichide 2 capete', [], 'dosing_pump'),
    ('Dozator automat fertilizant DP-4', ['Ingrasaminte'], 'dosing_pump'),
    ('Set dozare CO2 cu electrovalva', [], 'co2_accessory'),
    ('Smart ATO Duo - sistem de reumplere automată', [], 'auto_top_off'),
    ('Nano ATO', [], 'auto_top_off'),
    ('Hrănitor automat pentru pești de acvariu', [], 'auto_feeder'),
    ('Dozator mancare pesti 380 ml', [], 'auto_feeder'),
    ('Hrănitor automat câini și pisici', [], 'drop'),          # review round 1: pet products are out of the market
    ('Piatră de aer cilindrică 5 cm', [], 'air_stone'),
    ('Perdea de aer acvariu 60 cm', [], 'air_stone'),
    ('Difuzor aer acvariu cu bule fine', [], 'air_stone'),
    ('Difuzor CO2 din sticlă', [], 'co2_diffuser'),
    ('Pompă de aer pentru acvariu cu piatră de aer', [], 'air_pump'),
    ('Pompă aer iaz 60 l/min', [], 'drop'),
    ('Pompă iaz 5000 l/h', [], 'drop'),
    ('Pompa pentru fantani arteziene 1000 l/h', [], 'drop'),
    ('Pompa iaz PF3000', ['Pompe de apa'], 'drop'),
    ('Pompa apa pentru acvariu, iaz sau fantana arteziana', [], 'circulation_pump'),
    ('Filtru iaz sub presiune 4000 UV', [], 'drop'),
    ('Filtru iaz sub presiune 6000', ['Filtre externe'], 'drop'),
    ('Set filtrare PondClear 6000', [], 'drop'),
    ('Burete filtru iaz 50x50 cm', [], 'drop'),
    ('Stand pentru acvariu 85 alb', [], 'aquarium_stand'),
    ('Dulap acvariu 100x40 cm', [], 'aquarium_stand'),
    ('Stand pentru lampa acvariu', [], 'aquarium_light'),
    ('Castel decor acvariu', [], 'aquarium_decor'),
    ('Decor Volcano cu lumină roșie', [], 'aquarium_decor'),
    ('Pietriș decorativ acvariu 2 kg', [], 'aquarium_substrate'),
    # a wave pump is a circulation pump, never water care («Starter Kit» of a wave pump)
    ('Pompă de valuri 6000 l/h cu magnet', [], 'circulation_pump'),
    ('Wave Pump OP-2', [], 'circulation_pump'),
    ('WAV Starter Kit', [], 'uncertain'),
    ('Bacterii starter pentru acvariu', [], 'water_conditioner'),
    ('Hrană Starter pentru câini 2 kg', [], 'drop'),
]
NEW_ROLES = ['protein_skimmer', 'dosing_pump', 'auto_top_off', 'auto_feeder', 'air_stone', 'pond_pump', 'pond_filter',
             'aquarium_stand', 'aquarium_decor']


def test_round2_roles(pack):
    rows = [R(700 + i, t, c, {}) for i, (t, c, _) in enumerate(ROLE_ROWS)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    got = [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, ROLE_ROWS)]
    assert got == [(t, want) for t, _, want in ROLE_ROWS]


def test_round2_new_roles_are_outside_the_scope(pack):
    from portmatch.packs import judged
    cat = load_roles()
    for r in NEW_ROLES:
        assert r in cat and cat[r]['family'] == MARKET and not judged(pack, r), r
        assert pack['role_labels'][r] == cat[r]['label_ro'] and re.search(r'[ăâîșț]|acvari|iaz', cat[r]['label_ro']), r
    syn = pack['attr_synonyms']
    assert not [a for a, e in syn.items() if set(e.get('roles') or []) & set(NEW_ROLES)]


def test_round2_open_question_upto_vs_range(pack):
    assert [q for q in pack['open_questions'] if 'rated_tank_l' in q['rule'] and 'până la' in q['text']]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_round2_engine_verdicts(pack):
    from portmatch.engine import bundle, run
    rows = [R(800, 'Furtun 13/17 mm pentru acvariu', [], {}), R(801, 'Lampă LED pentru acvarii 30-45 cm', [], {}),
            R(802, 'Încălzitor acvariu 1 kW', [], {}), R(803, 'Condiționer pentru apă dulce și marine', [], {}),
            R(804, 'Pompă iaz 5000 l/h', [], {})]
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    cases = [('800', HOSTS[FR60], 'unknown'),        # a 13/17 hose is read, never judged against a 12/16 filter
             ('801', {'tank_len_cm': 40}, 'fits'), ('801', {'tank_len_cm': 120}, 'warn'),
             ('802', {'tank_l': 400}, 'unknown'),     # 1000 W on 400 l: no rated volume on the page, power alone never fits (twins round)
             ('803', HOSTS[MAR25], 'fits'), ('803', HOSTS[FR60], 'fits')]   # 804 (a pond pump) is dropped: not built (review round 2)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': 'produs/p%s/' % rid, 'host': h} for rid, h, _ in cases])
        for (rid, h, lvl), r in zip(cases, res):
            assert r['lvl'] == lvl, (rid, h, r)


# ---------------------------------------------------------------- review round 1 (2026-12-11): false fits and wrong roles, invented rows
GEAR_ROWS = [
    R(1000, 'Filtru intern Boyu EF-05', [], {}, 'Potrivit pentru acvarii de până la 40 L. Debit 300 l/h, până la 60 L.'),   # two maxima: unknown
    R(1001, 'Filtru extern Oase BioMaster Thermo 250', [], {}, 'Pentru acvarii de până la maximum 250 L.'),
    R(1002, 'Pompă apă acvariu 700 l/h', [], {}),
    R(1003, 'Pompa submersibila 10000 l/h debit mare', [], {}),
    R(1004, 'Filtru intern pentru acvariu', [], {'Tip apa': 'apa dulce si sarata'}),
    R(1005, 'Lampă LED pentru acvariu, apă dulce', [], {}),
    R(1006, 'Încălzitor acvariu 50 W', [], {}),
    R(1007, 'Încălzitor acvariu', [], {}),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review1_gear_without_a_rated_volume_is_unknown(pack):
    """a filter, pump, heater or lamp whose size check has no value is «nu știm», never «se potrivește» from the water type alone"""
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(GEAR_ROWS, pack)
    mapped, _ = map_attrs.map_all(GEAR_ROWS, pack, roles)
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in mapped.items()}
    assert 'rated_tank_max_l' not in sp['1000'] and sp['1001']['rated_tank_max_l'] == 250
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(GEAR_ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    cases = [('1000', FR60, 'unknown', 'volume'), ('1000', FR400, 'unknown', 'volume'),
             ('1001', FR240, 'fits', None), ('1001', FR400, 'block', 'volume'),
             ('1002', MAR25, 'unknown', 'volume'), ('1003', MAR25, 'unknown', 'volume'),
             ('1004', FR60, 'unknown', 'volume'), ('1004', MAR25, 'unknown', 'volume'),
             ('1005', FR112, 'unknown', 'light'),
             ('1006', FR60, 'unknown', 'volume'),         # 50 W on 60 l: power alone never fits (twins round 2026-12-11)
             ('1007', FR60, 'unknown', 'volume')]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': 'produs/p%s/' % rid, 'host': HOSTS[h]} for rid, h, _, _ in cases])
        for (rid, h, lvl, slot), r in zip(cases, res):
            assert r['lvl'] == lvl, (rid, h, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)


PET_ROWS = [   # (title, categories, role): pet, terrarium and household products are never aquarium roles
    ('Royal Canin Sterilised 7+ | hrană uscată pisici sterilizate', ['Hrană uscată pentru pisici'], 'drop'),
    ('Hrana umeda pentru pisici sterilizate Calibra Cat Premium', ['Petshop'], 'drop'),
    ('SANICAT Clumping Marseille, Așternut pentru litieră, 8L', ['Nisip'], 'drop'),
    ('Panzi nisip silicat pentru pisici cu aromă de lavandă', [], 'drop'),
    ('Feliway Optimum difuzor și rezervă pentru pisici', [], 'drop'),
    ('Trixie perie moale din plastic pentru câini şi pisici', [], 'drop'),
    ('Platinum Vetactive Light hrană dietetică pentru câini', [], 'drop'),
    ('Wolfsblut Wide Plain Light Adult Horse with Sweet Potatoes', ['Câini'], 'uncertain'),
    ('Flexi Neon lesă retractabilă reflectorizantă', [], 'drop'),
    ('Trixie Car Cooler cârlig de sprijin pentru ventilație', [], 'uncertain'),
    ('Bol cu răcire pentru hrană și apă', [], 'uncertain'),
    ('Giangarden corp iluminat terariu cu controler digital', [], 'drop'),
    ('Trixie Reptiland lampă infraroșie de încălzire terariu', [], 'drop'),
    ('Lampa de caldura din ceramica, Arcadia Ceramic Heater E27, 50W', ['Lumina Terariu'], 'drop'),
    ('Bec UVB 5% 15W pentru terarii, Komodo Compact Lamp', [], 'drop'),
    ('Exo Terra nisip terariu galben', [], 'drop'),
    ('Pompa de spray pentru terariu, Repti Planet, 1.5 litri', [], 'drop'),
    ('PADOVAN Turtle Sticks, Hrană pentru broaște țestoase, 330g', [], 'drop'),
    ('Platforma testoase 21,5 X 17,5 cm', ['Broaste testoase'], 'drop'),
    ('Masina profesionala de spalat vase cu capota si pompa de detergent K1500', [], 'drop'),
    ('Furtun alimentare masina de spalat Reecomer, 3 m', ['Sanitare'], 'drop'),
    ('Pompa compatibila ventilator cu apa 1500 lph 25W, H max 2m', [], 'uncertain'),
    ('Pompa evacuare apa drenaj 2500 L/h, 1.6 m H max reglaj debit', [], 'uncertain'),
    ('Pompa electrica cu plutitor 15000 l/h', [], 'uncertain'),
    ('Solutie SuperFish pentru curatare pompe si UVC-uri', [], 'uncertain'),
    ('Incalzitor iaz profesional 1kW', [], 'drop'),               # a pond heater: out of the market (review round 2)
    # kept: aquarium products that also name turtles or terrariums
    ('Filtru acvariu pesti si broaste testoase 500 l/h', [], 'internal_filter'),
    ('Nisip colorat pentru acvarii și terarii, 0,3–1,4 mm, 2 kg', [], 'aquarium_substrate'),
    ('Decor butuc pentru acvariu și terariu, 18 cm', [], 'aquarium_decor'),
    ('Sterilizator UV-C pentru acvariu 3W', [], 'uv_sterilizer'),
    ('Pompa de valuri WM3000', [], 'circulation_pump'),
]


def test_review1_pet_terrarium_and_household_roles(pack):
    rows = [R(1100 + i, t, c, {}) for i, (t, c, _) in enumerate(PET_ROWS)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, PET_ROWS)] == [(t, w) for t, _, w in PET_ROWS]


def test_review1_upto_rule_cites_two_domains(pack):
    ev = evidence()
    r = next(x for x in rules_of(pack) if x['id'] == 'rated_volume_upto')
    hosts = {urlparse(ev[i]['url']).netloc for i in r['evidence_ids']}
    assert len(hosts) >= 2 and hosts & MAKERS_OR_STANDARDS, hosts


# ---------------------------------------------------------------- twins round (2026-12-11): pond and pet products out, pump flow is no volume, missing values are «nu știm»
POND_ROWS = [   # (title, categories, role): written from the review cases (q shops); pond gear and pet items are no aquarium roles (review round 2: pond gear is dropped)
    ('Ham Julius-K9 IDC M: Verde Neon', [], 'uncertain'),
    ('Copca anti inghet cu incalzitor-600w', ['Sisteme anti îngheț la iazuri'], 'uncertain'),
    ('Senzor anti inghet pentru incalzitor titanium 600w', ['Sisteme anti îngheț la iazuri'], 'uncertain'),
    ('Element de încălzire a iazului de acvariu HTR-2000', ['Incalzitoare profesionale iaz'], 'uncertain'),
    ('Copca polistiren Heissner Ø 38cm', ['Incalzitoare iaz'], 'uncertain'),
    ('Dispozitiv anti-inghet – pinguin decorativ cu covor de incalzire integrat si pompa de aerare', ['Incalzitoare iaz'], 'uncertain'),
    ('Disc Anti ICE Velda', ['Incalzitoare iaz'], 'uncertain'),
    ('Protecție Plastic Pentru Încălzitoare 200-300 W', ['Incalzitoare profesionale'], 'uncertain'),
    ('Protectie Creveti Filtru Extern Neo Inlet M 12/16 mm', ['Accesorii și piese filtre externe'], 'aquarium_hose'),
    ('Filtru bio sub presiune-CPF-250 UVC 11W până la 10000l', ['Filtre sub presiune'], 'drop'),
    ('Filtru sub presiune Osaga OPF 8000', ['Filtre sub presiune'], 'drop'),
    ('Pompa Pontec PondoCompact 3000', ['Power Head/Pompe apa'], 'drop'),
    ('Pompa arteziana Pondovario 1500', ['Arteziene iaz'], 'drop'),
    ('Arteziana iaz Pontec PondoAir Set 1200 LED', [], 'drop'),
    ('Proiector iaz Pontec PondoStar LED Set 1', [], 'drop'),
    ('Set 3 spoturi LED iluminare iazuri gradina cu senzor de lumina', [], 'drop'),
    ('Iluminare iaz Osaga LED', [], 'drop'),
    ('Bazin de carantina complect sistem de filtrare si pompa', ['Bazine carantina koi'], 'uncertain'),
    ('Set aerare iaz Hailea ACO-388D cu furtun și difuzor', ['Seturi aerare complete'], 'drop'),
    # kept: aquarium gear, also when it names a pond
    ('Încălzitor acvariu 50 W', [], 'aquarium_heater'),
    ('Incalzitor cu protectie pentru acvariu cu termostat 25W', ['Incalzitoare'], 'aquarium_heater'),
    ('Incalzitor Schego 100W', ['Incalzitoare iaz'], 'aquarium_heater'),
    ('Pompa apa pentru acvariu, iaz sau fantana arteziana KM 7000', ['Pompe submersibile si Pompe fantani arteziene'], 'circulation_pump'),
    ('Lampa submersibila LED 30 cm alba iluminare acvariu / iaz', [], 'aquarium_light'),
    ('Lampă LED Neon pentru acvariu 60 cm', [], 'aquarium_light'),
]


def test_twins_pond_and_pet_roles(pack):
    rows = [R(1200 + i, t, c, {}) for i, (t, c, _) in enumerate(POND_ROWS)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, POND_ROWS)] == [(t, w) for t, _, w in POND_ROWS]


def test_twins_pump_flow_is_no_tank_volume(pack):
    rows = [R(1300, 'Pompa apa submersibila 3000', [], {}, 'Debit maxim: 3000 litri debit la 0.5 metri: 2200 litri'),
            R(1301, 'Pompa apa submersibila 8500', [], {}, 'Debit maxim: 138 litri pe minut'),
            R(1302, 'Filtru intern pentru acvarii', [], {}, 'Capacitate maxima iaz: 8000L.'),
            R(1303, 'Filtru intern pentru acvarii de până la 100 l', [], {})]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    for k in ('1300', '1301', '1302'):
        assert 'rated_tank_max_l' not in mapped[k]['sp'] and 'rated_tank_l' not in mapped[k]['sp'], (k, mapped[k]['sp'])
    assert _val(mapped['1303']['sp']['rated_tank_max_l']) == 100


TWIN_ROWS = [
    R(1400, 'Încălzitor acvariu 2000 W titan', [], {}),                 # power only: an oversize heater never «se potrivește»
    R(1401, 'Încălzitor acvariu 100 W pentru acvarii de până la 100 l', [], {}),
    R(1402, 'Test pH pentru acvariu', [], {}),                          # the page does not say fresh or marine water
    R(1403, 'Îngrășământ lichid pentru plante, apă dulce', [], {}),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_twins_missing_values_are_unknown(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(TWIN_ROWS, pack)
    assert [roles[r['id']] for r in TWIN_ROWS] == ['aquarium_heater', 'aquarium_heater', 'water_test', 'plant_fertilizer']
    mapped, _ = map_attrs.map_all(TWIN_ROWS, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(TWIN_ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    cases = [('1400', FR60, 'unknown', 'volume'), ('1400', MAR25, 'unknown', 'volume'),
             ('1401', FR60, 'fits', None), ('1401', FR112, 'block', 'volume'),
             ('1402', FR60, 'unknown', 'water'), ('1402', MAR25, 'unknown', 'water'),
             ('1403', FR60, 'fits', None), ('1403', MAR25, 'block', 'water')]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': 'produs/p%s/' % rid, 'host': HOSTS[h]} for rid, h, _, _ in cases])
    for (rid, h, lvl, slot), r in zip(cases, res):
        assert r['lvl'] == lvl, (rid, h, r)
        if slot:
            assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)


# ---------------------------------------------------------------- review round 2 (2026-12-12): 6 false fits on 3 products, pond gear out
REV2_ROWS = [
    # the smaller of two canister models: its own spec row says 80 l; a sentence names the larger model (120 l)
    R(1500, 'Filtru Extern Nordaqua KF-602', ['Filtre Externe'], {'Debit pompă': '400 l/h', 'Volum acvariu recomandat': 'până la 80 l'},
      'Filtru extern pentru acvarii de până la cam 80 l | Pompă de 400 l/h | KF-602 sau KF-603? | Ambele au aceeași pompă. '
      'KF-602 e potrivit pentru acvarii de până la cam 80 l. Pentru acvarii mai mari, de până la 120 l, alege | Nordaqua KF-603'),
    # a cascade filter: «80 - 140l» in the title, «max 45L» on the page: two volumes
    R(1501, 'Filtru cascada pentru acvariu 80 - 140l', ['Filtre cascada'], {}, 'Filtru cascada silențios | - pentru acvariu max 45L | - debit 300 l/h'),
    # a lamp page with a typo range (35 cm lamp that extends to 45 cm)
    R(1502, 'Lampa Nordaqua 24W 6500K', ['Iluminare'], {}, 'Lampa LED de 35 cm, extensibila pana la 45 cm, pentru acvarii intre 35-450cm.'),
    R(1503, 'Lampa LED pentru acvarii 60-90 cm', [], {}),                              # a normal range stays
    R(1504, 'Filtru extern pentru acvarii', [], {'Volum acvariu recomandat': 'până la 200 l'}),
    # the larger model: its page names the smaller one («până la cam 80 l ajunge»)
    R(1505, 'Filtru Extern Nordaqua KF-603', ['Filtre Externe'], {'Volum acvariu recomandat': 'până la 120 l'},
      'Filtru extern pentru acvarii de până la 120 l | KF-603 sau KF-602? | KF-603 e alegerea potrivită spre 100–120 l. '
      'Pentru acvarii de până la cam 80 l ajunge | Nordaqua KF-602'),
]


def test_review2_volume_and_length_values(pack):
    roles, _, _, _ = classify_role.classify_all(REV2_ROWS, pack)
    assert [roles[r['id']] for r in REV2_ROWS] == ['canister_filter', 'internal_filter', 'aquarium_light', 'aquarium_light', 'canister_filter', 'canister_filter']
    mapped, _ = map_attrs.map_all(REV2_ROWS, pack, roles)
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in mapped.items()}
    assert sp['1500'].get('rated_tank_max_l') == 80, sp['1500']      # the spec row and the own sentences, never the other model's 120 l
    assert 'light_tank_cm' not in sp['1502'], sp['1502']             # «35-450cm» is no lamp range
    assert (sp['1503']['light_tank_cm']['lo'], sp['1503']['light_tank_cm']['hi']) == (60, 90)
    assert sp['1504'].get('rated_tank_max_l') == 200
    assert sp['1505'].get('rated_tank_max_l') == 120, sp['1505']


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review2_false_fits_are_gone(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(REV2_ROWS, pack)
    mapped, _ = map_attrs.map_all(REV2_ROWS, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(REV2_ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    cases = [('1500', FR112, 'block', 'volume'), ('1500', FR60, 'fits', None),
             ('1501', FR112, 'unknown', 'volume'),    # two different volumes on one page: «nu știm», never a fit
             ('1501', FR400, 'unknown', 'volume'),    # the range rule is skipped on a conflict: «nu știm»
             ('1502', FR60, 'unknown', 'light'), ('1502', FR240, 'unknown', 'light'), ('1502', FR400, 'unknown', 'light'),
             ('1503', FR60, 'fits', None),
             ('1504', FR112, 'fits', None), ('1504', FR240, 'block', 'volume'),
             ('1505', FR112, 'fits', None), ('1505', FR240, 'block', 'volume')]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': 'produs/p%s/' % rid, 'host': HOSTS[h]} for rid, h, _, _ in cases])
    for (rid, h, lvl, slot), r in zip(cases, res):
        assert r['lvl'] == lvl, (rid, h, r)
        if slot:
            assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)


def test_review2_light_range_patterns_never_read_a_typo(pack):
    rxs = pack['attr_synonyms']['light_tank_cm']['re']
    for t in ('pentru acvarii intre 35-450cm', 'acvarii 30-300 cm', 'lampa 40-600 cm'):
        assert not any(re.search(rx, map_attrs.fold(t), re.I) for rx in rxs), t
    for t in ('pentru acvarii intre 35-45cm', 'acvarii 90-120 cm', '120 - 150 cm'):
        assert any(re.search(rx, map_attrs.fold(t), re.I) for rx in rxs), t


POND_DROP_ROWS = [   # (title, categories, role): pond and garden gear is out of the market (not built, not counted)
    ('Pompa iaz Nordaqua NP 5000', ['Pompe submersibile'], 'drop'),
    ('Cascada 90 cm LED', ['Cascade'], 'drop'),
    ('Filtru sub presiune Nordaqua OPF 8000', ['Filtre sub presiune'], 'drop'),
    ('Set filtrare iaz 9000 litri model 2', ['Seturi filtrare iaz'], 'drop'),
    ('Aerator iaz Nordaqua HAP 100', ['Aeratoare'], 'drop'),
    ('Pompă aer iaz Nordaqua MK-30, 30 l/min, 25 W', ['Aeratoare iaz'], 'drop'),
    ('Furtun Poros Aerare Iaz Nordaqua 25/16 mm', ['Dispozitive aerare'], 'drop'),
    ('Teu pentru furtun de grădină 25/32/40mm', [], 'drop'),
    ('Sterilizator iaz UV-C Nordaqua 24W', ['Sterilizatoare UV-C'], 'drop'),
    ('Aspirator iaz si piscina Nordaqua Vac 4', ['Aspiratoare de iaz'], 'drop'),
    ('Iaz preformat Nordaqua 500 l', ['Acvaristica'], 'drop'),
    ('Bacterii benefice pentru iaz 1 L', ['Tratamente pesti'], 'drop'),
    ('Fântâna arteziana FJ-600', ['Arteziene iaz'], 'drop'),
    # kept: aquarium gear, also when it names a pond
    ('Aerator iaz si acvarii Nordaqua 110 litri / minut', ['Compresor iaz acvariu si aerat'], 'air_pump'),
    ('Pompa apa pentru acvariu, iaz sau fantana arteziana KM 7000', [], 'circulation_pump'),
    ('Filtru cascada pentru acvariu 80 - 140l', ['Filtre cascada'], 'internal_filter'),
    ('Test de nitriți pentru iazuri și acvarii', ['Teste apa'], 'water_test'),
]


def test_review2_pond_and_garden_gear_is_dropped(pack):
    rows = [R(1600 + i, t, c, {}) for i, (t, c, _) in enumerate(POND_DROP_ROWS)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, POND_DROP_ROWS)] == [(t, w) for t, _, w in POND_DROP_ROWS]


# ---------------------------------------------------------------- review round 3 (2026-12-12): non-aquarium items out, «60–120 l» as min and max, conflicts on one page
REV3_ROLE_ROWS = [   # (title, categories, role): a general DIY shop's heating pumps, crop fertilizers, taps, tools, kitchen, baby, car and lighting items
    ('Pompa de circulatie Brandix ALPHA1 L 25-40 130, racord G 1 1/2, 230 V', [], 'drop'),
    ('Pompa dubla circulatie Brandix-Stratos GIGA-D, DN 80/1-21/3,5', [], 'drop'),
    ('Pompa hidrofor Jet 4-4, autoamorsanta cu rezervor de presiune', [], 'drop'),
    ('Pompa submersibila SQ 7-15, debit 7 m3/h', [], 'drop'),
    ('Pompa de podea, fier cromat, cu manometru, 57x35cm', [], 'drop'),
    ('Ingrasamant hidrosolubil 20-20-20+ME, sac 25 kg, pentru fertirigare, sere si solarii', [], 'drop'),
    ('Ingrasamant organo-mineral pentru legume cu fructe, cu guano, NPK 3,5-2,7-7, granulat', [], 'drop'),
    ('Biostimulator radicular si ingrasamant starter, acizi humici si fulvici, 1 L', [], 'drop'),
    ('Corector multiplu de microelemente, fier, zinc, mangan, aplicare foliara si radiculara', [], 'drop'),
    ('Ingrasamant complet solubil, azotat de calciu 15,5% N, perlat, 25 kg', [], 'drop'),
    ('Pamant universal cu perlit, substrat pe baza de turba, pH 6,5, 20 litri', [], 'drop'),
    ('Substrat pentru trandafiri, 50 L, cu turba si humus', [], 'drop'),
    ('Set 12 bucati lopeti rotunde pentru nisip, 300 x 270 mm', [], 'drop'),
    ('Robinet fluture FI-FE PN40, 3/4 inch', [], 'drop'),
    ('Robinet cu bila, D1 cu olandeza si clapeta de sens, 1 x 6/4', [], 'drop'),
    ('Set robineti radiator coltar, robinet tur termostatat si cap termostatic', [], 'drop'),
    ('Robinet coltar slim cromat, 1/2 x 3/8, apa rece/calda', [], 'drop'),
    ('Racord flexibil apa, I-I, L=80 3/8x1/2', [], 'drop'),
    ('Teava PE-RT/AL/PE-RT izolata, 26x3mm, colac 50m', [], 'drop'),
    ('Set 5 bucati niplu zincat redus, 3/4 x 1/2 inch', ['Racorduri'], 'drop'),
    ('Distribuitor alama cu debitmetre, 3 cai, racord teava multistrat 16x1/2 inch', [], 'drop'),
    ('Manometru pentru apa radial, 0-10 bar, racord 1/4 inch', [], 'drop'),
    ('Sifon flexibil pentru cadita cu ventil si cot, 40 mm', [], 'drop'),
    ('Programator irigare, display LCD, 2 iesiri, racord 3/4 inch', [], 'drop'),
    ('Conector reductie pentru furtun, imbinare 1/2-3/4 inch', [], 'drop'),
    ('Cupla rapida aer mama cu filet exterior, 3/8 inch, pentru unelte pneumatice', ['Racorduri'], 'drop'),
    ('Masina de gaurit si insurubat cu percutie fara perii, 18 V', [], 'drop'),
    ('Ferastrau sabie fara perii 18V, cursa 29 mm, 2 viteze', [], 'drop'),
    ('Perie industriala cu sarma de cupru', [], 'drop'),
    ('Perie cu aer cald 800 W, tehnologie ionica, 4 accesorii', [], 'drop'),
    ('Perie verticala pentru curatare cuptoare cu fire din alama', [], 'drop'),
    ('Racleta pentru emulsificator si masini multifunctionale', [], 'drop'),
    ('Aparat de sifon, 2 sticle si barometru', [], 'drop'),
    ('Set spalare pisoar incastrat, cu sifon senzor, 230 V', [], 'drop'),
    ('Incalzitor pentru biberon, control inteligent al temperaturii', [], 'drop'),
    ('Termostat programabil fara fir', [], 'drop'),
    ('Baterie de bucatarie, pipa inalta rabatabila, cartus ceramic 40 mm', [], 'drop'),
    ('Filtru combinat Rd40 A2P3, EN 143 si EN 14387', [], 'drop'),
    ('Filtru statie A/C 7950024130', [], 'drop'),
    ('Filtru de zgomot pentru semnal audio, intre player si amplificator', [], 'drop'),
    ('Panou LED rotund rosu 12+4W, 840 lm, 6500K', [], 'drop'),
    ('Panou LED patrat 60x60 cm, 40W, 2800 lm, 4500K', [], 'drop'),
    ('Banda LED cu 2 randuri de LED-uri, 14 W/m, 240 LED', [], 'drop'),
    ('Termometru bucatarie de buzunar, 0-100 gr C, sonda inox', [], 'drop'),
    ('Incubator electric cu termometru, 60 oua', [], 'drop'),
    ('Dezinfectant spray 750 ml, fara alcool, bactericid, levuricid', [], 'drop'),
    # pet grooming brushes are no aquarium cleaning tools; pet food is no light; fountain pumps are no aquarium pumps
    ('Perie din cauciuc, 13,3x9,2cm', [], 'drop'),
    ('Perie retractabila 2 randuri', [], 'drop'),
    ('Perie dubla ovala', [], 'drop'),
    ('Perie moale din plastic', [], 'drop'),
    ('Perie pentru scame dubla', [], 'drop'),
    ('Perie cu maner din lemn, ace din metal invelite in plastic', [], 'drop'),
    ('Perie pentru animale mici', [], 'drop'),
    ('Mini Grain Free Light & Sterilised iepure si somon', [], 'drop'),
    ('Pompa solara Nordaqua 1500', [], 'drop'),
    ('Set pompe jet de apa cu LED', [], 'drop'),
    # the departments of a general DIY shop are not the aquarium market (whatever the title says)
    ('Ingrasamant lichid cu microelemente, Fe 5%, Mn 4%, 1 kg', ['Fitofarmacie', 'Ingrasaminte'], 'drop'),
    ('Pompa submersibila, debit 7 m3/h', ['Sanitare', 'Apa', 'Pompe Submersibile'], 'drop'),
    ('Filtru auto pentru habitaclu', ['Auto'], 'drop'),
    ('Lampa LED 12 W', ['Materiale de constructii', 'Electrice si iluminat'], 'drop'),
    # kept: aquarium gear
    ('Filtru intern pentru acvariu 1100 L/h', ['Petshop'], 'internal_filter'),
    ('Pompa de circulatie pentru acvariu 3000 l/h', [], 'circulation_pump'),
    ('Pompa de valuri 6000 l/h cu suport magnetic', [], 'circulation_pump'),
    ('Banda LED pentru acvariu 60 cm', [], 'aquarium_light'),
    ('Lampă LED pentru acvarii 60-80 cm', [], 'aquarium_light'),
    ('Ingrasamant lichid pentru plante de acvariu, 250 ml', [], 'plant_fertilizer'),
    ('Îngrășământ lichid pentru plante, apă dulce', [], 'plant_fertilizer'),
    ('Substrat nutritiv pentru plante de acvariu 3 l', [], 'aquarium_substrate'),
    ('Incalzitor acvariu cu termostat 100 W', [], 'aquarium_heater'),
    ('Furtun transparent 12/16 mm 3 m', [], 'aquarium_hose'),
    ('Perie pentru curatat geamul acvariului', [], 'aquarium_cleaning'),
    ('Perie curățare', [], 'aquarium_cleaning'),
    ('Sifon acvariu autoamorsant cu racleta pentru alge', [], 'aquarium_cleaning'),
    ('Magnet curatare acvariu M', [], 'aquarium_cleaning'),
    ('Condiționer de apă pentru apă dulce și sărată', [], 'water_conditioner'),
]


def test_review3_non_aquarium_items_are_dropped(pack):
    rows = [R(1700 + i, t, c, {}) for i, (t, c, _) in enumerate(REV3_ROLE_ROWS)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, REV3_ROLE_ROWS)] == [(t, w) for t, _, w in REV3_ROLE_ROWS]


REV3_ROWS = [
    # a spec range («60–120 l») with the other models' ranges in the text: the range port is a conflict, the reader took the upper bound as a maximum
    R(1800, 'Filtru Intern Nordaqua Orca 350', ['Filtre Interne'], {'Volum acvariu recomandat': '60–120 l'},
      'Filtru intern pentru acvarii de 60–120 l | : 250 l/h, pentru acvarii de 20–60 l | : 600 l/h, pentru acvarii de 120–250 l'),
    # a lily-pipe set: the title names size M (13 mm, for 12/16 hoses), the page the facts of size L (16/22)
    R(1801, 'Lily pipe Nordaqua Flow M - 13mm', ['Furtunuri'], {'Furtun adecvat': '16/22 mm'}),
    R(1802, 'Lily pipe Nordaqua Flow L - 17mm', ['Furtunuri'], {'Furtun adecvat': '16/22 mm'}),
    R(1803, 'Lily pipe Nordaqua Flow M - 13mm v2', ['Furtunuri'], {'Furtun adecvat': '12/16 mm'}),
    R(1804, 'Furtun acvariu verde 12 X 16 mm', ['Furtunuri'], {'Diametru furtun': '12/16 mm'}),
    # two different maxima on one page: «nu știm»
    R(1805, 'Filtru extern Nordaqua 300 Thermo', ['Filtre Externe'], {},
      'Potrivit pentru apă marină (sărată) | Potrivit pentru acvarii: maxim 300L | Recomandare: max. 150 L | Debit maxim: 1000 l/h'),
    R(1806, 'Filtru extern Nordaqua 200', ['Filtre Externe'], {}, 'Pentru acvarii de până la 200 l | Volum maxim: 200 l | Debit maxim: 800 l/h'),
]


def test_review3_two_maxima_are_unknown(pack):
    roles, _, _, _ = classify_role.classify_all(REV3_ROWS, pack)
    mapped, _ = map_attrs.map_all(REV3_ROWS, pack, roles)
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in mapped.items()}
    assert 'rated_tank_max_l' not in sp['1805'], sp['1805']          # «maxim 300L» and «max. 150 L»
    assert sp['1806'].get('rated_tank_max_l') == 200, sp['1806']     # the same maximum twice is one value
    assert sp['1801']['hose_mm'] == '16/22' and sp['1803']['hose_mm'] == '12/16' and sp['1804']['hose_mm'] == '12/16'


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review3_engine_verdicts(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(REV3_ROWS, pack)
    assert [roles[r['id']] for r in REV3_ROWS] == ['internal_filter'] + ['aquarium_hose'] * 4 + ['canister_filter'] * 2
    mapped, _ = map_attrs.map_all(REV3_ROWS, pack, roles)
    assert 'rated_tank_l' not in mapped['1800']['sp'] and 'rated_tank_max_l' not in mapped['1800']['sp']
    # the checked page reading (ai_read) of the spec row, as the export writes it: one number with its quote
    mapped['1800']['sp']['rated_tank_max_l'] = {'v': 120.0, 'q': 'Volum acvariu recomandat: 60–120 l'}
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(REV3_ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    cases = [('1800', MAR25, 'warn', 'volume_low'),     # 25 l is under the written minimum 60 l: a warning, never «se potrivește»
             ('1800', FR60, 'fits', None), ('1800', FR112, 'fits', None), ('1800', FR240, 'block', 'volume'),
             ('1801', FR60, 'unknown', 'hose'), ('1801', FR400, 'unknown', 'hose'),   # title M - 13mm, page 16/22: «nu știm», never a block
             ('1802', FR60, 'block', 'hose'),                                         # L - 17mm and 16/22 agree: a real block
             ('1803', FR60, 'fits', None),
             ('1804', FR60, 'fits', None),
             ('1805', FR240, 'unknown', 'volume'), ('1805', MAR25, 'unknown', 'volume'),
             ('1806', FR112, 'fits', None), ('1806', FR240, 'block', 'volume')]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': 'produs/p%s/' % rid, 'host': HOSTS[h]} for rid, h, _, _ in cases])
    for (rid, h, lvl, slot), r in zip(cases, res):
        assert r['lvl'] == lvl, (rid, h, r)
        if slot:
            assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)


# ---------------------------------------------------------------- review round 4 (2026-12-31)
def test_review4_recommendation_and_designed_for_are_maxima(pack):
    """«Recomandare: până la N de litri» and «conceput pentru acvariile de până la N de litri» are maxima: two different maxima = «nu știm»"""
    rows = [R(1900, 'Filtru extern Nordaqua 850 Thermo', ['Filtre Externe'], {},
              'Potrivit pentru acvarii de până la maximum 850 L | Recomandare: până la 240 de litri | Debit maxim: 1550 litri/oră'),
            R(1901, 'Filtru extern Nordaqua Thermo 2 250', ['Filtre Externe'], {},
              'Filtrul cu încălzitor este conceput pentru acvariile de până la 250 de litri. | Recomandat pentru acvarii de până la 100 litri'),
            R(1903, 'Filtru extern Nordaqua 500', ['Filtre Externe'], {}, 'Filtrul este proiectat pentru acvarii de până la 500 de litri.'),
            R(1902, 'Filtru extern Nordaqua 120', ['Filtre Externe'], {}, 'Ideal pentru acvarii de până la 120 de litri.')]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    for rid in ('1900', '1901'):
        assert 'rated_tank_max_l' not in mapped[rid]['sp'] and 'rated_tank_max_l' in mapped[rid]['conflicts'], mapped[rid]
    assert _val(mapped['1902']['sp']['rated_tank_max_l']) == 120 and _val(mapped['1903']['sp']['rated_tank_max_l']) == 500
    # a marine salt that says «sea salt» states the water, the brand in front of it does not
    salt = [R(1950, 'Tropic Marin sea salt 10 kg', [], {}), R(1951, 'Sare Tropic Marin 10 kg', [], {})]
    sp = _sp(salt, 'marine_salt')
    assert [(sp[r['id']].get('water_type') or {}).get('k') for r in salt] == ['marine', None]


def test_review4_brand_names_are_no_water_type(pack):
    """«Marin» / «Reef» inside a brand or product line name says nothing about the water; a real water statement still counts"""
    cases = [('Carbon activ Tropic Marin 400 g', {}, None), ('Test PO4 Tropic Marin', {}, None), ('Sera Marin Silicate Clear', {}, None),
             ('Solutie Fauna Marin 100 ml', {}, None), ('Accesoriu EcoTech Marine', {}, None), ('Aditiv Reef Factory 1 l', {}, None),
             ('Aditiv Blue Marine', {}, None),
             ('Sare Tropic Marin pentru recif', {}, 'marine'), ('Test apa marina Tropic Marin', {}, 'marine'),
             ('Carbon Tropic Marin', {'Utilizare': 'apă dulce și apă marină'}, 'both'),
             ('Carbon Tropic Marin pentru apă dulce', {}, 'fresh'), ('Sera Aqua Test Box Marin', {}, 'marine'),
             ('Aditiv marin 1 l', {}, 'marine'), ('Marina Jet JF75 filtru intern', {}, None), ('Filtru Marina i110', {}, None),
             ('Sare marina 7 kg', {}, 'marine'), ('Apa marina 20 l', {}, 'marine')]
    rows = [R(1910 + i, t, [], s) for i, (t, s, _) in enumerate(cases)]
    sp = _sp(rows, 'water_conditioner')
    assert [(r['title'], (sp[r['id']].get('water_type') or {}).get('k')) for r in rows] == [(t, k) for t, _, k in cases]


def test_review4_cascade_filter_is_aquarium_gear(pack):
    """«filtru … cascadă» is an aquarium filter, never pond gear, also without «acvariu» in the title"""
    cases = [('Filtru extern Nordaqua 2 cascada', 'canister_filter'), ('Filtru cascada Nordaqua Mini', 'internal_filter'),
             ('Pompa cascada iaz Nordaqua', 'drop')]
    rows = [R(1930 + i, t, [], {}) for i, (t, _) in enumerate(cases)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(r['title'], roles[r['id']]) for r in rows] == cases


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review4_two_maxima_stay_unknown_with_a_filled_value(pack):
    """the export may fill the maximum from an AI read although the page gives two maxima: the recommendation keeps the verdict «nu știm»"""
    from portmatch.engine import bundle, run
    rows = [R(1960, 'Filtru extern Nordaqua 850', ['Filtre Externe'], {}, 'Potrivit pentru acvarii de până la maximum 850 L | Recomandare: până la 240 de litri'),
            R(1961, 'Filtru extern Nordaqua 90', ['Filtre Externe'], {}, 'Recomandat pentru acvarii de până la 90 litri')]
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    assert _val(mapped['1960']['sp']['rated_tank_rec_l']) == 240 and 'rated_tank_max_l' in mapped['1960']['conflicts']
    mapped['1960']['sp']['rated_tank_max_l'] = {'v': 850.0, 'q': 'Potrivit pentru acvarii de până la maximum 850 L'}
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    cases = [('1960', FR60, 'unknown'), ('1960', FR400, 'unknown'), ('1961', FR60, 'fits'), ('1961', FR240, 'block')]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': 'produs/p%s/' % rid, 'host': HOSTS[h]} for rid, h, _ in cases])
    assert [r['lvl'] for r in res] == [c[2] for c in cases], res


# ---------------------------------------------------------------- review round 6 (2026-12-31): independent test, invented rows
R6_ROWS = [   # (id, title, role before the pack sees it is None, spec, desc)
    (900, 'Lampă LED pentru acvarii de 90-110 cm', {}, ''),
    (901, 'Lampă LED suspendată pentru acvarii de 90-110 cm', {}, ''),
    (902, 'Filtru extern pentru acvarii de 100-200 litri', {'Tip apa': 'dulce'}, ''),
    (903, 'Robinet filtru extern 12/16 mm', {}, ''),
    (904, 'Sterilizator UV pentru acvariu', {'Volum acvariu': 'până la 200 l'}, 'Racord furtun 16/22 mm.'),
    (905, 'Tubulatura filtru extern Termix HW-900 16/22 mm', {}, ''),
    (906, 'Protecție creveți pentru filtru, intrare 12/16 mm', {}, ''),
    (907, 'Filtru extern cu prefiltru pentru acvarii de 100-200 litri', {}, ''),
]


def test_review6_roles(pack):
    rows = [R(i, t, [], sp, d) for i, t, sp, d in R6_ROWS]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [roles[r['id']] for r in rows] == ['aquarium_light', 'aquarium_light', 'canister_filter', 'aquarium_hose',
                                              'uv_sterilizer', 'aquarium_hose', 'aquarium_hose', 'canister_filter']


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review6_verdicts(pack):
    from portmatch.engine import bundle, run
    rows = [R(i, t, [], sp, d) for i, t, sp, d in R6_ROWS]
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    fr = {'tank_l': 150, 'tank_len_cm': 100, 'water_type': 'fresh', 'hose_mm': '12/16'}
    cases = [(900, dict(fr, tank_len_cm=60), 'warn'), (900, dict(fr, tank_len_cm=150), 'warn'), (900, dict(fr, tank_len_cm=80), 'warn'),
             (900, fr, 'fits'), (901, dict(fr, tank_len_cm=60), 'warn'),
             (902, dict(fr, water_type='marine'), 'warn'), (902, fr, 'fits'),
             (903, fr, 'fits'), (903, dict(fr, hose_mm='16/22'), 'block'),
             (904, dict(fr, hose_mm='16/22'), 'fits'), (904, fr, 'block'), (904, dict(fr, hose_mm='16/22', tank_l=400), 'block'),
             (905, dict(fr, hose_mm='16/22'), 'unknown'), (905, fr, 'block'), (906, dict(fr, hose_mm='16/22'), 'block')]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': rows[i - 900]['url'][len(shop['url_base']):], 'host': h} for i, h, _ in cases])
    got = [(i, r['lvl']) for (i, _, _), r in zip(cases, res)]
    assert got == [(i, want) for i, _, want in cases], [r['msg'] for r in res]
