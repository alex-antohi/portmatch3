"""The irrigation market pack (knowledge/irrigation: garden watering and irrigation, ported from the v1 packs `irigatii` and `gardening`
plus new research): it loads, it validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two
independent domains (one a standard body or a maker sheet); every port has a unit or an enum and a Romanian label; every role is in the
catalogue and in the scope; the shop words map to ports; and the engine gives the expected verdicts on invented rows."""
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

MARKET = 'irrigation'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
V1_RULES = ['thread', 'bridge', 'hose', 'tube', 'tubek', 'sys', 'flow', 'pres', 'roll',   # the 9 engine rules of the v1 pack `irigatii`
            'hose_connector', 'blade_model', 'chain_pitch', 'chain_gauge', 'chain_links', 'drip_connector', 'drip_pressure', 'reducer_thread',
            'seed_zone', 'fert_plant', 'trimmer_line', 'saucer']   # the 12 engine rules of the v1 pack `gardening`
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'committee.iso.org', 'www.iso.org', 'www.gardena.com', 'www.rainbird.com', 'rainbird.com', 'www.kaercher.com', 'www.metabo.com'}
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
    """a link is an irrigation or pump maker, a standard body or Wikipedia; a shop page would be an invented *.example.test host"""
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
    assert slots['supply_bar']['type'] == 'number' and slots['pipe_od_mm']['type'] == 'select' and slots['valve_v']['type'] == 'select'
    assert slots['thread_in']['type'] == 'select' and slots['hose_in']['type'] == 'select' and slots['water_depth_m']['type'] == 'number'


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'pipe_od_mm', 'thread_in', 'thread_gender', 'thread_std', 'hose_in', 'valve_v', 'max_bar', 'work_bar', 'suction_m', 'head_m'} <= set(fp)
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
    R(1, 'Tub picurare 16 mm, 30 cm, 2 l/h, rola 100 m', ['Irigatii', 'Tub picurare'], {'Presiune de lucru': '0,5-2,5 bar', 'Presiune maxima': '2,5 bar'}),
    R(2, 'Teu tub picurare 16 mm', [], {}),
    R(3, 'Teu picurare 20 mm', [], {}),
    R(4, 'Teava PEHD 32 mm PN6 rola 100 m', [], {}),
    R(5, 'Cot compresiune 32 mm x 1" FE', [], {}),
    R(6, 'Mufa compresiune 25 mm x 3/4" FI', [], {}),
    R(7, 'Niplu alama 3/4" FE-FE', [], {}),
    R(8, 'Reductie 1" x 3/4" FE-FI', [], {}),
    R(9, 'Furtun gradina 1/2" 20 m', ['Furtunuri'], {'Diametru interior': '12,5 mm', 'Diametru exterior': '16,9 mm', 'Presiune maxima': '9 bar'}),
    R(10, 'Conector furtun 13 mm (1/2") - 15 mm (5/8")', [], {}),
    R(11, 'Conector rapid furtun 3/4"', [], {}),
    R(12, 'Adaptor robinet 3/4" filet interior', [], {}),
    R(13, 'Electrovana 1" 24V', [], {}),
    R(14, 'Electrovana 1" 9V latching', [], {}),
    R(15, 'Programator irigatii 4 zone 24V AC', [], {}),
    R(16, 'Programator robinet cu baterie', [], {}),
    R(17, 'Pompa de suprafata 1000W', [], {'Inaltime maxima de aspiratie': '8 m', 'Inaltime de refulare': '45 m', 'Racord': '1"'}),
    R(18, 'Pompa submersibila 750W', [], {'Inaltime maxima de refulare': '35 m'}),
    R(19, 'Picurator autocompensant 4 l/h', [], {'Presiune de lucru': '1-4 bar'}),
    R(20, 'Aspersor rotativ 1/2" FE', [], {'Debit': '600 l/h', 'Presiune de lucru': '2-4 bar'}),
    R(21, 'Filtru disc 1" 120 mesh', [], {}),
    R(22, 'Reductor de presiune 3/4" BSP', [], {}),
    R(23, 'Pistol stropit 7 functii', [], {}),
    R(24, 'Tambur furtun 50 m', [], {}),
    R(25, 'Kit irigare prin picurare 20 plante', [], {}),
    R(26, 'Mufa 1/2" NPT', [], {}),
    R(27, 'Banda picurare 16mm 20cm', [], {}),
    R(28, 'Minivana banda picurare', [], {}),
    R(29, 'Furtun gradina 3/4" 25 m', [], {}),
    R(30, 'Racord 1 1/4" FI', [], {}),
    R(31, 'Teu tub picurare 17 mm', [], {}),
    R(32, 'Conector furtun 19 mm (3/4") - 16 mm (5/8")', [], {}),   # N1: the second Gardena connector class (5/8" = 16 mm here)
    R(33, 'Conector furtun 5/8"', [], {}),                            # N1: a bare 5/8" (15 or 16 mm)
    R(34, 'Electrovana 3/4" 24V DC', [], {}),                         # N2: an explicit DC coil
    R(35, 'Electrovana 3/4" 24 V AC', [], {}),                        # N2: an explicit AC coil
    # round 2 (2026-12-11): the wordings of 11 real shops (AI answers), invented rows
    R(36, 'Niplu alama ½" FE', [], {}),
    R(37, 'Mufa alama ¾ FI', [], {}),
    R(38, 'Racord 1,5″ FE', [], {}),
    R(39, 'Racord alama 1½ inch filet interior', [], {}),
    R(40, 'Racord olandez 3/4" (F)', [], {}),
    R(41, 'Racord olandez 1’’ (M)', [], {}),
    R(42, 'Adaptor robinet 3/4" femelă', [], {}),
    R(43, 'Adaptor robinet 3/4" filet extern', [], {}),
    R(44, 'Electrovana 1" solenoid 9VDC', [], {}),
    R(45, 'Aspersor rotativ 1/2" FE', [], {'Presiune de lucru': '1–4 bari'}),
    R(46, 'Aspersor sector 3/4" FI', [], {'Presiune lucru': '3-5 bari'}),
    R(47, 'Aspersor pop-up 1/2" FI', [], {'Presiune': 'intre 2 si 4 bar'}),
    R(48, 'Aspersor impact 3/4" FE', [], {'Presiune de lucru': '0.7 bar la 10.3 bar'}),
    R(49, 'Picurator autocompensant 2 l/h', [], {}, 'Picuratorul are presiunea optima de lucru 1-3 bari.'),
    R(50, 'Picurator reglabil 0-70 l/h', [], {'Presiune recomandată': '2,5\u20115 bar'}),
    R(51, 'Picurator fix 4 l/h', [], {'Presiune de lucru': '2 bar'}),          # one working pressure: no range (ai_single none)
    R(52, 'Tub picurare 16 mm, 33 cm', [], {'Presiune maximă de lucru': '8 bari'}),
    R(53, 'Tub picurare 20 mm, 30 cm', [], {}, 'Rezistent la UV. Presiunea maxima de lucru:2.5 bari.'),
    R(54, 'Furtun gradina 1/2" 25 m', [], {}, 'Furtunul este rezistent până la 5,5 bar.'),   # burst or working? not read
    R(55, 'Pompa de suprafata 1000W', [], {'Inaltime descarcare': '40 m', 'Inaltime absorbtie': '8 m'}),
    R(56, 'Pompa de suprafata 1100W', [], {'Cap de evacuare max.': '42 m', 'Cap de absorbție max.': '7 m'}),
    R(57, 'Pompa de suprafata 1200W', [], {'Înălțime maximă refulare (H-max)': '3,5 m', 'Adâncime aspirație': 'până la 9 m'}),
    R(58, 'Pompa submersibila 400W', [], {'Adancime maxima de imersie': '7 m', 'Inaltime refulare': '8 m'}),   # immersion is never suction
    R(59, 'Teu tub picurare 16x16x16mm', [], {}),
    R(60, 'Teu picurare', [], {'Diametru (0 mm)': '16'}),
    R(61, 'Teu tub picurare D17', [], {}),                              # 17 mm: no maker source for a 17 mm class, unknown
    R(62, 'Teu reductie tub picurare 16x20x16 mm', [], {}),             # two sizes: unknown
    R(63, 'Cot compresiune 32 mm FE', [], {}),                          # a thread (FE) with no size read
    R(64, 'Aspersor rotativ FE', [], {'Presiune de lucru': '2-4 bar'}),
    R(65, 'Programator robinet', [], {'Presiune de lucru': '1-8 bar'}),
    R(66, 'Pompa de suprafata 800W', [], {'Inaltime de refulare': '40 m'}),
    R(67, 'Pompa de suprafata 600W', [], {'Inaltime maxima de aspiratie': '8 m'}),
    R(68, "Adaptor cupla rapida 1/2'' FE", [], {}),                     # a thread, not a hose size
    R(69, 'Pompa centrifugala 1,5 kW', [], {}, 'Pompa are rotor dublu. | Debit maxim, m3/h | 46 m | Presiunea maxima de lucru | 4,6 bar'),   # a lone «46 m» is neither suction nor head
    # review round 1 (2026-12-11): false fits from wrong roles and wrong values (wordings of the real shops, invented rows)
    R(70, 'Racord tub picurare16x1/2 fe cu cupla, albastru', ['Irigatii', 'Picurare'], {}),        # a drip connector with a thread is no drip line
    R(71, 'Racord tub picurare Ø16×3/4″ FE cu cuplă – conector drept', ['Picurare'], {}),
    R(72, 'Racord FE D50x1″', [], {}),                                                              # a PE compression adaptor named by «D50x»
    R(73, 'Racord FI D32x3/4″', [], {}),
    R(74, 'Set rola 15m furtun gradina PVC impletit 1/2 inch cu duza, conectori si adaptor robinet 3/4-1/2 inch', ['Furtunuri'], {}),   # the 3/4 is the tap
    R(75, 'Furtun Lay-Flat PE ECO3 - cu adaptor 1/2"', ['Furtunuri'], {}),
    R(76, 'Programator de exterior 4 zone, Wi-Fi ready', [], {}),                                  # «Wi-Fi» is no FI
    R(77, 'Garnitura racord 16 mm', ['Picurare'], {}),
    R(78, 'Inel prindere tub 16 mm', ['Picurare'], {}),
    R(79, 'Burghiu perforare manual 16 mm', ['Picurare'], {}),
    R(80, 'Tijă fixare tub picurare', ['Picurare'], {}),
    R(81, 'Valva auto-curatire tub + clips 16mm', ['Picurare'], {}),
    R(82, 'Freza manuala pentru picurare', ['Picurare'], {}),
    R(83, 'Cârlig suport tub picurare 16 mm', ['Picurare'], {}),
    R(84, 'Duza picurare la radacina 3.8l/h', ['Picurare'], {}),
    R(85, 'Reductor de presiune la 2.8 bari', ['Picurare'], {}),
    R(86, 'Prelungitor picurare 17mm', ['Picurare'], {}),
    R(87, 'Conexiune cot cu inel de blocare pentru banda de picurare', ['Picurare'], {}),
    R(88, 'Baterie 9V alcalina', ['Programatoare'], {}),                                            # a battery is no controller
    R(89, 'Pompă de condens pentru aer condiționat', [], {}),
    R(90, 'Furtun condens spiralat (DREN) 16 mm', [], {}),
    R(91, 'Pompa Circulatie In-Line 25/60-180', [], {}),
    R(92, 'Pompă submersibilă Ns4 Noryl (1.5-7.5kW, H=27-120m)', [], {}),                          # a pump series page
    R(93, 'Motopompa apa diesel - pornire electrica / manuala', [], {}),
    R(94, 'Aspersor tun cu reductor', [], {'Racord': '2 1/2" X 2"'}),                                # a list of two sizes: never 2
    R(95, 'Cot metalic 90° cu filet interior/exterior', [], {}),                                    # both genders: none read
    R(96, 'Colier metalic, 20-32MM', [], {}),                                                       # a clamp range, never a 32 mm part
    R(97, 'Colier branșare 32 mm x 3/4”', [], {}),
    R(98, 'Filtru aer si ungator cu regulator de presiune', [], {}),
    R(99, 'Robinet 1" cu bila si filet', ['Aspersoare'], {}),                                     # a ball valve in a sprinkler category
]
WANT_ROLES = ['drip_line', 'drip_fitting', 'drip_fitting', 'pe_pipe', 'pe_fitting', 'pe_fitting', 'threaded_fitting', 'threaded_fitting', 'garden_hose',
              'hose_connector', 'hose_connector', 'tap_connector', 'irrigation_valve', 'irrigation_valve', 'irrigation_controller', 'irrigation_controller',
              'garden_pump', 'garden_pump', 'dripper', 'sprinkler', 'irrigation_filter', 'pressure_reducer', 'spray_gun', 'hose_reel', 'irrigation_kit',
              'threaded_fitting', 'drip_line', 'drip_fitting', 'garden_hose', 'threaded_fitting', 'drip_fitting', 'hose_connector', 'hose_connector',
              'irrigation_valve', 'irrigation_valve',
              'threaded_fitting', 'threaded_fitting', 'threaded_fitting', 'threaded_fitting', 'threaded_fitting', 'threaded_fitting', 'tap_connector',
              'tap_connector', 'irrigation_valve', 'sprinkler', 'sprinkler', 'sprinkler', 'sprinkler', 'dripper', 'dripper', 'dripper', 'drip_line',
              'drip_line', 'garden_hose', 'garden_pump', 'garden_pump', 'garden_pump', 'garden_pump', 'drip_fitting', 'drip_fitting', 'drip_fitting',
              'drip_fitting', 'pe_fitting', 'sprinkler', 'irrigation_controller', 'garden_pump', 'garden_pump', 'hose_connector', 'garden_pump',
              'drip_fitting', 'drip_fitting', 'pe_fitting', 'pe_fitting', 'garden_hose', 'garden_hose', 'irrigation_controller', 'uncertain', 'uncertain',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'dripper', 'pressure_reducer', 'drip_fitting', 'drip_fitting', 'uncertain',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'garden_pump', 'sprinkler', 'threaded_fitting', 'uncertain', 'pe_fitting', 'uncertain',
              'uncertain']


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
    assert sp['1']['pipe_od_mm'] == '16' and sp['1']['max_bar'] == 2.5 and sp['1']['flow_lph'] == 2
    assert (sp['1']['work_bar']['lo'], sp['1']['work_bar']['hi']) == (0.5, 2.5)
    assert sp['4'] == {'pipe_od_mm': '32', 'max_bar': 6}
    assert sp['5'] == {'pipe_od_mm': '32', 'thread_in': '1', 'thread_gender': 'male'}
    assert sp['6'] == {'pipe_od_mm': '25', 'thread_in': '3/4', 'thread_gender': 'female'}
    assert sp['7'] == {'thread_in': '3/4', 'thread_gender': 'male'}
    assert sp['8'] == {'thread_ends': 'both'}   # a reducer «1" x 3/4" FE-FI» names two sizes and two genders: conflict = unknown, never a guess
    assert sp['9'] == {'hose_in': ['1/2'], 'max_bar': 9}   # the outer diameter 16,9 mm is never read as a 5/8" hose
    assert set(sp['10']['hose_in']) == {'1/2', '15', '5/8'} and sp['11'] == {'hose_in': ['3/4']}   # N1: 15 mm and 16 mm are read apart
    assert set(sp['32']['hose_in']) == {'3/4', '16', '5/8'} and sp['33'] == {'hose_in': ['5/8']}
    assert sp['12'] == {'thread_in': '3/4', 'thread_gender': 'female'}
    assert sp['13'] == {'thread_in': '1', 'valve_v': '24v'} and sp['14']['valve_v'] == '9vdc' and sp['15'] == {'valve_v': '24vac'}   # N2: a bare «24V» names no current
    assert sp['34']['valve_v'] == '24vdc' and sp['35']['valve_v'] == '24vac'
    assert sp['16'] == {}
    assert sp['17'] == {'thread_in': '1', 'suction_m': 8, 'head_m': 45}   # the suction line is never read as the head
    assert sp['18'] == {'head_m': 35}
    assert sp['20']['thread_in'] == '1/2' and sp['20']['flow_lph'] == 600 and sp['20']['work_bar']['lo'] == 2
    assert sp['22'] == {'thread_in': '3/4', 'thread_std': 'bsp'} and sp['26'] == {'thread_in': '1/2', 'thread_std': 'npt'}
    assert sp['30'] == {'thread_in': '1 1/4', 'thread_gender': 'female'}   # «1 1/4"» is never read as 1/4 or 1
    assert sp['23'] == {} and sp['24'] == {} and sp['31'] == {}   # 17 mm is outside the enum



def test_round2_values(built):
    """round 2: «½», «¾», ’’ and ″, «1,5″», «1½ inch», «(F)» / «(M)», «femelă», «filet extern», «9VDC», ranges with «bari», «la», «intre ... si»,
    U+2011, the max pressure «de lucru», «descarcare», «evacuare», «absorbție», «(H-max)», «până la 9 m», a 16x16x16 tee, «Diametru (0 mm)»"""
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built[2].items()}
    rng = lambda i: (sp[i]['work_bar']['lo'], sp[i]['work_bar']['hi'])
    assert sp['36'] == {'thread_in': '1/2', 'thread_gender': 'male'} and sp['37'] == {'thread_in': '3/4', 'thread_gender': 'female'}
    assert sp['38'] == {'thread_in': '1 1/2', 'thread_gender': 'male'} and sp['39'] == {'thread_in': '1 1/2', 'thread_gender': 'female'}
    assert sp['40'] == {'thread_in': '3/4', 'thread_gender': 'female'} and sp['41'] == {'thread_in': '1', 'thread_gender': 'male'}
    assert sp['42'] == {'thread_in': '3/4', 'thread_gender': 'female'} and sp['43'] == {'thread_in': '3/4', 'thread_gender': 'male'}
    assert sp['44'] == {'thread_in': '1', 'valve_v': '9vdc'}
    assert rng('45') == (1, 4) and rng('46') == (3, 5) and rng('47') == (2, 4) and rng('48') == (0.7, 10.3)
    assert rng('49') == (1, 3) and 'work_bar' not in sp['51']
    assert rng('50') == (2.5, 5)   # U+2011 between the bounds
    assert sp['52'] == {'pipe_od_mm': '16', 'max_bar': 8} and sp['53'] == {'pipe_od_mm': '20', 'max_bar': 2.5}
    assert sp['54'] == {'hose_in': ['1/2']}   # «rezistent până la 5,5 bar» may be the burst pressure: not read
    assert sp['55'] == {'head_m': 40, 'suction_m': 8} and sp['56'] == {'head_m': 42, 'suction_m': 7} and sp['57'] == {'head_m': 3.5, 'suction_m': 9}
    assert sp['58'] == {'head_m': 8}
    assert sp['59'] == {'pipe_od_mm': '16'} and sp['60'] == {'pipe_od_mm': '16'} and sp['61'] == {} and sp['62'] == {}
    assert sp['63'] == {'pipe_od_mm': '32', 'thread_gender': 'male'}
    assert sp['68'] == {} and 'suction_m' not in sp['69'] and 'head_m' not in sp['69']


def test_review_round1_values(built):
    """review round 1 (2026-12-11): «Wi-Fi» is no FI; a size after «adaptor (robinet)» is the tap thread, never the hose; «2 1/2" X 2"» is two
    sizes (never 2); «filet interior/exterior» names both genders; «20-32MM» is a range; «D32x» names the PE pipe of a compression adaptor"""
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built[2].items()}
    assert sp['70'] == {'pipe_od_mm': '16', 'thread_in': '1/2', 'thread_gender': 'male'}
    assert sp['71'] == {'pipe_od_mm': '16', 'thread_in': '3/4', 'thread_gender': 'male'}
    assert sp['72'] == {'pipe_od_mm': '50', 'thread_in': '1', 'thread_gender': 'male'}
    assert sp['73'] == {'pipe_od_mm': '32', 'thread_in': '3/4', 'thread_gender': 'female'}
    assert sp['74'] == {'hose_in': ['1/2']} and sp['75'] == {}
    assert sp['76'] == {}
    assert 'thread_in' not in sp['94'] and 'thread_gender' not in sp['95'] and sp['97'] == {'pipe_od_mm': '32', 'thread_in': '3/4'}
    syn = load_pack(MARKET)['attr_synonyms']
    for t in ('Programator Wi-Fi 6 zone', 'Modul WI-FI integrat', 'Programator cu wi fi', 'Boxa Hi-Fi'):
        assert map_attrs.enum_hits(syn['thread_gender'], t) == {}, t
    assert set(map_attrs.enum_hits(syn['thread_gender'], 'Mufa 3/4 FI')) == {'female'}
    assert map_attrs.enum_hits(syn['pipe_od_mm'], 'Colier metalic 20-32MM') == {}


AI_QUOTES = [   # (attr, quote of a real AI answer, reworded where it named a shop; the value the pack patterns must read, None = nothing)
    ('work_bar', 'Presiune de lucru | 0,5 – 4 bar', [0.5, 4]), ('work_bar', 'Presiune recomandată: | ~1.0–5 bar', [1, 5]),
    ('work_bar', 'Presiune de lucru: | aprox. 1 – 12 bar', [1, 12]), ('work_bar', 'Interval de operare 1,5–4,8 bar', [1.5, 4.8]),
    ('work_bar', 'Presiune optimă: 0,8–1,2 bar', [0.8, 1.2]), ('work_bar', 'presiune de lucru cuprinsa intre 2 si 4 bar', [2, 4]),
    ('work_bar', 'Presiune de operare: | ~2.0\u201110.0 bar', [2, 10]), ('work_bar', 'Presiune lucru = 3-5 bari', [3, 5]),
    ('work_bar', 'Presiune de lucru (bar): 0,7', None), ('work_bar', 'Presiune maximă de lucru: 8 bari', None),
    ('max_bar', 'Presiune maximă de lucru: 8 bari', [8]), ('max_bar', 'presiunea maxima de lucru:2.5 bari', [2.5]),
    ('max_bar', 'Max. presiune de lucru | 0,4 bar', [0.4]), ('max_bar', 'Presiune maximă (Bar) | 2 Bar (35 PSI)', [2]),
    ('max_bar', 'Presiune maxima de lucru: 5.5bar', [5.5]), ('max_bar', 'Presiune maximă: 6 bari', [6]),
    ('max_bar', 'rezistent până la 5,5 bar', None),
    ('head_m', 'Înălțime maximă refulare (H-max) | 3,5 m', [3.5]), ('head_m', 'Înălțimea de descărcare max: 7 m', [7]),
    ('head_m', 'Cap de evacuare max.: 10 m', [10]), ('head_m', 'Inaltimea max de descarcare 62 M', [62]),
    ('head_m', 'Înălțime maximă de refulare | ~1,8 m', [1.8]), ('head_m', 'Diametru evacuare: 32 mm', None),
    ('suction_m', 'Adâncime aspirație: | până la 9 m', [9]), ('suction_m', 'Cap de absorbție max.: 2 m', [2]),
    ('suction_m', 'Adancime de max de absorbtie 8.5 M', [8.5]), ('suction_m', 'Adâncime maximă de imersie: 7 m', None),
    ('suction_m', 'Aspirație: da | Adâncime de imersie: 7 m', None),
]
AI_ENUM = [('thread_in', '½″ filet interior', '1/2'), ('thread_in', 'filet interior de ½’’', '1/2'), ('thread_in', '¾” filetat interior', '3/4'),
           ('thread_in', 'Dimensiune filet (toli) – 1,5″ (FI)', '1 1/2'), ('thread_in', 'racorduri de 1½ inch filet interior', '1 1/2'),
           ('thread_gender', 'Filet intrare: 1” (26/34) femelă', 'female'), ('thread_gender', 'G1/2(F) x G1/2(F)', 'female'),
           ('thread_gender', 'Conexiune cu filet extern', 'male'), ('valve_v', 'solenoid 9VDC', '9vdc'),
           ('pipe_od_mm', 'Diametru (0 mm): 16', '16'), ('pipe_od_mm', 'Teu conector stut egal tub picurare 16x16x16mm', '16')]


def test_ai_quotes_are_checked_by_the_pack(pack):
    """the AI reader's quotes are «checked» (not only «quoted») when the pack patterns read the same value"""
    syn = pack['attr_synonyms']
    for a, q, want in AI_QUOTES:
        got = [vals for vals, _ in map_attrs.find_numbers(syn[a], q)]
        if want is None:
            assert got == [], (a, q, got)
        else:
            assert got and [round(x, 3) for x in got[0]] == want, (a, q, got)
    for a, q, want in AI_ENUM:
        assert set(map_attrs.enum_hits(syn[a], q)) == {want}, (a, q)


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
DRIP = 'Picurare pe tub de 16 mm, robinet cu filet exterior 3/4", apă de la rețea 4 bar, 1200 l/h, 100 de picurătoare'
HOSE12, HOSE34 = 'Furtun de 1/2" la robinet cu filet exterior 3/4", apă 3 bar', 'Furtun de 3/4"'
PE25, BAT, AC = 'Conductă PE de 25 mm, capăt cu filet interior 1"', 'Programator cu baterie 9 V (electrovalve latching)', 'Programator la priză, electrovalve 24 V AC'
WELL, NPT = 'Fântână: apa la 10 m adâncime, ridicare 30 m', 'Fitinguri americane NPT de 3/4"'
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', DRIP, {}, 'warn', 'pressure_max'),         # 4 bar on a 2,5 bar line: a warning (a reducer solves it), never a block
    ('1', {}, {'pipe_od_mm': '16', 'supply_bar': 2}, 'fits', None),
    ('1', PE25, {}, 'block', 'pipe'),
    ('2', DRIP, {}, 'fits', None),
    ('2', PE25, {}, 'block', 'pipe'),
    ('3', DRIP, {}, 'block', 'pipe'),                # a 20 mm tee on a 16 mm line
    ('31', DRIP, {}, 'unknown', 'pipe'),             # «17 mm» (the insert class of the 16 mm line): unknown, never a block
    ('4', PE25, {}, 'block', 'pipe'),
    ('4', {}, {'pipe_od_mm': '32', 'supply_bar': 8}, 'warn', 'pressure_max'),
    ('5', {}, {'pipe_od_mm': '32', 'thread_in': '1', 'thread_gender': 'female'}, 'fits', None),
    ('5', {}, {'pipe_od_mm': '32', 'thread_in': '1', 'thread_gender': 'male'}, 'block', 'gender'),   # two male threads
    ('6', DRIP, {}, 'block', 'pipe'),
    ('6', {}, {'pipe_od_mm': '25', 'thread_in': '3/4', 'thread_gender': 'male'}, 'fits', None),
    ('6', PE25, {}, 'block', 'thread'),
    ('7', DRIP, {}, 'block', 'gender'),
    ('7', PE25, {}, 'block', 'thread'),
    ('7', {}, {'thread_in': '3/4', 'thread_gender': 'female'}, 'fits', None),
    ('8', {}, {'thread_in': '3/4'}, 'unknown', 'thread'),
    ('9', HOSE12, {}, 'fits', None),
    ('9', HOSE34, {}, 'block', 'hose'),
    ('10', HOSE12, {}, 'fits', None),
    ('10', HOSE34, {}, 'block', 'hose'),
    ('10', {}, {'hose_in': '5/8'}, 'unknown', 'hose'),   # N1: a 5/8" hose may be 16 mm, the connector names 13-15 mm: never a fit
    ('10', {}, {'hose_in': '15'}, 'fits', None),
    ('10', {}, {'hose_in': '16'}, 'unknown', 'hose'),    # N1: the false fit of a 16 mm hose on a 13-15 mm connector
    ('32', {}, {'hose_in': '16'}, 'fits', None),
    ('32', {}, {'hose_in': '15'}, 'unknown', 'hose'),
    ('32', {}, {'hose_in': '5/8'}, 'unknown', 'hose'),
    ('32', HOSE34, {}, 'fits', None),
    ('32', HOSE12, {}, 'block', 'hose'),
    ('33', {}, {'hose_in': '5/8'}, 'unknown', 'hose'),   # N1: bare 5/8" on both sides is not proven
    ('33', {}, {'hose_in': '16'}, 'unknown', 'hose'),
    ('33', HOSE34, {}, 'block', 'hose'),
    ('11', HOSE12, {}, 'block', 'hose'),
    ('11', HOSE34, {}, 'fits', None),
    ('12', HOSE12, {}, 'fits', None),                # a 3/4" female tap connector on a 3/4" male tap
    ('12', {}, {'thread_in': '1', 'thread_gender': 'male'}, 'block', 'thread'),
    ('13', AC, {}, 'unknown', 'coil'),               # N2: «24V» may be a DC coil: never a fit on a 24 V AC controller
    ('13', {}, {'valve_v': '24vdc'}, 'unknown', 'coil'),
    ('34', AC, {}, 'block', 'coil'),                 # N2: an explicit 24 V DC valve on a 24 V AC controller
    ('34', {}, {'valve_v': '24vdc'}, 'fits', None),
    ('34', BAT, {}, 'block', 'coil'),
    ('35', AC, {}, 'fits', None),
    ('35', {}, {'valve_v': '24vdc'}, 'block', 'coil'),
    ('35', {}, {'valve_v': '24v'}, 'unknown', 'coil'),   # the buyer does not know his current
    ('13', BAT, {}, 'block', 'coil'),                # a 24 V valve with a 9 V battery controller
    ('14', BAT, {}, 'fits', None),
    ('14', AC, {}, 'block', 'coil'),
    ('15', AC, {}, 'fits', None),
    ('15', BAT, {}, 'block', 'coil'),
    ('17', WELL, {}, 'block', 'suction'),            # water at 10 m, the page says 8 m suction
    ('17', {}, {'water_depth_m': 6, 'lift_m': 30}, 'fits', None),
    ('17', {}, {'water_depth_m': 6, 'lift_m': 50}, 'block', 'head'),
    ('18', WELL, {}, 'fits', None),
    ('19', DRIP, {}, 'fits', None),
    ('19', {}, {'supply_bar': 4, 'source_lph': 300, 'emitter_count': 100}, 'warn', 'flow'),   # 400 l/h on a 300 l/h source: practice, a warning
    ('20', DRIP, {}, 'block', 'thread'),
    ('20', {}, {'thread_in': '1/2', 'thread_gender': 'female', 'supply_bar': 1.5}, 'unknown', 'flow'),   # the pressure warning stays in the notes; the source flow is not given: «nu știm» (engine lead decision 2026-12-11)
    ('21', DRIP, {}, 'block', 'thread'),
    ('22', NPT, {}, 'block', 'thread_std'),
    ('22', DRIP, {}, 'unknown', 'thread'),         # lead decision 2026-12-11: the buyer gave a gender, the page names none: unknown, never fit
    ('26', {}, {'thread_std': 'bsp', 'thread_in': '1/2'}, 'block', 'thread_std'),
    ('26', NPT, {}, 'block', 'thread'),
    # round 2: a fit never rests on a side check alone while the key value is unread (review of the other markets, 2026-12-11)
    ('63', {}, {'pipe_od_mm': '32', 'thread_in': '1', 'thread_gender': 'female'}, 'unknown', 'thread'),   # FE read, the size not: unknown
    ('5', {}, {'pipe_od_mm': '32', 'thread_gender': 'female'}, 'unknown', 'thread'),   # the buyer gave no size: the gender alone never fits
    ('7', {}, {'thread_gender': 'female'}, 'unknown', 'thread'),
    ('22', {}, {'thread_std': 'bsp'}, 'unknown', 'thread'),     # BSP alone never fits
    ('22', {}, {'thread_std': 'npt'}, 'block', 'thread_std'),   # another standard blocks whatever the size
    ('7', {}, {'thread_gender': 'male'}, 'block', 'gender'),    # two male ends block whatever the size
    ('64', {}, {'thread_in': '1/2', 'supply_bar': 3}, 'unknown', 'thread'),   # a sprinkler with no thread size read
    ('65', {}, {'valve_v': '9vdc', 'supply_bar': 3}, 'unknown', 'coil'),      # a controller with no voltage read
    ('66', WELL, {}, 'unknown', 'suction'),          # a surface pump with no suction height read: never a fit on the head alone
    ('67', {}, {'water_depth_m': 6, 'lift_m': 30}, 'unknown', 'head'),
    ('58', {}, {'water_depth_m': 10, 'lift_m': 6}, 'fits', None),   # a submersible pump has no suction limit
    ('58', WELL, {}, 'block', 'head'),
    ('55', {}, {'water_depth_m': 6, 'lift_m': 30}, 'fits', None),
    ('55', WELL, {}, 'block', 'suction'),
    ('57', WELL, {}, 'block', 'suction'),            # 9 m suction, water at 10 m
    ('45', {}, {'thread_in': '1/2', 'thread_gender': 'female', 'supply_bar': 5}, 'warn', 'pressure'),
    ('59', DRIP, {}, 'fits', None),
    ('62', DRIP, {}, 'unknown', 'pipe'),
    ('40', {}, {'thread_in': '3/4', 'thread_gender': 'male'}, 'fits', None),
    ('41', {}, {'thread_in': '1', 'thread_gender': 'male'}, 'block', 'gender'),
    ('44', BAT, {}, 'fits', None),
    # round 2, after the rebuild of 11 shops: a key the buyer left empty while the product has it is unknown, never a fit on the pressure or the thread alone
    ('4', HOSE12, {}, 'unknown', 'pipe'),            # a PE pipe for a hose buyer: the pressure alone never fits
    ('9', DRIP, {}, 'unknown', 'hose'),              # a garden hose for a drip buyer
    ('14', PE25, {}, 'unknown', 'coil'),             # a 9 V valve, the buyer gave no voltage: the thread alone never fits
    ('12', NPT, {}, 'unknown', 'thread'),            # a 3/4" page with no BSP / NPT for an NPT buyer
    ('12', {}, {'thread_in': '3/4', 'thread_gender': 'male', 'thread_std': 'bsp'}, 'unknown', 'thread'),
    ('22', {}, {'thread_in': '3/4', 'thread_std': 'bsp'}, 'fits', None),
    # review round 1 (2026-12-11): the false fits of the real shops now block or are unknown
    ('70', DRIP, {}, 'block', 'thread'),             # 1/2" FE drip connector on the 3/4" FE tap (was a drip line: fit)
    ('71', DRIP, {}, 'block', 'gender'),             # FE on FE
    ('72', PE25, {}, 'block', 'pipe'),               # a D50 compression adaptor on a 25 mm pipe (was a threaded fitting: fit)
    ('73', DRIP, {}, 'block', 'pipe'),
    ('73', HOSE12, {}, 'unknown', 'pipe'),
    ('74', HOSE34, {}, 'block', 'hose'),             # a 1/2" hose set for a 3/4" hose (the 3/4 of the tap adaptor was read as the hose)
    ('74', HOSE12, {}, 'fits', None),
    ('75', HOSE12, {}, 'unknown', 'hose'),
    ('76', PE25, {}, 'unknown', None),               # «Wi-Fi»: no FI read, so no FI-on-FI block
    ('17', PE25, {}, 'unknown', 'thread'),           # lead decision: a 1" pump port with no gender on the page, the buyer's end is FI 1": never fit
    ('17', {}, {'thread_in': '1'}, 'unknown', 'suction'),    # no gender given by the buyer: the size decides the thread (fits); suction and head not given: «nu știm», never a fit (engine lead decision 2026-12-11)
    ('21', PE25, {}, 'unknown', 'thread'),           # a 1" filter, gender unread
    ('12', HOSE12, {}, 'fits', None),                # the page names the gender: the size and the gender fit
    ('99', PE25, {}, 'unknown', None),               # a ball valve is no sprinkler (no role, no verdict)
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


def test_assumed_edges_are_marked(pack):
    """review round 1 (2026-12-11): an edge with no source (the 80 % of emitter_flow) is marked assumed, warns only and is an open question"""
    oq = ' '.join(q['rule'] for q in pack['open_questions'])
    for r in rules_of(pack):
        if r.get('edge'):
            assert r.get('edge_source') == 'assumed' and r.get('edge_lvl') == 'warn' and r['basis'] == 'practice', r['id']
            assert r['id'] in oq, r['id']
    assert 'branșare' in (KDIR / 'terms.md').read_text(encoding='utf-8')


# ---------------------------------------------------------------- review round 2 and the twins round (2026-12-12)
ROUND3_ROLES = [   # (title, categories, role): invented rows written like the pages review round 2 flagged
    ('Pompa Ape Murdare 100 DML/A 515', ['Pompa Ape Murdare D'], 'uncertain'),
    ('Pompa Drenaj Portabila DUMPER/A 10', ['Pompa Drenaj DUMPER'], 'uncertain'),
    ('Pompă Submersibilă pentru APĂ Reziduală 600W', ['Pompe'], 'uncertain'),
    ('Pompa apa murdara, drenaj submersibila cu flotor 1000W', ['Irigații', 'Pompe apă'], 'uncertain'),
    ('Pompa Syncra 3.0 – 2700 l/h, Hmax 3 m, 45 W', ['Pompe de iazuri', 'Iazuri'], 'pond_pump'),
    ('Pompa + Filtru 12 800 l/h pentru iaz și cascade', ['Pompe de iazuri', 'Filtre si accesorii', 'Iazuri'], 'pond_pump'),
    ('Pompa submersibila 3000 l/h pentru iazuri si fantani', ['Pompe'], 'pond_pump'),
    ('Pompa Centrifugala 3D 32-125/1,1 M', ['Pompa Centrifugala 3D'], 'garden_pump'),         # lead 2026-12-12: an EN 733 end-suction surface pump pumps irrigation water
    ('Pompa Centrifugala 3LM/I 50-125/2,2 220/380-50 IE3', ['Pompa Centrifugala 3M'], 'garden_pump'),
    ('Pompa Centrifugala MD/I 32-250/11 IE3', ['Pompa Centrifugala MD'], 'garden_pump'),
    ('Pompa centrifugala industriala 40-160/4 inox', ['Pompe'], 'uncertain'),                 # industrial / process / chemical / HVAC stay out
    ('Pompa centrifugala pentru industria chimica 32-125', ['Pompe'], 'uncertain'),
    ('Pompa pentru incalzire 25-60/180', ['Pompe'], 'uncertain'),
    ('Pompa centrifugala 50-125/2,2 kW', ['Pompe industriale'], 'circulation_pump'),        # a category that says industrial or circulation
    ('Pompa apa de suprafata multietajata 1300W', ['Pompe recirculare', 'Pompe apă'], 'circulation_pump'),
    ('Pompa Centrifugala CMA/A 0.75 M', ['Pompa Centrifugala CM'], 'garden_pump'),             # a small house and garden pump stays
    ('Pompa Autoamorsanta JE/I 150 IE3', ['Pompa Autoamorsare JES'], 'garden_pump'),
    ('Pompa Submersibila 4" 4WN1-10', ['Pompa Submersibila 4WN'], 'garden_pump'),             # a well pump stays
    ('Pompă autoamorsantă JSW 3AL – 160 L/min', ['Sisteme de pompare', 'Pompe de suprafata'], 'garden_pump'),
    ('Cot 25 x 1″ FI cu olandez – racord 90° pentru electrovalve', ['Electrovalve'], 'pe_fitting'),
    ('Racord 32 x 1″ FI cu olandez – racord plastic între țeavă de 32 mm și electrovalve', ['Electrovalve'], 'pe_fitting'),
    ('Cot cu olandez 1″ FI/FE – racord 90° pentru electrovalve și conducte irigații', ['Electrovalve'], 'threaded_fitting'),
    ('Distribuitor pentru 4 electrovane, 1”', ['Electrovane'], 'threaded_fitting'),
    ('Manifold 3 electrovalve 1″ FI/FI/FI/FI/FE cu olandez – distribuitor irigații', ['Electrovalve'], 'threaded_fitting'),
    ('Teu cu olandez 1″ FI/FI/FI – racord T pentru electrovalve', ['Electrovalve'], 'threaded_fitting'),
    ('Electrovalvă 1″ FE 24V – control automat irigații', ['Electrovalve'], 'irrigation_valve'),
]


def test_round3_roles(pack):
    rows = [R(300 + i, t, c, {}) for i, (t, c, _) in enumerate(ROUND3_ROLES)]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    got = [(t, roles[r['id']]) for r, (t, _, _) in zip(rows, ROUND3_ROLES)]
    assert got == [(t, want) for t, _, want in ROUND3_ROLES]


def _parts(pack, cases):
    """[(role, title, sp, host)] -> the parts the whole pack writes for each case (through portmatch/engine/rule_kinds_harness.js)"""
    import subprocess
    prods = [{'r': role, 't': t, 'sp': sp, 'p': 10.0, 'u': 'u', 's': True} for role, t, sp, _ in cases]
    g = {'name': MARKET, 'engine': pack['engine'], 'pack': pack, 'data': {'P': prods},
         'cases': [{'id': str(i), 'pi': i, 'host': h} for i, (_, _, _, h) in enumerate(cases)]}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / 'in.json'
        f.write_text(json.dumps({'groups': [g]}, ensure_ascii=False), encoding='utf-8')
        res = subprocess.run(['node', str(paths.ROOT / 'portmatch' / 'engine' / 'rule_kinds_harness.js'), str(f)],
                             capture_output=True, text=True, encoding='utf-8')
    assert res.returncode == 0, res.stderr[:800]
    out = json.loads(res.stdout)['groups'][0]
    assert not out.get('error'), out.get('error')
    return [{(x['slot'], x['lvl']) for x in c['parts']} for c in out['cases']]


THREAD_ROLES = ['threaded_fitting', 'tap_connector', 'irrigation_valve', 'irrigation_filter', 'pressure_reducer', 'garden_pump', 'sprinkler']


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_missing_thread_is_unknown_where_a_thread_is_needed(pack):
    """twins round: a role that always joins by a thread (and a tap timer) with no thread read is «nu știm» on the thread for a buyer
    who gave his thread; a PE or drip fitting with no thread on its page joins by the pipe (decision N4: no thread part), and so does
    a zone controller"""
    buyers = [_host(DRIP, {}), _host(DRIP, {'thread_std': 'bsp'}), _host(DRIP, {'thread_gender': 'female'})]
    need = [(r, 'x', {}) for r in THREAD_ROLES] + [('irrigation_controller', t, {}) for t in (
        'Programator robinet cu baterie', 'Programator irigatii pentru furtun 1 zona', 'Programator Tap Timer Click cu baterie')]
    none = [('pe_fitting', 'Cot compresiune 16 mm', {'pipe_od_mm': '16'}), ('drip_fitting', 'Teu tub picurare 16 mm', {'pipe_od_mm': '16'}),
            ('irrigation_controller', 'Programator 6 zone interior 24V', {'valve_v': '24vac'})]
    cases = [(r, t, sp, h) for r, t, sp in need + none for h in buyers]
    got = _parts(pack, cases)
    for (r, t, sp, h), parts in zip(cases, got):
        if (r, t, sp) in need:
            assert ('thread', 'unknown') in parts, (r, t, h, parts)
        else:
            assert not [p for p in parts if p[0] in ('thread', 'gender', 'thread_std')], (r, t, h, parts)


# ---------------------------------------------------------------- error classes of an independent test (2026-12-31)
ERR_ROWS = [
    R(901, 'Conector rapid furtun 3/4"', [], {}, 'Conectorul se monteaza pe furtun de 1/2" in cateva secunde.'),
    R(902, 'Conector rapid furtun 3/4"', [], {}, 'Conectorul se monteaza pe furtun de 3/4" in cateva secunde.'),
    R(903, 'Adaptor robinet 1/2-3/4-1 FI', [], {}),
    R(916, 'Adaptor robinet 1/2″–3/4″–1″ FI', [], {}),
    R(917, 'Adaptor robinet filet interior 1/2” - 3/4”', [], {}),
    R(918, 'Adaptor robinet filet interior 1/2”-3/4”', [], {'Dimensiunea filetului de conectare': 'G1/2 (F), G3/4 (F)'}),
    R(904, 'Robinet FE/FI 3/4 rosu', ['Tub picurare'], {}),
    R(905, 'Programator irigatii pentru furtun 1 zona', [], {}, 'Intr-un capat are Filet Interior 3/4" pentru conectarea la robinet, iar in celalalt Filet Exterior 3/4" pentru furtun.'),
    R(906, 'Programator tap timer 1 zona', [], {}, 'Racord intrare: | G 3/4" interior | Racord iesire catre furtun: | G 3/4" exterior'),
    R(907, 'Conector apa din plastic 3/4 FE', [], {}),
    R(908, 'Conector cu filet extern 3/4"', [], {}),
    R(909, 'Robinet plastic 1" FI/FE', [], {}),
    R(910, 'Adaptor ½’’ FE furtun aspersor', [], {}),
    R(911, 'Robinet purjare FE 16×3/8', ['Tub picurare'], {}),
    R(912, 'Solenoid 24V AC pentru electrovana', [], {}),
    R(913, 'Pompa Syncra 3.0 - 2700 l/h, Hmax 3 m, 45 W', ['Pompe de iazuri'], {}),
    R(914, 'Furtun Lay Flat diametru 2", presiune lucru 4bar - rola 100 m', [], {}),
    R(919, 'Furtun Lay Flat diametru 50mm, presiune lucru 4bar', [], {}, 'Presiune de lucru: | 4 bar | Presiune de spargere: | 12 bar'),
    R(915, 'Electrovana 1" 24V AC FI', [], {}),
]
T34M, T34F = {'thread_in': '3/4', 'thread_gender': 'male'}, {'thread_in': '3/4', 'thread_gender': 'female'}
ERR_EXPECT = [   # (row id, host, level)
    ('901', {'hose_in': '3/4'}, 'unknown'), ('901', {'hose_in': '1/2'}, 'unknown'), ('902', {'hose_in': '3/4'}, 'fits'),
    ('903', T34M, 'fits'), ('903', {'thread_in': '1 1/4', 'thread_gender': 'male'}, 'unknown'), ('903', T34F, 'block'),
    ('916', T34M, 'fits'), ('917', T34M, 'fits'), ('917', {'thread_in': '1/2', 'thread_gender': 'male'}, 'fits'),
    ('918', T34M, 'fits'), ('918', {'thread_in': '1/2', 'thread_gender': 'male'}, 'fits'),
    ('904', T34M, 'fits'), ('904', T34F, 'fits'), ('904', {'thread_in': '1', 'thread_gender': 'male'}, 'block'),
    ('905', T34M, 'fits'), ('905', T34F, 'block'), ('905', {'thread_in': '1', 'thread_gender': 'male'}, 'block'),
    ('906', T34M, 'fits'), ('906', dict(T34M, thread_std='npt'), 'unknown'),
    ('907', T34F, 'fits'), ('908', T34F, 'fits'), ('909', {'thread_in': '1', 'thread_gender': 'male'}, 'fits'),
    ('910', {'thread_in': '1/2', 'thread_gender': 'female'}, 'fits'),
    ('911', T34F, 'block'),
    ('913', {'lift_m': 5}, 'block'), ('913', {'lift_m': 1}, 'fits'),
    
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_error_classes_of_20261231(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(ERR_ROWS, pack)
    mapped, _ = map_attrs.map_all(ERR_ROWS, pack, roles)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ERR_ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ERR_ROWS}
    cases = ERR_EXPECT + [('912', {'supply_bar': 3, 'valve_v': '24vac'}, 'fits'), ('914', {'supply_bar': 6}, 'unknown'), ('919', {'supply_bar': 6}, 'unknown'),
                          ('911', {'thread_in': '3/8', 'thread_gender': 'female', 'pipe_od_mm': '16'}, 'unknown')]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[i], 'host': h} for i, h, _ in cases])
    bad = [(i, h, want, r['lvl'], roles[i], r.get('msg')) for (i, h, want), r in zip(cases, res) if r['lvl'] != want]
    assert not bad, '\n'.join(map(str, bad))
    part = lambda n, slot: [x['lvl'] for x in res[n]['parts'] if x['slot'] == slot]
    n = len(ERR_EXPECT)
    assert part(n + 1, 'pressure_max') == ['warn'] == part(n + 2, 'pressure_max') and part(n + 3, 'thread') == ['fits']   # the layflat limit; the 3/8 thread is read
