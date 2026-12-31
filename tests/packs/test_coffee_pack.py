"""The coffee market pack (knowledge/coffee: portafilter size of tampers, distributors, puck screens, baskets and funnels; capsules per
system; water filter cartridges per machine maker; grinder burrs; V60 and AeroPress paper filters; moka pots on induction; ported from the
v1 pack `coffee` plus new research): it loads, it validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block
cites two independent domains (one a maker); every port has a unit or an enum and a Romanian label; every role is in the catalogue
and in the scope; the shop words map to ports; and the engine gives the expected verdicts on invented rows (0 false allows)."""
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

MARKET = 'coffee'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
V1_RULES = ['pf_dia', 'pf_range', 'handle_thread', 'filter_size', 'filter_family', 'aero_filter', 'moka_induction',   # the 7 engine rules of the v1 pack `coffee`
            'r310', 'r311', 'r312', 'r313', 'r314', 'r315', 'r316', 'r317', 'r318', 'r319', 'r320', 'r321', 'r322', 'r323', 'r324', 'r325',
            'r326', 'r403', 'r407', 'r408', 'r409', 'r410', 'r449', 'r450', 'r9301', 'r9302', 'r9303']   # and its 27 graph rules
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'www.contact.nespresso.com', 'www.nespresso.com', 'www.tassimo.com', 'nescafe.com', 'lavazza.co.uk', 'lavazza.com',
                       'www.breville.com', 'www.delonghi.com', 'decentespresso.com', 'www.usa.philips.com', 'www.bosch-home.com', 'www.bosch-home.co.uk',
                       'www.baratza.com', 'mahlkoenig.com', 'www.eureka.co.it', 'us.jura.com', 'www.hario.co.uk', 'aeropress.com', 'www.bialetti.co.nz', 'www.iso.org', 'www.cen.eu'}
REFERENCE_HOSTS = MAKERS_OR_STANDARDS | {'www.which.co.uk'}   # Which? is a consumer association, never a block source alone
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
    """a link is a machine, part or hob maker, a consumer association or a standard body; a shop page would be an invented *.example.test host"""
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


def test_no_tolerance_in_the_pack(pack):
    """the v1 tolerances (+-0,6 mm web_claim, 0 mm assumed) are not kept: no rule has a tol"""
    assert not [r['id'] for r in rules_of(pack) if r.get('tol') or r.get('tolerance')]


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
            assert r['kind'] != 'range_fit' or r.get('quote'), r['id']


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


def test_same_burr_or_portafilter_diameter_never_fits(pack):
    """burrs and portafilters are model-specific: the same diameter is unknown, never a fit"""
    rs = {r['id']: r for r in rules_of(pack)}
    assert not [c for c in rs['burr_size']['cases'] if c['lvl'] == 'fits']
    assert not [c for c in rs['grinder_burr_size']['cases'] if c['lvl'] == 'fits']
    pf = [c for c in rs['pf_class']['cases'] if 'espresso_portafilter' in json.dumps(c['when'])]
    assert pf and all(c['lvl'] == 'unknown' for c in pf)


# ---------------------------------------------------------------- ports: unit or enum, labels
def test_no_port_without_a_unit_or_an_enum(pack):
    syn = pack['attr_synonyms']
    for a, e in syn.items():
        assert e['type'] in ('number', 'range', 'enum', 'bool'), a
        assert set(e.get('roles') or []) <= type_roles(pack), a
        if e['type'] in ('number', 'range'):
            assert e.get('to') is not None, a
            for rx in e['re']:
                re.compile(rx)
        for rxs in (e.get('enum') or {}).values():
            for rx in rxs:
                re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] in ('numeric', 'enum', 'range', 'bool'), p['key']
        assert p['kind'] not in ('numeric', 'range') or p.get('unit'), p['key']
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
    assert all(slots[s]['type'] == 'select' for s in ('pf_class', 'capsule_system', 'water_filter', 'grinder_burr', 'v60_size', 'aeropress_size', 'hob'))


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'pf_mm', 'capsule_system', 'water_filter', 'burr_mm', 'v60_size', 'aeropress_size', 'induction'} <= set(fp)
    assert set(fp['pf_mm']['attrs']) == {'pf_mm', 'pf_range_mm'}   # one diameter port: a size or the range of sizes the page writes
    assert 'paper_filter_for' not in fp                               # it only says which size port applies
    assert all(p['label_ro'] and p['label_product_ro'] for p in fp.values())
    assert not set(fp) & set(pack['port_optional'])
    assert 'coffee_grinder' in fp['burr_mm']['roles'] and 'espresso_machine' in fp['water_filter']['roles']   # round 3: host ports
    assert 'machine_kind' not in fp and pack['port_applies']['water_filter'] == {'espresso_machine': {'machine_kind': 'bean_to_cup'}}
    # round 4: the «compatibil» claims of capsules and cartridges are flags (optional, never counted as missing)
    assert {'filter_compat', 'capsule_compat'} <= set(pack['port_optional']) and not {'filter_compat', 'capsule_compat'} & set(fp)


# ---------------------------------------------------------------- roles: catalogue, scope, groups
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    sc = in_scope(pack)
    jsonschema.validate(pack['scope'], jl(paths.SCHEMA / 'pack_scope.schema.json'))
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k]} | {x['to'] for x in rr['veto']} | {x['role'] for x in rr['veto']}
    used |= type_roles(pack) | set(pack['type_roles'].values()) | set(pack['role_labels'])
    used -= {'uncertain'}   # a veto may send a title back to «uncertain» (no role), as in the other packs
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
    R(1, 'Tamper din oțel inoxidabil 58 mm', [], {}),
    R(2, 'Tamper 58,35 mm cu mâner din lemn', [], {}),
    R(3, 'Tamper 58.5 mm', [], {}),
    R(4, 'Tamper 51 mm cu bază plată', [], {}),
    R(5, 'Distribuitor cafea 53 mm', [], {}),
    R(6, 'Puck screen 58.5 mm inox', [], {}),
    R(7, 'Portafiltru bottomless 54 mm', [], {}),
    R(8, 'Sită dublă pentru portafiltru 58 mm', [], {}),
    R(9, 'Sită oarbă 58 mm pentru backflush', [], {}),
    R(10, 'Pâlnie dozare magnetică 57-58,4 mm', [], {}),
    R(11, 'Capsule Nespresso Original Ristretto, 10 buc', [], {}),
    R(12, 'Capsule compatibile Nespresso, 10 buc', [], {}),
    R(13, 'Capsule Nespresso Vertuo Double Espresso', [], {}),
    R(14, 'Capsule NESCAFÉ Dolce Gusto Cappuccino', [], {}),
    R(15, 'T DISC TASSIMO Latte Macchiato', [], {}),
    R(16, 'Capsule Lavazza compatibile Nespresso Original', [], {}),
    R(17, 'Capsule Lavazza A Modo Mio Passionale', [], {}),
    R(18, 'Capsule reutilizabile pentru Nespresso Original', [], {}),
    R(19, 'Filtru de apă Philips AquaClean CA6903/10', [], {}),
    R(20, 'Filtru apă Bosch BRITA Intenza TCZ7003', [], {}),
    R(21, 'Filtru de apă DeLonghi DLSC002', [], {}),
    R(22, 'Set freze 64 mm pentru râșniță', [], {}),
    R(23, 'Râșniță electrică cu freze plate de 54 mm', [], {}),
    R(24, 'Filtre hârtie Hario V60 02, 100 buc', [], {}),
    R(25, 'Filtre hârtie AeroPress, 350 buc', [], {}),
    R(26, 'Filtre hârtie AeroPress XL, 200 buc', [], {}),
    R(27, 'Ibric moka 6 cești', [], {}, 'Ibricul nu este compatibil cu plita cu inducție.'),
    R(28, 'Ibric moka inox pentru inducție 4 cești', [], {}),
    R(29, 'Cană spumare lapte 600 ml', [], {}),
    R(30, 'Tablete curățare espressor, 10 buc', [], {}),
    R(31, 'Soluție decalcifiere espressor 500 ml', [], {}),
    R(32, 'Espressor cu portafiltru 58 mm, 15 bar', [], {}),
    R(33, 'Espressor cu capsule Nespresso Vertuo Pop', [], {}),
    R(34, 'Garnitură grup 73x57x8,5 mm', [], {}),
    R(35, 'Suport capsule rotativ', [], {}),
    R(36, 'Ibric moka aluminiu 3 cești', [], {}),
    R(37, 'Tamper 51/53/58 mm reglabil', [], {}),
    # round 2 (2026-12-11): title forms seen in the built shops (invented rows, Romanian with and without diacritics)
    R(38, 'Sita 58 mm IMS Big Bang H23.5 (18-20 gr)', [], {}),
    R(39, 'Sita single 58mm, E61, 7-8gr', [], {}),
    R(40, 'Sită grup IMS pentru espressor de 58 mm', [], {}),                       # the group's shower screen, not a basket
    R(41, 'Sita IMS puck diffuser screen 58.5 mm', [], {}),
    R(42, 'Cafea măcinată Perfetto Moka Classico 250g', [], {}),                     # ground coffee for a moka pot is not a moka pot
    R(43, 'Palnie pentru moka inox 6 cesti', [], {}),                                # a moka pot funnel is not an espresso dosing funnel
    R(44, 'Blister 3 garnituri + sita pentru moka 3-4 cesti', [], {}),               # moka pot gaskets are not a group gasket
    R(45, 'Espressor Bialetti Venus Inductie 4 cesti', [], {}),                      # a stovetop model without the word «moka»
    R(46, 'Espressor Bialetti Moka Express 6 cesti', [], {}, 'Nu se poate folosi pe inductie. Functioneaza pe aragaz, nu este compatibil cu plita pe inductie.'),
    R(47, 'Espressor electric Moka Timer 3 cesti', [], {}),                          # electric: not a stovetop pot
    R(48, 'Filtre apa | Abonament: 2 filtre apa sub chiuveta', [], {}),               # an under-sink filter is not a machine cartridge
    R(49, 'Watercooler cu filtre apa, apa rece si calda', [], {}),
    R(50, 'Saeco Filtru Brita Intenza + pentru aparatul de cafea', [], {}),
    R(51, 'Distribuitor WDT cu suport, 6 ace', [], {}),                              # a needle tool is made for no portafilter size
    R(52, 'Distribuitor WDT cu ace, baza magnetica 58mm', [], {}),
    R(53, 'Breloc tamper multicolor', [], {}),
    R(54, 'Inel dozare 57 / 58 mm, magnetic', [], {}, 'Potrivit pentru portafiltre de 57 sau 57 mm.'),
    R(55, 'Tamper dinamometric cu click, 58.35 mm', [], {}, 'Potrivit pentru orice aparat cu grup de 58 mm.'),
    R(56, 'Filtre hartie dripper V60 Kalita Wave 185, 100 buc', [], {}),
    R(57, 'Filtre hârtie espresso 58 mm', [], {}),
    R(58, 'Latieră inox 350 ml', [], {}),
    R(59, 'Filtru inox pentru AeroPress', [], {}),
    R(60, 'Sita pentru matcha din otel inoxidabil', [], {}),
    R(61, 'Moka Pot cu inductie 4 cupe 160 ml', [], {}),
    R(62, 'Set cuțite ceramice râșniță cafea compatibil Saeco', [], {}),             # «cuțite» of a grinder are its burrs
    R(63, 'Suport inferior cutit rasnita Saeco', [], {}),
    R(64, 'Distribuitor cafea espressor Jura Ena', [], {}),                         # the coffee spout of a bean-to-cup machine
    R(65, 'Garnitura rezistenta boiler espressor', [], {}),                         # not a group gasket
    R(66, 'Garnitură silicon portafiltru 72x57x8.5mm', [], {}),
    R(67, 'Sită portafiltru 2 cești pentru espressor manual', [], {}),
    R(68, 'Filtru intern apa espressor Saeco', [], {}),                             # not a basket
    R(69, 'BWT bestmax M filtru de apa', [], {}),                                   # a plumbed-in filter: no machine cartridge system
    R(70, 'Motor rasnita cafea Philips', [], {}),
    R(71, 'Ibric pentru cafea turceasca 500 ml', [], {}),                           # a cezve is not a moka pot
    R(72, 'Set 3 garnituri + 1 sita Moka Pot Express - 2 cupe', [], {}),             # spare gaskets of a moka pot
    R(73, 'Filtru microfiltrare apa 1500 L pentru espressor', [], {}),               # a plumbed-in filter
    R(74, 'Inel palnie apa automat cafea', [], {}),                                 # a vending machine part
    R(75, 'Mahlkonig Set cutite de macinare 65mm', [], {}),
    R(76, 'Sita oarba pentru curatarea espressorului – 58mm', [], {}),             # «oarbă»; a dash before the size is no range
    R(77, 'Naked portafilter 58 mm', [], {}),
    R(78, 'Filtre de hârtie 100 de bucăți - 51, 53, 58 mm', [], {}),               # espresso papers; a list of sizes
    R(79, 'Filtru de apa frigider original', [], {}),
    R(80, 'Set filtre anticalcar statie de calcat', [], {}),
    R(81, 'Pietre de măcinare de rezervă pentru râșniță', [], {}),
    R(82, 'Tamper 51 – 58 mm reglabil', [], {}),                                  # a range written with a dash: no size
    R(83, 'Capsule tip Lavazza Point – Epy Honduras (100buc)', [], {}),
    R(84, 'Capsule Orocrema, compatibile Lavazza Firma, 100 buc', [], {}),         # Lavazza Firma is not Espresso Point
    R(85, 'Moka Irish Cream cappuccino instant 1kg', [], {}),                       # a vending drink powder
    R(86, 'Palnie grup cafea Wittenborg 7100', [], {}),                             # a vending machine funnel
    R(87, 'Motoreductor distribuitor palete Opera 255314', [], {}),                 # a vending machine motor
    # round 3 (2026-12-11): the host carries the port (grinder burr size, machine water filter)
    R(88, 'Râșniță Eureka Mignon Specialità', [], {'Diametru cutite': '55 mm'}),
    R(89, 'Râșniță Eureka Atom W 65', [], {}, 'Cuțite plate de 65 mm, design espresso.'),
    R(90, 'Râșniță Eureka ATOM 65', [], {}),                                       # a model number, not a burr size
    R(91, 'Râșniță manuală Exagrind', [], {}, 'Cuțite din oțel inoxidabil de 38 mm.'),
    R(92, 'Râșniță electrică de cafea cu cuțite din inox, 150 W', [], {}),         # a blade grinder: no burr size
    R(93, 'Cutite Conice – Supernova SS 63 mm – Varia VS6', ['Rasnite'], {}),        # a burr set in the grinder category
    R(94, 'Rasnita profesionala Elektra KGD', [], {'Diametru cutite': '58 mm'}),
    R(95, 'Espressor automat Philips seria 2200 LatteGo EP2230/10', [], {'Compatibilitate cu filtre': 'AquaClean'}),
    R(96, 'Espressor automat Jura E8 Piano White', [], {}, 'Filtru de apă CLARIS Smart.'),
    R(97, 'Espressor manual Lelit Mara PL62X, grup E61', [], {}),
    R(98, 'Espressor semi-automat cu portafiltru 58 mm', [], {}),
    R(99, 'Espressor automat cafea boabe DeLonghi Magnifica S', [], {}),
    R(100, 'Espressor Lavazza Blue LB 2000', [], {}),
    R(101, 'Espressor Profesional Automat Brasilia Gala 2GR', [], {}),             # automatic dosing on a group machine: a portafilter machine
    R(102, 'Râșniță Fiorenzato F64 EVO', [], {}, 'Cuțite plate de 64 mm. Discuri de măcinare de 84 mm disponibile separat.'),
    R(103, 'Furca suport pentru cupa de dozare cu sistem de schimbare rapidă', ['Rasnite'], {}),   # a grinder accessory, not a grinder
    R(104, 'Scortisoara pentru cafea cu rasnita, 52G', [], {}),                    # a spice jar with a mill
    R(105, 'Espressor automat Gaggia Anima Prestige, carafa pentru lapte integrata rasnita ceramica', ['Rasnite'], {}),
    R(106, 'LELIT KATE – PL 82 T – Espressor manual cu rasnita incorporata, PID', [], {}),
    R(107, 'Eureka Set discuri de macinare plate din TITAN 65mm pentru rasnitele', [], {}),
    R(108, 'Varia AKU mini Scale – Negru', ['Rasnite'], {}),
    R(109, 'Geanta calatorie pentru rasnitele KINU', [], {}),
    R(110, 'Necta Suport cutite rasnita 099473', [], {}),                          # a vending grinder part
    R(111, 'Necta Motor rasnita 099732', [], {}),
    R(112, 'Necta Cutite rasnita set 2 buc 095840', [], {}),                        # the burrs of a vending grinder
    R(113, 'WPM Manseta silicon pentru rasnita ZP-1 - Negru', [], {}),
    R(114, 'Pinion rasnita Wittenborg 7100', [], {}),                              # vending and bean-to-cup grinder parts
    R(115, 'Râșniță V2 OMN 230 V Philips 421945052601', [], {}),
    R(116, 'Rasnita Cafea Espressor Incorporat Bosch/Siemens – 12008548', [], {}),
    R(117, 'Meraki Gen2 Espressor cu Rasnita Incorporata + Kit Barista Cadou', [], {}),
    R(118, 'Cafetto Grinder Clean 450g Granule curatare rasnita', [], {}),
    R(119, 'Rasnita manuala Timemore C2', [], {}, 'Tip Cuțite: Conice | Diametru Cuțite: 38 mm'),
    R(120, 'Rasnita electrica Fiorenzato AllGround', [], {}, 'Tip cutite: Plate | Diametru cutite: Ø 64 mm | Turatie cutite: 1600 rot/min'),
    R(121, 'Expresor automat profesional Jura X8, Platin', [], {}, 'CLARIS sistem de filtrare. CLARIS Pro Smart & CLARIS Pro Smart maxi.'),
    R(122, 'Filtru de apa Claris Pro Smart+ Jura', [], {}),                         # the professional cartridge is another type
    R(123, 'Expresor automat profesional Jura WE8', [], {}, 'CLARIS sistem de filtrare. CLARIS Pro Smart+ & CLARIS Smart+.'),   # two types: unknown
    # round 4 (2026-12-12): review round 1 fixes (invented rows in the forms the review found)
    R(124, 'Filtru Eurofilter WF046 compatibil AquaClean CA6903/10', ['Filtre de apa'], {},
      'Filtrul se potrivește în locașul AquaClean la modelele confirmate Philips și Saeco.'),   # a third-party cartridge
    R(125, 'Filtru compatibil DeLonghi DLSC002 WF042 – Eurofilter', [], {}),
    R(126, 'Filtru de apă Philips AquaClean CA6903/10, original', [], {}, 'Se folosește în espressoarele Philips și Saeco cu AquaClean.'),
    R(127, 'Suport Capsule Sara Compatibil Dolce Gusto', ['Capsule Dolce Gusto'], {}),          # a stand for 28 capsules
    R(128, 'Suport capsule Krups Dolce Gusto Infinissima KP170', [], {}),
    R(129, 'Recipient pentru capsule DeLonghi Nespresso, 5313265761', ['Nespresso'], {}),       # a machine part
    R(130, 'Capace de schimb SEALPOD 100 buc. pentru Nespresso', ['Capsule Nespresso'], {}),   # lids of a reusable capsule
    R(131, 'Dash Pods Classico, capsule detergent pentru rufe, 44 spălări', [], {}),
    R(132, 'Set Capsule Hidrosolubile Septice Pentru Fose Biologice WC, 12 buc', [], {}),
    R(133, 'Cafea boabe Arabica Cremoso, 1 KG, Capsulino', [], {}),                              # a brand name with «capsul»
    R(134, 'Zahar Brun Pliculete 100 BUC, Capsulino', [], {}),
    R(135, 'Eureka Tamper cu prindere perfecta D53 mm -58.3 mm', [], {}),                       # two sizes: no size
    R(136, 'Nivelator Brewvia, Baza inox 58.5 mm, Ajustabil', [], {'Compatibil': '57-58 mm'},
      'Diametru baza 58.5 mm | – potrivit pentru portafiltrele de 58 mm'),                        # the portafilter size is not the base
    R(137, 'Lavazza Qualita Rossa Capsule Nespresso aluminiu 10 buc', [], {},
      'Lavazza Qualita Rossa Capsule Nespresso aluminiu 10 buc – capsule compatibile Nespresso® Original, espresso echilibrat.'),
    R(138, 'Capsule Cafea Mokaccino, 12 capsule, compatibile cu Tchibo Cafissimo, Caffitaly si Beanz', [], {}),   # three systems
    R(139, 'Filtru de apa pentru combina frigorifica side by side, LG, WF010, EUROFILTER', ['Filtre de apa'], {}),
    R(140, 'Cartuș filtru apa 3M CS-51', [], {}),                                               # a plumbed-in cartridge
    R(141, 'Solutie Anticalcar Pentru Baie Chanteclair, 625 ml', [], {}),
    R(142, 'Spuma Activa Detartranta Pentru WC, 625 ml', [], {}),
    R(143, 'Tablete 3 in 1 anticalcar si degresant pentru masina de spalat, 12 buc', [], {}),
    R(144, 'Palnie pentru sare masina de spalat vase', [], {}),
    R(145, 'Garnitura usa frigider pentru aparate frigorifice, 57,5 x 99 x 1,5 cm', [], {}),
    R(146, 'Set 2 Produse – Soluție Curățare Geamuri cu Alcool 580 ml + Detergent Pardoseli', [], {}),
    R(147, 'Timemore suport silicon pentru portafiltru Magic Cube', [], {}),
    R(148, 'Brewvia Stand de tampare pentru portafiltru', [], {}),
    R(149, 'Curatator automat portafiltru cafenele - Negru', [], {}),
    R(150, 'Rezistenta boiler 1000W aparat de cafea cu portafiltru Delonghi EC', [], {}),
    R(151, 'Arc portafiltru Philips 996530011667', [], {}),
    R(152, 'Joe Frex WDT Distribuitor cafea în portafiltru', [], {}),
    R(153, 'Gemilai Ele G3028A - Espressor pentru acasa, Sistem Hybrid Boiler, Portafiltru 58 mm', [], {}),
    R(154, 'PuqPress M5 D58.3 mm – Tamper Automat Profesional pentru Portafiltru', ['Portafiltre'], {}),
    R(155, 'Flair Classic + Kit Manometru + Tamper Espressor Portabil', [], {}),                 # a portable espresso kit
    R(156, 'Aparat pentru spumarea laptelui Caffitaly Buongiorno, White', [], {}),               # a milk frother
    R(157, 'PACHET BARISTA: Gaggia Classic UP + Rasnita Eureka Mignon Zero 55 S + ACCESORII', [], {}),
    R(158, 'Rasnita Cafea Espressor Siemens EQ9', [], {}),                                      # a part of a bean-to-cup machine
    R(159, 'Rasnita Cafea Jura P.A.G.', [], {}),
    R(160, 'Bartscher KV1 Deluxe – Espressor automat premium cu rasnita integrata', [], {}),
    R(161, 'Espressor La Marzocco Linea Micra – Negru', [], {}),
    R(162, 'Espressor illy Francis Francis X7.1 – Negru', [], {}),
    R(163, 'Espressor Lelit Mara PL62T', [], {}),
    R(164, 'Espressor HEINNER HEM-350WH', [], {}),
    R(165, 'Espressor Lavazza LB 300 Classy Mini', [], {}),
    R(166, 'Espressor Tchibo Esperto 2 Milk negru', [], {}),
    R(167, 'Espressor Gaggia Classic E24 Blue', [], {}),
    R(168, 'Aparat de cafea Carimali Cento 2 groupuri', [], {}),
    R(169, 'ESPRESSOR BIALETTI CF80 CUORE ALB', [], {}),
    R(170, 'Aparat de cafea de voiaj Staresso (roz)', [], {}),
    R(171, 'Espressor Lavazza Ep Mini, Negru', [], {}),
    R(172, 'Espressor Automat Saeco Dually Espresso Point (rezervor independent)', [], {}),
    R(173, 'Filtru de apa Jura Claris Smart/compatibil Claris Blue', [], {}),                  # a JURA page: «compatibil» is a claim too (unknown, safe)
    R(174, 'Tamper 53 mm, 58 mm', [], {}),
    # round 5 (2026-12-12): review round 2 fixes
    R(175, 'Sita 58mm Brewvia, Single, E61 | 7-8gr |', [], {},
      'Sita single – Brewvia | E61, 58mm, 7-8g | 3,1 mm | 70 mm | 60 mm | 58,9 mm | 58,4 sau 58,5 mm | 21 mm'),   # bare table cells: no page claim
    R(176, 'Capsulă reîncărcabilă pentru Tassimo, inox', [], {}),                                # a reusable TASSIMO capsule
    R(177, 'Capsule Cafea Brewvia Cappuccino, 16 capsule, compatibile Tassimo', [], {}),
    R(178, 'Capsule Cafea Brewvia Espresso, 16 capsule, compatibile Dolce Gusto', [], {}),
    R(179, 'Capsule Cafea Brewvia Nero, 10 capsule, compatibile cu Bialetti', [], {}),
    R(180, 'Illy Capsule Iperespresso Classico, 18 buc', [], {}),
    R(181, 'Capsule Cafea Brewvia Classico, 18 paduri, compatibile cu Senseo', [], {}),
    R(182, 'Capsule Cafea Brewvia Arabica, 10 capsule, compatibile cu Uno System', [], {}),
    R(183, 'Brewvia Miscela Oro Lavazza Firma 80 Capsule Compatibile', [], {}),
    R(184, 'Espressor Profesional Automat Saeco Iperautomatica Premium 9 gr', [], {}),          # «9 gr» is grams, not groups
    R(185, 'Breloc Tamper Brewvia', ['Tampere Cafea'], {}),                                     # a keychain
    R(186, 'Bază tamper cauciuc', [], {}),                                                      # a rubber tamping mat
    R(187, 'Magnet pentru Indepartarea Puck Screen-ului', [], {}),
    R(188, 'Brewvia Filtru Tamper din oțel inoxidabil pentru Aeropress', [], {}),
    R(189, 'Distribuitor cafea Brewvia', [], {'Compatibil': '53-54 mm'}),                      # a page range on a tool
    R(190, 'Espressor Barista Signature cu tehnologie Dual Thermoblock', [], {}),
    R(191, "Espressor manual de cafea boabe DE'LONGHI La Specialista ARTE EC 9155.MB", [], {}),
    R(192, 'Espressor Philips Baristina BAR300, Negru', [], {}),
    R(193, 'Espressor Graef, Salita ES403', [], {}),
    R(194, 'Espressor Illy X1 Anniversary ECOMODE, negru', [], {}),
    R(195, 'Espressor Andy Multix 5in1', [], {}),
    R(196, 'Espressor DeLonghi Magnifica S ECAM20.116.B Revizionat', [], {}),
    R(197, 'Espressor Jura ONO Coffee Black', [], {}),
    R(198, 'Capsulă reutilizabilă pentru Nespresso Original, inox', [], {}),
    R(199, 'Tamper cu reglare a presiunii și WDT 51 mm', [], {}),                               # a tamper with a WDT tool stays a tamper
    R(200, 'Subminimal Flick WDT Tool | Distribuitor de ace', ['Tampere'], {}),                 # a WDT tool is no tamper
    R(201, 'Capsule cafea Bialetti Napoli, 16 buc', [], {}),                                     # a Bialetti system capsule
    R(202, 'Capsule Bialetti compatibile Nespresso Intenso, 10 buc', [], {}),                      # a Bialetti-brand Nespresso capsule
    R(203, '1 capsulă din oțel inoxidabil SEALPOD pentru Dolce Gusto ®', [], {}),               # a steel capsule is reusable
    R(204, 'Capsule Cafea Gimoka Dolce Gusto 16Caps Cappuccino', [], {}),                       # a third-party brand without «compatib»
    R(205, 'Dolce Vita Cappuccino capsule Dolce Gusto, 16 buc', [], {}),
    R(206, 'Capsule Cafea Lavazza 16CapsDolce Gusto Espresso Cremoso', [], {}),                 # words run together
    # round 6 (2026-12-12): review round 3 fixes
    R(207, 'Capsule Cafea Nescafe 16Caps Dolce Gusto Dallmayr Crema D`Oro Intensa', [], {}),    # a title template adds «Nescafe» to a third-party brand
    R(208, 'Capsule Cafea Nescafe 8Caps 120G Dolce Gusto Snickers Chocolate', [], {}),
    R(209, 'Nescafe Dolce Gusto Espresso Roma Capsule, 30 buc', [], {},
      'Capsule de cafea espresso compatibile cu sistemul NESCAFÉ Dolce Gusto, cu profil aromatic echilibrat.'),   # the maker's own capsule
    R(210, 'Jacobs Kronung XL Capsule Tassimo, 16 buc', [], {},
      'Capsule Jacobs Kronung XL compatibile Tassimo, ideale pentru o cafea lungă.'),
    R(211, 'Jacobs Tassimo Cappuccino capsule cafea 8 bauturi', [], {'Sistem compatibil': 'Tassimo'},
      'Aceste capsule (T-Discs) sunt compatibile exclusiv cu gama de espressoare TASSIMO.'),
    R(212, 'Capsule Brewvia Gusto Top compatibile Nescafe Dolce Gusto 16buc', [], {}),          # «compatibile Nescafe»: third-party
    R(213, 'Espressor Mahlkonig XENIA Brew-by-Sync', [], {}),
    R(214, 'Meraki Gen2 Espressor cu Rasnita Incorporata + Kit Barista Cadou', [], {}),
    R(215, 'Espressor profesional electronic Carimali Nimble E2, High Black', [], {}),
    R(216, 'Espressor Brewvia Jessica 2 grupuri de cafea – monodoze ESE (cialde)', [], {}),      # an ESE pod machine with groups
    R(217, 'Brita Intenza Plus Filtru dedurizator', [], {}),                                    # «INTENZA+» is the Philips Saeco cartridge
    R(218, 'Esprssor capsule Lavazza LB 2301 – Refurbish', [], {}),                              # a capsule machine (typo in the title)
    R(219, 'Expressor capsule Lavazza LB 2500 Plus (refurbish)', [], {}),
    R(220, 'Caseta reziduuri capsule uzate Lavazza LB 900', [], {}),                             # a used-capsule drawer
    R(221, 'Brewvia Blue kit garnituri grup cafea capsule RLA 63990', [], {}),                   # a gasket kit of a capsule group
    # round 7: a shop that also sells kitchen, bar and vending goods
    R(222, 'Râșniță pentru sare din lemn închis, Ø 57x215 mm', [], {}),
    R(223, 'Sare roz de Himalaya în râșniță de sticlă, 60 g', [], {}),
    R(224, 'Râșniță universală pentru alune, nuci, migdale și ciocolată', [], {}),
    R(225, 'ROTITA RASNITA KORO NECTA', [], {}),
    R(226, 'RASNITA PENTRU AUTOMAT CAFEA RHEA VENDORS', [], {}),
    R(227, 'Rasnita Profesionala Manuala Eureka Drogheria MCD4 65 mm', [], {}),
    R(228, 'GRUP INSERARE CAPSULE LAVAZZA', [], {}),
    R(229, 'BOILER CAPSULAT R 1500W NECTA', [], {}),
    R(230, 'Cartuș Filtrare Apă 3M P165BN – Soluție Profesională Anticalcar', [], {}),
    R(231, 'Cana de spumare a laptelui pentru mixerele de bar HBH750', [], {}),
    R(232, 'Distribuitor de băuturi termoizolant cu robinet, 18 L', [], {}),
    R(233, 'Distribuitor de prosoape de hârtie, cu încuietoare', [], {}),
    R(234, 'Distribuitor de Cafea Hendi 58 mm', [], {}),
    R(235, 'Sită cu plasă dublă, mâner din lemn, 260x570 mm', [], {}),
    R(236, 'Pachet presor din lemn cu garnitură, storcător', [], {}),
    R(237, 'Filtru de apă pentru mașina de gheață 9.0', [], {}),
    R(238, 'Filtru de apă pentru mop Bissell PowerFresh', [], {}),
    R(239, 'Filtru de Apa Claris Krups F088', [], {}),
]
WANT_ROLES = ['tamper', 'tamper', 'tamper', 'tamper', 'coffee_distributor', 'puck_screen', 'espresso_portafilter', 'filter_basket', 'blind_basket',
              'dosing_funnel', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule',
              'coffee_capsule', 'reusable_capsule', 'coffee_water_filter', 'coffee_water_filter', 'coffee_water_filter', 'grinder_burr', 'coffee_grinder',
              'coffee_paper_filter', 'coffee_paper_filter', 'coffee_paper_filter', 'moka_pot', 'moka_pot', 'milk_jug', 'coffee_cleaner', 'coffee_descaler',
              'espresso_machine', 'capsule_machine', 'group_gasket', 'uncertain', 'moka_pot', 'tamper',
              'filter_basket', 'filter_basket', 'shower_screen', 'puck_screen', 'uncertain', 'uncertain', 'uncertain', 'moka_pot', 'moka_pot',
              'espresso_machine', 'uncertain', 'uncertain', 'coffee_water_filter', 'uncertain', 'coffee_distributor', 'uncertain', 'dosing_funnel',
              'tamper', 'coffee_paper_filter', 'coffee_paper_filter', 'milk_jug', 'coffee_paper_filter', 'uncertain', 'moka_pot',
              'grinder_burr', 'uncertain', 'uncertain', 'uncertain', 'group_gasket', 'filter_basket', 'coffee_water_filter', 'uncertain', 'uncertain',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'grinder_burr', 'blind_basket', 'espresso_portafilter', 'coffee_paper_filter',
              'uncertain', 'uncertain', 'grinder_burr', 'tamper', 'coffee_capsule', 'coffee_capsule',
              'uncertain', 'uncertain', 'uncertain',
              'coffee_grinder', 'coffee_grinder', 'coffee_grinder', 'coffee_grinder', 'coffee_grinder', 'grinder_burr', 'coffee_grinder',
              'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine',
              'espresso_machine', 'coffee_grinder', 'uncertain', 'uncertain', 'espresso_machine', 'espresso_machine', 'grinder_burr',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'grinder_burr', 'uncertain',
              'uncertain', 'uncertain', 'uncertain', 'espresso_machine', 'uncertain', 'coffee_grinder', 'coffee_grinder',
              'espresso_machine', 'coffee_water_filter', 'espresso_machine',
              # round 4
              'coffee_water_filter', 'coffee_water_filter', 'coffee_water_filter', 'uncertain', 'uncertain', 'uncertain', 'uncertain',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'tamper', 'coffee_distributor', 'coffee_capsule', 'coffee_capsule',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'espresso_machine', 'tamper',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'espresso_machine',
              'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine',
              'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine',
              'coffee_water_filter', 'tamper',
              # round 5
              'filter_basket', 'reusable_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule',
              'coffee_capsule', 'coffee_capsule', 'espresso_machine', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'coffee_distributor',
              'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine',
              'espresso_machine', 'espresso_machine', 'reusable_capsule', 'tamper', 'uncertain', 'coffee_capsule', 'coffee_capsule',
              'reusable_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule',
              # round 6
              'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule', 'coffee_capsule',
              'espresso_machine', 'espresso_machine', 'espresso_machine', 'espresso_machine', 'coffee_water_filter',
              'capsule_machine', 'capsule_machine', 'uncertain', 'uncertain',
              # round 7
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'coffee_grinder',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain',
              'coffee_distributor', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'coffee_water_filter']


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
    assert sp['1'] == {'pf_mm': 58} and sp['2'] == {'pf_mm': 58.35} and sp['3'] == {'pf_mm': 58.5} and sp['4'] == {'pf_mm': 51}
    assert sp['5'] == {'pf_mm': 53} and sp['6'] == {'pf_mm': 58.5} and sp['7'] == {'pf_mm': 54} and sp['8'] == {'pf_mm': 58} and sp['9'] == {'pf_mm': 58}
    assert sp['10']['pf_range_mm']['lo'] == 57 and sp['10']['pf_range_mm']['hi'] == 58.4 and 'pf_mm' not in sp['10']   # a range is never one size
    assert sp['11'] == {'capsule_system': 'nespresso_original'} and sp['12'] == {'capsule_system': 'nespresso', 'capsule_compat': 'yes'}   # «Nespresso» alone: no line
    assert sp['13'] == {'capsule_system': 'nespresso_vertuo'} and sp['14'] == {'capsule_system': 'dolce_gusto', 'capsule_compat': 'no'} and sp['15'] == {'capsule_system': 'tassimo'}
    assert sp['16'] == {'capsule_system': 'nespresso_original', 'capsule_compat': 'yes'}   # «Lavazza» is a brand, not the A Modo Mio system
    assert sp['17'] == {'capsule_system': 'lavazza_amm'} and sp['18'] == {'capsule_system': 'nespresso_original'}
    assert sp['19'] == {'water_filter': 'philips_aquaclean'} and sp['20'] == {'water_filter': 'bsh_intenza'} and sp['21'] == {'water_filter': 'delonghi'}
    assert sp['22'] == {'burr_mm': 64} and sp['23'] == {'burr_mm': 54}
    assert sp['24']['v60_size'] == '02' and sp['25']['aeropress_size'] == 'standard' and sp['26']['aeropress_size'] == 'xl'
    assert sp['27'] == {'induction': 'no'} and sp['28'] == {'induction': 'yes'}
    assert sp['29'] == {'milk_ml': 600}
    assert sp['36'] == {}   # «aluminiu» alone is never read as «no induction» (Moka Induction is aluminium with a steel base)
    assert sp['37'] == {}   # a list of sizes is never one size
    assert sp['30'] == {} and sp['31'] == {} and sp['34'] == {}   # never a value the page does not give
    assert sp['24']['paper_filter_for'] == 'v60' and sp['25']['paper_filter_for'] == 'aeropress'
    # round 2
    assert sp['38'] == {'pf_mm': 58} and sp['39'] == {'pf_mm': 58} and sp['41'] == {'pf_mm': 58.5} and sp['52'] == {'pf_mm': 58}
    assert sp['45'] == {'induction': 'yes'} and sp['61'] == {'induction': 'yes'}
    assert sp['46'] == {'induction': 'no'}             # «nu se poate folosi pe inductie»: never read as yes
    assert sp['50'] == {'water_filter': 'philips_intenza'} and sp['75'] == {'burr_mm': 65} and sp['62'] == {}
    assert sp['54'].get('pf_mm') is None               # «57 sau 57 mm» (a list) is never one size; the title range is 57-58
    assert sp['55'] == {'pf_mm': 58.35}                # «aparat cu grup de 58 mm» is the machine, not the tamper
    assert sp['56'] == {'paper_filter_for': 'kalita'} and sp['57'] == {'paper_filter_for': 'espresso'}
    assert sp['83'] == {'capsule_system': 'lavazza_ep'} and sp['84'] == {'capsule_system': 'lavazza_firma', 'capsule_compat': 'yes'}   # round 5: Firma is its own system
    assert sp['76'] == {'pf_mm': 58} and sp['77'] == {'pf_mm': 58} and sp['78'] == {'paper_filter_for': 'espresso'} and sp['82'] == {}
    assert sp['59'] == {'aeropress_size': 'standard', 'paper_filter_for': 'aeropress'}
    # round 3: the grinder's burr size and the machine's water filter and kind
    assert sp['88'] == {'burr_mm': 55} and sp['89'] == {'burr_mm': 65} and sp['91'] == {'burr_mm': 38} and sp['94'] == {'burr_mm': 58}
    assert sp['90'] == {} and sp['92'] == {}           # «ATOM 65» is a model name; a blade grinder has no burr size
    assert sp['93'] == {'burr_mm': 63}
    assert sp['95'] == {'water_filter': 'philips_aquaclean', 'machine_kind': 'bean_to_cup'}
    assert sp['96'] == {'water_filter': 'jura_claris', 'machine_kind': 'bean_to_cup'}
    assert sp['97'] == {'machine_kind': 'portafilter'} and sp['98'] == {'machine_kind': 'portafilter'} and sp['32'] == {'machine_kind': 'portafilter'}
    assert sp['99'] == {'machine_kind': 'bean_to_cup'} and sp['100'] == {'machine_kind': 'capsule'} and sp['47'] == {'machine_kind': 'other'}
    assert sp['101'] == {'machine_kind': 'portafilter'}   # «Automat» with «2GR»: the groups decide
    assert sp['102'] == {}                             # 64 and 84 mm on one page: a conflict, never a size
    assert sp['119'] == {'burr_mm': 38} and sp['120'] == {'burr_mm': 64}
    assert sp['121'] == {'water_filter': 'jura_claris_pro', 'machine_kind': 'bean_to_cup'} and sp['122'] == {'water_filter': 'jura_claris_pro'}
    assert sp['123'] == {'machine_kind': 'bean_to_cup'}   # CLARIS Pro and CLARIS Smart on one page: never one type
    assert sp['105'] == {'machine_kind': 'bean_to_cup'} and sp['106'] == {'machine_kind': 'portafilter'} and sp['107'] == {'burr_mm': 65}
    # round 4: third-party cartridges and capsules say so; two sizes or systems on one page are no value
    assert sp['124'] == {'water_filter': 'philips_aquaclean', 'filter_compat': 'yes'}
    assert sp['125'] == {'water_filter': 'delonghi', 'filter_compat': 'yes'}
    assert sp['126'] == {'water_filter': 'philips_aquaclean'}          # «se folosește în ... cu AquaClean»: the maker's own cartridge
    assert sp['173'] == {'water_filter': 'jura_claris', 'filter_compat': 'yes'}
    assert sp['135'] == {} and sp['174'] == {}                         # «D53 mm -58.3 mm», «53 mm, 58 mm»: two sizes
    assert sp['136']['pf_mm'] == 58.5 and sp['136']['pf_range_mm']['lo'] == 57   # «portafiltrele de 58 mm» is the machine, not the base
    assert sp['137'] == {'capsule_system': 'nespresso_original', 'capsule_compat': 'yes'}   # «compatibile» in the description
    assert sp['138'] == {'capsule_compat': 'yes'}                      # Cafissimo, Caffitaly and Beanz: three systems, no value
    assert sp['154'] == {'pf_mm': 58.3}
    assert sp['160'] == {'machine_kind': 'bean_to_cup'}
    for i in ('161', '163', '164', '167', '168'):
        assert sp[i] == {'machine_kind': 'portafilter'}, i
    for i in ('162', '165', '166', '169', '171', '172'):
        assert sp[i] == {'machine_kind': 'capsule'}, i
    assert sp['170'] == {'machine_kind': 'other'}
    # round 5: a bare table cell is no page claim; systems the rule does not compare are values, not «missing»; machine kinds
    assert sp['175'] == {'pf_mm': 58}                                  # «58,9 mm», «58,4 sau 58,5 mm» bare cells: neither a size nor a range
    assert sp['176'] == {'capsule_system': 'tassimo'} and sp['177'] == {'capsule_system': 'tassimo', 'capsule_compat': 'yes'}
    assert sp['178'] == {'capsule_system': 'dolce_gusto', 'capsule_compat': 'yes'}
    assert sp['179'] == {'capsule_system': 'bialetti', 'capsule_compat': 'yes'} and sp['180'] == {'capsule_system': 'iperespresso'}
    assert sp['181'] == {'capsule_system': 'senseo', 'capsule_compat': 'yes'} and sp['182'] == {'capsule_system': 'uno_system', 'capsule_compat': 'yes'}
    assert sp['183'] == {'capsule_system': 'lavazza_firma'}
    assert sp['184'] == {'machine_kind': 'bean_to_cup'}
    assert sp['189']['pf_range_mm']['lo'] == 53 and sp['189']['pf_range_mm']['hi'] == 54
    for i in ('190', '191', '192', '193', '194'):
        assert sp[i] == {'machine_kind': 'portafilter'}, i
    assert sp['195'] == {'machine_kind': 'capsule'} and sp['196'] == {'machine_kind': 'bean_to_cup'} and sp['197'] == {'machine_kind': 'bean_to_cup'}
    assert sp['198'] == {'capsule_system': 'nespresso_original'} and sp['199'] == {'pf_mm': 51}
    assert sp['201'] == {'capsule_system': 'bialetti'} and sp['202'] == {'capsule_system': 'nespresso', 'capsule_compat': 'yes'}
    assert sp['203'] == {'capsule_system': 'dolce_gusto'}
    assert sp['204'] == sp['205'] == {'capsule_system': 'dolce_gusto', 'capsule_compat': 'yes'}   # third-party Dolce Gusto brands
    assert sp['206'] == {'capsule_compat': 'yes'}                      # «16CapsDolce Gusto»: the claim is read, the system is not (unknown)
    # round 6: third-party brands next to «Dolce Gusto»; the maker's own page that writes «compatibil(e) cu sistemul ...»; machine kinds
    assert sp['207'] == sp['208'] == {'capsule_system': 'dolce_gusto', 'capsule_compat': 'yes'}   # Dallmayr, Snickers: third-party
    assert sp['209'] == {'capsule_system': 'dolce_gusto'}             # NESCAFÉ title, «compatibile cu sistemul» text: no third-party claim
    assert sp['210'] == {'capsule_system': 'tassimo'}                  # Jacobs title, «compatibile Tassimo» text: a conflict, no claim
    assert sp['211'] == {'capsule_system': 'tassimo', 'capsule_compat': 'no'}   # Jacobs TASSIMO: the maker's own T DISC (round 6: «no»)
    assert sp['212'] == {'capsule_system': 'dolce_gusto', 'capsule_compat': 'yes'}
    for i in ('213', '214', '215'):
        assert sp[i] == {'machine_kind': 'portafilter'}, i
    assert sp['216'] == {'machine_kind': 'capsule'}                    # ESE pods: no water cartridge
    assert sp['217'] == {'water_filter': 'philips_intenza'}
    assert sp['218'] == sp['219'] == {}


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
P58, P54, P51 = 'Espressor cu portafiltru de 58 mm', 'Espressor cu portafiltru de 54 mm', 'Espressor cu portafiltru de 51 mm'
ORIG, VERT, DG, TAS, AMM = 'Aparat Nespresso Original', 'Aparat Nespresso Vertuo', 'Aparat NESCAFÉ Dolce Gusto', 'Aparat TASSIMO', 'Aparat Lavazza A Modo Mio'
AQC, BSH = 'Espressor automat Philips cu filtru AquaClean', 'Espressor automat Bosch cu filtru BRITA Intenza'
G54, V02, AXL, IND = 'Râșniță cu freze de 54 mm', 'Dripper V60 02', 'AeroPress XL', 'Plită cu inducție'
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', P58, {}, 'fits', None),
    ('1', P54, {}, 'block', 'pf'),                                   # a 58 mm tamper does not enter a 54 mm basket
    ('1', P51, {}, 'block', 'pf'),
    ('2', P58, {}, 'fits', None),                                    # 58,35 mm: the size the maker recommends for 58 mm baskets
    ('3', P58, {}, 'warn', 'pf'),                                    # 58,5 mm tamper: Decent does not recommend it, a warning
    ('4', P58, {}, 'warn', 'pf'),                                    # 51 mm on 58: a wide untamped ring; no source gives a limit, so a warning
    ('4', P51, {}, 'fits', None),
    ('5', P54, {}, 'warn', 'pf'),
    ('6', P58, {}, 'unknown', 'pf'),                                 # the 58,35 band is for tampers only
    ('7', P54, {}, 'unknown', 'pf'),                                 # same diameter, the lugs differ: never fits
    ('7', P58, {}, 'block', 'pf'),
    ('8', P58, {}, 'warn', 'pf'),                                    # a basket fits MOST portafilters of its size
    ('8', P54, {}, 'block', 'pf'),
    ('9', P58, {}, 'warn', 'pf'),
    ('10', P58, {}, 'fits', None),                                   # 58 inside the page range 57-58,4
    ('10', P54, {}, 'block', 'pf_range'),                            # outside the page range, the page quote is the basis
    ('11', ORIG, {}, 'fits', None),
    ('11', VERT, {}, 'block', 'capsule'),                            # Original and Vertuo never mix
    ('12', ORIG, {}, 'unknown', 'capsule'),                          # «Nespresso» alone: never fits
    ('12', VERT, {}, 'unknown', 'capsule'),
    ('13', VERT, {}, 'warn', 'capsule_note'),                        # not every Vertuo capsule fits every Vertuo machine
    ('13', ORIG, {}, 'block', 'capsule'),
    ('14', DG, {}, 'fits', None),
    ('14', TAS, {}, 'block', 'capsule'),
    ('14', {}, {'capsule_system': 'dolce_gusto_neo'}, 'unknown', 'capsule'),   # NEO vs classic: not proven
    ('15', TAS, {}, 'fits', None),
    ('15', DG, {}, 'block', 'capsule'),
    ('16', ORIG, {}, 'warn', 'capsule_note'),                        # a third-party capsule: most Original machines, not all
    ('16', AMM, {}, 'block', 'capsule'),
    ('17', AMM, {}, 'warn', 'capsule_note'),                         # Lavazza: not every A Modo Mio machine
    ('17', ORIG, {}, 'block', 'capsule'),
    ('18', ORIG, {}, 'warn', 'capsule_note'),                       # round 5: a reusable capsule is not the maker's: most machines, not all (P5)
    ('19', AQC, {}, 'fits', None),
    ('19', BSH, {}, 'block', 'water_filter'),
    ('19', {}, {'water_filter': 'philips_intenza'}, 'unknown', 'water_filter'),   # same maker, another type
    ('20', BSH, {}, 'fits', None),
    ('21', AQC, {}, 'block', 'water_filter'),
    ('22', G54, {}, 'block', 'burr'),
    ('22', {}, {'grinder_burr': '64'}, 'unknown', 'burr'),           # same diameter: burrs are model-specific, never fits
    ('24', V02, {}, 'fits', None),
    ('24', {}, {'v60_size': '01'}, 'warn', 'paper_filter'),
    ('25', AXL, {}, 'warn', 'paper_filter'),
    ('26', AXL, {}, 'fits', None),
    ('27', IND, {}, 'block', 'hob'),
    ('27', {}, {'hob': 'other'}, 'fits', None),
    ('28', IND, {}, 'fits', None),
    ('1', {}, {}, 'unknown', None),                                  # empty host
    ('45', IND, {}, 'fits', None),                                   # round 2: «Venus Inductie»
    ('46', IND, {}, 'block', 'hob'),
    ('61', IND, {}, 'fits', None),
    ('55', P58, {}, 'fits', None),                                   # 58,35 mm tamper for a 58 mm basket
    ('54', P58, {}, 'unknown', None),                                # title 57/58 and text «57 sau 57»: the page disagrees, never fits
    ('50', BSH, {}, 'block', 'water_filter'),                        # Saeco BRITA Intenza (CA6702) is not the Bosch one
    ('59', AXL, {}, 'warn', 'paper_filter'),
    ('56', V02, {}, 'unknown', None),                                # a Kalita filter: no V60 size, never fits a V60
    ('59', V02, {}, 'unknown', None),                                # an AeroPress filter on a V60 host: never fits
    # round 3: the host product carries the port
    ('89', G54, {}, 'unknown', 'burr'),                              # round 6: a whole grinder is no burr set for the buyer's grinder: never a block
    ('89', {}, {'grinder_burr': '65'}, 'unknown', 'burr'),           # same diameter: burrs are model-specific, never fits
    ('88', {}, {'grinder_burr': '55'}, 'unknown', 'burr'),
    ('90', G54, {}, 'unknown', None),                                # no burr size on the page
    ('95', AQC, {}, 'fits', None),                                   # the machine takes AquaClean
    ('95', BSH, {}, 'block', 'water_filter'),
    ('95', {}, {'water_filter': 'philips_intenza'}, 'unknown', 'water_filter'),   # same maker, another type
    ('96', AQC, {}, 'block', 'water_filter'),
    ('99', AQC, {}, 'unknown', None),                                # the page names no filter
    ('97', AQC, {}, 'unknown', None),                                # a portafilter machine: no cartridge rule
    ('121', {}, {'water_filter': 'jura_claris'}, 'unknown', 'water_filter'),   # a professional JURA takes CLARIS Pro, not the home CLARIS
    ('121', {}, {'water_filter': 'jura_claris_pro'}, 'fits', None),
    ('122', {}, {'water_filter': 'jura_claris'}, 'unknown', 'water_filter'),
    ('96', {}, {'water_filter': 'jura_claris_pro'}, 'unknown', 'water_filter'),
    # round 4: review round 1 (0 false fits)
    ('124', AQC, {}, 'unknown', 'water_filter'),                     # a third-party «compatibil AquaClean» cartridge: never fits
    ('124', BSH, {}, 'block', 'water_filter'),                       # it is still made for the AquaClean slot
    ('125', {}, {'water_filter': 'delonghi'}, 'unknown', 'water_filter'),
    ('126', AQC, {}, 'fits', None),                                  # the maker's own cartridge still fits
    ('127', DG, {}, 'unknown', None),                                # a capsule stand is no capsule
    ('135', P58, {}, 'unknown', 'pf'),                               # two sizes in the title
    ('174', P58, {}, 'unknown', 'pf'),
    ('136', P58, {}, 'unknown', 'pf'),                               # a 58,5 mm base on a 58 mm buyer, although the page range fits
    ('137', ORIG, {}, 'warn', 'capsule_note'),                       # «compatibile Nespresso Original» in the description (P5)
    ('138', {}, {'capsule_system': 'caffitaly'}, 'unknown', 'capsule'),   # three systems named: no system
    ('16', ORIG, {}, 'warn', 'capsule_note'),
    # the unknown twins: a missing product value with a buyer value is «Nu știm», never «Se potrivește»
    ('37', P58, {}, 'unknown', 'pf'),                                # a tamper with no one size
    ('82', P58, {}, 'unknown', 'pf'),
    ('90', G54, {}, 'unknown', 'burr'),                              # a grinder page with no burr size
    ('81', G54, {}, 'unknown', 'burr'),                              # a burr set with no size
    ('99', AQC, {}, 'unknown', 'water_filter'),                      # a bean-to-cup machine page with no filter
    ('68', AQC, {}, 'unknown', 'water_filter'),
    ('36', IND, {}, 'unknown', 'hob'),                               # «aluminiu» alone: the page does not say
    ('35', DG, {}, 'unknown', None),
    ('161', AQC, {}, 'unknown', None),                               # a portafilter machine has no cartridge: no part either
    # round 5: review round 2
    ('175', P58, {}, 'warn', 'pf'),                                  # a 58 mm basket on a 58 mm buyer (bare cells are no range): never a block
    ('176', TAS, {}, 'unknown', 'capsule'),                          # TASSIMO: only official T DISCs (tassimo_only); a reusable capsule never fits
    ('177', TAS, {}, 'unknown', 'capsule'),                          # a third-party «compatibile Tassimo» capsule never fits
    ('177', DG, {}, 'block', 'capsule'),
    ('15', TAS, {}, 'fits', None),                                   # the official T DISC still fits
    ('178', DG, {}, 'warn', 'capsule_note'),                         # a third-party Dolce Gusto capsule warns, like Original (P5)
    ('14', DG, {}, 'fits', None),
    ('179', ORIG, {}, 'unknown', 'capsule'),                         # a system the rule does not compare: never fits, never blocks
    ('181', DG, {}, 'unknown', 'capsule'),
    ('198', ORIG, {}, 'warn', 'capsule_note'),                       # a reusable Original capsule: most machines, not all
    ('203', DG, {}, 'warn', 'capsule_note'),                         # a steel (reusable) Dolce Gusto capsule
    ('204', DG, {}, 'warn', 'capsule_note'),                         # a third-party brand: a warning, as P5
    ('205', DG, {}, 'warn', 'capsule_note'),
    ('206', DG, {}, 'unknown', 'capsule'),                          # no system read: never a fit
    ('189', P54, {}, 'fits', None),                                  # inside the page range 53-54
    ('189', P58, {}, 'warn', 'pf_range'),                            # 4 mm under the portafilter: a wide untamped ring, as pf_tool_size
    ('189', P51, {}, 'block', 'pf_range'),                           # a tool larger than the portafilter does not enter: the page quote is the basis
    ('184', AQC, {}, 'unknown', 'water_filter'),                     # a bean-to-cup machine that names no filter
    # round 6: review round 3
    ('22', G54, {}, 'block', 'burr'),                                # a 64 mm burr set still blocks the 54 mm grinder
    ('120', G54, {}, 'unknown', 'burr'),                             # a 64 mm grinder: never «Nu se potrivește» on the burr buyer
    ('88', G54, {}, 'unknown', 'burr'),
    ('207', DG, {}, 'warn', 'capsule_note'),                         # Dallmayr next to «Dolce Gusto»: third-party (P5)
    ('208', DG, {}, 'warn', 'capsule_note'),
    ('209', DG, {}, 'fits', None),                                   # the NESCAFÉ page that says «compatibile cu sistemul»
    ('210', TAS, {}, 'fits', None),                                  # the Jacobs T DISC that says «compatibile Tassimo»
    ('211', TAS, {}, 'fits', None),
    ('212', DG, {}, 'warn', 'capsule_note'),
    ('217', AQC, {}, 'unknown', 'water_filter'),                     # Intenza+ is Philips, but not AquaClean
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
        empty = run.evaluate(p, [{'u': url[r['id']], 'host': {}} for r in ROWS if roles[r['id']] != 'uncertain'])
        assert not [x for x in empty if x['lvl'] == 'block']   # an empty host never blocks


# fix round 2026-12-31: undersize gap, precision bases, title words
def _verdicts(pack, rows, cases):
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
        return run.evaluate(p, [{'u': url[i], 'host': h} for i, h in cases])


FIX_ROWS = [
    R(901, 'Tamper inox 51 mm', [], {}),
    R(902, 'Tamper inox 57 mm', [], {}),
    R(903, 'Distribuitor cafea 54 mm', [], {}),
    R(904, 'Sita Puck Screen 54 mm 150 microni', [], {}),
    R(905, 'Tamper inox 58.5 mm', [], {}),
    R(906, 'Tamper inox 54.3 mm', [], {}),
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_fix_tool_size_gap(pack):
    cases = [('901', {'pf_class': '58'}, 'warn'), ('901', {'pf_class': '54'}, 'warn'), ('901', {'pf_class': '53'}, 'warn'),
             ('902', {'pf_class': '58'}, 'warn'), ('903', {'pf_class': '58'}, 'warn'), ('904', {'pf_class': '58'}, 'warn'),
             ('905', {'pf_class': '58'}, 'warn'), ('906', {'pf_class': '54'}, 'unknown'), ('905', {'pf_class': '57'}, 'block')]
    res = _verdicts(pack, FIX_ROWS, [(i, h) for i, h, _ in cases])
    assert [r['lvl'] for r in res] == [lvl for _, _, lvl in cases]


def test_fix_title_reading(pack):
    rows = [
        R(911, 'Filtre hartie V60-02 Timemore 100 buc', [], {}),
        R(912, 'Set cutite plate 55mm', [], {}),
        R(913, 'Cutite Conice - titan 63 mm', [], {}),
        R(914, 'Cutit masina de tocat carne nr. 5', [], {}),
        R(915, 'Cutit robot de bucatarie 120 mm', [], {}),
        R(916, 'Cafetiera moka aluminiu 3 cesti', [], {}, 'Utilizare: numai plite pe gaz sau electrice.'),
        R(917, 'Cafetiera moka aluminiu 3 cupe', [], {}, 'Potrivita pentru toate plitele, cu exceptia celor cu inductie.'),
        R(919, 'Rasnita Mahlkonig Cutite plate 85mm', [], {}),
        R(920, 'Rasnita manuala cu cutite conice 38 mm', [], {}),
        R(918, 'Cafetiera moka 3 cupe', [], {}, 'Nu este potrivit pentru utilizarea pe plite cu inducție.'),
    ]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    sp = {k: {a: _val(v) for a, v in m['sp'].items()} for k, m in mapped.items()}
    assert roles['911'] == 'coffee_paper_filter' and sp['911']['v60_size'] == '02' and sp['911']['paper_filter_for'] == 'v60'
    assert roles['912'] == roles['913'] == 'grinder_burr' and sp['912']['burr_mm'] == 55 and sp['913']['burr_mm'] == 63
    assert not {'914', '915', '919', '920'} & {k for k, r in roles.items() if r == 'grinder_burr'}
    assert [sp[i].get('induction') for i in ('916', '917', '918')] == ['no', 'no', 'no']


def test_a_stand_or_a_machine_bundle_is_not_the_tool_it_names(pack):
    """a holder, a stand or a mat takes many sizes; a machine sold with a grinder or a gift tamper is two products (2026-12-31)"""
    def R(i, title):
        return {'id': str(i), 'url': f'https://cafea.example.test/p/{i}', 'title': title, 'specs': [], 'description': '', 'categories': [],
                'breadcrumb': [], 'images': [], 'price': 10, 'currency': 'RON', 'gtin': None, 'mpn': None, 'brand': None, 'availability': 'InStock'}
    none = ['Espresso Puck Screen Stand Magnet', 'Wood Portafilter Holder 51-58mm universal', 'Moka Pot Heat insulation mat 105*105mm',
            'Coffee Dripper Stand walnut', 'Stand tampare din inox', 'Gama ANNA PL41 + tamper cadou', 'Model Elizabeth PL92 + cadou tamper 58mm',
            'Pachet: aparat Classic E24 + râșniță Fred PL043', 'Pachet: Espressor Classic GT + Rasnita MDF 55']
    keep = {'Puck Screen 58.5mm': 'puck_screen', 'Bottomless Portafilter 58mm': 'espresso_portafilter', 'Moka Pot 3 cups': 'moka_pot',
            'Coffee Dripper V60 02': 'coffee_dripper', 'Tamper 58mm': 'tamper', 'Tamper + distribuitor 58mm': 'tamper', 'Rasnita MDF 55': 'coffee_grinder'}
    rows = [R(i, t) for i, t in enumerate(none + list(keep))]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    got = {r['title']: roles[r['id']] for r in rows}
    assert {t: got[t] for t in none if got[t] != 'uncertain'} == {}
    assert {t: got[t] for t in keep if got[t] != keep[t]} == {}
