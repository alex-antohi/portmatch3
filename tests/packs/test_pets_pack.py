"""The pets market pack (knowledge/pets: collars, harnesses, leashes, clothes, carriers, round 1): it loads, it validates, every rule
has a v3 kind, a basis and an evidence id; a rule that can block cites two independent domains; every role is in the catalogue and in
the scope; the shop words map to ports; the nine known false fits are stopped; and the engine gives the expected verdicts on invented
rows."""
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

MARKET = 'pets'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}   # the kinds engine.js interprets (RULE_KINDS.md)
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
ROLES = {'dog_collar', 'cat_collar', 'harness', 'retractable_leash', 'leash', 'pet_clothes', 'pet_carrier', 'dog_crate', 'muzzle',
         'litter_box', 'pet_door'}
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


REFERENCE_HOSTS = {urlparse(q['url']).netloc for q in evidence().values()}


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
    assert type_roles(pack) == ROLES


def test_files_are_json_and_lf():
    files = [f for f in KDIR.rglob('*') if f.is_file()] + [Path(__file__)]
    assert len(files) > 30
    for f in files:
        b = f.read_bytes()
        assert b'\r\n' not in b, f
        if f.suffix == '.json':
            json.loads(b.decode('utf-8'))


def test_only_reference_sources_or_test_domains():
    """a link is a source of the evidence file (maker pages); a shop page would be an invented *.example.test host"""
    for f in KDIR.rglob('*'):
        if f.is_file():
            for host in re.findall(r'https?://([^/"\s)]+)', f.read_text(encoding='utf-8')):
                assert host.endswith('.example.test') or host in REFERENCE_HOSTS, (f.name, host)


# ---------------------------------------------------------------- rules: kind, basis, evidence
def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids)) and len(ids) >= 8
    for r in rules_of(pack):
        assert r['kind'] in KINDS and r.get('basis') in BASES and r.get('slot'), r['id']
        assert set(r.get('roles') or []) <= type_roles(pack), r['id']
    assert set(pack['engine']['main_slots']) <= {r['slot'] for r in rules_of(pack)}
    assert len(fit_ports(pack)) >= 4


def _can_block(r):
    if r['basis'] not in CAN_BLOCK:
        return False
    if r['kind'] == 'table':
        return any(c['lvl'] == 'block' for c in r['cases'])
    return r.get('out_lvl') != 'warn'


def test_only_the_three_measured_rules_can_block(pack):
    """the design table: collar neck, harness chest (both tagged) and the leash maker load limit"""
    assert {r['id'] for r in rules_of(pack) if _can_block(r)} == {'collar_neck', 'harness_chest', 'leash_kg'}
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
        if _can_block(r):
            assert len({urlparse(ev[i]['url']).netloc for i in r['evidence_ids']}) >= 2, r['id']
            assert (r.get('src') or {}).get('text'), r['id']


def test_messages_follow_the_label_words(pack):
    for r in rules_of(pack):
        m = r.get('msgs') or {}
        warn = r['basis'] in ('practice', 'premise') or r.get('out_lvl') == 'warn'
        for k in ('below', 'above', 'tol_lo', 'tol_hi'):
            if k in m:
                assert m[k].startswith('Atenție:' if warn or k.startswith('tol') else 'Nu se potrivește:'), (r['id'], k)
        for k in ('ok', 'fits'):
            if k in m:
                assert m[k].startswith('Se potrivește:') and 'nu știm' not in m[k].lower(), (r['id'], k)
        for k in ('missing_prod', 'missing_host'):
            if k in m:
                assert m[k].startswith('Nu știm:'), (r['id'], k)
        for c in r.get('cases') or []:
            want = {'block': 'Nu se potrivește:', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}[c['lvl']]
            assert c['msg'].startswith(want), (r['id'], c['msg'])


# ---------------------------------------------------------------- ports: unit or enum, labels
def test_no_port_without_a_unit_or_an_enum(pack):
    syn = pack['attr_synonyms']
    for a, e in syn.items():
        assert e['type'] in ('number', 'range', 'enum', 'bool'), a
        assert set(e.get('roles') or []) <= type_roles(pack), a
        for rx in e.get('re') or []:
            re.compile(rx)
        for rxs in (e.get('enum') or {}).values():
            for rx in rxs:
                re.compile(rx)
    ports = {p['key']: p for p in pack['ports']}
    for p in ports.values():
        assert p['kind'] in ('numeric', 'enum', 'range', 'bool'), p['key']
        assert p['kind'] != 'numeric' or p.get('unit'), p['key']
        assert p.get('label_ro'), p['key']
    labels = pack['engine']['labels']
    for a in set(SP_RE.findall(json.dumps(rules_of(pack)))):
        assert a in syn and a in ports, a
    for s in host_slots(pack):
        assert s in ports, 'buyer slot %s has no port (label, unit)' % s
        assert ports[s]['kind'] != 'enum' or s in labels, s


def test_every_attr_has_a_romanian_label(pack):
    keys = {p['key'] for p in pack['ports']} | set(pack['attr_synonyms'])
    for product in (False, True):
        lab = attr_labels(pack, product=product)
        assert sorted(k for k in keys if not lab.get(k)) == []
    jsonschema.validate(jl(paths.pack_dir(MARKET) / 'attr_labels.json'), jl(paths.SCHEMA / 'pack_attr_labels.schema.json'))


def test_buyer_slots(pack):
    slots = make_config.infer_slots(pack)
    assert set(slots) == host_slots(pack) == {'species', 'neck_cm', 'chest_cm', 'back_cm', 'weight_kg'}
    for n, s in slots.items():
        assert not s['label'].lower().startswith(n.replace('_', ' ')), n
    assert slots['species']['type'] == 'select' and slots['neck_cm']['type'] == 'number'


# ---------------------------------------------------------------- roles
def test_roles_are_in_the_catalogue_and_the_scope(pack):
    cat = set(load_roles())
    sc = in_scope(pack)
    jsonschema.validate(pack['scope'], jl(paths.SCHEMA / 'pack_scope.schema.json'))
    rr = pack['role_rules']
    used = {x['role'] for k in ('categories', 'title') for x in rr[k]} | type_roles(pack) | set(pack['type_roles'].values()) | set(pack['role_labels'])
    assert used <= cat, sorted(used - cat)
    assert sc == type_roles(pack)
    assert {r for _, rs in pack['groups'] for r in rs} == sc
    re.compile(rr['drop'])
    for part in ('categories', 'title', 'veto', 'suspect'):
        for x in rr[part]:
            re.compile(x['re'])
            if x.get('unless'):
                re.compile(x['unless'])


def test_hosts_use_rule_slots(pack):
    h = jl(KDIR / 'hosts.json')
    slots = host_slots(pack)
    assert set(h['slots_of_the_market']) == slots
    for name, host in h['hosts'].items():
        assert host and set(host) <= slots, name
        assert len(h['host_sources'].get(name) or []) >= 2, name


def test_rounds_pair_slots_and_research_files(pack):
    r = jl(KDIR / 'rounds.json')
    assert r['market'] == MARKET and r['thresholds']['max_false_allows'] == 0 and r['rounds'] == []
    doc = jl(KDIR / 'pair_slots.json')
    jsonschema.validate(doc, jl(paths.SCHEMA / 'pair_slots.schema.json'))
    assert doc['market'] == MARKET
    assert jl(paths.pack_dir(MARKET) / 'known_gaps.json') and jl(paths.pack_dir(MARKET) / 'open_questions.json')
    terms = (KDIR / 'terms.md').read_text(encoding='utf-8')
    assert len([ln for ln in terms.splitlines() if ln.startswith('| ') and not ln.startswith('| term')]) >= 40
    dec = (KDIR / 'decisions.md').read_text(encoding='utf-8')
    for rl in rules_of(pack):
        assert '`%s`' % rl['id'] in dec, rl['id']


# ---------------------------------------------------------------- shop rows (invented)
def R(i, t, spec=None, desc='', cats=()):
    return {'id': str(i), 'title': t, 'categories': list(cats), 'spec': spec or {}, 'desc': desc,
            'url': 'https://shop.example.test/produs/p%s/' % i}


def _val(v):
    return v['v'] if isinstance(v, dict) and 'v' in v else v


def _build(rows, pack):
    roles, why, _, _ = classify_role.classify_all(rows, pack)
    mapped, _ = map_attrs.map_all(rows, pack, roles)
    sp = {k: {a: _val(v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in mapped.items()}
    return roles, why, mapped, sp


def _rng(sp, a):
    v = sp.get(a)
    return (v['lo'], v['hi']) if v else None


DROPPED = [
    ('antiparasitic collar', 'Zgarda antiparazitara pentru caini 70 cm'),
    ('flea collar', 'Zgarda impotriva purice si capuse 38 cm'),
    ('repellent collar', 'Zgarda cu actiune repelenta pentru caini'),
    ('calming collar', 'Zgarda calmanta pentru pisici'),
    ('dermatologic collar', 'Zgarda Dermatologica pentru caini, 75 cm (>10 kg)'),
    ('pipettes', 'Pipete antiparazitare caini 10-20 kg'),
    ('GPS collar', 'Zgarda cu GPS pentru caini'),
    ('training collar', 'Zgarda electrica pentru dresaj caini'),
    ('anti bark collar', 'Zgarda anti latrat reglabila'),
    ('name tag', 'Medalion pentru zgarda, os, rosu'),
    ('name tag 2', 'Adresier metalic pentru zgarda'),
    ('litter', 'Nisip pentru litiera silicat 8 L'),
    ('litter 2', 'Asternut igienic pentru litiera pisici'),
    ('litter deodorant', 'Odorizant litiera lavanda'),
    ('litter spare', 'Filtru de carbune pentru litiera'),
    ('litter scoop', 'Lopatica pentru litiera'),
    ('litter bags', 'Pungi igienice pentru litiera'),
    ('bird cage', 'Colivie pentru papagali'),
    ('rodent cage', 'Cusca pentru hamsteri cu accesorii'),
    ('rodent harness', 'Ham si lesa pentru rozatoare'),
    ('spare tape', 'Banda de schimb pentru lesa retractabila M'),
    ('toy', 'Jucarie minge pentru caini'),
    ('bed', 'Culcus pentru pisici gri'),
    ('bed 2', 'Perna pentru caini 80 cm'),
    ('food with the word ham', 'Brit Care Mini Grain Free With Ham 2 kg'),
    ('treat', 'Recompense Ham for Puppies 100 g'),
    ('treat bag', 'Geanta pentru recompense caini'),
    ('car seat cover', 'Husa de protectie scaun auto pentru caini'),
    ('car belt', 'Centura de siguranta auto pentru caini'),
    ('car belt lead', 'Lesa Centura de Siguranta auto'),
    ('groomer apron', 'Halat de frizerie canina pentru dama'),
    ('clothes for people', "Liz'N Bibi Hanorac unisex"),
    ('grooming table lead', 'Lesa pentru Masa de Toaletaj'),
    ('dog house', 'Cusca pentru caine din lemn pentru exterior'),
    ('crate accessory', 'Husa pentru cusca de transport'),
    ('dog shoes', 'Botosei pentru caini set 4'),
]


@pytest.mark.parametrize('what,title', DROPPED, ids=[w for w, _ in DROPPED])
def test_drop_list(pack, what, title):
    roles, _, _, _ = classify_role.classify_all([R(1, title)], pack)
    assert roles['1'] not in ROLES, (title, roles['1'])


ROLE_ROWS = [
    ('Zgarda nylon reglabila pentru caini 22-35cm / 10mm', 'dog_collar'),
    ('Zgarda reglabila pentru pisici 1cm x 31cm', 'cat_collar'),
    ('Zgarda pentru caini si pisici 30 cm', 'dog_collar'),
    ('Zgarda pentru caini cu Adresier si Clopotel', 'dog_collar'),
    ('Set zgarda si lesa pentru caini', 'dog_collar'),
    ('Ham pentru caini, marime s: 42-60 cm/15 mm', 'harness'),
    ('Ham si lesa pentru pisici, 27-45 cm/10 mm, 1.20 m', 'harness'),
    ('Lesa retractabila classic, marime m: 8 m/pana la 20 kg', 'retractable_leash'),
    ('Flexi Classic Tape L, 50 kg 8 m Negru', 'retractable_leash'),
    ('Lesa din piele 120 cm', 'leash'),
    ('Pulover pentru caini, marime xs: 30 cm', 'pet_clothes'),
    ('Haina cu Ham pentru caini Marime S 33cm', 'pet_clothes'),
    ('Cusca de transport pentru pisici, 32 x 31 x 48 cm/pana la 6 kg', 'pet_carrier'),
    ('Geanta transport caini si pisici, max. 10 kg, 28 x 47 x 28 cm', 'pet_carrier'),
    ('Cusca kennel pentru caini, metal', 'dog_crate'),
    ('Cusca Metalica Pliabila M', 'dog_crate'),
    ('Botnita nylon XS-S 14-28 cm', 'muzzle'),
    ('Litiera pentru pisici cu capac', 'litter_box'),
    ('Usa magnetica pentru caini si pisici', 'pet_door'),
]


def test_shop_rows_roles(pack):
    roles, _, _, _ = classify_role.classify_all([R(i, t) for i, (t, _) in enumerate(ROLE_ROWS)], pack)
    assert [(t, roles[str(i)]) for i, (t, _) in enumerate(ROLE_ROWS)] == ROLE_ROWS


# ---------------------------------------------------------------- the nine false fits of the design
def test_ff1_one_number_on_a_collar_is_no_neck_range(pack):
    _, _, _, sp = _build([R(1, 'Zgarda lant pentru caini 60 cm'), R(2, 'Zgarda piele pentru caini 55 cm/2.5 mm')], pack)
    for k, n in (('1', 60), ('2', 55)):
        assert 'neck_cm' not in sp[k] and 'girth_cm' not in sp[k] and sp[k]['single_len_cm'] == n, sp[k]


@pytest.mark.parametrize('title,girth,single', [
    ('Zgarda Nylon pentru caini 22-35cm / 10mm', (22, 35), None),
    ('Zgarda pentru caini dimensiune L0: 37/1.2 cm', None, None),
    ('Zgarda semistrangulare pentru caini 60cm / 2.5mm', None, 60),
    ('Zgarda lant pentru caini 2,5 x 45 cm', None, 45),
    ('Zgarda pentru caini 2.5cm x 48-73 cm', (48, 73), None),
    ('Zgarda din piele pentru caini 3.0/62 cm', None, 62),
])
def test_ff2_a_width_is_never_a_girth(pack, title, girth, single):
    _, _, _, sp = _build([R(1, title)], pack)
    assert _rng(sp['1'], 'girth_cm') == girth and 'neck_cm' not in sp['1'], sp['1']
    if single:
        assert sp['1']['single_len_cm'] == single, sp['1']


def test_ff3_untagged_range_is_not_a_chest(pack):
    _, _, _, sp = _build([R(1, 'Ham pentru caini 42-60 cm/15 mm'), R(2, 'Pulover pentru caini 42-60 cm')], pack)
    assert 'chest_cm' not in sp['1'] and _rng(sp['1'], 'girth_cm') == (42, 60)
    assert 'chest_cm' not in sp['2'] and 'girth_cm' not in sp['2']


def test_ff4_several_sizes_on_one_page_are_unknown(pack):
    rows = [R(1, 'Lesa retractabila pentru caini', {}, 'S maxim 12 kg; M maxim 20 kg'),
            R(2, 'Ham pentru caini', {}, 'S = circumferinta piept 39-50 cm | M = circumferinta piept 50-60 cm'),
            R(3, 'Ham pentru caini', {}, 'Circumferinta gatului: S 30-34 cm, M 35-40 cm'),
            R(4, 'Haina pentru caini', {}, 'M =lungime spate 30cm | L =lungime spate 35cm'),
            R(5, 'Lesa retractabila pentru caini, marime S: 12 kg / M: 20 kg'),
            R(6, 'Zgarda pentru caini', {'Circumferinta': '30-40 cm, 40-50 cm'})]
    _, _, _, sp = _build(rows, pack)
    assert 'max_dog_kg' not in sp['1'] and 'chest_cm' not in sp['2'] and 'neck_cm' not in sp['3']
    assert 'back_cm' not in sp['4'] and 'max_dog_kg' not in sp['5'] and 'girth_cm' not in sp['6']


def test_ff6_a_carrier_outer_size_is_never_inner_space(pack):
    rule = next(r for r in rules_of(pack) if r['id'] == 'carrier_dims')
    assert all(c['lvl'] == 'unknown' for c in rule['cases'])


def test_ff7_a_belt_or_a_lead_length_is_no_girth(pack):
    rows = [R(1, 'Ham pentru caini cu lesa 120-200 cm'), R(2, 'Zgarda pentru caini, lungime 35-42 cm'),
            R(3, 'Ham pentru caini', {}, 'Lungime lesa: 120 cm. Lungime 40-60 cm'),
            R(4, 'Zgarda pentru caini', {}, 'Latime 2 cm, lungime 35 cm - 42 cm')]
    _, _, _, sp = _build(rows, pack)
    for k in sp:
        assert not {'neck_cm', 'chest_cm', 'girth_cm'} & set(sp[k]), (k, sp[k])


def test_ff9_leash_length_parcel_weight_and_inches(pack):
    rows = [R(1, 'Lesa retractabila pentru caini 8 m'), R(2, 'Ham pentru caini', {}, 'Greutate: 2,1 kg'),
            R(3, 'Zgarda pentru caini 14-20 inch'), R(4, 'Geanta transport pisici', {}, 'Greutate: 2,1 kg')]
    _, _, _, sp = _build(rows, pack)
    assert 'max_dog_kg' not in sp['1'] and 'dog_kg' not in sp['2'] and 'carrier_max_kg' not in sp['4']
    assert not {'neck_cm', 'girth_cm', 'single_len_cm'} & set(sp['3'])


# ---------------------------------------------------------------- values
def test_values_are_read(pack):
    rows = [R(1, 'Zgarda pentru caini', {}, 'CIRCUMFERINTA GAT: MIN 34 CM – MAX 47 CM'),
            R(2, 'Ham pentru caini', {}, 'Circumferinţa la nivelul pieptului intre 38 – 56 cm. Circumferinta gatului intre 34 si 52 cm'),
            R(3, 'Ham pentru caini', {}, 'Circuferinta piept: 51 – 67 cm'),
            R(4, 'Lesa retractabila pentru caini, marime m: 8 m/pana la 20 kg'),
            R(5, 'Flexi Classic L, 50 kg 8 m'),
            R(6, 'Ham pentru caini 40 - 80kg, marime 3'),
            R(7, 'Pulover pentru caini, marime xs: 30 cm'),
            R(8, 'Haina pentru caini Marime S (L=36cm)'),
            R(9, 'Haina pentru caini', {}, 'Marimea M Lungime Spate 45cm'),
            R(10, 'Cusca de transport caini, 32 x 31 x 48 cm/pana la 6 kg'),
            R(11, 'Ham Julius pentru caini, marime xl: 71 - 96/50 mm'),
            R(12, 'Ham pentru pisici', {'Categoria': 'Pisici'}),
            R(13, 'Ham pentru caini si pisici')]
    _, _, _, sp = _build(rows, pack)
    assert _rng(sp['1'], 'neck_cm') == (34, 47)
    assert _rng(sp['2'], 'chest_cm') == (38, 56) and _rng(sp['2'], 'neck_cm') == (34, 52)
    assert _rng(sp['3'], 'chest_cm') == (51, 67)
    assert sp['4']['max_dog_kg'] == 20 and sp['5']['max_dog_kg'] == 50
    assert _rng(sp['6'], 'dog_kg') == (40, 80)
    assert sp['7']['back_cm'] == 30 and sp['8']['back_cm'] == 36 and sp['9']['back_cm'] == 45
    assert sp['10']['carrier_max_kg'] == 6 and (sp['10']['carrier_l_cm'], sp['10']['carrier_w_cm'], sp['10']['carrier_h_cm']) == (32, 31, 48)
    assert _rng(sp['11'], 'girth_cm') == (71, 96)
    assert sp['12']['species'] == 'cat' and 'species' not in sp['13']


# ---------------------------------------------------------------- engine verdicts
ROWS = [
    R(1, 'Zgarda pentru caini', {}, 'Circumferinta gat: 30-40 cm'),
    R(2, 'Zgarda pentru caini 30-40 cm'),
    R(3, 'Zgarda pentru caini 45 cm'),
    R(4, 'Zgarda pentru caini'),
    R(5, 'Ham pentru caini', {}, 'Circumferinta piept: 40-50 cm'),
    R(6, 'Ham pentru caini 40-50 cm'),
    R(7, 'Ham pentru caini 5-8 kg'),
    R(8, 'Ham pentru caini marime M'),
    R(9, 'Lesa retractabila pentru caini pana la 12 kg'),
    R(10, 'Lesa retractabila pentru caini'),
    R(11, 'Pulover pentru caini', {}, 'Circumferinta piept: 40-50 cm. Lungime spate: 35 cm'),
    R(12, 'Pulover pentru caini, marime xs: 35 cm'),
    R(13, 'Cusca de transport caini, 32 x 31 x 48 cm/pana la 6 kg'),
    R(14, 'Lesa din piele 120 cm'),
    R(15, 'Ham pentru pisici', {}, 'Circumferinta piept: 30-50 cm'),
    R(16, 'Ham pentru caini', {}, 'Circumferinta piept: 40-50 cm. Circumferinta gat: 25-30 cm'),
]
DOG = {'species': 'dog', 'neck_cm': 35, 'chest_cm': 45, 'weight_kg': 6, 'back_cm': 35}
EXPECT = [   # (row id, buyer, level, the slot that decides or None)
    ('1', DOG, 'fits', None),
    ('1', {'neck_cm': 45}, 'block', 'neck'),
    ('1', {'neck_cm': 41}, 'warn', 'neck'),             # inside the assumed 2 cm band
    ('1', {'weight_kg': 6}, 'unknown', 'neck'),
    ('2', {'neck_cm': 35}, 'fits', None),
    ('2', {'neck_cm': 50}, 'warn', 'neck'),
    ('3', {'neck_cm': 50}, 'warn', 'neck'),
    ('3', {'neck_cm': 35}, 'unknown', 'neck'),          # one number on a collar is never a fit
    ('4', DOG, 'unknown', 'neck'),
    ('5', DOG, 'fits', None),
    ('5', {'chest_cm': 70}, 'block', 'chest'),
    ('6', DOG, 'warn', 'chest'),                        # untagged: at most a warning
    ('6', {'chest_cm': 70}, 'warn', 'chest'),
    ('7', DOG, 'unknown', 'chest'),                     # ff5: the weight inside the range never lifts an unknown girth
    ('8', DOG, 'unknown', 'chest'),
    ('9', DOG, 'fits', None),
    ('9', {'weight_kg': 25}, 'block', 'leash'),
    ('9', {'neck_cm': 30}, 'unknown', 'leash'),
    ('10', DOG, 'unknown', 'leash'),
    ('11', DOG, 'fits', None),
    ('11', dict(DOG, back_cm=45), 'warn', 'back'),
    ('11', {'back_cm': 35}, 'unknown', 'chest'),        # one back length is never a fit alone
    ('12', DOG, 'unknown', 'chest'),
    ('13', DOG, 'unknown', None),
    ('13', {'weight_kg': 25}, 'warn', None),
    ('14', DOG, 'unknown', None),                       # an ordinary lead has no port
    ('15', DOG, 'warn', 'species'),                     # ff7: a cat product for a dog buyer
    ('16', DOG, 'warn', 'harness_neck'),
    ('16', {'neck_cm': 28}, 'unknown', 'chest'),        # the neck of a harness never makes a fit by itself
]


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts_on_shop_rows(pack):
    from portmatch.engine import bundle, run
    roles, why, mapped, _ = _build(ROWS, pack)
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': h} for rid, h, _, _ in EXPECT])
        bad = [(rid, h, lvl, r['lvl'], r.get('msg')) for (rid, h, lvl, _), r in zip(EXPECT, res) if r['lvl'] != lvl]
        assert not bad, bad


def test_ff4_size_table_with_no_space_before_cm(pack):
    """one page, one sentence, several sizes, units glued to the numbers and new lines between rows"""
    rows = [R(1, 'Ham pentru caini', {}, 'M =lungime spate 30cm,circumferinta piept 45-50cm,circumferinta gat 30-34cm L =lungime spate 35cm,circumferinta piept 50-55cm'),
            R(2, 'Vesta pentru caini', {}, 'Marimea S: circumferința pieptului 40-50cm, greutate 5-9kg\nMarimea M: circumferința pieptului 50-60cm, greutate 9-14kg'),
            R(3, 'Haina pentru caini', {}, 'S= lungime spate 18-20cm; circumferinta piept 30-32cm\nM= lungime spate 24-26cm; circumferinta piept 36-38cm'),
            R(4, 'Ham pentru caini', {}, 'M- circumferinta gat intre 38cm-40cm piept 48cm-50cm L- circumferinta gat intre 40cm-44cm piept 50cm-54cm')]
    _, _, _, sp = _build(rows, pack)
    for k in sp:
        assert not {'chest_cm', 'neck_cm', 'back_cm', 'dog_kg'} & set(sp[k]), (k, sp[k])


def test_title_value_stays_with_a_size_table_on_the_page(pack):
    """the title names one size and its range: another size's row on the page does not remove it"""
    rows = [R(1, 'Zgarda pentru caini M 30-40 cm', {}, 'S 20-30 cm\nM 30-40 cm\nL 40-50 cm'),
            R(2, 'Lesa retractabila pentru caini pana la 20 kg', {}, 'S: max 12 kg; M: max 20 kg')]
    _, _, _, sp = _build(rows, pack)
    assert _rng(sp['1'], 'girth_cm') == (30, 40) and sp['2']['max_dog_kg'] == 20


def test_drop_accessories_and_supplements(pack):
    rows = [R(1, 'Flasher pentru zgarda cainilor'), R(2, 'Zgarda pentru disconfort articular, supliment pentru caini'), R(3, 'Lesa cu zgarda reglabila 1.2m')]
    roles, _, _, _ = classify_role.classify_all(rows, pack)
    assert roles['1'] not in ROLES and roles['2'] not in ROLES and roles['3'] == 'leash'


def test_roles_with_the_brand_first_and_commas(pack):
    want = [('BRAND Power Rosu, Marime 1, Ham Caine 23-30kg', 'harness'), ('BRAND Blue Mountains, Zgarda Pentru Caini, Marime L 51-66cm', 'dog_collar'),
            ('BRAND Kitty, litiera pisici, 27x9x37 cm', 'litter_box'), ('BRAND 3 Role, pungi litiera pisici, 10buc', 'drop'),
            ('BRAND 5L | Nisip Silicat Alb pentru Litiera', 'drop'), ('BRAND Snake Chain, Zgarda Metalica Pentru Caini, 50cm', 'dog_collar'),
            ('Cusca pentru Caini din plastic Kenny 89x60x60cm', 'pet_carrier'),
            ('Pilou Deodorant pentru litiera, 750 g', 'drop'), ('Scafa Mica pentru Litiera', 'drop'), ('Marca Culcus pentru cusca, 53x36x2 cm', 'drop'),
            ('Set accesorii pentru cusca de transport', 'drop'), ('Multibox pentru lesa flexi, 5 x 7 cm', 'drop'), ('Amortizor de soc pentru lese', 'drop'),
            ('Sistem de iluminare pentru lese Flexi', 'drop'), ('Led pentru Lese Flexi Negru 7 cm', 'drop'), ('Cos Transport Caini sau Pisici pe Bicicleta, 35x49x55cm', 'pet_carrier')]
    roles, _, _, _ = classify_role.classify_all([R(i, t) for i, (t, _) in enumerate(want)], pack)
    assert [(t, roles[str(i)]) for i, (t, _) in enumerate(want)] == want


def test_two_neck_ranges_on_one_page_are_unknown(pack):
    two = 'CIRCUMFERINTA GAT: MIN 44 CM – MAX 55 CM; MIN 46 CM – MAX 58 CM;'
    one = 'CIRCUMFERINTA GAT: MIN 44 CM – MAX 55 CM; MIN 44 CM – MAX 55 CM;'
    for desc, want in ((two, None), (one, 44.0)):
        sp = map_attrs.map_row({'id': 'n', 'title': 'Zgarda caine, piele, 3 cm', 'desc': desc, 'spec': {}}, 'dog_collar', pack['attr_synonyms'])[0]
        assert (sp.get('neck_cm') or {}).get('lo') == want


def test_back_length_from_a_size_table_line_does_not_fight_the_title(pack):
    row = {'id': 'b', 'title': 'Haina caine, Lungime Spate 21cm', 'desc': 'Marimea S: L = 36 cm, C = 50 cm', 'spec': {}}
    assert map_attrs.map_row(row, 'pet_clothes', pack['attr_synonyms'])[0]['back_cm'] == 21.0


def test_carrier_sides_with_a_multiplication_sign(pack):
    sp = map_attrs.map_row({'id': 'c', 'title': 'Cusca transport 92 × 63 × 70 cm', 'desc': '', 'spec': {}}, 'pet_carrier', pack['attr_synonyms'])[0]
    assert (sp['carrier_l_cm'], sp['carrier_w_cm'], sp['carrier_h_cm']) == (92.0, 63.0, 70.0)


def test_a_title_range_is_not_a_girth_when_the_page_calls_it_the_collar_length(pack):
    row = {'id': 'l', 'title': 'Zgarda caine, piele, 3 cm, 60 – 65 cm', 'desc': 'Lungime zgarda: 60 – 65 cm | Latime zgarda: 3 cm', 'spec': {}}
    assert not map_attrs.map_row(row, 'dog_collar', pack['attr_synonyms'])[0].get('girth_cm')
