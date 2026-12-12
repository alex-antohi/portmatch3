"""The wheels market pack (knowledge/wheels, a port of the wheel part of the v1 pack `auto`): it loads, it validates, every rule
that can block has a basis and a source, every port has a unit or an enum and a Romanian label, every role is in the catalogue and
in the scope, the Romanian shop words map to ports, and the engine gives the verdicts of the v1 wheel decisions on invented rows."""
import json
import re
import shutil
import tempfile
from pathlib import Path

import jsonschema
import pytest

from portmatch import paths
from portmatch.build import classify_role, make_config, make_data, map_attrs
from portmatch.market.gap import fit_ports
from portmatch.ai.category_map import market_roles
from portmatch.packs import NOT_ROLES, attr_labels, in_scope, judged, load_pack, load_roles

MARKET = 'wheels'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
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


# ---------------------------------------------------------------- loads and validates
def test_loads_and_index_schema(pack):
    jsonschema.validate(jl(paths.pack_dir(MARKET) / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    assert pack['domain'] == MARKET
    for k in ('attr_synonyms', 'role_rules', 'types', 'roles', 'ports', 'groups', 'name_ro', 'scope'):
        assert pack.get(k), k
    assert rules_of(pack) and set(pack['engine']['msgs']) >= {'empty_host', 'nothing_related'}
    assert pack['blocked_sites'] == [] and pack['readable_sites'] == []   # no shop named in git


def test_files_are_json_and_lf():
    files = [f for f in KDIR.rglob('*') if f.is_file()] + [Path(__file__)]
    assert len(files) > 30
    for f in files:
        b = f.read_bytes()
        assert b'\r\n' not in b, f
        if f.suffix == '.json':
            json.loads(b.decode('utf-8'))


def test_only_test_domains_or_reference_sources():
    """an evidence link to a shop page is an invented *.example.test host; only reference sources (no shop) keep their host"""
    keep = {'cararac.com', 'schrader-pacific.com', 'www.tirereview.com', 'en.wikipedia.org', 'de.wikipedia.org', 'committee.iso.org',
            'hrsprings.com', 'mcgard.com', 'shop.mcgard.com', 'wegmann-automotive.com', 'www.wheel-size.com'}
    for f in KDIR.rglob('*.json'):
        for host in re.findall(r'https?://([^/"\s]+)', f.read_text(encoding='utf-8')):
            assert host.endswith('.example.test') or host in keep, (f.name, host)


# ---------------------------------------------------------------- rules: kind, basis, source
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


def test_every_rule_that_can_block_has_a_source(pack):
    for r in rules_of(pack):
        if _can_block(r):
            assert (r.get('src') or {}).get('text') or (r.get('src') or {}).get('quote'), r['id']


def _evidence():
    return {q['id']: q for q in jl(KDIR / 'evidence' / 'wheels.json')['quotes']}


def _site(url):
    """the registered domain of a source (en. and de.wikipedia.org are one source; mcgard.com and shop.mcgard.com too)"""
    return '.'.join(re.match(r'https://([^/]+)/', url).group(1).split('.')[-2:])


def test_evidence_file_entries():
    ev = jl(KDIR / 'evidence' / 'wheels.json')
    assert ev['market'] == MARKET and ev['quotes']
    ids = [q['id'] for q in ev['quotes']]
    assert len(ids) == len(set(ids))
    for q in ev['quotes']:
        assert q['url'].startswith('https://') and not q['url'].split('/')[2].endswith('.example.test'), q['id']   # never a shop page
        assert q['kind'] in ('standard', 'maker', 'reference'), q['id']
        assert 0 < len(q['quote'].split()) < 15, q['id']
        assert re.fullmatch(r'\d{4}-\d\d-\d\d', q['read']) and q['rules'], q['id']


def test_every_rule_has_evidence(pack):
    """every engine rule names a quote of evidence/wheels.json, and that quote names the rule back"""
    ev = _evidence()
    ids = {r['id'] for r in rules_of(pack)}
    for r in rules_of(pack):
        e = ev.get(r.get('evidence_id'))
        assert e, r['id']
        assert r['id'] in e['rules'] and e['url'] == r['evidence_url'] and e['quote'] == r['evidence_quote'], r['id']
        for x in r.get('evidence_also') or []:
            assert x in ev and r['id'] in ev[x]['rules'], (r['id'], x)
    for e in ev.values():
        assert set(e['rules']) <= ids, e['id']
        for rid in e['rules']:
            r = next(x for x in rules_of(pack) if x['id'] == rid)
            assert e['id'] in [r['evidence_id']] + (r.get('evidence_also') or []), (e['id'], rid)


def test_no_block_without_a_blocking_basis(pack):
    """practice and premise never block (the engine caps them to warn): no block case, and the messages say «Atenție»"""
    for r in rules_of(pack):
        if r['basis'] in ('practice', 'premise'):
            assert all(c['lvl'] != 'block' for c in r.get('cases') or []), r['id']
            assert not str((r.get('msgs') or {}).get('block', 'Atenție:')).startswith('Nu se potrivește'), r['id']


def test_blocking_rules_have_two_sources(pack):
    """a rule that can block: 2 independent sites, one of them a standard body or a maker sheet; a warn rule needs 1"""
    ev = _evidence()
    for r in rules_of(pack):
        qs = [ev[i] for i in [r['evidence_id']] + (r.get('evidence_also') or [])]
        if _can_block(r):
            assert len({_site(q['url']) for q in qs}) >= 2, r['id']
            assert any(q['kind'] in ('standard', 'maker') for q in qs), r['id']


def test_tolerances_have_a_source(pack):
    """a warn band (tol) cites a quote id; an `assumed` band never sits on a rule that can block"""
    ev = _evidence()
    for r in rules_of(pack):
        t = r.get('tolerance')
        if r.get('tol'):
            assert t and t['minus'] == r['tol'], r['id']
        if t:
            assert t['source'] in ev or t['source'] == 'assumed', r['id']
            if t['source'] == 'assumed':
                assert not _can_block(r), r['id']


def test_deep_research_files(pack):
    """decisions.md names every rule; terms.md has 40 terms or more; the gaps and the open questions are not empty"""
    dec = (KDIR / 'decisions.md').read_text(encoding='utf-8')
    for r in rules_of(pack):
        assert '`%s`' % r['id'] in dec, r['id']
    terms = [ln for ln in (KDIR / 'terms.md').read_text(encoding='utf-8').splitlines()
             if ln.startswith('| ') and ln.rstrip().endswith('| unknown |') or re.search(r'\|\s*\d+\s*\|$', ln)]
    assert len(terms) >= 40
    assert pack['known_gaps'] and pack['open_questions']


def test_list_basis_blocks_cite_the_page(pack):
    for r in rules_of(pack):
        if r['basis'] == 'list' and _can_block(r):
            assert str(r.get('quote', '')).startswith(('sp.', 'p.t')) or all(c.get('quote') for c in r.get('cases') or []), r['id']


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
        for k in ('tol_lo', 'tol_hi', 'edge_hi', 'edge_lo'):
            if k in m:
                assert m[k].startswith('Atenție:'), (r['id'], k)
        for k in ('missing_prod', 'missing_host', 'unknown', 'out_of_enum'):
            if k in m:
                assert m[k].startswith('Nu știm:'), (r['id'], k)
        for c in r.get('cases') or []:
            want = {'block': ('Nu se potrivește',), 'warn': ('Atenție:',), 'unknown': ('Nu știm:',), 'fits': ('Se potrivește:',)}[c['lvl']]
            assert c['msg'].startswith(want), r['id']


def test_hub_rules_split_by_written_decimals(pack):
    """v1 `contain` with rounded_dec 0.15 / rounded_int: one rule per way the page writes the hole (two decimals strict, one decimal
    up to 0,15 mm under = warn, a whole number up to 1 mm under = warn); never two of them on one value"""
    for base in ('spacer_hub', 'adapter_hub'):
        rs = {r['id']: r for r in rules_of(pack) if r['id'].startswith(base) and r['kind'] == 'range_fit'}
        assert set(rs) == {base, base + '_dec1', base + '_int'}
        assert 'tol' not in rs[base] and rs[base + '_dec1']['tol'] == 0.15 and rs[base + '_int']['tol'] == 0.99
        rx = [r['applies']['any'][0]['re'] for r in rs.values()]
        for v in ('57.1', '57', '72.56'):
            assert sum(bool(re.search(x, v)) for x in rx) == 1, v


# ---------------------------------------------------------------- ports: unit or enum, labels
def test_no_port_without_a_unit_or_an_enum(pack):
    syn = pack['attr_synonyms']
    for a, e in syn.items():
        assert e['type'] in ('number', 'range', 'enum', 'bool'), a
        assert set(e.get('roles') or []) <= type_roles(pack), a
        if e['type'] == 'number':
            assert e.get('to') is not None, a
        for rx in (e.get('re') or []) + [x for v in (e.get('enum') or {}).values() for x in v] if isinstance(e.get('enum'), dict) else e.get('re') or []:
            re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] in ('numeric', 'enum', 'range', 'bool'), p['key']
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro'), p['key']
        assert p['side'] == 'buyer' or p.get('label_product_ro'), p['key']
    labels = pack['engine']['labels']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))) - {'fin'}:
        if a.endswith('_q'):
            continue
        assert a in syn, 'a rule reads sp.%s and no attr_synonyms entry fills it' % a
        assert a in ports, a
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
    assert slots['hub_bore']['type'] == 'number' and slots['bolt_pattern']['type'] == 'select'


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'thread_size', 'mounting_seat', 'bolt_pattern', 'center_bore_mm', 'inner_diameter_mm', 'outer_diameter_mm', 'valve_hole'} <= set(fp)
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
    assert used - set(NOT_ROLES) <= cat, sorted(used - cat)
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


def test_hosts_use_rule_slots():
    h = jl(KDIR / 'hosts.json')
    pack = load_pack(MARKET)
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


def test_rounds_and_pair_slots():
    r = jl(KDIR / 'rounds.json')
    assert r['market'] == MARKET and r['thresholds']['max_false_allows'] == 0 and r['rounds'] == []
    doc = jl(KDIR / 'pair_slots.json')
    jsonschema.validate(doc, jl(paths.SCHEMA / 'pair_slots.schema.json'))
    assert doc['market'] == MARKET


# ---------------------------------------------------------------- shop rows (invented, written like the pages of the v1 rounds)
def R(i, t, cats, spec, desc=''):
    return {'id': str(i), 'title': t, 'categories': cats, 'spec': spec, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


ROWS = [
    R(1, 'Prezon roata M14x1.5 28mm cap sferic R13 cheie 17', ['Prezoane'], {}),
    R(2, 'Prezon roata M12x1.25 35mm cap conic cheie 17', ['Prezoane'], {}),
    R(3, 'Piulita roata M12x1.5 conica cheie 19', ['Piulite'], {}),
    R(4, 'Set 2 distantiere 20mm 5x112 CB 57.1 prindere dubla', ['Distantiere'], {'Filet': 'M14x1.5'}),
    R(5, 'Distantiere 5mm 5x112 slip on', ['Distantiere'], {'Gaura centrala': '66.5'}),
    R(6, 'Inele de centrare 72.6-57.1', ['Inele de centrare'], {'Diametru exterior': '72.6 mm', 'Diametru interior': '57.1 mm'}),
    R(7, 'Inele de centrare 72.6-60.1', ['Inele de centrare'], {'Diametru exterior': '72.6 mm', 'Diametru interior': '60.1 mm'}),
    R(8, 'Valva auto TR413 tubeless', ['Valve'], {}),
    R(9, 'Adaptor PCD de la 5x100 la 5x112 20mm', ['Distantiere'], {'Alezaj butuc': '57.1/57.1'}),
    R(10, 'Valva camion V3.20.1 clamp-in', ['Valve'], {}),
    R(11, 'Senzor presiune TPMS 433 MHz', ['Senzori presiune'], {}),
    R(12, 'Distantiere 15mm 5x112 CB 57', ['Distantiere'], {'Filet': 'M14x1.5', 'Tip montaj': 'prindere dubla (prezoane fixare distantier)'}),
    R(13, 'Piulita roata ATV M10x1.25 conica', ['Piulite'], {}),
    R(14, 'Bolt roata M12x1.5 cu randalina', ['Bolturi'], {}),
    R(15, 'Cheie roti in cruce 17-19-21-23', ['Chei roti'], {}),
    R(16, 'Valva TPMS TR413R', ['Valve'], {}, 'Se potriveste jantelor din otel sau aluminiu cu un orificiu pentru valva de 11,3 mm.'),
    R(17, 'Piulita roata M12x1.5 cheie 21', ['Piulite'], {'Tip scaun': 'ghidaj'}),
    R(18, 'Piulita roata M12x1.25 plata cu saiba', ['Piulite'], {}),
]
WANT_ROLES = ['wheel_bolt', 'wheel_bolt', 'wheel_nut', 'wheel_spacer', 'wheel_spacer', 'wheel_centering_ring', 'wheel_centering_ring',
              'tyre_valve', 'wheel_adapter', 'tyre_valve', 'tpms_sensor', 'wheel_spacer', 'wheel_nut', 'wheel_stud', 'tool',
              'tyre_valve', 'wheel_nut', 'wheel_nut']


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
    sp = {k: {a: _val(v) for a, v in m['sp'].items()} for k, m in built[2].items()}
    assert sp['1'] == {'thread_size': 'M14x1.5', 'mounting_seat': 'sphere_r13'}
    assert sp['3'] == {'thread_size': 'M12x1.5', 'mounting_seat': 'cone'}
    assert sp['4']['bolt_pattern'] == ['5x112'] and sp['4']['center_bore_mm'] == 57.1 and sp['4']['mount'] == 'double' and sp['4']['car_thread_size'] == 'M14x1.5'
    assert sp['6'] == {'outer_diameter_mm': 72.6, 'inner_diameter_mm': 57.1}
    assert sp['8'] == {'valve_hole': '11.5'}
    assert sp['9']['car_side_pattern'] == '5x100' and sp['9']['car_side_hub_mm'] == 57.1
    assert sp['10'] == {'vehicle_kind': 'truck', 'valve_hole': '9.7'}
    assert sp['11'] == {}   # never a value the page does not give
    assert sp['14']['stud_kind'] == 'press_in'
    assert sp['16'] == {'valve_hole': '11.3'}   # ISO 14960 / Wegmann: the passenger-car hole is 11,3 (+0,4) mm
    assert sp['17']['mounting_seat'] == 'shank'   # «Tip scaun: ghidaj»: the flat seat with a shank (guide) of Japanese nuts
    assert sp['18']['mounting_seat'] == 'flat'    # «plat cu saiba» alone: also the flat washer nuts of other makes (known gap), never read as shank


HOSTS = jl(KDIR / 'hosts.json')['hosts']
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', 'VW Golf 7', {}, 'fits', None),
    ('1', 'Mercedes C-Class W205', {}, 'block', 'seat_r'),           # R13 on an R14 seat
    ('1', 'BMW 3 Series F30', {}, 'block', 'thread'),
    ('2', 'BMW 3 Series F30', {}, 'block', 'thread'),                 # M12x1.25 on M14x1.25
    ('3', 'Ford Focus 3', {}, 'fits', None),
    ('3', 'Dacia Logan 2', {}, 'block', 'fastener'),                  # a nut on a car with bolts
    ('4', 'VW Golf 7', {}, 'unknown', 'fastener'),                    # twins round: a double spacer, its car fixing not on the page
    ('4', 'VW Golf 7', {'center_bore_mm': 57.1}, 'unknown', 'fastener'),
    ('4', 'Mercedes C-Class W205', {}, 'block', 'hub'),               # 57,1 mm hole on a 66,6 mm hub
    ('5', 'VW Golf 7', {}, 'warn', 'hub'),                            # 66,5 on 57,1: a centring ring is needed
    ('5', 'Mercedes C-Class W205', {}, 'warn', 'hub'),                # 66,5 (one decimal) on 66,6: maybe rounded, check (decision 2026-11-28)
    ('6', 'VW Golf 7', {}, 'warn', 'ring_od'),                        # rim bore not given (principle C6)
    ('6', 'VW Golf 7', {'center_bore_mm': 72.6}, 'fits', None),
    ('6', 'BMW 3 Series F30', {}, 'block', 'ring_id'),
    ('7', 'VW Golf 7', {'center_bore_mm': 72.6}, 'warn', 'ring_id'),   # ring hole 3 mm larger than the hub: loose, no source for the play (O1)
    ('7', 'VW Golf 7', {'center_bore_mm': 72.0}, 'block', 'ring_od'),  # ring 72,6 mm outside in a 72,0 mm rim bore: does not go in
    ('6', 'VW Golf 7', {'center_bore_mm': 73.1}, 'warn', 'ring_od'),   # ring 72,6 in a 73,1 mm rim bore: loose (O1)
    ('8', 'VW Golf 7', {}, 'warn', 'tpms_note'),
    ('9', 'VW Golf 7', {}, 'block', 'pcd'),                           # car side 5x100
    ('10', 'VW Golf 7', {}, 'block', 'vehicle'),
    ('11', 'VW Golf 7', {}, 'unknown', 'valve'),
    ('12', 'VW Golf 7', {}, 'warn', 'hub'),                           # «CB 57» on 57,1: rounded, check
    ('13', 'Toyota Corolla E210', {}, 'block', 'vehicle'),
    ('14', 'Dacia Logan 2', {}, 'block', 'fastener'),                 # a press-in stud on a hub with threaded holes
    ('15', 'VW Golf 7', {}, 'unknown', 'tool'),
    ('16', 'VW Golf 7', {}, 'warn', 'tpms_note'),                      # the 11,3 mm valve fits the 11,5 mm class (part `valve` fits)
    ('17', 'Ford Focus 3', {}, 'block', 'seat'),                       # a shank nut on a cone seat
    ('17', 'Ford Focus 3', {'mounting_seat': 'shank'}, 'fits', None),
]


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
        res = run.evaluate(p, [{'u': url[rid], 'host': dict(HOSTS[h], **extra)} for rid, h, extra, _, _ in EXPECT])
        for (rid, h, extra, lvl, slot), r in zip(EXPECT, res):
            assert r['lvl'] == lvl, (rid, h, extra, r)
            if slot:
                assert any(x['slot'] == slot and x['lvl'] == lvl for x in r['parts']), (rid, h, r)
        v16 = res[[e[0] for e in EXPECT].index('16')]
        assert [x['lvl'] for x in v16['parts'] if x['slot'] == 'valve'] == ['fits'], v16
        # an empty host blocks only a part the page names for another kind of vehicle (identity, page title quoted)
        empty = run.evaluate(p, [{'u': url[r['id']], 'host': {}} for r in ROWS])
        for r, x in zip(ROWS, empty):
            if x['lvl'] == 'block':
                assert [q['slot'] for q in x['parts'] if q['lvl'] == 'block'] == ['vehicle'], (r['id'], x)


# ---------------------------------------------------------------- round 2 (AI answers of w01-w11): roles and labels
ROLE_ROWS = [   # (title, categories, role): invented rows written like the pages the AI answers flagged
    ('Flansa evacuare F10 BMW (N57S, N57N)', ['Flanse'], 'uncertain'),
    ('Flansa downpipe T3/T4 V-Band 63.5mm clapeta Wastegate', ['Flanse'], 'uncertain'),
    ('Flansa pentru traseu evacuare, 54mm', ['Flanse'], 'uncertain'),
    ('Flansa sonda lambda M18x1.5 45', ['Accesorii'], 'uncertain'),
    ('Flansa fiting retur ulei T3 T4 AN4', ['Turbine'], 'uncertain'),
    ('Kit prezoane chiulasa pentru BMW 520d M47D20', ['Garnituri'], 'uncertain'),
    ('Prezoane chiulasa VW 1.9 TDI', ['Prezoane'], 'uncertain'),
    ('Distantier butuc volan 12.5mm', ['Butuc volan'], 'uncertain'),
    ('Flansa universala pentru echilibrat roti fara gaura centrala 3, 4, 5 prezoane', ['Conuri', 'Masini echilibrat'], 'uncertain'),
    ('Piulita rapida 40X4mm', ['Masini echilibrat'], 'uncertain'),
    ('Piulita de fixare rapida 36 X 3mm pentru masina de echilibrat roti', [], 'uncertain'),
    ('Capac piulita rapida cu protectie cauciuc', ['Masini echilibrat'], 'uncertain'),
    ('Blow Off BOV Kompact EM Toyota Yaris GR', ['Valve Blow Off'], 'uncertain'),
    ('Adaptor vacuum Turbo Boost, VAG 1.0 TSI', ['Valve Blow Off'], 'uncertain'),
    ('KIT FLANSE inaltare suspensie +5cm Nissan Pathfinder R51', ['Suspensii'], 'car_part'),
    ('Distantiere amortizoare pentru Suzuki Jimny 1998-2018 +4cm', ['Suspensii'], 'car_part'),
    ('Flanse brat reglabile (fata) drift BMW E30/E36', ['Suspensie'], 'car_part'),
    # valves and their accessories in a «caps for bolts and valves» or a «valves» category
    ('Set 4 Valve Metalice Cromate cu capac hexagonal', ['Capace Prezoane și Valve'], 'tyre_valve'),
    ('Set 4 capacele auto pentru ventil, din aluminiu, model Hexagon', ['Capace Prezoane și Valve'], 'valve_accessory'),
    ('Set 2 Capace Valva cu LED Verde', ['Capace Prezoane și Valve'], 'valve_accessory'),
    ('Set 5 Ventile pentru valva Auto, Moto din metal', ['Capace Prezoane și Valve'], 'valve_accessory'),
    ('Set capace prezoane 21 mm, culoare Negru', ['Capace Prezoane și Valve'], 'wheel_bolt_cover'),
    ('Capacel negru (100buc/cutie)', ['Accesorii pentru valve', 'Valve pentru autoturisme'], 'valve_accessory'),
    ('Ventil pentru valva vola', ['Accesorii pentru valve', 'Valve pentru agricultura'], 'valve_accessory'),
    ('Reductie pentru valva vola', ['Accesorii pentru valve', 'Valve pentru agricultura'], 'valve_accessory'),
    ('Adaptor umflare valve ascunse', ['Accesorii pentru valve', 'Valve pentru autoturisme'], 'valve_accessory'),
    ('Extensie flexibila cauciuc 125 mm', ['Accesorii pentru valve', 'Valve camioane si agricole'], 'valve_accessory'),
    ('Suport dublu pentru extensie flexibila', ['Accesorii pentru valve', 'Valve camioane si agricole'], 'valve_accessory'),
    ('Dop pentru orificiul valvei TPMS', ['Accesorii jante', 'Valve'], 'valve_accessory'),
    ('Valve caps aluminium Hexagonal, 5pcs - Blue', ['Wheel tuning', 'Valve caps'], 'valve_accessory'),
    ('Scula montat valve', ['Scule si unelte', 'Valve si accesorii pentru valve'], 'tool'),
    ('Surubelnita pentru ventil cu 2 capete', ['Accesorii pentru valve', 'Valve turisme'], 'tool'),
    ('Dispozitiv tras valve', ['Accesorii pentru valve', 'Valve turisme'], 'tool'),
    ('Baza pentru valve aplicate 12X90mm', ['Petice pentru valve', 'Valve pentru camere de aer'], 'uncertain'),
    ('Valva tubeless TR413 (100buc/cutie)', ['Valve pentru autoturisme', 'Valve si accesorii pentru valve'], 'tyre_valve'),
    # universal wheel covers and centre caps: a catalogue role outside the market scope, never car_part
    ('Set 4 capace roti Black Core, ABS rezistent, Universal, pentru jante R14', ['Capace Roți și Ornamente Jante'], 'wheel_cover'),
    ('Capace roti 14" model 243', ['Capace jante tabla'], 'wheel_cover'),
    ('Set capace roti auto GTX Carbon 4buc - 15\'\'', ['Accesorii auto exterior'], 'wheel_cover'),
    ('Set capace jante aliaj N32', ['Capace jante'], 'wheel_cover'),
    ('Set 4 capace centrale pentru jante aliaj, diametru 77 mm', ['Capace Roți și Ornamente Jante'], 'wheel_cover'),
    ('Inele de protectie si decor jante, adezive, din plastic flexibil', ['Capace Roți și Ornamente Jante'], 'uncertain'),
    ('Set 16 ornamente Reflectorizante pentru jante auto, moto', ['Capace Roți și Ornamente Jante'], 'uncertain'),
    # still wheel parts
    ('Set 2 distantiere 20mm 5x112 CB 57,1', ['Flanse auto'], 'wheel_spacer'),
    ('Flanse Distantiere 30mm 5x114,3 M12x1,5 cu inel de centrare', ['Flanșe Distanțiere'], 'wheel_spacer'),
    ('Prezon roata M14x1.5 cap conic', ['Prezoane'], 'wheel_bolt'),
    ('Piulita roata M12x1.5 conica', ['Piulite'], 'wheel_nut'),
    ('Janta aliaj 17 5x112 ET45', ['Jante'], 'car_part'),
]


def test_round2_roles(pack):
    rows = [R(100 + i, t, c, {}) for i, (t, c, _) in enumerate(ROLE_ROWS)]
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    got = [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, ROLE_ROWS)]
    assert got == [(t, want) for t, _, want in ROLE_ROWS]


def test_wheel_cover_is_outside_the_scope(pack):
    assert 'wheel_cover' in load_roles() and not judged(pack, 'wheel_cover')


def test_valves_get_no_wrench_question(pack):
    """a valve or a valve cap in a «Capace prezoane si valve» category never gets the wrench size of a bolt cover"""
    rows = [R(200 + i, t, c, {}) for i, (t, c, _) in enumerate(ROLE_ROWS) if 'valv' in t.lower() or 'ventil' in t.lower()]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    for r in rows:
        assert roles[r['id']] != 'wheel_bolt_cover', r['title']   # the wrench-size port applies to bolt covers only
        assert 'wrench_size' not in (mapped.get(r['id']) or {}).get('sp', {}), r['title']
    assert pack['attr_synonyms']['wrench_size']['roles'] == ['wheel_bolt_cover']


def test_role_labels_are_romanian(pack):
    """the roles an AI category job offers and the buyer's shelves carry Romanian names, never the English id («tyre valve»)"""
    for x in market_roles(pack):
        assert x['label'] != x['role'].replace('_', ' '), x
    cat = load_roles()
    fam = {r for r, e in cat.items() if e.get('family') in ('tyre_valve', 'wheel_fastener', 'wheel_spacer', 'wheel_cover')}
    assert fam >= in_scope(pack) - {'tool', 'car_part'} | {'wheel_cover'}
    for r in fam:
        lab = cat[r]['label_ro']
        assert lab and lab.lower() != r.replace('_', ' ') and not re.search(r'\b(?:wheel|tyre|ring|bolt|nut|cover|spacer)\b', lab, re.I), (r, lab)


# ---------------------------------------------------------------- twins round (2026-12-12): a missing product value is never skipped
def _parts(pack, cases):
    """[(role, sp, host)] -> the parts the whole pack writes for each case (through portmatch/engine/rule_kinds_harness.js)"""
    import subprocess
    prods = [{'r': role, 't': 'x', 'sp': sp, 'p': 10.0, 'u': 'u', 's': True} for role, sp, _ in cases]
    g = {'name': MARKET, 'engine': pack['engine'], 'pack': pack, 'data': {'P': prods},
         'cases': [{'id': str(i), 'pi': i, 'host': h} for i, (_, _, h) in enumerate(cases)]}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / 'in.json'
        f.write_text(json.dumps({'groups': [g]}, ensure_ascii=False), encoding='utf-8')
        res = subprocess.run(['node', str(paths.ROOT / 'portmatch' / 'engine' / 'rule_kinds_harness.js'), str(f)],
                             capture_output=True, text=True, encoding='utf-8')
    assert res.returncode == 0, res.stderr[:800]
    out = json.loads(res.stdout)['groups'][0]
    assert not out.get('error'), out.get('error')
    return [{(x['slot'], x['lvl']) for x in c['parts']} for c in out['cases']]


GOLF = {'bolt_pattern': '5x112', 'hub_bore': 57.1, 'thread_size': 'M14x1.5', 'mounting_seat': 'sphere_r13', 'fastener': 'bolt'}
FOCUS = {'bolt_pattern': '5x108', 'hub_bore': 63.4, 'thread_size': 'M12x1.5', 'mounting_seat': 'cone', 'fastener': 'nut'}
MISSING = [   # (role, product values, buyer, (slot, level) that must be written, (slot, level) that must not)
    ('wheel_adapter', {}, GOLF, ('hub', 'unknown'), None),                       # adapter_hub: no car-side bore read
    ('wheel_adapter', {}, GOLF, ('fastener', 'unknown'), None),                  # spacer_fixing: no car fixing read
    ('wheel_spacer', {}, GOLF, ('fastener', 'unknown'), None),                   # mount unread: it may be a bolt-on spacer
    ('wheel_spacer', {'mount': 'double'}, FOCUS, ('fastener', 'unknown'), None),
    ('wheel_spacer', {'mount': 'single'}, GOLF, None, ('fastener', 'unknown')),  # slip-on: the wheel bolts pass through, no fixing of its own
    ('wheel_spacer', {}, GOLF, ('thread', 'warn'), None),                        # spacer_thread: mount and thread unread
    ('wheel_spacer', {'mount': 'single'}, GOLF, None, ('thread', 'warn')),
    ('wheel_stud', {}, GOLF, ('fastener', 'unknown'), ('fastener', 'block')),    # a stud of unread kind on a bolt car: unknown, never a block
    ('wheel_stud', {'stud_kind': 'press_in'}, GOLF, ('fastener', 'block'), None),
    ('wheel_stud', {'stud_kind': 'screw_in'}, GOLF, None, ('fastener', 'block')),
    ('wheel_centering_ring', {'inner_diameter_mm': 57.1}, dict(GOLF, center_bore_mm=72.6), ('ring_od', 'warn'), None),   # ring_outer
    ('wheel_spacer', {'mount': 'double', 'car_fixing': 'bolt'}, dict(GOLF, center_bore_mm=72.6), ('hub', 'unknown'), None),  # spacer_rim
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_missing_product_values_are_never_skipped(pack):
    got = _parts(pack, [(r, sp, h) for r, sp, h, _, _ in MISSING])
    for (role, sp, h, want, never), parts in zip(MISSING, got):
        if want:
            assert want in parts, (role, sp, want, parts)
        if never:
            assert never not in parts, (role, sp, never, parts)
