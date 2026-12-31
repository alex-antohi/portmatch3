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
MAKERS_OR_STANDARDS = {'help.prusa3d.com', 'ultimaker.com', 'store.creality.com', 'e3d-online.com', 'siraya.tech', 'iso.org', 'www.iso.org'}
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
    # round 2 (2026-12-11, from the AI answers of 10 real shops; the rows are invented)
    R(17, 'Filament PC-ABS 1.75mm 1kg', [], {'Temperatura de printare': '240-260 ℃'}),
    R(18, 'Filament PET-CF 1.75mm 500g', [], {}),
    R(19, 'Unicorn K2 Plus Quick-Swap Nozzle 0.4mm', [], {}),
    R(20, 'Rășină standard 1kg', [], {'Lungime de undă': '395 – 405 nm'}),
    R(21, 'Rășină ABS-like 500g', [], {'Lungime de undă': '385 - 420 nm'}),
    R(22, 'Filament PLA Matte 1.75mm', [], {'Abraziv': 'Nu'}),
    R(23, 'Filament PA-CF 1.75mm', [], {}, 'Filamentul necesită o duză rezistentă la uzură.'),
    R(24, 'Filament ASA 1.75mm', [], {}, 'Temperatura Printare: 230-250⁰C. Temperatura pat de printare: 90-110 ℃.'),
    R(25, 'Stilou 3D pentru copii cu 3 filamente', [], {}),
    R(26, 'Scaner 3D portabil 0,1 mm', [], {}),
    R(27, 'Stilou 3D profesional', ['Imprimante 3D'], {}),
    # review round 1 (2026-12-11, invented rows)
    R(28, 'Duză E3D V6 0.4mm alamă pentru filament 1.75mm', [], {}),
    R(29, 'Duza Volcano 0.8mm – 1.75mm', [], {}),
    R(30, 'Unicorn K2 Plus Quick-Swap Nozzle 0.4mm, filament 1.75 mm', [], {}),
]
WANT_ROLES = ['filament', 'filament', 'filament', 'filament', 'print_resin', 'print_nozzle', 'print_nozzle', 'hotend', 'build_plate',
              'printer_part', 'filament_dryer', 'printer_3d', 'filament', 'filament', 'filament', 'filament',
              'filament', 'filament', 'print_nozzle', 'print_resin', 'print_resin', 'filament', 'filament', 'filament', 'pen_3d',
              'scanner_3d', 'pen_3d', 'print_nozzle', 'print_nozzle', 'print_nozzle']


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
    assert sp['8'] == {'nozzle_family': 'revo'} and sp['9'] == {}   # round 4: a hotend has a mount too
    assert sp['13']['abrasive'] == 'yes' and 'hardened_required' not in sp['13']   # glow wears brass; the page did not say «obligatoriu»
    assert sp['14']['min_nozzle_mm'] == 0.6
    assert sp['15']['material'] == 'PA'
    assert sp['16'] == {'material': 'PLA'}   # never a value the page does not give
    # round 2
    assert sp['17']['material'] == 'PC-ABS' and sp['17']['print_temp_c']['lo'] == 240   # «℃» is read; PC-ABS is neither PC nor ABS
    assert sp['18']['material'] == 'PET' and sp['18']['abrasive'] == 'yes'   # PET-CF: the base polymer is the material, the fibre is abrasive
    assert sp['19'] == {'nozzle_family': 'creality_k2_plus', 'nozzle_mm': 0.4}
    assert sp['20']['resin_nm'] == '405' and sp['21']['resin_nm'] == 'both'   # a page range holds 405 only / 385 and 405
    assert sp['22']['abrasive'] == 'no'
    assert sp['23']['hardened_required']['k'] == 'yes' and sp['23']['material'] == 'PA'
    assert sp['24']['print_temp_c']['lo'] == 230 and sp['24']['bed_temp_c']['lo'] == 90   # «⁰C» and «℃»
    for k in ('25', '26', '27'):
        assert sp[k] == {}   # 3D pens and scanners: out of scope, no ports


def _map(rows, role='filament'):
    mapped, _ = map_attrs.map_all(rows, load_pack(MARKET), {r['id']: role for r in rows})
    return {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in mapped.items()}


MATERIALS = [   # (title, material) - round 2: new materials; PET is never PETG, PC-ABS is never PC or ABS, a flexible word alone is «flexible»
    ('Filament PCTG 1.75mm', 'PCTG'), ('Filament PET 1.75mm', 'PET'), ('Filament PETG 1.75mm', 'PETG'), ('Filament PET-G 1.75mm', 'PETG'),
    ('Filament PETG-CF 1.75mm', 'PETG'), ('Filament PET CF 1.75mm', 'PET'), ('Filament PPS-CF 1.75mm', 'PPS'), ('Filament PPA-CF 1.75mm', 'PPA'),
    ('Filament PPSU 1.75mm', 'PPSU'), ('Filament PVB 1.75mm', 'PVB'), ('Filament PEI 1010 1.75mm', 'PEI'), ('Filament ULTEM 9085 1.75mm', 'PEI'),
    ('Filament LDPE 1.75mm', 'LDPE'), ('Filament PCL 1.75mm', 'PCL'), ('Filament PC/ABS 1.75mm', 'PC-ABS'), ('Filament PC 1.75mm', 'PC'),
    ('Filament ABS 1.75mm', 'ABS'), ('Filament TPE 1.75mm', 'TPE'), ('Filament TPU 95A flexibil 1.75mm', 'TPU'),
    ('Sample Filament Flexible 98A Black', 'flexible'), ('Filament Flex 98A 1.75mm', 'flexible'), ('Filament flexibil 1.75mm', 'flexible'),
    ('Filament PA12 1.75mm', 'PA'), ('Filament PP 1.75mm', 'PP'),
]


def test_round2_materials():
    rows = [R(100 + i, t, [], {}) for i, (t, _) in enumerate(MATERIALS)]
    sp = _map(rows)
    for i, (t, want) in enumerate(MATERIALS):
        assert sp[str(100 + i)].get('material') == want, t


def test_round2_materials_keep_the_enclosure_warning(pack):
    """a material that is a blend of two enclosure materials keeps the warning; no material read by round 2 lifts it"""
    rule = next(r for r in rules_of(pack) if r['id'] == 'enclosure_material')
    assert {'ABS', 'ASA', 'PC', 'PA', 'PEEK', 'PC-ABS'} <= set(rule['applies']['in'])
    assert set(rule['applies']['in']) <= set(pack['attr_synonyms']['material']['enum'])


def _reads(attr, text):
    """the values the pack's own patterns read from a text: what a spec value gives, and what checks an AI quote (claude_read check 3)"""
    return set(map_attrs.enum_hits(load_pack(MARKET)['attr_synonyms'][attr], text))


ABRASIVE = [   # (spec, title, abrasive or None): since review round 2 the description is read too (fibre words, `sources`)
    ({'Abraziv': 'Nu'}, 'Filament PLA 1.75mm', 'no'),
    ({'Abraziv': 'Da'}, 'Filament PLA 1.75mm', 'yes'),
    ({'Abraziv': 'Nu'}, 'Filament PLA-CF 1.75mm', None),   # the title says fibres, the spec says no: a conflict = unknown
]
ABRASIVE_QUOTES = [   # (AI quote, values the patterns read)
    ('Nu este abraziv', {'no'}), ('Acest filament nu e abraziv.', {'no'}), ('Un filament neabraziv, ușor de printat.', {'no'}),
    ('Fiind abraziv', {'yes'}), ('din cauza particulelor abrazive', {'yes'}), ('Usor mai abraziv decat PLA-ul obisnuit', {'yes'}),
    ('Non-abrasive formula', {'no'}),
]
ABRASIVE_NEGATED = [   # fix round 3: «non-abraziv» / «neabraziv» / «non-abrasive» are a no, never a yes (the yes pattern matched after «non-»)
    'Filament non-abraziv', 'Filament non abraziv', 'Filament nonabraziv', 'Filament non-abrazivă', 'Filament non-abraziva',
    'Filament neabraziv', 'Filament neabrazivă', 'Filament neabraziva', 'Filament ne-abraziv', 'Filament ne-abrazivă',
    'Non-abrasive formula', 'non abrasive', 'NON-ABRAZIV', 'Material NEABRAZIV',
]


def test_round2_abrasive_no():
    rows = [R(200 + i, t, [], s) for i, (s, t, _) in enumerate(ABRASIVE)]
    sp = _map(rows)
    for i, (s, t, want) in enumerate(ABRASIVE):
        assert sp[str(200 + i)].get('abrasive') == want, (s, t)
    for q, want in ABRASIVE_QUOTES:
        assert _reads('abrasive', q) == want, q


def test_fix3_negated_abrasive_is_no():
    for q in ABRASIVE_NEGATED:
        assert _reads('abrasive', q) == {'no'}, q
    rows = [R(260 + i, 'Filament PLA 1.75mm', [], {'Abraziv': q}) for i, q in enumerate(ABRASIVE_NEGATED)]
    sp = _map(rows)
    assert [sp[r['id']].get('abrasive') for r in rows] == ['no'] * len(rows)
    assert _reads('abrasive', 'Filament abraziv cu fibră de carbon') == {'yes'}   # the plain word stays a yes


HARDENED = [   # (page text, values the patterns read): «yes» blocks a brass nozzle with the quote; «no» changes no verdict
    ('Are nevoie de incintă închisă, pat încălzit și duză călită', {'yes'}),
    ('folosiți obligatoriu duză din oțel călit sau rubin', {'yes'}),
    ('Material foarte abraziv: necesită duză întărită', {'yes'}),
    ('Este esentiala folosirea unei duze rezistente la uzura, cum ar fi cele din otel durificat sau carbura de tungsten', {'yes'}),
    ('Duza din oțel întărit este obligatorie.', {'yes'}),
    ('Nozzle recomandat: Oțel întărit sau rezistent la uzură (obligatoriu)', {'yes'}),
    ('Cerințe pentru a lucra cu filamente PET CF: | Duză întărită', set()),   # a list of needs split by «|»: not read (no verb in its cell)
    ('Filamentul nu necesită duză călită; merge pe duza de alamă.', {'no'}),
    ('Nu are nevoie de duză din oțel întărit.', {'no'}),
    ('Recomandăm o duză din oțel călit pentru o viață mai lungă.', set()),   # a recommendation is not a requirement
    ('Compatibil cu duze întărite ≥ 0,4 mm', set()),
    ('Folosiți o duză din oțel întărit', set()),   # advice, not «obligatoriu»: stays a warning through `abrasive`
]


def test_round2_hardened_wording():
    for q, want in HARDENED:
        assert _reads('hardened_required', q) == want, q
    rows = [R(300, 'Filament PA Special 1.75mm', [], {}, 'Filamentul necesită o duză rezistentă la uzură.'),
            R(301, 'Filament PA Special 1.75mm', [], {}, 'Acest filament nu necesită duză călită.')]
    sp = _map(rows)
    assert sp['300']['hardened_required']['k'] == 'yes' and sp['301']['hardened_required']['k'] == 'no'


RESIN_TEXTS = [   # (page text, resin_nm or None): convention R2 in decisions.md: the value is what the page range holds (385, 405 or both)
    ('405 nm', '405'), ('385 nm', '385'), ('395 – 405 nm', '405'), ('lumina UV intre 395 si 405 nm', '405'), ('395-405 nm', '405'),
    ('Sensibilă la lumina UV de 355–405 nm', 'both'), ('365-410 nm', 'both'), ('în intervalul 385 - 420 nm', 'both'),
    ('LCD (385 - 405nm)', 'both'), ('385 nm și 405 nm', 'both'), ('385 nm - 405 nm', 'both'), ('365/405nm', 'both'),
    ('405-450 nm', None),   # a range that reaches above our values: not read
    ('365-385 nm', '385'),
]


def test_round2_resin_ranges():
    for q, want in RESIN_TEXTS:
        got = _reads('resin_nm', q)
        assert got == ({want} if want else set()), q
    rows = [R(400 + i, 'Rășină standard 1kg', [], {'Lungime de undă': q}) for i, (q, _) in enumerate(RESIN_TEXTS)]
    sp = _map(rows, 'print_resin')
    for i, (q, want) in enumerate(RESIN_TEXTS):
        assert sp[str(400 + i)].get('resin_nm') == want, q


TEMPS = [   # (spec, description, print lo, bed lo)
    ({'Temperatura duzei': '190-215⁰C'}, '', 190, None),
    ({'Temperatura duzei': '200-230 ℃'}, '', 200, None),
    ({'Temperatura patului': '70 – 90 ° C'}, '', None, 70),
    ({}, 'Temperatura Printare: 190-230⁰C.', 190, None),
    ({}, 'Temperatura pat de printare: 60-80 ℃.', None, 60),
    ({}, 'Temperatura de printare 220 - 250 ° C.', 220, None),
    ({}, 'Se imprimă între 220 și 250 °C.', 220, None),
    ({}, 'Patul trebuie încălzit între 60 și 80 °C.', None, 60),
    ({}, 'Temperatura duzei 210 ± 10 °C.', None, None),   # one number with a tolerance: no range from the pack (known_gaps)
]


def test_round2_temperature_signs():
    rows = [R(500 + i, 'Filament PETG 1.75mm', [], s, d) for i, (s, d, _, _) in enumerate(TEMPS)]
    sp = _map(rows)
    for i, (s, d, lo, blo) in enumerate(TEMPS):
        got = sp[str(500 + i)]
        assert (got.get('print_temp_c') or {}).get('lo') == lo, (s, d, got)
        assert (got.get('bed_temp_c') or {}).get('lo') == blo, (s, d, got)


NOZZLES = [   # (title, nozzle_family or None): a family only with a maker source (evidence); else none (known_gaps)
    ('Unicorn Creality K2 Plus Quick-Swap Nozzle', 'creality_k2_plus'), ('Duză Creality K2P quick swap 0.6mm', 'creality_k2_plus'),
    ('Unicorn Quick-Swap Nozzle Kit for K1C/Ender-3 V3', None), ('Duză Creality K2 Pro 0.4mm', None),
    ('Duză MK10 0.4 mm', None), ('Duza MK7 0.4mm', None), ('Duza originala Flashforge Creator 3 - 0.4', None),
    ('Pachet 5 duze 0,40 mm UltiMaker 2+', None), ('Duza imprimanta 3D Ultimaker, 0.6mm, filet M6', None),
]


def test_round2_nozzle_families():
    rows = [R(600 + i, t, [], {}) for i, (t, _) in enumerate(NOZZLES)]
    sp = _map(rows, 'print_nozzle')
    for i, (t, want) in enumerate(NOZZLES):
        assert sp[str(600 + i)].get('nozzle_family') == want, t


def test_round2_pens_and_scanners_are_out_of_scope(pack):
    cat = load_roles()
    for r in ('pen_3d', 'scanner_3d'):
        assert r in cat and r not in in_scope(pack)
        assert not [x for x in rules_of(pack) if r in (x.get('roles') or [])]
    rows = [R(700, 'Filament PLA pentru stilou 3D 1.75mm 10 culori', [], {}), R(701, 'Pix 3D cu ecran LCD', [], {}),
            R(702, '3D Scanner portabil', [], {}), R(703, 'Imprimantă 3D FDM cu scaner laser', [], {})]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [roles[r['id']] for r in rows] == ['filament', 'pen_3d', 'scanner_3d', 'printer_3d']


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
V6, UM, NX = ('Imprimantă FDM 1,75 mm, duză V6 din alamă de 0,4 mm, fără incintă', 'Imprimantă FDM 2,85 mm, duză până la 280 °C',
              'Imprimantă FDM 1,75 mm cu Nextruder, duză din oțel călit, cu incintă')
SMALL, HOT, RESIN = ('Imprimantă FDM 1,75 mm, duză de 0,25 mm până la 240 °C, pat până la 60 °C',
                     'Imprimantă FDM 1,75 mm, duză până la 300 °C, pat până la 110 °C', 'Imprimantă cu rășină 405 nm')
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', V6, {}, 'unknown', 'hotend_temp'),          # the page writes the print temperature, the buyer gave no nozzle maximum: an explicit «nu știm», never a fit (lead decision 2026-12-11)
    ('1', UM, {}, 'block', 'filament'),                 # 1,75 mm filament on a 2,85 mm printer
    ('1', HOT, {}, 'fits', None),
    ('1', RESIN, {}, 'block', 'tech'),                  # filament on a resin printer
    ('2', UM, {}, 'unknown', 'hotend_temp'),           # the buyer's nozzle reaches 280 °C, the page gives no print temperature: never «se potrivește» (twins round 2026-12-11)
    ('2', V6, {}, 'block', 'filament'),
    ('3', V6, {}, 'unknown', 'hotend_temp'),            # ABS without an enclosure: the warning stays in the notes; the nozzle maximum is not given (lead decision 2026-12-11)
    ('3', NX, {}, 'unknown', 'hotend_temp'),
    ('3', SMALL, {}, 'warn', 'bed_temp'),               # the page asks 90-110 °C, the bed reaches 60 °C: one maker source, a warning (review round 1)
    ('3', {}, {'print_tech': 'fdm', 'filament_dia_mm': '1.75', 'hotend_max_c': 220}, 'block', 'hotend_temp'),
    ('4', V6, {}, 'block', 'nozzle_wear'),              # the page says the hardened nozzle is required, the nozzle is brass
    ('4', NX, {}, 'fits', None),
    ('4', HOT, {}, 'unknown', 'nozzle_wear'),           # nozzle material not given
    ('5', RESIN, {}, 'fits', None),
    ('5', V6, {}, 'block', 'tech'),
    ('5', {}, {'print_tech': 'resin', 'resin_nm': '385'}, 'warn', 'wavelength'),
    ('6', V6, {}, 'unknown', 'filament'),               # a V6 nozzle with no filament size: V6 nozzles exist for 1,75 and 2,85 mm (review round 1)
    ('6', NX, {}, 'unknown', 'filament'),
    ('7', V6, {}, 'unknown', 'filament'),
    ('8', V6, {}, 'unknown', 'model'),
    ('9', V6, {}, 'unknown', 'model'),
    ('10', V6, {}, 'unknown', 'model'),
    ('13', V6, {}, 'warn', 'nozzle_wear'),              # abrasive filament on a brass nozzle: warning
    ('13', NX, {}, 'fits', None),
    ('13', HOT, {}, 'unknown', 'nozzle_wear'),          # abrasive filament, the buyer gave no nozzle material: «nu știm», never «se potrivește» (twins round 2026-12-11)
    ('22', HOT, {}, 'unknown', 'hotend_temp'),          # no print temperature on the page, the buyer gave his nozzle maximum (twins round)
    ('14', V6, {}, 'warn', 'nozzle_size'),              # the page asks a 0,6 mm nozzle at least: one maker source, a warning (review round 1)
    ('14', NX, {}, 'fits', None),
    ('16', V6, {}, 'unknown', 'filament'),              # no diameter on the page: never «nu se potrivește»
    # round 2
    ('17', V6, {}, 'unknown', 'hotend_temp'),           # PC-ABS without an enclosure: the warning stays in the notes; the nozzle maximum is not given
    ('17', {}, {'print_tech': 'fdm', 'filament_dia_mm': '1.75', 'hotend_max_c': 230}, 'block', 'hotend_temp'),   # «240-260 ℃»
    ('18', V6, {}, 'warn', 'nozzle_wear'),              # PET-CF on brass
    ('18', NX, {}, 'fits', None),
    ('19', {}, {'print_tech': 'fdm', 'nozzle_family': 'creality_k2_plus'}, 'unknown', 'filament'),   # no filament size on the page
    ('19', V6, {}, 'unknown', 'filament'),
    ('20', RESIN, {}, 'fits', None),                    # 395-405 nm holds 405
    ('20', {}, {'print_tech': 'resin', 'resin_nm': '385'}, 'warn', 'wavelength'),
    ('21', {}, {'print_tech': 'resin', 'resin_nm': '385'}, 'fits', None),   # 385-420 nm holds 385 and 405
    ('22', V6, {}, 'fits', None),                       # «Abraziv: Nu»: no wear warning, no block
    ('23', V6, {}, 'block', 'nozzle_wear'),             # «necesită o duză rezistentă la uzură», a brass nozzle
    ('24', {}, {'print_tech': 'fdm', 'filament_dia_mm': '1.75', 'hotend_max_c': 300, 'bed_max_c': 60, 'enclosed': 'yes'}, 'warn', 'bed_temp'),
    ('25', V6, {}, 'unknown', None),                    # a 3D pen: out of scope, never judged
    ('26', V6, {}, 'unknown', None),
    # review round 1 (2026-12-11): a nozzle needs its family AND its filament size; the buyer must give both
    ('28', V6, {}, 'fits', None),
    ('28', UM, {}, 'block', 'filament'),                # a 1,75 mm nozzle on a 2,85 mm printer
    ('28', {}, {'print_tech': 'fdm', 'filament_dia_mm': '1.75'}, 'unknown', 'nozzle'),   # the buyer gave no nozzle family: never «se potrivește»
    ('28', HOT, {}, 'unknown', 'nozzle'),
    ('29', UM, {}, 'block', 'filament'),                # «Volcano 0.8mm – 1.75mm» on a 2,85 mm printer
    ('30', {}, {'print_tech': 'fdm', 'filament_dia_mm': '1.75', 'nozzle_family': 'creality_k2_plus'}, 'fits', None),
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


# ---------------------------------------------------------------- review round 1 (2026-12-11): false fits and false blocks, invented rows
def test_review1_nozzle_filament_size(built):
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built[2].items()}
    assert sp['28'] == {'nozzle_family': 'e3d_v6', 'nozzle_mm': 0.4, 'filament_dia_mm': '1.75'}
    assert sp['29']['nozzle_family'] == 'volcano' and sp['29']['filament_dia_mm'] == '1.75'
    assert sp['30']['filament_dia_mm'] == '1.75'


def test_review1_bare_lines_are_not_min_nozzle_or_bed(pack):
    rows = [R(900, 'Filament eSun PEBA 1.75 mm 800 g', [], {'Material': 'PEBA'}, 'Diametru 1.75 mm, 800 g | 1.75 mm'),
            R(901, 'Filament PETG 2.85 mm', [], {}, 'Diametru | 2,85 mm'),
            R(902, 'Filament PETG 1.75mm', [], {}, 'Temperatura de printare | 230-250°C | 215 – 230 °C'),
            R(903, 'Filament PLA-CF 1.75mm', [], {'Diametru minim duza': '0,6 mm', 'Temperatura pat': '70 – 90 °C'}),
            R(904, 'Filament PLA Wood 1.75mm', [], {}, 'Recomandăm o duză de minim 0,6 mm. Temperatura patului 50-60 °C.')]
    sp = _map(rows)
    for k in ('900', '901', '902'):
        assert 'min_nozzle_mm' not in sp[k] and 'bed_temp_c' not in sp[k], (k, sp[k])
    assert sp['903']['min_nozzle_mm'] == 0.6 and sp['903']['bed_temp_c']['lo'] == 70
    assert sp['904']['min_nozzle_mm'] == 0.6 and sp['904']['bed_temp_c']['lo'] == 50


def test_review1_one_source_list_rules_only_warn(pack):
    """bed_temperature and min_nozzle_diameter have one maker domain: they warn until a second independent source is read"""
    for rid in ('bed_temperature', 'min_nozzle_diameter'):
        r = next(x for x in rules_of(pack) if x['id'] == rid)
        assert r['basis'] == 'practice', rid


RESIN_ROLE_ROWS = [   # (title, categories, role): print_resin only for a printing resin
    ('Rasina tip sacaz cu flux pentru cositorit', ['Lipit si accesorii lipit'], 'uncertain'),
    ('TermoPasty Rasina siliconica bicomponenta 100g', ['Accesorii pentru lipit'], 'uncertain'),
    ('Prima Creator Rasina Cleaner – 5000 ml, Solutie pentru Curatare', ['Rășină Standard'], 'uncertain'),
    ('Rășină Formfutura EasyClean Resin Cleaner', ['Rășini'], 'uncertain'),
    ('Filtru Rasina PrimaCreator (5buc)', [], 'uncertain'),
    ('Set filtre pentru rășină – accesorii imprimante 3D cu rășină', [], 'uncertain'),
    ('Marime Rasina', [], 'uncertain'),
    ('Tipuri Rasina', [], 'uncertain'),
    ('Rășină Formfutura Spectrum Color Pigment', ['Rășini'], 'uncertain'),
    ('Rasina epoxidica transparenta pentru turnare 1kg', [], 'uncertain'),
    ('Film FEP Anycubic Photon / Photon S', ['Rășini 3D și consumabile SLA'], 'printer_part'),
    ('Rezervor de rasina Creality LD-001', [], 'printer_part'),
    ('Flashforge Foto 13.3 LCD Resin Printer', ['Rășină Standard'], 'printer_3d'),
    ('Rășină Prusa Prusament Model+ Resin', ['Rășini'], 'print_resin'),
    ('Rasina eSUN Hard Tough 1Kg Black', ['Rasina'], 'print_resin'),
    ('Anycubic Normal UV Resin Gray 1Kg', [], 'print_resin'),
    ('Rășină ABS Sunlu UV405nm', [], 'print_resin'),
]


def test_review1_resin_roles(pack):
    rows = [R(950 + i, t, c, {}) for i, (t, c, _) in enumerate(RESIN_ROLE_ROWS)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, RESIN_ROLE_ROWS)] == [(t, w) for t, _, w in RESIN_ROLE_ROWS]


# ---------------------------------------------------------------- review round 2 (2026-12-12): false fits, invented rows and brands
def _verdicts(pack, rows, roles, cases):
    """the engine verdicts of invented rows: cases [(row id, host)] -> [result]"""
    from portmatch.engine import bundle, run
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    why = {r['id']: 'title' for r in rows}
    data, _ = make_data.build_data(rows, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in rows}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        return run.evaluate(p, [{'u': url[rid], 'host': _host(h, {})} for rid, h in cases])


HIGH_TEMP_ROWS = [   # high-temperature materials whose page gives no print temperature (invented brand «Termix»)
    R(1100, 'Filament Termix PEI 1010 Natural 1.75 mm 500 g', [], {'Material': 'PEI'}),
    R(1101, 'Filament Termix PEKK Negru 1.75 mm 500 g', [], {}),
    R(1102, 'Filament Termix PEEK GF10 1.75 mm 1 kg', [], {}),
    R(1103, 'Filament Termix PPSU Natural 1.75 mm 1 kg', [], {}),
    R(1104, 'Filament Termix PPS-CF 1.75 mm 500 g', [], {}),
    R(1105, 'Filament Termix PPA-CF Negru 1.75 mm 1 kg', [], {}),
    R(1106, 'Filament Termix ULTEM 9085 1.75 mm', [], {}),
    R(1107, 'Filament Termix PEEK 1.75 mm', [], {'Temperatura de printare': '380-420 °C'}),
    R(1108, 'Filament Termix PLA 1.75 mm', [], {}),   # an ordinary material without a print temperature: unchanged
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review2_high_temperature_material_without_temperature_is_unknown(pack):
    """fix 1: PEI, PEEK/PEKK, PPSU, PPS and PPA need 290-440 °C; a page with no print temperature and a buyer with no nozzle maximum is «nu știm»"""
    roles = {r['id']: 'filament' for r in HIGH_TEMP_ROWS}
    cases = [(r['id'], h) for r in HIGH_TEMP_ROWS[:7] for h in (V6, NX)]
    for (rid, h), res in zip(cases, _verdicts(pack, HIGH_TEMP_ROWS, roles, cases)):
        assert res['lvl'] in ('unknown', 'warn', 'block') and res['lvl'] != 'fits', (rid, h, res)
        assert any(x['slot'] == 'hotend_temp' and x['lvl'] == 'unknown' for x in res['parts']), (rid, h, res)
    more = [('1107', V6), ('1107', HOT), ('1100', HOT), ('1108', V6), ('1108', NX)]
    got = [r['lvl'] for r in _verdicts(pack, HIGH_TEMP_ROWS, roles, more)]
    assert got == ['unknown', 'block', 'unknown', 'fits', 'fits'], got
    rule = next(r for r in rules_of(pack) if r['id'] == 'high_temp_material')
    assert {'PEI', 'PEEK', 'PPSU', 'PPS', 'PPA'} <= set(rule['applies']['all'][0]['in'])
    hosts = {urlparse(evidence()[i]['url']).netloc for i in rule['evidence_ids']}
    assert len(hosts) >= 2 and hosts & MAKERS_OR_STANDARDS, hosts


def test_review2_bare_temperature_line_is_not_the_print_temperature():
    """fix 2: a shop whose pages drop the spec labels: a bare «210–230 °C» cell is not read as the print temperature"""
    rows = [R(1200, 'Filament Termix PPSU', [], {}, 'Rezistă până la 220°C pe termen scurt | 210–230 °C | 50–70 °C | ≥ 0,4 mm | 40–80 mm/s'),
            R(1201, 'Filament Termix PPSU', [], {}, '360 – 400° C'),   # without a sign; round 4 reads a signed cell of 170 °C or more
            R(1202, 'Filament Termix PETG', [], {'Temperatura duzei': '210–230 °C'}),
            R(1203, 'Filament Termix PETG', [], {}, 'Temperatura de printare: 210–230 °C')]
    sp = _map(rows)
    assert 'print_temp_c' not in sp['1200'] and 'print_temp_c' not in sp['1201'], (sp['1200'], sp['1201'])
    assert 'bed_temp_c' not in sp['1200'] and 'min_nozzle_mm' not in sp['1200']
    assert sp['1202']['print_temp_c']['lo'] == 210 and sp['1203']['print_temp_c']['lo'] == 210   # a labelled value is still read


MIN_NOZZLE_TEXTS = [   # fix 3: (description, min_nozzle_mm)
    ('Recomandam folosirea unei duze de 0.5 mm minim.', 0.5),
    ('Recomandăm folosirea unei duze de 0,5 mm minim pentru a evita înfundarea.', 0.5),
    ('Folosiți o duză de minim 0,5 mm.', 0.5),
    ('Necesită o duză de cel puțin 0.6 mm.', 0.6),
    ('Se recomandă o duză de 0.6 mm sau mai mare.', 0.6),
    ('Duza de 0.4 mm din alamă este inclusă.', None),
]


def test_review2_min_nozzle_after_the_number():
    rows = [R(1300 + i, 'Filament Termix PLA Wood 1.75mm', [], {}, d) for i, (d, _) in enumerate(MIN_NOZZLE_TEXTS)]
    sp = _map(rows)
    for i, (d, want) in enumerate(MIN_NOZZLE_TEXTS):
        assert sp[str(1300 + i)].get('min_nozzle_mm') == want, (d, sp[str(1300 + i)])


ABRASIVE_DESC = [   # fix 4: (description, abrasive): the description is read for the fibre words
    ('Filament PLA armat cu fibră de carbon, rigid și ușor.', 'yes'),
    ('PLA cu insertie de fibra de carbon pentru piese rigide.', 'yes'),
    ('Filament ranforsat cu fibre de sticlă.', 'yes'),
    ('Compozit cu fibră din carbon tocată.', 'yes'),
    ('Un filament neabraziv, ușor de printat.', 'no'),
    ('Filament ușor de printat, culori vii.', None),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review2_fibre_words_in_the_description_are_abrasive(pack):
    rows = [R(1400 + i, 'Filament Termix PLA Pro 1.75mm', [], {}, d) for i, (d, _) in enumerate(ABRASIVE_DESC)]
    sp = _map(rows)
    for i, (d, want) in enumerate(ABRASIVE_DESC):
        assert sp[str(1400 + i)].get('abrasive') == want, (d, sp[str(1400 + i)])
    roles = {r['id']: 'filament' for r in rows}
    got = [r['lvl'] for r in _verdicts(pack, rows, roles, [('1400', SMALL), ('1400', HOT), ('1400', V6), ('1401', SMALL)])]
    assert got == ['unknown', 'unknown', 'warn', 'unknown'], got


def test_review2_support_temperature_is_the_bed():
    """fix 5: «Temperatura suportului» is the bed (support plate) temperature, never the print temperature"""
    rows = [R(1500, 'Filament Termix ABS 1.75mm', [], {'Temperatura suportului': '70 – 90 ° C'}),
            R(1501, 'Filament Termix ASA 1.75mm', [], {}, 'Temperatura de printare: 240 – 260 ° C | Temperatura suportului: 70 – 90 ° C'),
            R(1502, 'Filament Termix PETG 1.75mm', [], {}, 'Temperatura suportului: 70 – 90 ° C')]
    sp = _map(rows)
    assert sp['1500']['bed_temp_c']['lo'] == 70 and 'print_temp_c' not in sp['1500']
    assert sp['1501']['bed_temp_c']['lo'] == 70 and sp['1501']['print_temp_c']['lo'] == 240
    assert sp['1502']['bed_temp_c']['lo'] == 70 and 'print_temp_c' not in sp['1502']


PART_ROLE_ROWS = [   # fix 6: (title, categories, role): general electronics are not printer parts; filaments and nozzles are not printers
    ('Rezistor metal film, rezistenta 100kΩ 0.6W', ['Componente electronice|Rezistente si termistori'], 'uncertain'),
    ('Condensator ceramic 100 pF, 2,54mm', ['Componente electronice'], 'uncertain'),
    ('Releu Solid State SSR-25DA, 25A', ['Componente Electronice', 'Relee'], 'uncertain'),
    ('Senzor proximitate SN04-P2, 3 fire, PNP', ['Mecatronica si IoT'], 'uncertain'),
    ('Senzor de temperatura si umiditate DHT22', ['Arduino si ESP32'], 'uncertain'),
    ('Senzor touch capacitiv, TTP223', [], 'uncertain'),
    ('40 fire Dupont 10cm, Tata-Tata', ['Componente Electronice'], 'uncertain'),
    ('Cablu Dupont mama mama 3 pin 200mm', [], 'uncertain'),
    ('Cablu adaptor mufa DC jack mama 5.5x2.1mm', [], 'uncertain'),
    ('Potentiometru reglabil 3386P 50KΩ', ['Componente electronice'], 'uncertain'),
    ('Buton PCB, Mini, 6x6x5, 4 pini', ['Componente Electronice'], 'uncertain'),
    ('Motor DC cu reductor 25GA370, 12V, 10RPM', [], 'uncertain'),
    ('Modul BMS 2S, 5A, Litiu', ['Componente Electronice'], 'uncertain'),
    ('Cablu USB 2.0 tip B 50cm', [], 'uncertain'),
    ('Senzor culoare TCS34725', [], 'uncertain'),
    ('Motorul JGB37-520 DC12V 35RPM/MIN', ['Mecanice'], 'uncertain'),
    ('Cablu UTP Cat6 – 305 m, cu conductor din cupru', ['Cablu Ethernet'], 'uncertain'),
    ('Senzor de apasare circular', ['Senzori'], 'uncertain'),
    ('Cablu motor Nema 1.5m', [], 'printer_part'),
    ('Motor Termix 42HS63 pentru axa Z', ['Piese imprimante 3D|Motoare'], 'printer_part'),
    ('Senzor de limita a axei Z Termix X1', ['Piese imprimante 3D|Senzori'], 'printer_part'),
    ('Motor pas cu pas Termix', ['Piese imprimante 3D'], 'printer_part'),
    ('Cablu adaptor Termix Single', ['Piese imprimante 3D|Extrudere'], 'printer_part'),
    ('Cablu USB intern Artillery Hornet', ['Piese imprimante 3D'], 'printer_part'),
    ('Senzor Nivelare Presiune Elegoo Centauri', ['Piese imprimante 3D|Senzori'], 'printer_part'),
    ('Kit upgrade motor spindle Termix 500W, 12000 rpm, ER11', ['Piese imprimante 3D'], 'uncertain'),
    ('Senzor autonivelare CR-Touch', ['Accesorii|Imprimare 3D'], 'printer_part'),
    ('Ventilator 4010 24V', [], 'printer_part'),
    ('Termistor 100K cu mufa', [], 'printer_part'),
    ('Motor pas cu pas NEMA 17, imprimanta 3D', [], 'printer_part'),
    ('Modul MOSFET 30A pentru pat incalzit imprimanta 3D', ['Piese si componente imprimante 3D si CNC'], 'printer_part'),
    ('Rulment liniar LM8UU', [], 'printer_part'),
    ('Ventilator axial 3010, 12V DC', ['Piese si componente imprimante 3D si CNC'], 'printer_part'),
    ('Duza cap printare 0.5mm, MK8', ['Imprimante 3D si CNC'], 'print_nozzle'),
    ('Filament Termix ABS 1KG 1.75 mm - Albastru', ['Imprimante 3D'], 'filament'),
    ('Filament LED COB Flexibil, Verde, 185mm, 3V', ['Componente Electronice'], 'uncertain'),
    ('Cartus incalzire hotend, 24V, 40W', ['Imprimante 3D si CNC'], 'printer_part'),
    ('Conector PC4, M6, ID 4mm', ['Imprimante 3D si CNC'], 'printer_part'),
    ('Bloc incalzire Termix V6, versiune noua', ['Imprimante 3D si CNC', 'Duze si Hotend'], 'printer_part'),
    ('Placa suport pentru extruder Termix V6, aluminiu', ['Imprimante 3D si CNC'], 'printer_part'),
    ('Protectie silicon MK8, MK7', ['Imprimante 3D si CNC'], 'printer_part'),
    ('Tub teflon PTFE, 2x4mm, pentru filament 1.75 mm, 1 metru', ['Imprimante 3D si CNC'], 'printer_part'),
    ('Tub PTFE pentru Imprimante 3D, ID 2.5mm, OD 4mm, 1m', ['Imprimante 3D si CNC'], 'printer_part'),
    ('Instrument lipire filament 1.75mm', ['Imprimante 3D si CNC'], 'uncertain'),
    ('Imprimanta 3D Termix X2 cu extruder direct si tub PTFE', ['Imprimante 3D'], 'printer_3d'),
    ('Imprimanta 3D Termix X1, duza 0.4 mm', ['Imprimante 3D'], 'printer_3d'),
    ('Rasina Termix standard – 1 kg, pentru imprimante 3D cu rasina UV', ['Rășină Standard'], 'print_resin'),
    ('Termix Foto 13.3 LCD Resin Printer', ['Rășină Standard'], 'printer_3d'),
]


def test_review2_part_and_printer_roles(pack):
    rows = [R(1600 + i, t, c, {}) for i, (t, c, _) in enumerate(PART_ROLE_ROWS)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, PART_ROLE_ROWS)] == [(t, w) for t, _, w in PART_ROLE_ROWS]


def test_review2_temperature_texts_do_not_claim_the_page(pack):
    """fix 7: a print or bed temperature may be inferred from a sibling product (rule `family`): the text cites the value, never «pagina scrie»"""
    for r in rules_of(pack):
        if r.get('quote') in ('sp.print_temp_c.q', 'sp.bed_temp_c.q') or r['id'] in ('nozzle_temperature', 'bed_temperature'):
            for k, m in (r.get('msgs') or {}).items():
                assert 'pagina' not in m.lower(), (r['id'], k, m)


# ---------------------------------------------------------------- review round 3 (2026-12-31)
def test_review3_one_bed_temperature_is_read():
    """«Temperatura patului 80 °C» is one value (lo = hi); a range stays a range; an upper limit is no minimum; a size is no temperature"""
    cases = [({}, 'Temperatura patului 80 °C', (80, 80)), ({}, 'Temperatura pat: 90°C', (90, 90)), ({'Temperatura patului': '100 °C'}, '', (100, 100)),
             ({}, 'Temperatura patului: 60-80 °C', (60, 80)), ({}, 'Temperatura patului 70 °C - 80 °C', (70, 80)), ({}, 'Temperatura patului 80 ± 10 °C', None),
             ({}, 'Temperatura patului: până la 60 °C', None), ({}, 'Temperatura patului: max. 60 °C', None), ({}, 'Pat de printare 220 x 220 mm', None),
             ({}, 'Temperatura patului 80 °C/90 °C', None),
             ({}, 'Temperatura patului: 50-70 °C | Pentru a scoate piesa se recomandă încălzirea patului la 110 °C', (50, 70))]
    rows = [R(2000 + i, 'Filament PETG 1.75mm', ['Filamente 3D'], s, d) for i, (s, d, _) in enumerate(cases)]
    sp = _map(rows)
    got = [sp[r['id']].get('bed_temp_c') for r in rows]
    assert [(g['lo'], g['hi']) if g else None for g in got] == [c[2] for c in cases]


def test_review3_sanding_text_is_not_abrasive():
    for q in ('Post procesare ușoară cu hârtie abrazivă.', 'Puteți folosi hârtie abrazivă pentru finisare.', 'Folosiți hârtia abrazivă.',
              'Se finisează cu burete abraziv.', 'Se șlefuiește cu material abraziv.'):
        assert not _reads('abrasive', q), q
    for q in ('Acest filament este abraziv.', 'Material foarte abraziv.', 'Fibrele de carbon sunt abrazive.'):
        assert _reads('abrasive', q) == {'yes'}, q
    rows = [R(2100, 'Filament ASA 1.75mm', ['Filamente 3D'], {}, 'Post procesare ușoară cu hârtie abrazivă.')]
    assert _map(rows)['2100'].get('abrasive') is None


def test_review3_electronics_are_not_printer_parts(pack):
    out = ['Senzor de umiditatea solului cu Qwiic', 'Senzor de praf DSM501A PM2.5', 'Senzor amprenta, cablu cu 6 pini', 'Senzor debit apa G3/4',
           'Motor electronic LEGO E-Motor 9670', 'Motor cu aburi Ugears', 'Cablu audio TRS - 1m', 'Motor electric micro metal 380:1 6V',
           'Motor cu angrenaj metalic 37D cu encoder']
    keep = ['Senzor de filament Nordaqua', 'Senzor autonivelare BLTouch', 'Senzor nivelare presiune Elegoo', 'Motor pas cu pas NEMA 17',
            'Cablu motor Nema 1m', 'Senzor temperatura NTC 100K imprimanta 3D', 'Termistor NTC 100K', 'Cablu extruder']
    rows = [R(2200 + i, t, ['Senzori'], {}) for i, t in enumerate(out + keep)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert [(r['title'], roles[r['id']] == 'printer_part') for r in rows] == [(t, False) for t in out] + [(t, True) for t in keep]


# ---------------------------------------------------------------- review round 4 (2026-12-31): signed temperatures, stated limits, mount
def test_review4_signed_and_worded_nozzle_temperatures():
    cases = [('± 370 – 420° C', (370, 420)), ('± 270 – 310°C', (270, 310)), ('± 195 – 225 °C *', (195, 225)),
             ('Extruder: 210-240°C | pat: 23-60°C', (210, 240)), ('Temperatura de imprimare: 210-220 grade', (210, 220)),
             ('Temperatura print: 190-220 C', (190, 220)), ('Temperatura de printare: 205 - 235 ˚C', (205, 235)),
             ('Temperatura recomandată a extruderului este de 185 – 220 °C.', (185, 220)),
             ('± 100 – 130°C', None),   # a label-less low range may be the bed or drying
             ('210 – 240 °C', None),    # a label-less range without the sign stays unread
             ('Uscare: ± 70 – 80 °C', None)]
    rows = [R(3000 + i, 'Filament PETG 1.75mm', [], {}, d) for i, (d, _) in enumerate(cases)]
    sp = _map(rows)
    got = [sp[r['id']].get('print_temp_c') for r in rows]
    assert [(g['lo'], g['hi']) if g else None for g in got] == [c[1] for c in cases]


def test_review4_stated_minimum_nozzle_and_required_enclosure_values():
    cases = [('Diametru minim al duzei: ≥ 0,6 mm', 0.6, None), ('Diametru duză: ≥ 0,6 mm, oțel întărit', 0.6, None),
             ('Se recomandă duza de minim 0,6 mm.', None, None), ('Recomandăm o duză de cel puțin 0,5 mm.', None, None),
             ('Carcasă închisă (Enclosure): Obligatorie', None, 'yes'), ('Necesită imprimante cu incintă (enclosure)', None, 'yes'),
             ('Carcasă închisă necesară: Da', None, 'yes'), ('Nu necesită incintă închisă.', None, None),
             ('Carcasă închisă (Enclosure): Nu este necesară', None, None), ('Necesită incinta inchisa : Nu', None, None),
             ('Carcasă închisă: recomandată', None, None), ('Pentru piese mari necesită incintă.', None, None),
             ('Se imprimă fără a necesita carcasă închisă.', None, None)]
    rows = [R(3100 + i, 'Filament ASA 1.75mm', [], {}, d) for i, (d, _, _) in enumerate(cases)]
    sp = _map(rows)
    for r, (d, nz, enc) in zip(rows, cases):
        v = sp[r['id']]
        assert v.get('min_nozzle_req_mm') == nz, (d, v)
        assert (v.get('enclosure_required') or {}).get('k') == enc if isinstance(v.get('enclosure_required'), dict) else v.get('enclosure_required') is None and enc is None, (d, v)


def test_review4_resin_wavelength_in_a_sentence_about_printers():
    cases = [('Formula este foarte reactivă la lumina UV de 405 nm.', '405'),
             ('Rășina este destinată imprimantelor 3D cu rășină LCD/DLP care folosesc lumină UV de 405 nm.', '405'),
             ('Compatibilă cu imprimantele cu lumină UV între 365 și 405 nm.', 'both'),
             ('Pentru imprimante LCD/DLP 395–405 nm.', '405')]
    rows = [R(3200 + i, 'Rășină Termix 1kg', ['Rasini'], {}, d) for i, (d, _) in enumerate(cases)]
    sp = _map(rows, 'print_resin')
    assert [sp[r['id']].get('resin_nm') for r in rows] == [c[1] for c in cases]


V6 = {'print_tech': 'fdm', 'filament_dia_mm': '1.75', 'nozzle_family': 'e3d_v6', 'nozzle_material': 'brass', 'nozzle_mm': 0.4, 'enclosed': 'no'}


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_review4_verdicts(pack):
    rows = [R(3300, 'Filament Termix PLA-CF 1.75 mm', [], {}, 'Diametru minim al duzei: ≥ 0,6 mm'),
            R(3301, 'Filament Termix ASA 1.75 mm', [], {}, 'Carcasă închisă (Enclosure): Obligatorie'),
            R(3302, 'Duză Termix Revo 0.4 mm alamă', [], {}),
            R(3303, 'Duză Termix Nextruder 0.4 mm alamă', [], {}),
            R(3304, 'Duză Termix V6 0.4 mm alamă', [], {}),
            R(3305, 'Hotend Bambu Lab Termix 1.75 mm', [], {})]
    roles = {'3300': 'filament', '3301': 'filament', '3302': 'print_nozzle', '3303': 'print_nozzle', '3304': 'print_nozzle', '3305': 'hotend'}
    revo = dict(V6, nozzle_family='revo')
    res = _verdicts(pack, rows, roles, [
        ('3300', V6), ('3300', dict(V6, nozzle_mm=0.6)), ('3301', V6), ('3301', dict(V6, enclosed='yes')),
        ('3302', revo), ('3302', dict(revo, filament_dia_mm='2.85')), ('3303', dict(V6, nozzle_family='nextruder')),
        ('3304', V6), ('3302', V6), ('3305', dict(V6, nozzle_family='nextruder')), ('3305', dict(V6, nozzle_family='bambu'))])
    part = lambda r, slot: [x['lvl'] for x in r['parts'] if x['slot'] == slot]
    assert res[0]['lvl'] == 'block' and part(res[0], 'nozzle_size') == ['block']
    assert res[1]['lvl'] != 'block'
    assert res[2]['lvl'] == 'block' and 'block' in part(res[2], 'enclosure')
    assert res[3]['lvl'] != 'block'
    assert res[4]['lvl'] == 'fits' and part(res[4], 'filament') == ['fits']
    assert res[5]['lvl'] == 'warn'
    assert res[6]['lvl'] == 'fits'
    assert part(res[7], 'filament') == ['unknown']   # a V6 nozzle exists for both diameters
    assert part(res[8], 'nozzle') == ['warn']
    assert part(res[9], 'nozzle') == ['warn']
    assert part(res[10], 'nozzle') == ['unknown'] and res[10]['lvl'] == 'unknown'   # an A1 hotend and an X1 hotend are both «Bambu Lab»: never a green fit


def test_review4_a_range_and_a_printer_value_agree_and_a_question_demands_nothing(pack):
    """A resin of 365–405 nm «for printers with 405 nm light» stays readable; «necesită incintă?» states nothing."""
    res = _map([R(3320, 'Rășină Termix 1kg', ['Rasini'], {}, 'Lungime de undă 365–405 nm | Rășina este destinată imprimantelor care folosesc lumină UV de 405 nm.')], 'print_resin')
    fil = _map([R(3321, 'Set filamente PLA Termix 1.75mm', ['Filamente'], {}, 'Întrebări: | 4. Necesită incintă închisă? | Nu.')], 'filament')
    assert res['3320']['resin_nm'] == 'both' and 'enclosure_required' not in fil['3321']
