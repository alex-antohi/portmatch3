"""The network market pack (knowledge/network): it loads, it validates, every blocking rule has a basis and a cited quote,
every port has a unit or an enum, the Romanian shop words map to known ports, and the engine gives the expected verdicts
on rows written from real real product pages (read 2026-12-02)."""
import json
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import jsonschema
import pytest

from portmatch import paths
from portmatch.packs import load_pack
from portmatch.build import classify_role, map_attrs, make_data, make_config, pair_fit
from portmatch.build.ports import market_ports

MARKET = 'network'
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
    d = paths.pack_dir(MARKET)
    jsonschema.validate(jl(d / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    assert pack['domain'] == MARKET   # the build reads the market (hosts.json) from pack_used.json `domain`
    for k in ('attr_synonyms', 'role_rules', 'types', 'roles', 'ports', 'groups', 'name_ro'):
        assert pack.get(k), k
    assert rules_of(pack) and set(pack['engine']['msgs']) >= {'empty_host', 'nothing_related'}


def test_files_are_json_and_lf():
    files = [f for f in KDIR.rglob('*') if f.is_file()] + [Path(__file__)]
    assert len(files) > 30
    for f in files:
        b = f.read_bytes()
        assert b'\r\n' not in b, f
        if f.suffix == '.json':
            json.loads(b.decode('utf-8'))


# ---------------------------------------------------------------- rules: kind, basis, evidence
def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids))
    for r in rules_of(pack):
        assert r['kind'] in KINDS, r['id']
        assert r.get('basis') in BASES, r['id']
        assert r.get('slot'), r['id']
        assert set(r.get('roles') or []) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}


MAKERS_OR_STANDARDS = {'webstore.iec.ch', 'www.astm.org', 'www.vertiv.com', 'www.rittal.com', 'assets.tripplite.com', 'leviton.com',
                       'www.platinumtools.com', 'www.flukenetworks.com', 'www.belden.com', 'www.interpower.com'}
REFERENCE_HOSTS = MAKERS_OR_STANDARDS | {'en.wikipedia.org'}


def evidence():
    return {q['id']: q for q in jl(KDIR / 'evidence' / 'network.json')['quotes']}


def _can_block(r):
    if r['basis'] not in CAN_BLOCK or r.get('out_lvl') == 'warn':   # out_lvl warn: out of range is a warning only
        return False
    if r['kind'] == 'table':
        return any(c['lvl'] == 'block' for c in r['cases'])
    return True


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
    """review network round 1: a rule that can block has 2 domains, one a standard body or a maker sheet (a list rule blocks only with the page quote)"""
    ev = evidence()
    for r in rules_of(pack):
        if _can_block(r) and r['basis'] != 'list':
            hosts = {urlparse(ev[i]['url']).netloc for i in r['evidence_ids']}
            assert len(hosts) >= 2 and hosts & MAKERS_OR_STANDARDS, (r['id'], hosts)
            assert (r.get('src') or {}).get('text'), r['id']


def test_no_block_on_practice_or_premise(pack):
    for r in rules_of(pack):
        if r['basis'] in ('practice', 'premise'):
            assert r.get('out_lvl') in (None, 'warn') and all(c['lvl'] != 'block' for c in r.get('cases') or []), r['id']


def test_only_reference_sources_or_test_domains():
    """no shop page, shop name or shop brand in the knowledge: a link is a standard body, a maker or Wikipedia; a shop is an invented *.example.test host"""
    for f in KDIR.rglob('*'):
        if f.is_file():
            t = f.read_text(encoding='utf-8')
            for host in re.findall(r'https?://([^/"\s)»]+)', t):
                assert host.endswith('.example.test') or host in REFERENCE_HOSTS, (f.name, host)
            assert 'lankatt' not in t.lower(), f.name


def test_known_gaps_and_open_questions_are_not_empty(pack):
    assert pack.get('known_gaps') and pack.get('open_questions')


def test_list_basis_blocks_cite_the_page(pack):
    """basis list blocks only with a page quote (capBasis): every list rule names the quote path of the product value"""
    for r in rules_of(pack):
        if r['basis'] == 'list':
            assert str(r.get('quote', '')).startswith('sp.'), r['id']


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
            want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}[c['lvl']]
            assert c['msg'].startswith(want), r['id']
            if c['lvl'] == 'block':
                assert r['basis'] in CAN_BLOCK and c.get('quote'), r['id']


# ---------------------------------------------------------------- ports: unit or enum
def test_no_port_without_a_unit_or_an_enum(pack):
    syn = pack['attr_synonyms']
    for a, e in syn.items():
        assert e['type'] in ('number', 'range', 'enum', 'bool'), a
        assert set(e.get('roles') or []) <= type_roles(pack), a
        if e['type'] == 'number':
            assert e.get('to'), a   # the unit of the value
        if e['type'] == 'enum':
            assert isinstance(e.get('enum'), dict) and e['enum'], a
        for rx in (e.get('re') or []) + [x for v in (e.get('enum') or {}).values() for x in v]:
            re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] in ('numeric', 'enum', 'range', 'bool'), p['key']   # bool = a yes / no buyer slot (radio)
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro'), p['key']
    labels = pack['engine']['labels']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))) - {'fin'}:
        assert a in syn, 'a rule reads sp.%s and no attr_synonyms entry fills it' % a
        assert a in ports, a
    for s in host_slots(pack):
        assert s in ports, 'buyer slot %s has no port (label, unit)' % s
        assert ports[s]['kind'] != 'enum' or s in labels, 'enum buyer slot %s has no engine.labels (select options)' % s


def test_market_ports_cover_the_rules(pack):
    mp = market_ports(pack)
    attrs = {p['attr'] for p in mp['ports']}
    assert {'height_u', 'mount_width_in', 'category', 'shield', 'conductor', 'awg_range', 'outlet_type', 'cord_ends'} <= attrs


def test_role_rules_compile_and_name_pack_roles(pack):
    from portmatch.packs import load_roles
    rr = pack['role_rules']
    roles = type_roles(pack)
    named = roles | set(load_roles()) | {'uncertain'}   # K1: a rule may give any catalogue role (outside the scope: not judged)
    for part in ('categories', 'title', 'veto'):
        for x in rr[part]:
            re.compile(x['re'])
            assert x.get('role') in named and x.get('to', x['role']) in named, x
    for label, rs in pack['groups']:
        assert set(rs) <= roles, label
    assert {r for rs in pack['groups'] for r in rs[1]} == roles


# ---------------------------------------------------------------- hosts, rounds, pair slots
def test_hosts_use_rule_slots_and_cite_two_sources(pack):
    h = jl(KDIR / 'hosts.json')
    slots = host_slots(pack)
    labels = pack['engine']['labels']
    assert set(h['slots_of_the_market']) == slots
    used = set()
    for name, host in h['hosts'].items():
        assert host and set(host) <= slots, name
        used |= set(host)
        assert len(h['host_sources'].get(name) or []) >= 2, name
        for s, v in host.items():
            if s in labels:
                assert str(v) in labels[s], (name, s, v)
            elif s != 'need_lszh':
                assert isinstance(v, (int, float)) and v > 0, (name, s)
    assert used == slots, 'every buyer slot is measured by at least one host: %s' % sorted(slots - used)


def test_rounds_thresholds():
    r = jl(KDIR / 'rounds.json')
    assert r['market'] == MARKET and r['thresholds']['max_false_allows'] == 0 and r['rounds'] == []


def test_pair_slots_schema_and_pack(pack):
    doc = jl(KDIR / 'pair_slots.json')
    jsonschema.validate(doc, jl(paths.SCHEMA / 'pair_slots.schema.json'))
    assert doc['market'] == MARKET
    syn = pack['attr_synonyms']
    for row in pair_fit.load_rows(MARKET):
        reading = {r for rule in rules_of(pack) if 'h.' + row['slot'] in json.dumps(rule) for r in rule.get('roles') or []}
        assert set(row['with_roles']) <= reading, row['slot']
        assert set(row['roles']) <= set(syn[row['attr']]['roles']), row['attr']
        assert row['value_key'] in syn[row['attr']]['shape'], row['attr']


# ---------------------------------------------------------------- terms: Romanian shop words -> ports
TERM_ROWS = [   # (title, spec, desc, role, {attr: value})
    ('Cablu UTP cat6, fir solid 0.57mm, rolă 305m', {}, '', 'network_cable', {'category': 'cat6', 'shield': 'utp', 'conductor': 'solid', 'conductor_mm': 0.57}),
    ('Cablu S/FTP cat7 LSZH', {}, '', 'network_cable', {'category': 'cat7', 'shield': 'ecranat', 'jacket': 'lszh'}),
    ('Cablu FTP cat. 5e', {'Fir': 'Litat', 'Manta': 'PVC'}, '', 'network_cable', {'category': 'cat5e', 'shield': 'ecranat', 'conductor': 'litat', 'jacket': 'pvc'}),
    ('Patch cord cat6A ecranat 2m', {}, 'Cupru 100% litat, 26AWG.', 'patch_cord', {'category': 'cat6a', 'shield': 'ecranat', 'conductor': 'litat', 'awg': 26}),
    ('Mufă RJ45 cat6 UTP pentru fir solid sau litat 23AWG', {}, '', 'rj45_plug', {'category': 'cat6', 'shield': 'utp', 'conductor': 'both', 'awg': 23}),
    ('Mufă RJ45', {'Diametru maxim cablu': '6,5 mm'}, '', 'rj45_plug', {'max_cable_od_mm': 6.5}),
    ('Keystone jack cat6 neecranat', {}, 'Fire solide de 22AWG până la 26AWG', 'keystone', {'category': 'cat6', 'shield': 'utp', 'conductor': 'solid', 'awg_range': (22, 26)}),
    ('Patch panel 19″ 24 porturi cat5e UTP 1U', {}, '', 'patch_panel', {'mount_width_in': '19', 'height_u': 1, 'category': 'cat5e', 'shield': 'utp'}),
    ('Dulap rack 10″ 6U de perete', {'Montaj': 'Perete', 'Adâncime utilă': '250 mm'}, '', 'rack', {'mount_width_in': '10', 'rack_height_u': 6, 'rack_mount': 'perete', 'rack_usable_depth_mm': 250}),
    ('Raft rack 19″ 1U, adâncime 350 mm', {'Sarcină maximă': '25 kg'}, '', 'rack_shelf', {'mount_width_in': '19', 'height_u': 1, 'device_depth_mm': 350, 'load_kg': 25}),
    ('PDU 19″ 1U cu 8 prize C13', {'Prize': '8 x C13', 'Conector cablu': 'C14'}, '', 'pdu', {'outlet_type': ['c13'], 'outlets_count': 8, 'height_u': 1}),
    ('Cablu alimentare C13-C14 1,8m', {}, '', 'power_cord', {'cord_ends': ['c13', 'c14']}),
    ('Cablu alimentare Schuko - C19, 3 m', {}, '', 'power_cord', {'cord_ends': ['c19', 'schuko']}),
]


def _val(v):
    if isinstance(v, dict):
        if 'lo' in v:
            return (v['lo'], v['hi'])
        return next(v[k] for k in ('k', 'v', 'u', 'mm', 'n', 'kg') if k in v)
    return v


@pytest.mark.parametrize('title,spec,desc,role,want', TERM_ROWS, ids=[t[0][:40] for t in TERM_ROWS])
def test_terms_map_to_known_ports(pack, title, spec, desc, role, want):
    row = {'id': '1', 'title': title, 'spec': spec, 'desc': desc, 'categories': []}
    mapped, _ = map_attrs.map_all([row], pack, {'1': role})
    got = {a: _val(v) for a, v in mapped['1']['sp'].items()}
    for a, v in want.items():
        assert a in pack['attr_synonyms'] and role in pack['attr_synonyms'][a]['roles'], a
        assert got.get(a) == v, (a, got, mapped['1']['conflicts'])


NOT_READ = [   # never a value: lists, sturdy «solid», the PDU's own plug, the insulation
    ('Mufă RJ45 ecranată pentru cabluri cat6/6a/7', {'Categorie': 'Cat5e, Cat6, Cat6A, Cat7'}, '', 'rj45_plug', 'category'),
    ('Mufă UTP RJ45 neecranată cat6 (compatibilitate și cu cablu cat5e)', {}, '', 'rj45_plug', None),
    ('Mufă RJ45 cu carcasă solidă', {}, '', 'rj45_plug', 'conductor'),
    ('PDU 19″ cu ștecher Schuko', {'Conector cablu': 'Schuko'}, 'Alimentare prin conector Schuko.', 'pdu', 'outlet_type'),
    ('Cablu UTP cat5e', {}, 'izolație PE (Ø 0,88 mm)', 'network_cable', 'conductor_mm'),
]


@pytest.mark.parametrize('title,spec,desc,role,attr', NOT_READ, ids=[t[0][:40] for t in NOT_READ])
def test_terms_that_are_not_values(pack, title, spec, desc, role, attr):
    row = {'id': '1', 'title': title, 'spec': spec, 'desc': desc, 'categories': []}
    sp = map_attrs.map_all([row], pack, {'1': role})[0]['1']['sp']
    if attr:
        assert attr not in sp, sp
    else:   # the plug's own category is read, the listed cable category is not
        assert _val(sp['category']) == 'cat6', sp


def test_terms_md_names_the_shop_words():
    t = (KDIR / 'terms.md').read_text(encoding='utf-8')
    for w in ('CABLU UTP', 'PATCH CORD', 'MUFĂ RJ45', 'KEYSTONE', 'PATCH PANEL', 'DULAP RACK', 'U', 'ADÂNCIME', 'SCHUKO', 'C13', 'C19', 'AWG', 'litat', 'ecranat', 'LSZH'):
        assert w in t, w


# ---------------------------------------------------------------- shop rows: roles, values, engine verdicts
def R(i, t, cats, spec, desc=''):
    return {'id': str(i), 'title': t, 'categories': cats, 'spec': spec, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


ROWS = [   # written from real product pages (spec rows and description sentences as the pages give them)
    R(1, 'Dulap rack 19″ 42U 600×800, echipat, montare pe podea (free standing), metalic, negru, dezasamblat', ['Rack-uri și accesorii', 'Cabinete rack 19″'],
      {'Număr unități': '42U', 'Dimensiuni exterioare (l × a)': '600 × 800 mm', 'Montaj': 'Pardoseală', 'Ventilatoare': '4'},
      'Cabinet cu înălțime de 204 cm și adâncime de 80 cm. | Sarcină statică 850 kg, distribuită uniform | Adâncime de 80 cm, cu șine reglabile față și spate.'),
    R(2, 'Dulap rack 19″ 9U 600×450, montare pe perete, metalic, negru, asamblat', ['Cabinete rack 19″'],
      {'Număr unități': '9U', 'Dimensiuni exterioare (l × a)': '600 × 450 mm', 'Montaj': 'Perete'}, 'Nouă unități de 19″ cu adâncime exterioară de numai 45 cm | Încărcare admisă 75 kg (uniform distribuită)'),
    R(3, 'Bară alimentare profesională PDU rack 19″ din aluminiu, cu 9 prize SCHUKO, siguranță 16A și alimentare prin conector Schuko', ['Prelungitoare rackabile (PDU) 19″'],
      {'Număr prize': '9', 'Tip conector PDU': 'Schuko', 'Conector cablu': 'Schuko', 'Prize': '9 x schuko', 'Flanșe de montaj': '19″'}, 'Carcasă din aluminiu, 1U. | Ocupă 1U.'),
    R(4, 'Cablu FTP (ecranat) cat5e, cupru 100%, ideal supraveghere și cablare structurată, fir solid 0.51mm, rolă 305m', ['Cabluri'],
      {'Categorie': 'Cat5e', 'Ecranare': 'Ecranat (FTP/STP)', 'Fir': 'Solid', 'Lungime': '305 m', 'Tip cablu': 'FTP'}, 'Cupru 100% solid, 0,51 mm, pe toate cele 4 perechi. | izolație PE nou (Ø 0,88 mm ± 0,02 mm) | manta PVC nou, gri.'),
    R(5, 'Cablu UTP Patch cord cat. 5e, 0.5m, cupru 100%, neecranat, mufă turnată (molded type)', ['Patch cord'],
      {'Categorie': 'Cat5e', 'Ecranare': 'Neecranat (UTP)', 'Lungime': '0,5 m', 'Tip cablu': 'UTP', 'Conector': '2 x RJ45'}, 'Cupru 100% litat, mufe turnate.'),
    R(6, 'Patch Panel 19″ cat6 UTP 24port x RJ45 - 1U, Gigabit', ['Patch panel'],
      {'Categorie': 'Cat6', 'Ecranare': 'Neecranat (UTP)', 'Număr unități': '1U', 'Număr porturi': '24', 'Tip cablu': 'UTP', 'Dimensiuni (L × Î × A, mm)': '482 × 43 × 48'},
      'Fire solide de 22AWG până la 26AWG, diagrame T568A și T568B | 1U, adâncime 48 mm'),
    R(7, 'Mufă conector RJ45 cat6A ecranată (compatibilitate cu cabluri cat7/6A/6/5e) cu fire groase 23AWG, AutoSertizare', ['Mufe RJ45'],
      {'Categorie': 'Cat5e, Cat6, Cat6A, Cat7', 'Ecranare': 'Ecranat (FTP/STP)', 'Montaj': 'Cu autosertizare'}, 'Fire de 23AWG sau 24AWG, solide ori litate.'),
    R(8, 'Conector modul Keystone Jack cat6A 10GB FTP/STP ecranat (full shield) - Autosertizare (toolless), 500Mhz, suport de cabluri integrat - 10 Gigabit',
      ['Conectori, keystone jack, adaptori, cuple'], {'Categorie': 'Cat6A', 'Ecranare': 'Ecranat (FTP/STP)', 'Montaj': 'Cu autosertizare'},
      'Fire solide de 22AWG până la 26AWG, cu diagrame color T568A și T568B'),
    R(9, 'Cuplă conector modul Keystone Jack cat5e FTP/STP ecranat (full shield), Mamă - Mamă (RJ45-RJ45), modular, Snap in', ['Conectori, keystone jack, adaptori, cuple'], {'Categorie': 'Cat5e'}),
    R(10, 'Clește profesional sertizat modular RJ45 / RJ11 / RJ12 / RJ9', ['Scule, testere și clești de sertizat'], {}),
    R(11, 'Cablu alimentare Schuko - C13, 1,8m', ['Cabluri'], {}),
]
WANT_ROLES = ['rack', 'rack', 'pdu', 'network_cable', 'patch_cord', 'patch_panel', 'rj45_plug', 'keystone', 'coupler', 'tool', 'power_cord']


@pytest.fixture(scope='module')
def built(pack):
    roles, why, _, _ = classify_role.classify_all(ROWS, pack)
    mapped, review = map_attrs.map_all(ROWS, pack, roles)
    return roles, why, mapped, review


def test_shop_rows_roles(built):
    roles = built[0]
    assert [roles[r['id']] for r in ROWS] == WANT_ROLES


def test_shop_rows_values(built):
    sp = {k: {a: _val(v) for a, v in m['sp'].items()} for k, m in built[2].items()}
    assert sp['1'] == {'rack_height_u': 42, 'mount_width_in': '19', 'rack_depth_mm': 800, 'load_kg': 850, 'rack_mount': 'podea'}
    assert sp['2']['rack_depth_mm'] == 450 and sp['2']['load_kg'] == 75 and sp['2']['rack_mount'] == 'perete'
    assert sp['3'] == {'height_u': 1, 'mount_width_in': '19', 'outlet_type': ['schuko'], 'outlets_count': 9}
    assert sp['4'] == {'category': 'cat5e', 'shield': 'ecranat', 'conductor': 'solid', 'conductor_mm': 0.51, 'jacket': 'pvc'}
    assert sp['5'] == {'category': 'cat5e', 'shield': 'utp', 'conductor': 'litat'}
    assert sp['6']['device_depth_mm'] == 48 and sp['6']['awg_range'] == (22, 26) and sp['6']['conductor'] == 'solid'
    assert sp['7']['category'] == 'cat6a' and sp['7']['conductor'] == 'both' and sp['7']['awg_range'] == (23, 24)
    assert sp['11'] == {'cord_ends': ['c13', 'schuko']}


HOSTS = jl(KDIR / 'hosts.json')['hosts']
EXPECT = [   # (row id, host name start, level, slot that decides or None)
    ('1', 'Aparat 19″ de 2U', 'fits', None),
    ('2', 'Aparat 19″ de 2U', 'block', 'rack_depth'),         # 450 mm outside, 450 mm device: as deep as the outside = no room for walls and door
    ('2', 'Echipamente 19″ de 30U', 'block', 'rack_u'),
    ('3', 'Rack de perete 10″', 'block', 'rack_width'),
    ('3', 'PDU în rack 19″ pentru 8 aparate', 'block', 'outlet'),   # Schuko outlets, C14 plugs
    ('3', 'PDU pentru 6 aparate cu ștecher Schuko', 'fits', None),
    ('4', 'Instalare Cat6 UTP', 'warn', 'cat_sys'),
    ('4', 'Instalare Cat6A ecranată', 'block', 'cat_req'),
    ('4', 'Clădire care cere cablu LSZH', 'block', 'jacket'),
    ('4', 'Am mufe pentru fir 23-24 AWG', 'unknown', 'cable_od'),   # 0,51 mm = 24 AWG fits, but no outer diameter on the page (review round 1)
    ('5', 'Cablu FTP Cat5e', 'warn', 'shield'),
    ('5', 'Clădire care cere cablu LSZH', 'unknown', 'jacket'),
    ('6', 'Patch cord făcut din cablu Cat5e UTP litat', 'block', 'conductor'),
    ('6', 'Instalare Cat6 UTP', 'fits', None),
    ('7', 'Instalare Cat6A ecranată', 'unknown', 'cable_od'),   # category, shield and AWG fit; the plug page gives no largest jacket for the 7,5 mm cable
    ('7', 'Patch cord făcut din cablu Cat5e UTP litat', 'warn', 'awg'),   # 26 AWG thinner than 23-24
    ('8', 'Patch cord făcut din cablu Cat5e UTP litat', 'block', 'conductor'),
    ('9', 'Instalare Cat6A ecranată', 'block', 'cat_req'),
    ('11', 'Server cu intrare C14', 'block', 'cord_supply'),     # Schuko-C13 into a C13 outlet
    ('11', 'Server cu intrare C20', 'block', 'cord_device'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts_on_shop_rows(pack, built):
    from portmatch.engine import bundle, run
    roles, why, mapped, _ = built
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS, roles, mapped, pack, shop, why)
    cfg = make_config.build_config(data, pack, shop)
    js = bundle.bundle(data, pack, cfg)
    assert bundle.check(js)[0] == 0
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / 'data').mkdir()
        (d / 'data_site.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        (d / 'data' / 'engine.js').write_text(js, encoding='utf-8')
        url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS}
        cases = [(rid, next(h for h in HOSTS if h.startswith(hs)), lvl, slot) for rid, hs, lvl, slot in EXPECT]
        res = run.evaluate(d / 'data' / 'engine.js', [{'u': url[rid], 'host': HOSTS[h]} for rid, h, _, _ in cases])
        for (rid, h, lvl, slot), r in zip(cases, res):
            assert r['lvl'] == lvl, (rid, h, r)
            if slot:
                assert any(p['slot'] == slot and p['lvl'] == lvl for p in r['parts']), (rid, h, r)
        # no product is blocked by an empty host, and a tool never depends on the buyer's setup
        empty = run.evaluate(d / 'data' / 'engine.js', [{'u': url[r['id']], 'host': {}} for r in ROWS])
        assert all(x['lvl'] != 'block' for x in empty)


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_full_rack_zero_free_units_is_a_value(pack):
    """0 free units is a buyer value, not «empty» (n04 fresh set, 2026-12-03): a part whose units the page does not state is
    unknown in a full rack, never «se potrivește»; a 1U part is blocked."""
    from portmatch.engine import bundle, run
    rows = [R(21, 'Panou blank pentru cabinete metalice rack 19″', ['Accesorii rack'], {'Flanșe de montaj': '19″'}), ROWS[2]]
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    assert roles['21'] == 'rack_accessory' and 'height_u' not in mapped['21']['sp'] and roles['3'] == 'pdu'
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        full = {'rack_width_in': '19', 'rack_free_u': 0, 'rack_depth_mm': 800}
        res = run.evaluate(p, [{'u': r['url'][len(shop['url_base']):], 'host': full} for r in rows])
    assert [r['lvl'] for r in res] == ['unknown', 'block'], res


# ---------------------------------------------------------------- no depth / no diameter on the page = «nu știm» (review network round 1)
KVM_TEXT = ('LCD: 17" TFT-LCD Rezoluție: 1280 x 1024 @ 75 Hz Carcasă: metal + plastic cu o pereche de șine pentru instalare în rack '
            'Dimensiuni: 640.2 x 483 x 44 mm (adâncime x lățime x înălțime)')


@pytest.mark.parametrize('spec,want', [
    ({'Date tehnice': KVM_TEXT}, 640.2),                                   # the page labels the order: the number at «adâncime»
    ({'Date tehnice': 'Dimensiuni: 640.2 x 483 x 44 mm'}, None),          # no axis names: which number is the depth? not read
    ({'Date tehnice': 'Dimensiuni: 483 x 44 x 640 mm (lățime x înălțime x adâncime)'}, 640),
])
def test_device_depth_from_labelled_dimensions(pack, spec, want):
    row = {'id': '1', 'title': 'Consolă KVM cu monitor LCD 17″, 8 porturi, 1U pe standard 19″', 'spec': spec, 'desc': '', 'categories': []}
    sp = map_attrs.map_all([row], pack, {'1': 'rack_device'})[0]['1']['sp']
    assert (_val(sp['device_depth_mm']) if 'device_depth_mm' in sp else None) == want, sp


UNKNOWN_ROWS = [
    R(31, 'Consolă KVM cu monitor LCD 17″, 8 porturi, 1U pe standard 19″', ['Accesorii cabinete rack 19″', 'LCD, KVM switch'], {'Date tehnice': KVM_TEXT}),
    R(32, 'Consolă KVM cu monitor LCD 17″, 16 porturi, 1U pe standard 19″', ['Accesorii cabinete rack 19″', 'LCD, KVM switch'], {}),
    R(33, 'Patch cord cat6 UTP 2m, cupru 100% litat 24AWG', ['Patch cord'], {'Categorie': 'Cat6', 'Ecranare': 'Neecranat (UTP)'}),
    R(34, 'Patch cord cat6 UTP 3m, cupru 100% litat 24AWG', ['Patch cord'], {'Categorie': 'Cat6', 'Ecranare': 'Neecranat (UTP)', 'Diametru exterior': '6,2 mm'}),
    R(35, 'Mufă RJ45 cat6 UTP pentru fir solid 23AWG', ['Mufe RJ45'], {'Categorie': 'Cat6'}),
    R(36, 'Mufă RJ45 cat6 UTP pentru fir solid 23AWG, pass through', ['Mufe RJ45'], {'Categorie': 'Cat6', 'Diametru maxim cablu': '6,5 mm'}),
]
UNKNOWN_EXPECT = [   # (row id, host name start, level, slot that decides or None)
    ('31', 'Rack de perete 19″ 9U', 'block', 'rack_depth'),    # 640 mm deep in a 450 mm rack
    ('31', 'Rack 19″ 42U', 'fits', None),                      # 640 mm in an 800 mm rack (160 mm to spare)
    ('32', 'Rack de perete 19″ 9U', 'unknown', 'rack_depth'),  # no depth on the page: never «se potrivește»
    ('32', 'Rack 19″ 42U', 'unknown', 'rack_depth'),
    ('33', 'Am mufe pentru fir 23-24 AWG', 'unknown', 'cable_od'),   # no diameter on the page, the buyer's plugs take up to 7 mm
    ('34', 'Am mufe pentru fir 23-24 AWG', 'fits', None),
    ('35', 'Instalare Cat6 UTP', 'unknown', 'cable_od'),        # the buyer's cable is 6 mm, the plug page gives no maximum
    ('36', 'Instalare Cat6 UTP', 'fits', None),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_no_depth_or_diameter_on_the_page_is_unknown(pack):
    from portmatch.engine import bundle, run
    rows = UNKNOWN_ROWS
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    assert [roles[r['id']] for r in rows] == ['rack_device', 'rack_device', 'patch_cord', 'patch_cord', 'rj45_plug', 'rj45_plug']
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in rows}
    cases = [(rid, next(h for h in HOSTS if h.startswith(hs)), lvl, slot) for rid, hs, lvl, slot in UNKNOWN_EXPECT]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': HOSTS[h]} for rid, h, _, _ in cases])
    for (rid, h, lvl, slot), r in zip(cases, res):
        assert r['lvl'] == lvl, (rid, h, r)
        if slot:
            assert any(p['slot'] == slot and p['lvl'] == lvl for p in r['parts']), (rid, h, r)


# ---------------------------------------------------------------- review network round 2 (2026-12-11): a missing category or AWG is «nu știm»
TWIN_ROWS = [   # written from the review cases (invented ids, the page words of the review)
    R(41, 'Patchcord S/FTP CAT 6A', ['Patchords Cabluri de Date'],
      {'Tip cablare': 'CAT6A', 'Categorie': 'CAT 6', 'Tip invelis exterior': 'LSZH – Low Smoke Zero Halogen', 'Tip conector 1': '1 x RJ45'}),   # the page says 6A and 6: no category
    R(42, 'Conector RJ45 Cat5e / Cat6 UTP pentru cablu de rețea – compatibil camere IP', ['Mufe RJ45'], {}, 'UTP / FTP (solid & stranded)'),   # no AWG on the page
    R(43, 'Cablu UTP Cat6 pentru exterior, rola 305m', ['Cabluri'], {'Categorie': 'Cat6', 'Diametru exterior': '6,5 mm'}),   # no AWG, no conductor size
    R(44, 'Cablu FTP CAT 5E + 2x0.75mm cu Sufa de Exterior', ['Cabluri'],
      {'Categorie Cablu': 'Cat5e', 'Conductor': 'cupru masiv 0.52 mm', 'Cablul de alimentare': 'CUPRU MASIV LITAT 2 X 0.75', 'Diametru exterior': '6 mm'}),
    R(45, 'Patch Panel 19″ cat6 UTP 24 porturi 1U', ['Patch panel'], {'Categorie': 'Cat6'}),   # no AWG range on the page
]
TWIN_EXPECT = [   # (row id, host name start, extra buyer values, level, slot that decides or None)
    ('41', 'Instalare Cat6A ecranată', {}, 'unknown', 'cat_req'),     # the buyer demands Cat6A; the page is a conflict: never «se potrivește»
    ('42', 'Patch cord făcut din cablu Cat5e UTP litat', {}, 'unknown', 'awg'),   # the buyer gave 26 AWG, the plug page no AWG
    ('42', 'Instalare Cat6 UTP', {}, 'unknown', 'awg'),
    ('43', 'Am mufe pentru fir 23-24 AWG', {}, 'unknown', 'awg'),     # the buyer's plugs take 23-24 AWG, the cable page gives no AWG
    ('44', 'Am mufe pentru fir 23-24 AWG', {'plug_conductor': 'solid'}, 'unknown', 'awg'),   # 0,52 mm is no AWG table value: unknown, never «se potrivește»
    ('45', 'Instalare Cat6 UTP', {}, 'unknown', 'awg'),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review2_missing_category_or_awg_is_unknown(pack):
    from portmatch.engine import bundle, run
    rows = TWIN_ROWS
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    assert [roles[r['id']] for r in rows] == ['patch_cord', 'rj45_plug', 'network_cable', 'network_cable', 'patch_panel']
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    assert 'category' not in mapped['41']['sp'] and 'category' in mapped['41']['conflicts']
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in rows}
    cases = [(rid, dict(HOSTS[next(h for h in HOSTS if h.startswith(hs))], **extra), lvl, slot) for rid, hs, extra, lvl, slot in TWIN_EXPECT]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': h} for rid, h, _, _ in cases])
    for (rid, h, lvl, slot), r in zip(cases, res):
        assert r['lvl'] == lvl, (rid, h, r)
        if slot:
            assert any(p['slot'] == slot and p['lvl'] == lvl for p in r['parts']), (rid, h, r)


def test_review2_conductor_not_from_the_power_pair(pack):
    """«Cablul de alimentare: CUPRU MASIV LITAT 2 X 0.75» is the power pair of a combined cable: never the data conductor;
    «Conductor: cupru masiv 0.52 mm» is solid"""
    sp = map_attrs.map_all([TWIN_ROWS[3]], pack, {'44': 'network_cable'})[0]['44']['sp']
    assert _val(sp['conductor']) == 'solid', sp
    row = R(46, 'Cablu UTP Cat5e cu alimentare', ['Cabluri'], {'Categorie': 'Cat5e'}, 'Cablul de alimentare: CUPRU LITAT 2 X 0.75')
    sp = map_attrs.map_all([row], pack, {'46': 'network_cable'})[0]['46']['sp']
    assert 'conductor' not in sp, sp


@pytest.mark.parametrize('title,cats,want', [
    ('Dulap de baie îngust cu roți, gri beton, lemn prelucrat', ['Organizare si Arhivare'], 'uncertain'),
    ('Picioare măsuță de cafea alb 2 buc 80x(72-73) cm Oțel', ['Accesorii Mobila'], 'uncertain'),
    ('Set 2 picioare metalice pentru masă Mariager 42x40 cm negre', ['Accesorii Mobila'], 'uncertain'),
    ('Fotoliu cu picioare balansoar din lemn de hevea negru textil', ['Fotolii'], 'uncertain'),
    ('Distribuitor manual îngrășăminte Ai7700, 12 L, cu roți', [], 'uncertain'),
    ('Set 4 capace roti Evo 15 inch negru antracit pentru jante otel, ABS', ['Capace Roti Auto'], 'wheel_cover'),
    ('Termostat inteligent EZVIZ, pentru calorifer, afisaj LED, comunicare Wireless ZigBee', ['Termostate și electrovane'], 'smart_home_device'),
    ('Kit incuietoare inteligenta cu hub pentru conexiune internet inclus si scenarii smart', ['Hub-uri și accesorii'], 'smart_home_device'),
    ('Set suruburi si saibe pentru montaj cremaliera CRM5', ['Porți culisante'], 'gate_automation'),
    ('Cabinet metalic 459 x 414 x 103 mm - DSC HSC3020C', ['Diverse accesorii efracție'], 'alarm_device'),
    ('Cabinet plastic pentru centrale PowerSeries Pro, EN50131 Grad 3', ['Accesorii efractie'], 'alarm_device'),
    # kept
    ('Set 4 roti pentru cabinet rack', ['Accesorii rack'], 'rack_accessory'),
    ('Raft mobil pentru rack 19” cu adâncime de gabarit de 1000 mm', ['Polite rack 19”'], 'rack_shelf'),   # «mobil» = sliding, no furniture
    ('Set picioare reglabile pentru dulap rack', ['Accesorii rack'], 'rack_accessory'),
    ('Termostat pentru ventilatoare rack', ['Accesorii rack'], 'rack_accessory'),
    ('Cabinet metalic rack 19″ 12U 600x450, montare pe perete', ['Cabinete rack 19″'], 'rack'),
])
def test_review2_roles_outside_the_rack(pack, title, cats, want):
    roles, _, _, _ = classify_role.classify_all([R(50, title, cats, {})], pack)
    assert roles['50'] == want


# ---------------------------------------------------------------- review network round 3 (2026-12-12): roles outside the network roles
@pytest.mark.parametrize('title,cats,want', [   # invented titles written from the review cases (no shop or house brand)
    ('Comodă discuri, alb, 100x38x48 cm, lemn prelucrat', ['Mobila si Saltele', 'Rafturi si Etajere'], 'furniture'),
    ('Rafturi de perete 2 buc., 100x23,5 cm, negru oțel inoxidabil', ['Rafturi si Etajere'], 'furniture'),
    ('Raft cu 3 niveluri, gri sonoma, 60x21x78,5 cm, lemn prelucrat', ['Rafturi si Etajere'], 'furniture'),
    ('Raft pentru lavoar montat pe perete, oțel și lemn masiv fag', ['Masa Toaleta Machiaj'], 'furniture'),
    ('Mufă mamă pentru remorcă din plastic, rezistentă la uzură', ['Mufe si Conectori Diverse'], 'car_part'),
    ('Ramă navigație 9" cu cablaj și modul CANBUS pentru VW Touareg 7L', ['Rame Adaptoare Player Auto'], 'car_part'),
    ('Manson scurt din cauciuc pentru aparat de muls vaci', ['Articole Zootehnie'], 'uncertain'),
    ('Cablu conductor flexibil MYF 1,5mm, rola 100 metri, albastru', ['Cabluri', 'Cabluri electrice'], 'electric_wire'),
    ('Conductor FY 4 mm, solid, 100 m', ['Cabluri', 'Cabluri electrice'], 'electric_wire'),
    ('Cablu alimentare 2X1 MYYUP, 100m', [], 'electric_wire'),
    ('Prelungitor cu 3 prize, cablu 10m, 3x1.5mm, alb', ['Alimentatori si surse', 'Prelungitoare'], 'extension_lead'),
    ('Prelungitor cu 6 prize, 16A, 3500W, lungime 1.5m, protectie la supratensiune', ['Prelungitoare'], 'extension_lead'),
    ('Prelungitor Wi-Fi Smart, 3 prize, 1 x USB-C, 2 x USB-A', ['Prize smart'], 'smart_home_device'),
    ('Prelungitor Wi-Fi Smart, 3 prize, 1 x USB-C, 2 x USB-A', [], 'smart_home_device'),
    ('Ramă pentru 3 întrerupătoare, 3 locuri', ['Accesorii sisteme de alarmă'], 'smart_home_device'),
    ('Rama montaj ingropat din otel inoxidabil, 3 module, pentru Interfon modular', [], 'intercom'),
    ('Cabinet metalic 288 x 298 x 78 mm', ['Diverse accesorii efracție'], 'enclosure'),
    ('Cablu LAN Cat.6A S/FTP 0,3m negru', [], 'patch_cord'),
    ('Cablu 3m Cat.6A S/FTP LSZH Network', [], 'patch_cord'),
    ('Cablu LAN Cat.6 U/UTP 1m alb', [], 'patch_cord'),
    ('Cablu UTP cu alimentare Cat5e+2×0.75 exterior, 0.51mm Cupru, rola 305m', ['Cabluri', 'Cabluri de retea'], 'network_cable'),
    ('Cablu twin coaxial + alimentare 2x0.5mm', ['Cabluri'], 'coax_cable'),
    # kept
    ('Raft fix rack 19 inch, Tava Rack 1U 350 mm, cu prindere reglabila', ['Accesorii rack-uri'], 'rack_shelf'),
    ('Raft cu montare fixă între stâlpi, pentru rack 19” cu adâncime de gabarit de 800 mm', ['Polițe rack 19”'], 'rack_shelf'),
    ('Prelungitor Rackabil cu 9 Prize Schuko', ['Accesorii Cablare Structurata'], 'pdu'),
    ('Prelungitor UPS/IEC/C14 cu 3 Prize Schuko', ['Accesorii Cablare Structurata'], 'pdu'),
    ('Priză de rack 19 inch, PDU Smart Management 1U, 8 posturi C13', ['Prize pentru rack (PDU)'], 'pdu'),
    ('Priza dubla UTP Cat5e 2 port', ['Prize de retea'], 'faceplate'),
    ('Cabinet metalic rack 19″ 12U 600x450, montare pe perete', ['Cabinete rack 19″'], 'rack'),
    ('Cablu FTP Cat6, 23 AWG cupru 100%, 100m', ['Cabluri', 'Cabluri de retea'], 'network_cable'),
    ('Cablu UTP Cat6, 0.57mm CCA, rola 305m', ['Cabluri', 'Cabluri de retea'], 'network_cable'),
    ('Cablu Alimentare C13 la C14 3 m', ['Mufe si Adaptoare pentru Cabluri de Date'], 'power_cord'),
    ('Cablu C14 to C13 0.5m portocaliu', [], 'power_cord'),
])
def test_review3_roles_outside_the_network(pack, title, cats, want):
    roles, _, _, _ = classify_role.classify_all([R(60, title, cats, {})], pack)
    assert roles['60'] == want


# ---------------------------------------------------------------- review network round 3: no category or shield on the page = «nu știm»
R3_ROWS = [
    R(71, 'Patchcord UTP, material CCA', ['Patch cord'], {'Material': 'CCA'}),            # no category on the page
    R(72, 'Patch cord Cat6 litat 2m', ['Patch cord'], {'Categorie': 'Cat6'}),              # no shield on the page
]
R3_EXPECT = [   # (row id, host name start, slot, part level, part message start)
    ('71', 'Instalare Cat6 UTP', 'cat_sys', 'unknown', 'Nu știm'),       # the buyer's system is Cat6: never «se potrivește» with no category
    ('71', 'Patch cord făcut din cablu Cat5e UTP litat', 'cat_sys', 'unknown', 'Nu știm'),
    ('72', 'Cablu FTP Cat5e', 'shield', 'unknown', 'Nu știm'),           # the buyer's system is shielded, the page names no shield
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review3_missing_category_or_shield_is_unknown(pack):
    from portmatch.engine import bundle, run
    rows = R3_ROWS
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    assert [roles[r['id']] for r in rows] == ['patch_cord', 'patch_cord']
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    assert 'category' not in mapped['71']['sp'] and 'shield' not in mapped['72']['sp']
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in rows}
    cases = [(rid, HOSTS[next(h for h in HOSTS if h.startswith(hs))], slot, lvl, msg) for rid, hs, slot, lvl, msg in R3_EXPECT]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': h} for rid, h, _, _, _ in cases])
    for (rid, h, slot, lvl, msg), r in zip(cases, res):
        assert r['lvl'] != 'fits', (rid, h, r)
        assert any(p['slot'] == slot and p['lvl'] == lvl for p in r['parts']), (rid, h, r['parts'])
        assert msg in r['msg'], (rid, h, r['msg'])


@pytest.mark.parametrize('desc,want', [
    ('Keystone Jack Cat6A este optimizat pentru canale 10GBASE-T, suportând conexiuni Ethernet de 10 Gigabiți și fiind compatibil cu fire '
     'de 23 până la 26 AWG, fie solide, fie multifir.', (23, 26)),   # the accepted wire range of the keystone itself (review round 3)
    ('Modulul este compatibil cu fire de 22-24 AWG.', (22, 24)),
    ('Se folosește cu cablul de rețea de 23 AWG.', None),             # one figure in a use sentence: no range
])
def test_review3_awg_range_compatible_with_wires(pack, desc, want):
    row = R(80, 'Conector modul Keystone Jack Cat6A FTP ecranat', ['Keystone'], {'Categorie': 'Cat6A'}, desc)
    sp = map_attrs.map_all([row], pack, {'80': 'keystone'})[0]['80']['sp']
    assert (_val(sp['awg_range']) if 'awg_range' in sp else None) == want, sp


def _verdicts(pack, rows, cases):
    """the engine verdicts of (row id, buyer values) pairs on a shop built from `rows`"""
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in rows}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        return roles, run.evaluate(p, [{'u': url[i], 'host': h} for i, h in cases])


def _host(start):
    return HOSTS[next(h for h in HOSTS if h.startswith(start))]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review4_pdu_buyer_gets_no_verdict_for_other_parts(pack):
    """decision N6 (b) (lead, 2026-12-12): a buyer who gave the number of devices to power looks for a PDU; a rack part that is no PDU
    (shelf, blank panel) gets no verdict for him («Nu știm: nimic ... nu se leagă», as a rack or a cable), never a block resting on the role
    and never «Se potrivește» by width and units; a PDU is judged as before; a rack buyer still gets the shelf judged by width and units"""
    rows = [R(91, 'Raft fix rack 19 inch, Tava Rack 1U 350 mm', ['Accesorii rack-uri'], {'Număr unități': '1U', 'Flanșe de montaj': '19″'}),
            R(92, 'Panou blank 1U pentru rack 19″', ['Accesorii rack'], {'Număr unități': '1U', 'Flanșe de montaj': '19″'}),
            ROWS[2]]
    pdu6, rack = _host('PDU pentru 6 aparate'), _host('Rack 19″ 42U')
    roles, res = _verdicts(pack, rows, (('91', pdu6), ('92', pdu6), ('3', pdu6), ('91', rack)))
    assert [roles[r['id']] for r in rows] == ['rack_shelf', 'rack_accessory', 'pdu']
    assert [r['lvl'] for r in res[:3]] == ['unknown', 'unknown', 'fits'], res
    for r in res[:2]:
        assert not r['parts'] and r['msg'] in (pack['engine']['msgs']['nothing_related'], pack['engine']['msgs']['empty_host']), r   # no rule part: no verdict
    assert res[3]['lvl'] != 'block' and res[3]['parts'], res[3]
    assert 'pdu_wanted' not in {r['id'] for r in rules_of(pack)}


# ---------------------------------------------------------------- review network round 4 (2026-12-12)
@pytest.mark.parametrize('title,cats,want', [
    ('Manson sertizabil VERDE pentru conectori - CAP SYSTEM CAP-V', [], 'connector_adapter'),   # a coax crimp sleeve is no RJ45 boot
    ('Manson sertizabil pentru conectori coaxiali, cablu până la 7 mm', ['Prize de retea'], 'connector_adapter'),
    ('Mufa F compresie RG6', ['Retelistica', 'Prize de retea'], 'connector_adapter'),   # a coax F connector is no RJ45 plug
    ('Ventilator Spacer 120mm, 1400RPM, albastru', [], 'pc_part'),                        # a PC case fan
    ('SINA MONTAJ XY0001', [], 'uncertain'),                                               # a rail with no rack word: not a rack part
    ('Sina DIN 35x15mm, perforata, lungime 2m', [], 'uncertain'),                          # an electrical DIN rail, 2 m
    ('Rama Aparenta pentru Instalare Echipamente Rack 1U', ['Accesorii Cablare Structurata'], 'rack_accessory'),   # a rack frame, no wall faceplate
    # kept
    ('Manson mufa RJ45 Transparent, set 50 buc, OD: 8.50mm', ['Retelistica', 'Prize de retea'], 'plug_boot'),
    ('Manson Protectie Mufa RJ45', ['Mufe si Adaptoare pentru Cabluri de Date'], 'plug_boot'),
    ('Mufa RJ-45 Cat.5e EZ Pass-Through, 100 buc.', ['Video balun si mufe'], 'rj45_plug'),
    ('Ventilator Rack 12x12cm', ['Accesorii Cablare Structurata'], 'rack_accessory'),
    ('Ventilator rack 1U, 2 fan', ['Accesorii rack-uri'], 'rack_accessory'),
    ('Sina DIN pentru Montare in Rack 19', ['Accesorii Cablare Structurata'], 'rack_accessory'),
    ('Priza dubla UTP Cat5e 2 port', ['Prize de retea'], 'faceplate'),
])
def test_review4_roles(pack, title, cats, want):
    roles, _, _, _ = classify_role.classify_all([R(60, title, cats, {})], pack)
    assert roles['60'] == want


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review4_coax_sleeve_no_fit_for_cat6_buyer(pack):
    """review round 4: the coax crimp sleeve («pentru toate cablurile coaxiale de pana la ... 7 mm») fitted the Cat6 UTP Ø 6 mm buyer as a plug boot"""
    rows = [R(93, 'Manson sertizabil VERDE pentru conectori - CAP SYSTEM CAP-V', [], {'Diametru maxim cablu': '7 mm'},
              'Manson pentru toate cablurile coaxiale de pana la un diametru de 7 mm.')]
    roles, res = _verdicts(pack, rows, (('93', _host('Instalare Cat6 UTP')),))
    assert roles['93'] != 'plug_boot'
    assert res[0]['lvl'] != 'fits', res[0]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review4_shelf_with_no_depth_is_unknown_for_a_device_buyer(pack):
    """lead decision N6 (2026-12-12): a shelf with no depth of its own on the page is «Nu știm» for the device buyer, never «se potrivește»
    by load only; a page list of rack depths is about the rack, not the device, so it does not lift it"""
    rows = [R(94, 'Raft fix pentru rack 19″, 1U', ['Polițe rack 19”'], {'Număr unități': '1U', 'Flanșe de montaj': '19″', 'Sarcină maximă': '60 kg'}),
            R(95, 'Raft fix pentru rack 19″ cu adâncime de gabarit de 450 mm', ['Polițe rack 19”'],
              {'Număr unități': '1U', 'Flanșe de montaj': '19″', 'Sarcină maximă': '60 kg'})]
    dev = _host('Aparat 19″ de 2U')
    roles, res = _verdicts(pack, rows, (('94', dev), ('95', dev), ('94', _host('Rack 19″ 42U'))))
    assert [roles[r['id']] for r in rows] == ['rack_shelf', 'rack_shelf']
    for r in res[:2]:
        assert r['lvl'] == 'unknown', r
        assert any(p['slot'] == 'shelf_depth' and p['lvl'] == 'unknown' for p in r['parts']), r['parts']
    assert not any(p['slot'] == 'shelf_depth' for p in res[2]['parts']), res[2]   # a rack buyer gave no device depth


@pytest.mark.parametrize('title,spec,want', [
    ('Patchcord retea CAT5, 2m, galben', {}, 'cat5'),             # plain «CAT5» cords (review round 4: no enum value before)
    ('Cablu UTP Patch cord cat. 5, 1m', {}, 'cat5'),
    ('Patch cord', {'Categorie': 'Cat5'}, 'cat5'),
    ('Patchcord retea CAT5e, 2m', {}, 'cat5e'),
    ('Patch cord Cat 5e UTP 3m', {}, 'cat5e'),
    ('Patch cord Cat6, 1U', {}, 'cat6'),
    ('Mufa RJ45 pentru cabluri cat5/cat5e', {}, None),             # a list of categories is never the category
    ('Mufa RJ-45 Cat.5e Pass-Through, 100 buc. RJ45-CAT5-XY', {}, 'cat5e'),   # «CAT5» inside a model code is no second category
])
def test_review4_cat5_value(pack, title, spec, want):
    sp = map_attrs.map_all([R(61, title, ['Patch cord'], spec)], pack, {'61': 'patch_cord'})[0]['61']['sp']
    assert (_val(sp['category']) if 'category' in sp else None) == want, sp


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review4_cat5_cord_warns_a_cat6_buyer(pack):
    rows = [R(96, 'Patchcord retea CAT5, 2m, galben', ['Patch cord'], {'Ecranare': 'Neecranat (UTP)'})]
    _, res = _verdicts(pack, rows, (('96', _host('Instalare Cat6 UTP')),))
    assert res[0]['lvl'] == 'warn' and any(p['slot'] == 'cat_sys' and p['lvl'] == 'warn' for p in res[0]['parts']), res[0]


# ---------------------------------------------------------------- review network round 5 (2026-12-31)
def _sp(pack, role, title, spec=None, desc=''):
    row = R(70, title, [], spec or {}, desc)
    mapped, _ = map_attrs.map_all([row], pack, {'70': role})
    return {a: _val(v) for a, v in mapped['70']['sp'].items()}, mapped['70']['conflicts']


@pytest.mark.parametrize('title,desc,want,conflict', [
    ('Mufa ecranata RJ-45 UTP Cat.6 tool-less XX1', 'XX1 este o mufa Keystone Cat6A ecranata.', None, True),
    ('Mufa Keystone Cat6A ecranata XX2', 'XX2 este o mufa Keystone Cat6 ecranata.', None, True),
    ('Mufa Keystone Cat6 ecranata XX3', 'XX3 este o mufa Keystone Cat6 ecranata.', 'cat6', False),
    ('Cablu UTP Cat6, rola 305m', 'Este un cablu mai bun decat Cat6A.', 'cat6', False),   # a comparison, not a self description
    ('Mufa Keystone Cat6 XX4', 'Se foloseste cu un patch panel Cat6A.', 'cat6', False),   # another product
])
def test_review5_title_and_page_category_differ(pack, title, desc, want, conflict):
    sp, conf = _sp(pack, 'keystone' if 'Mufa' in title else 'network_cable', title, desc=desc)
    assert sp.get('category') == want and ('category' in conf) == conflict, (sp, conf)


@pytest.mark.parametrize('role,spec,want', [
    ('rack_shelf', {'Date tehnice': 'Adâncime utilă: 650 mm Incarcare statica: 60 Kg'}, 650),
    ('rack_shelf', {'Date tehnice': 'Adâncime utilă: 350 mm Adâncime de gabarit: 390 mm'}, None),   # two depths: not the part's overall one
    ('cable_manager', {'Date tehnice': 'Adâncime utilă: 650 mm'}, None),
])
def test_review5_shelf_usable_depth(pack, role, spec, want):
    assert _sp(pack, role, 'Raft fix pentru rack 19″', spec)[0].get('device_depth_mm') == want


@pytest.mark.parametrize('title,want', [
    ('Rack 12U, 530×400 mm, montare pe perete', 400),
    ('Cabinet de perete 19″, 4U 520x450 mm', 450),
    ('Rack perete 4U 19\'\' 542X400, 50 kg', 400),
    ('Cabinet Rack 19″ 18U 600x450x910mm', 450),      # 910 can only be the height, 450 cannot be the height of 18U
    ('Cabinet rack 6U 600x368x450', None),            # which is the depth? not certain
    ('Rack 4U, 530x400x200 mm', None),
    ('Rack 9U 450x600', None),                        # first number is no cabinet width
])
def test_review5_rack_depth_from_the_title(pack, title, want):
    assert _sp(pack, 'rack', title)[0].get('rack_depth_mm') == want


def test_review5_switch_depth_from_labelled_l_h_d(pack):
    t = 'Switch cu 4 porturi'
    assert _sp(pack, 'switch', t, desc='Dimensiune (L × H × D): 440 mm × 44 mm × 220,8 mm')[0].get('device_depth_mm') == 220.8
    assert _sp(pack, 'switch', t, desc='Dimensiune (L × H × D): 440 × 44 × 220,8 mm')[0].get('device_depth_mm') == 220.8
    assert 'device_depth_mm' not in _sp(pack, 'switch', t, desc='Dimensiuni ambalaj (L × H × D): 500 × 100 × 300 mm')[0]
    assert 'device_depth_mm' not in _sp(pack, 'switch', t, desc='Dimensiune: 440 × 44 × 220 mm')[0]


@pytest.mark.parametrize('role,title,desc,attr,want', [
    ('patch_cord', 'Patch cord Cat6A FTP 32AWG OD4.0mm, 0.5m', '', 'outer_diameter_mm', 4.0),
    ('patch_cord', 'Patch cord Cat6 UTP OD 6,2 mm', '', 'outer_diameter_mm', 6.2),
    ('switch', 'Switch 24 porturi', 'Se poate instala intr-un rack standard de 19 inchi.', 'mount_width_in', '19'),
    ('rj45_plug', 'Mufa RJ45 Cat6 UTP', 'Mufa este compatibila cu cabluri UTP Cat6 23AWG, 24AWG.', 'awg_range', (23, 24)),
    ('rj45_plug', 'Mufa RJ45 Cat6A', 'Potrivit pentru cabluri LAN de 23 AWG până la 22 AWG.', 'awg_range', (22, 23)),
    ('cable_manager', 'Organizator de cabluri 1U', 'Dimensiuni de gabarit: 70 mm x standard 19" x standard 1U (adâncime x lățime x înălțime)',
     'device_depth_mm', 70),
])
def test_review5_small_values(pack, role, title, desc, attr, want):
    assert _sp(pack, role, title, desc=desc)[0].get(attr) == want


@pytest.mark.parametrize('title,spec,want', [
    ('Cablu FTP cu sufa Cat6 exterior CCA', {}, 'cca'),
    ('Cablu UTP Cat5e', {'Conductor': 'Aluminiu placat cu cupru'}, 'cca'),
    ('Cablu UTP Cat6 LSOH Cca 305m', {}, None),            # Cca = a fire class
    ('Cablu UTP Cat6, clasa Cca-s1a,d1,a1', {}, None),
    ('Cablu UTP Cat6 cupru, fara CCA', {}, None),
])
def test_review5_cca_value(pack, title, spec, want):
    assert _sp(pack, 'network_cable', title, spec)[0].get('conductor_material') == want


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review5_cca_warns_and_never_blocks(pack):
    rows = [R(97, 'Cablu FTP Cat6 exterior CCA', ['Cabluri'], {'Categorie': 'Cat6'})]
    _, res = _verdicts(pack, rows, (('97', _host('Instalare Cat6 UTP')), ('97', {})))
    part = [p for p in res[0]['parts'] if p['slot'] == 'conductor_material']
    assert part and part[0]['lvl'] == 'warn' and res[0]['lvl'] == 'warn', res[0]
    assert not any(p['slot'] == 'conductor_material' for p in res[1]['parts'])


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review5_shelf_load_against_all_equipment_is_unknown(pack):
    rows = [R(98, 'Raft fix pentru rack 19″, 1U', ['Polițe rack 19”'],
              {'Număr unități': '1U', 'Flanșe de montaj': '19″', 'Sarcină maximă': '60 kg', 'Adâncime': '750 mm'})]
    _, res = _verdicts(pack, rows, (('98', _host('Echipamente 19″ de 30U')), ('98', _host('Aparat 19″ de 2U'))))
    big = [p for p in res[0]['parts'] if p['slot'] == 'rack_load']
    assert big[0]['lvl'] == 'unknown' and res[0]['lvl'] != 'block', res[0]
    assert [p['lvl'] for p in res[1]['parts'] if p['slot'] == 'rack_load'] == ['fits'], res[1]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review5_device_deeper_than_the_shelf_is_unknown(pack):
    rows = [R(99, 'Poliță rack 19″, 1U', ['Polițe rack 19”'],
              {'Număr unități': '1U', 'Flanșe de montaj': '19″', 'Sarcină maximă': '60 kg', 'Date tehnice': 'Adâncime utilă: 350 mm'})]
    _, res = _verdicts(pack, rows, (('99', _host('Aparat 19″ de 2U')),))   # 450 mm deep device
    assert res[0]['lvl'] == 'unknown' and any(p['slot'] == 'shelf_depth' and p['lvl'] == 'unknown' for p in res[0]['parts']), res[0]
