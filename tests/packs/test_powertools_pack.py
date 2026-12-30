"""The powertools market pack (knowledge/powertools: drill bit shanks, chuck capacity, grinder discs, saw blades, battery platforms,
oscillating tool interface; ported from the v1 pack `diy` plus new research): it loads, it validates, every rule has a v3 kind, a basis and an evidence id; a rule that can block cites two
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

MARKET = 'powertools'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
V1_RULES = ['bit_drive', 'charger_sys', 'battery_sys', 'adapter_from', 'adapter_to', 'saw_outer', 'saw_arbor', 'pendulum_shank', 'sander_attach',
            'cutoff_collet', 'bit_shank', 'bit_diameter', 'anchor_metal_load', 'anchor_plastic_load', 'hammer_mode']   # the 15 engine rules of the v1 pack `diy`
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'bosch-pt.co.in', 'www.bosch-pt.com.au', 'bosch-pt.com', 'www.bosch-professional.com', 'www.boschtools.com', 'www.ampshare.com',
                       'makitatools.com', 'www.makita.co.nz', 'www.milwaukeetool.com', 'www.metabo.com', 'metabo.com', 'fein.com', 'baer.tools', 'ruko.de',
                       'www.weilerabrasives.com', 'www.safework.nsw.gov.au', 'www.iso.org', 'www.cen.eu', 'www.einhell.co.uk', 'uk.milwaukeetool.eu'}
REFERENCE_HOSTS = MAKERS_OR_STANDARDS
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
    """a link is a tool or accessory maker, a safety regulator or a standard body; a shop page would be an invented *.example.test host"""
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
    assert all(slots[s]['type'] == 'number' for s in ('chuck_max_mm', 'disc_mm', 'grinder_rpm', 'blade_mm', 'saw_rpm'))
    assert all(slots[s]['type'] == 'select' for s in ('tool_holder', 'grinder_mount', 'blade_bore', 'battery_platform', 'osc_interface'))


def test_fit_ports(pack):
    fp = {p['id']: p for p in fit_ports(pack)}
    assert {'shank', 'shank_mm', 'disc_mm', 'disc_max_rpm', 'grinder_mount', 'blade_mm', 'blade_bore', 'blade_max_rpm', 'battery_platform',
            'osc_interface'} <= set(fp)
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
    used -= {'uncertain'}   # a veto may send a title to the review queue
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
    rows = [ln for ln in terms.splitlines() if ln.startswith('| ') and ln.count('|') == 6 and not ln.startswith('| term')]
    seen = [int(re.search(r'\| (\d+) shops? (?:\(under 2\) )?\|$', ln).group(1)) for ln in rows]
    assert len([n for n in seen if n >= 2]) >= 40                     # 40+ terms seen in 2+ shops
    assert all(n >= 2 or ln.endswith('(under 2) |') for n, ln in zip(seen, rows))   # a term seen in under 2 shops is marked
    dec = (KDIR / 'decisions.md').read_text(encoding='utf-8')
    for rid in [r['id'] for r in rules_of(load_pack(MARKET))] + V1_RULES:
        assert '`%s`' % rid in dec, rid


# ---------------------------------------------------------------- shop rows (invented)
def R(i, t, cats, spec, desc=''):
    return {'id': str(i), 'title': t, 'categories': cats, 'spec': spec, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


ROWS = [
    R(1, 'Burghiu SDS-plus pentru beton 8x160 mm', [], {}),
    R(2, 'Burghiu SDS-max 18x540 mm', [], {}),
    R(3, 'Burghiu metal HSS 12 mm, coadă cilindrică', [], {'Diametru coada': '12 mm'}),
    R(4, 'Burghiu lemn 6 mm', [], {}),
    R(5, 'Set biți PH2 25 mm, prindere 1/4"', [], {}),
    R(6, 'Daltă SDS-max plată 400 mm', [], {}),
    R(7, 'Disc debitare metal 125x1 mm', [], {'Turatie maxima': '12250 rpm', 'Alezaj': '22,23 mm'}),
    R(8, 'Disc debitare inox 230x1.9x22.23 mm', [], {'Turatie maxima': '6600 rpm'}),
    R(9, 'Disc diamantat X-LOCK 125 x 22,23 mm', [], {}),
    R(10, 'Disc lamelar 115 mm granulatie 60', [], {}),
    R(11, 'Pânză fierăstrău circular 190x30 mm 48 dinți', [], {'Turatie maxima': '8000 rpm'}),
    R(12, 'Pânză circular pentru lemn 165x30 mm cu inel de reducție 20 mm', [], {}),
    R(13, 'Pânză fierăstrău circular 210x30 mm', [], {}),
    R(14, 'Acumulator Makita BL1850B 18V LXT 5.0Ah', [], {}),
    R(15, 'Acumulator Milwaukee M18 B5 5.0Ah', [], {}),
    R(16, 'Încărcător Makita DC18RC 14.4-18V LXT', [], {}),
    R(17, 'Mașină de găurit și înșurubat Makita DDF485Z 18V LXT, fără acumulator', [], {}),
    R(18, 'Acumulator 18V 2.0Ah', [], {}),
    R(19, 'Lamă multitool Starlock pentru lemn 32 mm', [], {}),
    R(20, 'Lamă multitool StarlockMax pentru metal', [], {}),
    R(21, 'Polizor unghiular 125 mm 1100 W', [], {}),
    R(22, 'Disc șlefuire cu arici 125 mm P80', [], {}),
    R(23, 'Pânză fierăstrău pendular T101B lemn', [], {}),
    R(24, 'Acumulator AMPShare ProCORE18V 4.0Ah', [], {}),
    R(25, 'Adaptor acumulator Makita LXT la Milwaukee M18', [], {}),
    # round 2 (AI answers of 15 real shops): wrong roles
    R(26, 'Flex 255.171 perie pentru aparat de spălat cu presiune', [], {}),
    R(27, 'Aspirator cu acumulator Makita DCL184Z 18V LXT, fără acumulator și încărcător', [], {}),
    R(28, 'Nivelă laser cu linii Bosch GCL 12V-50-22 CG, 1 x 2 Ah acumulator + încărcător', [], {}),
    R(29, 'Lampă de lucru cu acumulator Makita ML811 18 V, fără acumulator și încărcător', [], {}),
    R(30, 'Jachetă cu încălzire 10.8/18.0 V, fără acumulator și încărcător', [], {}),
    R(31, 'Încărcător auto cu 4 porturi USB pentru telefon mobil', [], {}),
    R(32, 'Dalta lemn 18 mm cu mâner de plastic', [], {}),
    R(33, 'Disc diamantat turbo pentru ceramica 115 X 1.2 X 22.2 MM', ['Panze circulare debitat materiale de constructii'], {}),
    R(34, '100×0.9×22.2-90NV0 Nmax=11400', ['Panze circulare debitat lemn'], {}),
    R(35, 'Discuri abrazive albe universale 225mm, gradatie 180, 5 buc', [], {}),
    R(36, 'Disc de fierăstrău circular HSS, 32 dinți, 20x3x5 mm, DIN 1837A', ['Discuri debitare metal'], {}),
    R(37, 'Incarcator rapid Milwaukee M18 DBSC 18V', [], {}),
    # missed titles
    R(38, 'Ferăstrău vertical Bosch Professional GST 750', [], {}),
    R(39, 'Pânză pentru ferăstrău vertical Bosch T 101 B', [], {}),
    R(40, 'Set de 10 foi abrazive Bosch C430', [], {}),
    R(41, 'Burghiu metal HSS-G CYL 10X133X87mm', [], {}),
    R(42, 'Dalta lata MAKITA P-16302, SDS - MAX, L=360mm', [], {}),
    R(43, 'Disc fibra vulcanica Bosch X-LOCK 115mm G80 115 x 22,23 mm', [], {}),
    R(44, 'Disc cu diamant pentru ceramica 250 x 25.4 mm', [], {}),
    R(45, 'Preducea 16 mm', [], {}),
    # out-of-scope roles (no rules: never a wrong in-scope role)
    R(46, 'Fierăstrău sabie 18V fără acumulator', [], {}),
    R(47, 'Set 2 pânze fierăstrău sabie pentru lemn 150 mm', [], {}),
    R(48, 'Pânză fierăstrău cu bandă pentru metale 1140 x 0,5 x 13 mm', [], {}),
    R(49, 'Carotă diamantată pentru gresie 68 mm, M14', [], {}),
    R(50, 'Carotă bimetal 32 mm', [], {}),
    R(51, 'Polizor drept 6 mm 400W', [], {}),
    R(52, 'Perie cupă din sârmă cu toroane 100 mm, M14', [], {}),
    R(53, 'Ciocan demolator SDS-max 1700W', [], {}),
    R(54, 'Cheie de impact 1/2" 18V fără perii', [], {}),
    # values
    R(55, 'Disc abraziv din fibră 180 mm granulație 60', [], {'Turatie maxima': '8.500 rot/min'}),
    R(56, 'Disc abraziv debitare inox 115×1.0x22.23mm, 13.300Rpm', [], {}),
    R(57, 'Disc abraziv pentru taierea metalului 125X1X22.2 mm', [], {'Viteza maxima de rotatie': '12230 rp/min'}),
    R(58, 'Panza circulara pentru lemn 350×1.8×30 56 dinti', [], {'Nr max de rotatii': '5400'}),
    R(59, 'Disc debitare metal 125x1x22,23 mm 12.250', [], {'Viteza periferica': '80 m/s'}),
    R(60, 'Disc debitare metal 125x1x22,23 mm', [], {'Turatie maxima': '12 250 rpm'}),
    # platforms
    R(61, 'Ciocan rotopercutor SDS-Plus 26 mm M18™ M18BLH-502X', [], {}),
    R(62, 'Acumulator Makita BL4040 40V max XGT 4.0Ah', [], {}),
    R(63, 'Fierastrau circular 165mm 40V LXT Makita HS012GD201', [], {}),
    R(64, 'Acumulator Einhell Power X-Change 18V 4.0Ah', [], {}),
    R(65, 'Acumulator Metabo LiHD 18V 5.5Ah CAS', [], {}),
    R(66, 'Mașină de găurit și înșurubat Bosch GSR 18V-55, fără acumulator', [], {}),
    R(67, 'Mașină de găurit și înșurubat Ingco 20V, fără acumulator', [], {'Platforma acumulator': 'Ingco P20S (20 V)'}),
    R(68, 'Burghiu SDS-Quick pentru lemn 6 mm', [], {}),
    R(69, 'Burghiu cu coadă con Morse MK2 14 mm', [], {}),
    # round 2 fit review: a missing key value never lets the other parts make a fit
    R(70, 'Disc abraziv de tăiere 125×1.2mm/230x2.0mm, alezaj 22,23 mm', [], {}),
    R(71, 'Disc debitare metal 125x1x22,23 mm', [], {}),
    R(72, 'Disc lamelar pentru slefuit 125 mm', [], {'Turatie maxima': '12200 rpm'}),
    R(73, 'Panza circulara pentru lemn 30 mm 24 dinti', [], {}),
    # round 3 review: an «ideal» or working speed range is not the maximum speed
    R(74, 'Disc lamelar frontal 125 mm zirconiu', [], {}, 'Tip produs: Disc lamelar frontal Diametru disc: 125 mm Viteza ideală de lucru: 6.000 – 7.000 rpm'),
    R(75, 'Disc lamelar pentru slefuit 125 x 22,23 mm', [], {}, 'Turație de lucru recomandată: 8000-10000 rpm.'),
    R(76, 'Disc abraziv debitare metal 125x1x22,23 mm', [], {}, 'Viteză maximă de lucru: 80 m/s Viteză maximă de rotație: 13300 rpm'),
    R(77, 'Disc lamelar cu alezaj 200x30x20 mm', [], {}, 'Viteză de lucru optimă pentru eficiență maximă. Diametru disc: 200 mm Viteză de lucru: 40 m/s Turație maximă: 3.850 rpm'),
]
WANT_ROLES = ['drill_bit', 'drill_bit', 'drill_bit', 'drill_bit', 'screwdriver_bit', 'sds_chisel', 'abrasive_disc', 'abrasive_disc', 'diamond_disc',
              'abrasive_disc', 'circular_saw_blade', 'circular_saw_blade', 'circular_saw_blade', 'tool_battery', 'tool_battery', 'tool_charger',
              'drill_driver', 'tool_battery', 'oscillating_blade', 'oscillating_blade', 'angle_grinder', 'sanding_disc', 'jigsaw_blade', 'tool_battery',
              'uncertain',
              'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'uncertain', 'diamond_disc', 'uncertain', 'sanding_disc',
              'uncertain', 'tool_charger',
              'jigsaw', 'jigsaw_blade', 'sanding_disc', 'drill_bit', 'sds_chisel', 'abrasive_disc', 'diamond_disc', 'drop',
              'reciprocating_saw', 'reciprocating_saw_blade', 'band_saw_blade', 'core_bit', 'hole_saw', 'straight_grinder', 'wire_brush',
              'demolition_hammer', 'impact_wrench',
              'abrasive_disc', 'abrasive_disc', 'abrasive_disc', 'circular_saw_blade', 'abrasive_disc', 'abrasive_disc',
              'rotary_hammer', 'tool_battery', 'circular_saw', 'tool_battery', 'tool_battery', 'drill_driver', 'drill_driver', 'drill_bit', 'drill_bit',
              'abrasive_disc', 'abrasive_disc', 'abrasive_disc', 'circular_saw_blade',
              'abrasive_disc', 'abrasive_disc', 'abrasive_disc', 'abrasive_disc']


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
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q') and a not in ('voltage_v', 'power_source')} for k, m in built[2].items()}
    assert sp['1'] == {'shank': 'sds_plus'} and sp['2'] == {'shank': 'sds_max'} and sp['6'] == {'shank': 'sds_max'}
    assert sp['3'] == {'shank': 'round', 'shank_mm': 12} and sp['4'] == {} and sp['5'] == {'shank': 'hex_1_4'}
    assert sp['7'] == {'disc_mm': 125, 'disc_max_rpm': 12250, 'grinder_mount': 'b22'}
    assert sp['8'] == {'disc_mm': 230, 'disc_max_rpm': 6600, 'grinder_mount': 'b22'}
    assert sp['9'] == {'disc_mm': 125, 'grinder_mount': 'x_lock'}   # X-LOCK and 22,23 on one page: the X-LOCK mount (refine)
    assert sp['10'] == {'disc_mm': 115}
    assert sp['11'] == {'blade_mm': 190, 'blade_bore': ['30'], 'blade_max_rpm': 8000}   # «48 dinți» is never a bore
    assert sp['12'] == {'blade_mm': 165, 'blade_bore': ['20', '30'], 'blade_rings': ['20'], 'rings_note': 'mentioned'}   # the reducing ring the page lists is one more bore
    assert sp['14'] == {'battery_platform': 'makita_lxt', 'battery_ah': 5} and sp['15'] == {'battery_platform': 'milwaukee_m18', 'battery_ah': 5}
    assert sp['16'] == {'battery_platform': 'makita_lxt'} and sp['17'] == {'battery_platform': 'makita_lxt'}
    assert sp['18'] == {'battery_ah': 2}   # «18V» alone is no platform
    assert sp['19'] == {'osc_interface': 'starlock'} and sp['20'] == {'osc_interface': 'starlock_max'}
    assert sp['24'] == {'battery_platform': 'bosch_pro_18v', 'battery_ah': 4}
    assert sp['21'] == {} and sp['22'] == {} and sp['23'] == {}   # never a value the page does not give


def test_round2_values(built):
    """round 2: a speed with a dot thousands separator is read only with a speed unit after it; the new spellings of shank and
    platforms; a model code or a value no maker page backs stays unknown"""
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q') and a not in ('voltage_v', 'power_source')} for k, m in built[2].items()}
    assert sp['41'] == {'shank': 'round'} and sp['42'] == {'shank': 'sds_max'}
    assert sp['43'] == {'disc_mm': 115, 'grinder_mount': 'x_lock'}
    assert sp['55'].get('disc_max_rpm') == 8500 and sp['56'].get('disc_max_rpm') == 13300 and sp['57'].get('disc_max_rpm') == 12230
    assert sp['58'].get('blade_max_rpm') == 5400
    assert 'disc_max_rpm' not in sp['59'] and 'disc_max_rpm' not in sp['60']   # no unit after «12.250»; a space separator; m/s
    assert sp['61'] == {'battery_platform': 'milwaukee_m18'}                    # «if it's M18™ it fits» (Milwaukee)
    assert sp['62'] == {'battery_platform': 'makita_xgt', 'battery_ah': 4}
    assert sp['63'] == {} and sp['66'] == {} and sp['67'] == {}                # «40V LXT» contradicts itself; a Bosch model code; Ingco P20S
    assert sp['64'] == {'battery_platform': 'einhell_pxc', 'battery_ah': 4} and sp['65'] == {'battery_platform': 'metabo_cas_18v', 'battery_ah': 5.5}
    assert sp['68'] == {} and sp['69'] == {}                                    # SDS-Quick and a Morse taper are no shank value


def test_round3_working_speed_is_no_maximum(built):
    """round 3 review: «Viteza ideală de lucru: 6.000 – 7.000 rpm» and a recommended working range are not the maximum speed of the disc
    (they blocked both grinder buyers); a maximum speed next to an m/s working speed is still read"""
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built[2].items()}
    assert 'disc_max_rpm' not in sp['74'] and 'disc_max_rpm' not in sp['75']
    assert sp['76'].get('disc_max_rpm') == 13300
    assert sp['77'].get('disc_max_rpm') == 3850                                # «de lucru optimă» with no speed after it is no working speed


def test_round3_missing_speed_is_unknown(pack):
    """lead decision 2026-12-11: a disc or blade page with no maximum speed gives an explicit UNKNOWN part (missing = unknown; a safety value)"""
    rs = {r['id']: r for r in rules_of(pack)}
    for rid in ('disc_speed_missing', 'blade_speed_missing'):
        assert [c['lvl'] for c in rs[rid]['cases']] == ['unknown'], rid


def test_round3_power_source_and_port_applies(pack, built):
    """round 3 review: battery_platform is a port of cordless tools (and batteries and chargers): a corded tool is not «missing» it;
    shank_mm is a port of round-shank bits only (an SDS or hex shank has no round diameter)"""
    pa = pack['port_applies']
    tools = next(r for r in rules_of(pack) if r['id'] == 'tool_platform')['roles']
    assert pa['battery_platform'] == {t: {'power_source': 'cordless'} for t in tools}
    assert pa['shank_mm'] == {'drill_bit': {'shank': 'round'}}
    assert 'power_source' in pack['port_optional']
    ps = {k: _val(m['sp'].get('power_source')) for k, m in built[2].items()}
    assert ps['17'] == 'cordless' and ps['66'] == 'cordless' and ps['63'] == 'cordless' and ps['21'] == 'corded'
    assert ps['38'] is None and ps['61'] is None                                # no power word (a model code says nothing)
    for t, want in [('Ciocan rotopercutor SDS-Plus 800 W, 2.8 J', 'corded'), ('Bormasina cu percutie 230 V, 750W', 'corded'),
                    ('Polizor unghiular pneumatic 125 mm', 'corded'), ('Polizor unghiular fără fir 20V, fără acumulator', 'cordless'),
                    ('Polizor unghiular fără cablu de alimentare Bosch EasyCut&Grind', 'cordless'), ('Masina de gaurit 18V 500W', None),
                    ('Fierastrau circular cu acumulator 18 V, cablu de alimentare inclus', None)]:
        row = R(900, t, [], {})
        sp = map_attrs.map_all([row], pack, {'900': 'drill_driver'})[0]['900']['sp']
        assert _val(sp.get('power_source')) == want, t


def test_round3_role_vetoes(pack):
    """round 3 review: garden tools, pumps, sprayers, a laser level, heated-clothing packs, loose cells, a concrete vibrator and an impact
    wrench are no tool battery; a tool or a dust part is no oscillating blade; a hand multitool, sanding sheets and a heat-gun kit are no
    multitool; an extension for core bits is no drill bit. The AI category map gave most of them: the vetoes of the mapped role apply"""
    rr = pack['role_rules']
    cases = [
        ('tool_battery', 'Nivela Laser Profesionala 16V, laser verde 360°, 0-35 m, 1H + 2V', 'uncertain'),
        ('tool_battery', 'Sapa electrica motocultor 48v cu 2 acumulatori 8AH', 'uncertain'),
        ('tool_battery', 'Pompa butoi cu acumulator 12V 2.0Ah', 'uncertain'),
        ('tool_battery', 'Pompa de stropit 12L cu acumulator 12V 8Ah', 'uncertain'),
        ('tool_battery', 'Pachet scule acumulatori foarfeca de gard 10.8V / 2.0Ah, lame 200 / 120 mm', 'uncertain'),
        ('tool_battery', 'Acumulator extern pentru haine încălzite 12V', 'uncertain'),
        ('tool_battery', 'Acumulator reincarcabil cu varf LI-Ion 3,7V 8800mAh', 'uncertain'),
        ('tool_battery', 'Acumulator 1608M00C43, 3.7 V, 1.0 Ah, pentru telemetru', 'uncertain'),
        ('tool_battery', 'Acumulator pentru drujba electrica, 40 V, 4 Ah', 'uncertain'),
        ('tool_battery', 'Vibrator pentru beton XGT 40Vmax, 1,2 m, livrat cu un acumulator 4,0Ah', 'uncertain'),
        ('tool_battery', 'Cheie de strans cu impact cu acumulatori 18V/3Ah, 180 Nm', 'impact_wrench'),
        ('tool_battery', 'Acumulator 18V 4.0Ah', 'tool_battery'),
        ('tool_battery', 'Acumulator LXT BL1850B 18V 5.0Ah', 'tool_battery'),
        ('oscillating_blade', 'Sculă multifuncțională StarlockMax GOP 55-36', 'multitool'),
        ('oscillating_blade', 'Accesoriu de aspirare a prafului pentru scule multifuncționale', 'uncertain'),
        ('oscillating_blade', 'Accesoriu cu fir STA1700, atasament pentru multifunctionala', 'uncertain'),
        ('oscillating_blade', 'Pânză multitool Starlock BIM 20TPI 10x30 mm', 'oscillating_blade'),
        ('multitool', 'Unealta multifunctionala 16 in 1 DWHT71844-9', 'uncertain'),
        ('multitool', 'Set șmirghel 80 mm pentru unealtă multifuncțională, 20 bucăți', 'uncertain'),
        ('multitool', 'Set pistol de aer cald și unealtă multifuncțională 20V cu acumulatori 2Ah și 4Ah', 'uncertain'),
        ('multitool', 'Unealtă multifuncțională oscilantă 300W + accesorii', 'multitool'),
        ('drill_bit', 'Prelungitor pentru burghie coroana 450 mm, maner SDS+', 'uncertain'),
    ]
    for role, title, want in cases:
        row = R(901, title, ['Categorie test'], {})
        got = classify_role.classify_row(row, rr, {'categorie test': role})[0]
        assert got == want, (role, title, got)


HOSTS = json.loads((KDIR / 'hosts.json').read_text(encoding='utf-8'))['hosts']
DRILL, SDSP = 'Mașină de găurit cu mandrină de 13 mm', 'Ciocan rotopercutor SDS-plus'
GR125, GRX = 'Polizor unghiular 125 mm, 11000 rot/min, prindere clasică', 'Polizor unghiular X-LOCK 125 mm, 11500 rot/min'
SAW190, SAW165 = 'Fierăstrău circular 190 mm, ax 30 mm, 5000 rot/min', 'Fierăstrău circular 165 mm, ax 20 mm, 5000 rot/min'
LXT, M18, OSC = 'Acumulatori Makita LXT 18V', 'Acumulatori Milwaukee M18', 'Unealtă oscilantă StarlockPlus'
EXPECT = [   # (row id, host, extra buyer values, level, slot that decides or None)
    ('1', SDSP, {}, 'fits', None),
    ('1', {}, {'tool_holder': 'sds_max'}, 'block', 'shank'),        # SDS-plus bit in an SDS-max hammer
    ('2', SDSP, {}, 'block', 'shank'),
    ('1', DRILL, {}, 'warn', 'shank'),                              # an SDS bit in a jaw chuck: a warning only
    ('3', DRILL, {}, 'fits', None),                                 # a round 12 mm shank in a 13 mm chuck
    ('3', DRILL, {'chuck_max_mm': 10}, 'block', 'chuck'),
    ('3', SDSP, {}, 'block', 'shank'),                              # a round shank needs a chuck, not the SDS-plus holder
    ('5', {}, {'tool_holder': 'hex_1_4'}, 'fits', None),
    ('5', DRILL, {}, 'unknown', 'shank'),                           # hex in a jaw chuck: the maker says not for all chucks
    ('5', SDSP, {}, 'block', 'shank'),
    ('6', SDSP, {}, 'block', 'shank'),
    ('4', DRILL, {}, 'unknown', 'shank'),                           # no shank on the page: an explicit unknown part (bit_shank_unknown)
    ('7', GR125, {}, 'fits', None),
    ('7', GRX, {}, 'block', 'mount'),                               # a 22,23 mm disc on an X-LOCK grinder
    ('7', GR125, {'disc_mm': 115}, 'block', 'disc'),                # a 125 mm disc on a 115 mm grinder
    ('8', GR125, {}, 'block', 'disc'),
    ('8', {}, {'disc_mm': 230, 'grinder_rpm': 8500, 'grinder_mount': 'b22'}, 'block', 'disc_rpm'),   # 6600 rpm disc on an 8500 rpm grinder
    ('9', GR125, {}, 'unknown', 'disc_rpm'),                        # a 125 mm X-LOCK disc on a classic grinder (no speed on the page)
    ('9', GRX, {}, 'unknown', 'disc_rpm'),
    ('10', GR125, {}, 'unknown', 'mount'),                          # a 115 mm flap disc with no bore on the page
    ('56', GR125, {}, 'warn', 'disc_small'),                        # a 115 mm disc on a 125 mm grinder
    ('11', SAW190, {}, 'fits', None),
    ('11', SAW165, {}, 'block', 'blade'),
    ('11', {}, {'blade_mm': 190, 'blade_bore': '30', 'saw_rpm': 9000}, 'block', 'blade_rpm'),
    ('11', {}, {'blade_mm': 190, 'blade_bore': '20'}, 'block', 'bore'),
    ('12', SAW165, {}, 'unknown', 'blade_rpm'),                     # 30 mm bore with a 20 mm ring on a 20 mm arbor (no speed on the page)
    ('13', SAW190, {}, 'block', 'blade'),
    ('14', LXT, {}, 'warn', 'platform_note'),                       # a 5,0 Ah LXT battery: only tools with the star
    ('14', M18, {}, 'block', 'platform'),
    ('15', M18, {}, 'fits', None),
    ('15', LXT, {}, 'block', 'platform'),
    ('16', LXT, {}, 'fits', None),
    ('17', LXT, {}, 'fits', None),
    ('17', M18, {}, 'block', 'platform'),
    ('18', LXT, {}, 'unknown', 'platform'),                         # «18V» alone: never fits a platform
    ('24', LXT, {}, 'block', 'platform'),
    ('24', {}, {'battery_platform': 'bosch_pro_18v'}, 'fits', None),
    ('19', OSC, {}, 'fits', None),                                  # a Starlock blade on a StarlockPlus tool
    ('20', OSC, {}, 'unknown', 'osc'),                              # a StarlockMax blade on a StarlockPlus tool: not proven, never fits
    ('7', {}, {}, 'unknown', None),                                 # empty host
    ('37', M18, {}, 'fits', None),
    ('61', M18, {}, 'fits', None),
    ('61', LXT, {}, 'block', 'platform'),
    ('62', LXT, {}, 'block', 'platform'),                           # an XGT 40V battery is not an LXT battery
    ('62', {}, {'battery_platform': 'makita_xgt'}, 'fits', None),
    ('63', LXT, {}, 'unknown', None),                               # no platform read: the tool rule does not apply
    ('66', {}, {'battery_platform': 'bosch_pro_18v'}, 'unknown', 'platform'),   # no platform read: tool_platform says «Nu știm»
    ('64', LXT, {}, 'block', 'platform'),
    ('56', {}, {'disc_mm': 115, 'grinder_rpm': 12000, 'grinder_mount': 'b22'}, 'fits', None),
    ('56', {}, {'disc_mm': 115, 'grinder_rpm': 14000, 'grinder_mount': 'b22'}, 'block', 'disc_rpm'),
    ('35', GR125, {}, 'unknown', None),                             # a wall-sander disc: no disc port asked
    ('46', LXT, {}, 'unknown', None),                               # out-of-scope roles: never a fit
    ('49', GR125, {}, 'unknown', None),
    ('70', GR125, {}, 'unknown', 'disc'),                           # two sizes on one page: the mount alone never fits
    ('71', GR125, {}, 'unknown', 'disc_rpm'),                       # no speed on the page: unknown (lead decision 2026-12-11), never a fit
    ('75', GR125, {}, 'unknown', 'disc_rpm'),                       # a working speed range is no maximum speed: unknown, never a block
    ('76', GR125, {}, 'fits', None),
    ('76', {}, {'disc_mm': 125, 'grinder_rpm': 14000, 'grinder_mount': 'b22'}, 'block', 'disc_rpm'),
    ('72', GR125, {}, 'unknown', 'mount'),                          # no bore or X-LOCK on the page: never fits
    ('73', SAW190, {}, 'unknown', 'blade'),                         # no blade diameter: never fits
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
        empty = run.evaluate(p, [{'u': url[r['id']], 'host': {}} for r in ROWS if roles[r['id']] not in ('uncertain', 'drop')])
        assert not [x for x in empty if x['lvl'] == 'block']   # an empty host never blocks


# ---------------------------------------------------------------- error classes of 2026-12-31 (invented rows)
ERR_ROWS = [
    R(901, 'Dalta plata SDS-plus 250 mm', [], {}),
    R(902, 'Burghiu SDS-plus pentru beton 6x110 mm', [], {}),
    R(903, 'Dalta ingusta HEX 28 mm x 400 mm pentru ciocan demolator', [], {}),
    R(904, 'Burghiu metal HSS DIN 338 4 mm', [], {}),
    R(905, 'Burghiu HSS 8 mm', [], {'Suport pentru scule': 'în formă de hexagon'}),
    R(906, 'Burghiu HSS 9 mm', [], {'Sistem prindere': 'Cilindrica'}),
    R(907, 'Carota diamantata pentru polizor unghiular M14, 35 mm', [], {}),
    R(908, 'Carota diamantata pentru beton 68 mm', [], {}),
    R(909, 'Panza circulara 185 x 30 mm 36 dinti', [], {}, 'Pachetul contine 3 inele de reductie pentru gauri de 16 mm, 20 mm si 25.4 mm.'),
    R(910, 'Panza circulara 185 x 30 mm 40 dinti', [], {}, 'Potrivita pentru diverse axe datorita inelelor de reductie incluse.'),
    R(911, 'Panza circulara 185 x 30 mm 24 dinti', [], {}, 'Inelele de reductie 20 mm nu sunt incluse.'),
    R(912, 'Disc diamantat continuu 125x2x25.4 mm ceramica', [], {}),
    R(913, 'Incarcator 6 porturi Milwaukee M1418 C6', [], {}, 'Sistem compatibil M14™ si M18™.'),
    R(914, 'Masina de gaurit cu acumulator Bosch Professional GSR 18V-90', [], {}),
    R(915, 'Masina de gaurit cu acumulator Bosch GSB 18V', [], {}),
    R(916, 'Burghiu lemn elicoidal HEX 28x400x330', [], {}),
]
ERR_EXPECT = [   # (row, host, level, slot or None)
    ('901', {'tool_holder': 'jaw_chuck'}, 'block', 'action'),
    ('902', {'tool_holder': 'jaw_chuck'}, 'warn', 'shank'),
    ('903', {'tool_holder': 'sds_plus'}, 'block', 'shank'),
    ('903', {'tool_holder': 'jaw_chuck'}, 'block', 'shank'),
    ('904', {'tool_holder': 'sds_plus'}, 'block', 'shank'),
    ('905', {'tool_holder': 'sds_plus'}, 'block', 'shank'),
    ('905', {'tool_holder': 'hex_1_4'}, 'unknown', 'shank'),
    ('906', {'tool_holder': 'sds_plus'}, 'block', 'shank'),
    ('907', {'grinder_mount': 'x_lock'}, 'block', 'mount'),
    ('907', {'grinder_mount': 'b22', 'grinder_rpm': 11000}, 'unknown', 'disc_rpm'),
    ('908', {'grinder_mount': 'b22'}, 'unknown', 'mount'),
    ('909', {'blade_bore': '20', 'blade_mm': 190}, None, 'bore:fits'),
    ('909', {'blade_bore': '30', 'blade_mm': 190}, None, 'bore:fits'),
    ('909', {'blade_bore': '10', 'blade_mm': 190}, 'block', 'bore'),
    ('910', {'blade_bore': '20', 'blade_mm': 190}, None, 'bore:unknown'),
    ('910', {'blade_bore': '30', 'blade_mm': 190}, None, 'bore:fits'),
    ('911', {'blade_bore': '20', 'blade_mm': 190}, 'block', 'bore'),
    ('912', {'grinder_mount': 'b22', 'disc_mm': 125}, 'block', 'mount'),
    ('913', {'battery_platform': 'milwaukee_m12'}, 'block', 'platform'),
    ('914', {'battery_platform': 'makita_lxt'}, 'block', 'platform'),
    ('915', {'battery_platform': 'makita_lxt'}, 'unknown', 'platform'),
    ('916', {'tool_holder': 'jaw_chuck'}, 'unknown', 'shank'),   # «HEX 28x400» on a drill bit is its diameter
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_error_classes_of_20261231(pack):
    from portmatch.engine import bundle, run
    roles, why, _, _ = classify_role.classify_all(ERR_ROWS, pack)
    mapped, _ = map_attrs.map_all(ERR_ROWS, pack, roles)
    assert roles['901'] == roles['903'] == 'sds_chisel' and roles['907'] == 'core_bit'
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ERR_ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ERR_ROWS}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[i], 'host': h} for i, h, _, _ in ERR_EXPECT])
    bad = []
    for (i, h, lvl, slot), r in zip(ERR_EXPECT, res):
        name, _, part = (slot or '').partition(':')
        ok = (lvl is None or r['lvl'] == lvl) and any(x['slot'] == name and x['lvl'] == (part or lvl) for x in r['parts'])
        if not ok:
            bad.append((i, h, r['lvl'], [(x['slot'], x['lvl']) for x in r['parts']]))
    assert not bad, bad
