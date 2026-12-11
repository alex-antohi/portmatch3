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
from portmatch.packs import attr_labels, in_scope, load_pack, load_roles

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
    R(12, 'Distantiere 15mm 5x112 CB 57', ['Distantiere'], {'Filet': 'M14x1.5', 'Tip montaj': 'prindere dubla'}),
    R(13, 'Piulita roata ATV M10x1.25 conica', ['Piulite'], {}),
    R(14, 'Bolt roata M12x1.5 cu randalina', ['Bolturi'], {}),
    R(15, 'Cheie roti in cruce 17-19-21-23', ['Chei roti'], {}),
]
WANT_ROLES = ['wheel_bolt', 'wheel_bolt', 'wheel_nut', 'wheel_spacer', 'wheel_spacer', 'wheel_centering_ring', 'wheel_centering_ring',
              'tyre_valve', 'wheel_adapter', 'tyre_valve', 'tpms_sensor', 'wheel_spacer', 'wheel_nut', 'wheel_stud', 'tool']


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


HOSTS = jl(KDIR / 'hosts.json')['hosts']
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', 'VW Golf 7', {}, 'fits', None),
    ('1', 'Mercedes C-Class W205', {}, 'block', 'seat_r'),           # R13 on an R14 seat
    ('1', 'BMW 3 Series F30', {}, 'block', 'thread'),
    ('2', 'BMW 3 Series F30', {}, 'block', 'thread'),                 # M12x1.25 on M14x1.25
    ('3', 'Ford Focus 3', {}, 'fits', None),
    ('3', 'Dacia Logan 2', {}, 'block', 'fastener'),                  # a nut on a car with bolts
    ('4', 'VW Golf 7', {}, 'fits', None),
    ('4', 'VW Golf 7', {'center_bore_mm': 57.1}, 'fits', None),
    ('4', 'Mercedes C-Class W205', {}, 'block', 'hub'),               # 57,1 mm hole on a 66,6 mm hub
    ('5', 'VW Golf 7', {}, 'warn', 'hub'),                            # 66,5 on 57,1: a centring ring is needed
    ('5', 'Mercedes C-Class W205', {}, 'warn', 'hub'),                # 66,5 (one decimal) on 66,6: maybe rounded, check (decision 2026-11-28)
    ('6', 'VW Golf 7', {}, 'warn', 'ring_od'),                        # rim bore not given (principle C6)
    ('6', 'VW Golf 7', {'center_bore_mm': 72.6}, 'fits', None),
    ('6', 'BMW 3 Series F30', {}, 'block', 'ring_id'),
    ('7', 'VW Golf 7', {'center_bore_mm': 72.6}, 'block', 'ring_id'),  # ring hole 3 mm larger than the hub: loose
    ('8', 'VW Golf 7', {}, 'warn', 'tpms_note'),
    ('9', 'VW Golf 7', {}, 'block', 'pcd'),                           # car side 5x100
    ('10', 'VW Golf 7', {}, 'block', 'vehicle'),
    ('11', 'VW Golf 7', {}, 'unknown', 'valve'),
    ('12', 'VW Golf 7', {}, 'warn', 'hub'),                           # «CB 57» on 57,1: rounded, check
    ('13', 'Toyota Corolla E210', {}, 'block', 'vehicle'),
    ('14', 'Dacia Logan 2', {}, 'block', 'fastener'),                 # a press-in stud on a hub with threaded holes
    ('15', 'VW Golf 7', {}, 'unknown', 'tool'),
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
        # an empty host blocks only a part the page names for another kind of vehicle (identity, page title quoted)
        empty = run.evaluate(p, [{'u': url[r['id']], 'host': {}} for r in ROWS])
        for r, x in zip(ROWS, empty):
            if x['lvl'] == 'block':
                assert [q['slot'] for q in x['parts'] if q['lvl'] == 'block'] == ['vehicle'], (r['id'], x)
