"""The craft market pack (knowledge/craft: beads and jewelry findings, knitting yarn): it loads, every rule has a v3 kind, a basis and an
evidence id; a rule that can block cites two independent domains (one a maker or a standard body); the research files are in the goal
format; the «AxB mm» hole (an oval or slot hole) is read by its smaller side; and the engine gives the expected verdicts on invented rows
(shop.example.test) for every rule."""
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
from portmatch.packs import load_pack

MARKET = 'craft'
KDIR = paths.KNOWLEDGE / MARKET
KINDS = {'table', 'range_fit', 'requires', 'enum_fit'}
BASES = {'physical', 'standard', 'safety', 'identity', 'list', 'practice', 'premise'}
CAN_BLOCK = {'physical', 'standard', 'safety', 'identity', 'list'}
MAKERS_OR_STANDARDS = {'www.miyuki-beads.co.jp', 'softflexcompany.com', 'craftyarncouncil.com'}   # bead maker, beading wire maker, yarn standards body
RETAILER_GUIDES = {'www.perlesandco.co.uk', 'www.firemountaingems.com', 'www.gr8beads.com', 'artbeads.com'}
V1_RULES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 364, 365, 366, 367, 368, 369, 392, 395, 401, 429, 436, 507, 508, 522, 523, 524,
            525, 526, 527]   # the 34 graph rules of the v1 pack (pack/rules.json)
EYE_RULES = {'cord_clasp', 'clasp_cord', 'wire_clasp', 'elastic_clasp', 'jump_ring_wire', 'cord_end_cord'}   # kept physical: as warn they gave false allows
SYN = load_pack(MARKET)['attr_synonyms']


@pytest.fixture(scope='module')
def pack():
    return load_pack(MARKET)


def jl(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def rules_of(pack):
    return pack['engine']['rules']


def evidence():
    return {q['id']: q for q in jl(KDIR / 'evidence' / (MARKET + '.json'))['quotes']}


def _can_block(r):
    if r['basis'] not in CAN_BLOCK:
        return False
    if r['kind'] == 'table':
        return any(c['lvl'] == 'block' for c in r['cases'])
    return r.get('out_lvl') in (None, 'block')


# ---------------------------------------------------------------- loads, files
def test_loads_and_index_schema(pack):
    jsonschema.validate(jl(paths.pack_dir(MARKET) / '_index.json'), jl(paths.SCHEMA / 'pack_index.schema.json'))
    files = jl(paths.pack_dir(MARKET) / '_index.json')['entries']['engine']['entries']['rules']['files']
    assert sorted(files) == sorted(f.name for f in (paths.pack_dir(MARKET) / 'engine' / 'rules').glob('*.json'))   # every rule file is loaded
    assert len(rules_of(pack)) == len(files) >= 8


def test_files_are_json_and_lf():
    files = [f for f in KDIR.rglob('*') if f.is_file()] + [Path(__file__)]
    for f in files:
        b = f.read_bytes()
        assert b'\r\n' not in b, f
        if f.suffix == '.json':
            json.loads(b.decode('utf-8'))


def test_only_reference_sources_or_test_domains():
    """a link is a maker, a standard body or a retailer guide; a shop page would be an invented *.example.test host"""
    for f in KDIR.rglob('*'):
        if f.is_file():
            for host in re.findall(r'https?://([^/"\s)]+)', f.read_text(encoding='utf-8')):
                assert host.endswith('.example.test') or host in MAKERS_OR_STANDARDS | RETAILER_GUIDES, (f.name, host)


# ---------------------------------------------------------------- rules: kind, basis, evidence
def test_rules_kind_basis_unique(pack):
    ids = [r['id'] for r in rules_of(pack)]
    assert len(ids) == len(set(ids))
    for r in rules_of(pack):
        assert r['kind'] in KINDS, r['id']
        assert r.get('basis') in BASES, r['id']
        assert r.get('slot'), r['id']


def test_no_block_on_practice_or_premise(pack):
    for r in rules_of(pack):
        if r['basis'] in ('practice', 'premise'):
            assert r.get('out_lvl') in (None, 'warn') and all(c['lvl'] != 'block' for c in r.get('cases') or []), r['id']
    assert {r['id'] for r in rules_of(pack) if r['basis'] == 'physical'} >= EYE_RULES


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
        assert 'example.test' not in e['url'], e['id']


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


def test_tolerances_are_assumed_or_quoted(pack):
    ev = evidence()
    for r in rules_of(pack):
        t = r.get('tolerance')
        if t:
            assert t['source'] == 'assumed' or t['source'] in ev, r['id']


def test_messages_follow_the_label_words(pack):
    for r in rules_of(pack):
        m = r.get('msgs') or {}
        for k in ('below', 'above'):
            if k in m:
                start = 'Atenție:' if r['basis'] in ('practice', 'premise') or r.get('out_lvl') == 'warn' else 'Nu se potrivește:'
                assert m[k].startswith(start), (r['id'], k)
        for k in ('tol_lo', 'tol_hi'):
            if k in m:
                assert m[k].startswith('Atenție:'), (r['id'], k)
        if 'ok' in m:
            assert m['ok'].startswith('Se potrivește:'), r['id']
        for k in ('missing_prod', 'missing_host', 'unknown'):
            if k in m:
                assert m[k].startswith('Nu știm:'), (r['id'], k)
        for c in r.get('cases') or []:
            want = {'block': 'Nu se potrivește', 'warn': 'Atenție:', 'unknown': 'Nu știm:', 'fits': 'Se potrivește:'}[c['lvl']]
            assert c['msg'].startswith(want), r['id']


# ---------------------------------------------------------------- research files
def test_research_files():
    r = jl(KDIR / 'rounds.json')
    assert r['thresholds']['max_false_allows'] == 0
    jsonschema.validate(jl(KDIR / 'pair_slots.json'), jl(paths.SCHEMA / 'pair_slots.schema.json'))
    gaps, qs = jl(paths.pack_dir(MARKET) / 'known_gaps.json'), jl(paths.pack_dir(MARKET) / 'open_questions.json')
    assert gaps and qs
    terms = (KDIR / 'terms.md').read_text(encoding='utf-8')
    rows = [ln for ln in terms.splitlines() if ln.startswith('| ') and not ln.startswith('| term') and not ln.startswith('|---')]
    assert len(rows) >= 40
    seen = [int(m.group(1)) for ln in rows for m in [re.search(r'\|\s*(\d+)\s*\|\s*$', ln)] if m]
    assert len(seen) == len(rows) and sum(1 for n in seen if n >= 2) >= 40   # the «seen in» column: shops whose build shows the term
    dec = (KDIR / 'decisions.md').read_text(encoding='utf-8')
    for rid in [r['id'] for r in rules_of(load_pack(MARKET))]:
        assert '`%s`' % rid in dec, rid
    for n in V1_RULES:
        assert re.search(r'\| %d \|' % n, dec), n
    assert 'closed 2026-12-11' in dec and 'nu știm' not in dec.split('## Open principles')[-1].lower()   # M6 is closed (jump_ring_wire gives fits)


# ---------------------------------------------------------------- the «AxB mm» hole (review craft round 1)
def sp(title, role, spec=None, desc=''):
    return map_attrs.map_row({'id': '1', 'title': title, 'desc': desc, 'spec': spec or {}}, role, SYN)[0]


def test_an_oval_hole_is_never_read_as_its_larger_side():
    s = sp('Margele sticla ovale 12 mm', 'bead', {'Orificii': '10.5x4mm'})
    assert 'hole_mm' not in s
    assert (s['hole_slot']['lo'], s['hole_slot']['hi']) == (4.0, 10.5)
    s = sp('Margele sticla ovale 12 mm', 'bead', {'Orificii': '3.5x6 mm'})
    assert 'hole_mm' not in s and (s['hole_slot']['lo'], s['hole_slot']['hi']) == (3.5, 6.0)
    s = sp('Pandantiv otel', 'pendant', {'Orificii': '7x7mm'})
    assert (s['hole_slot']['lo'], s['hole_slot']['hi']) == (7.0, 7.0)


def test_hole_key_values_that_are_not_one_hole():
    assert sp('Cristale patrate 8 mm', 'bead', {'Orificii': '1.2~1.5mm'})['hole_range'] == {'lo': 1.2, 'hi': 1.5, 'q': '1.2~1.5mm'}
    for v in ('0.8mm 1', '3 cm', '1.6mm si 2.5mm', '8x5mm si 3x2mm', 'fara orificiu'):
        s = sp('Margele sticla', 'bead', {'Orificii': v})
        assert not ({'hole_mm', 'hole_slot'} & set(s)), v
    assert sp('Margele sticla', 'bead', {'Orificii': '1'})['hole_mm']['mm'] == 1.0
    assert sp('Margele sticla', 'bead', {'Orificii': '0.8 mm'})['hole_mm']['mm'] == 0.8
    assert sp('Margele sticla', 'bead', {'Orificii': 'cca. 1,5 mm'})['hole_mm']['mm'] == 1.5


def test_a_slot_is_read_only_under_a_hole_key():
    assert 'hole_slot' not in sp('Sirag hematit dreptunghi cu doua orificii 6x2mm', 'bead')   # the bead size, not the hole
    assert 'hole_slot' not in sp('Link oval argint cu 2 gauri 7.5x15mm', 'connector')
    assert 'hole_slot' not in sp('Pandantiv sidef, semigaurit', 'pendant', {'Orificii': '5x1 mm'})   # half-drilled: no through hole


# ---------------------------------------------------------------- finished jewelry, pins and loom bands (review craft round 2)
def test_finished_jewelry_pins_and_loom_bands_are_not_thin_roles(pack):
    rr = pack['role_rules']
    role = lambda t, cats=None: classify_role.classify_row(R(1, t, cats=cats), rr)[0]
    thin = {'cord', 'elastic_cord', 'beading_wire', 'headpin', 'jump_ring', 'flat_cord'}
    assert role('Bratara elastica cu cristale, rosu, interior 5.5cm - x1', ['Martisoare', 'Bratari gata de purtat']) == 'finished_jewelry'
    assert role('Bratara elastica cu cristale, rosu, interior 5.5cm - x1') == 'finished_jewelry'
    assert role('Brățară elastică cu cristale metalice') == 'finished_jewelry'
    assert role('Bratara reglabila din snur cerat') not in thin
    for t in ('Ace gamalie cu cap de sticla 0,6 x 43 mm', 'Ace cu gămălie de sticlă, diverse culori', 'Set ace cu gamalie, fine, 30x0.60 mm',
              'Ace de gamalie cu cap de sticla 30 x 0.6 mm', 'Bolduri cu gamalie mici'):
        assert role(t) == 'sewing_pin', t
    for t in ('Set 1000 benzi elastice culori inchise', 'Set benzi elastice (500 buc si accesorii)'):
        assert role(t) == 'loom_band', t
    assert role('Baza placaj rotunda pentru crosetat cu 24 orificii pe margine 10cm') == 'knitting_accessory'
    assert role('Elastic transparent 0,8 mm, 10 m') == 'elastic_cord' and role('Ace cu cap plat 0,7 x 50 mm, 50 buc') == 'headpin'

def test_a_cord_or_elastic_with_a_width_is_flat(pack):
    """a page that states a width («lățime 10 mm») describes a flat cord or band: its thickness is no diameter (principle M3: unknown)"""
    rr = pack['role_rules']
    row = R(1, 'Snur piele naturala 10*2,5mm', desc='Aproximativ: latime 10 mm, grosime 2.5 mm', cats=['Mercerie', 'Snur piele'])
    assert classify_role.classify_row(row, rr)[0] == 'flat_cord'
    assert classify_role.classify_row(R(2, 'Elastic standard, latime 5 mm, lungime 10 m, alb'), rr)[0] == 'flat_cord'
    assert classify_role.classify_row(R(3, 'Elastic alb', desc='Elastic, lățime 5 mm.'), rr)[0] == 'flat_cord'
    assert classify_role.classify_row(R(4, 'Snur cerat 1 mm, 10 m', desc='Grosime 1 mm.'), rr)[0] == 'cord'


def test_a_crystal_size_or_width_is_never_a_cord_or_wire_diameter():
    desc = 'Bratara cu cristale, elastica, dimensiune cristal: 1.9mm, latime 2mm, diametru interior 5.5cm.'
    assert 'diameter_mm' not in sp('Elastic cu cristale', 'elastic_cord', desc=desc)
    assert 'diameter_mm' not in sp('Elastic transparent', 'elastic_cord', desc='Elastic plat, lățime 2mm.')
    assert 'diameter_mm' not in sp('Elastic transparent', 'elastic_cord', desc='Potrivit pentru mărgele de 4 mm.')
    assert 'diameter_mm' not in sp('Sarma siliconata', 'beading_wire', desc='Pentru perle de 6 mm.')
    assert 'thickness_mm' not in sp('Snur cerat', 'cord', desc='Potrivit pentru margele de 3 mm.')
    assert sp('Elastic transparent', 'elastic_cord', desc='Elastic 0,8 mm, pentru margele de 4 mm.')['diameter_mm']['mm'] == 0.8
    assert sp('Elastic transparent 0,8 mm', 'elastic_cord')['diameter_mm']['mm'] == 0.8
    assert sp('Sarma pentru margele 0,38 mm, 10 m', 'beading_wire')['diameter_mm']['mm'] == 0.38   # «pentru mărgele» names the use, the figure is the wire


# ---------------------------------------------------------------- size lists, closed rings, finished cords, other roles (review craft round 3)
def test_a_list_of_sizes_is_a_variant_choice_never_the_first_size():
    """«Dimensiune: 0,12mm ; 0,15mm ; ... 1 mm»: the buyer picks one size; the page states no one diameter (unknown, never the first)"""
    assert 'diameter_mm' not in sp('Guta elastica 100M', 'elastic_cord', desc='Dimensiune: 0,12mm ; 0,15mm ; 0,50 mm; 0,60 mm; 0,80 mm; 1 mm.')
    assert 'thickness_mm' not in sp('Guta fixa', 'cord', desc='Dimensiune: 0,2 mm; 0,3 mm; 0,35 mm; 0,40 mm; 0,90 mm; 1 cm.')
    assert 'diameter_mm' not in sp('Sarma siliconata', 'beading_wire', desc='Grosimi: 0.38mm / 0.45mm / 0.6mm.')
    assert 'headpin_d' not in sp('Ace cu cap', 'headpin', desc='Grosime: 0,5 mm, 0,6 mm, 0,7 mm.')
    assert sp('Guta elastica 0,8 mm', 'elastic_cord', desc='Elastic transparent, rola 10 m.')['diameter_mm']['mm'] == 0.8   # one size is read


def test_closed_rings_finished_cords_and_other_roles(pack):
    rr = pack['role_rules']
    role = lambda t, cats=None, desc='': classify_role.classify_row(R(1, t, desc=desc, cats=cats), rr)[0]
    for t in ('Zale sudate aplatizate argintiu - 30 buc, 8 mm, grosime 1mm', 'Zale din sudate inox de 4 mm, grosime 1.2 mm, 20 buc',
              'Zale sudate (intregi) 6 mm, 100 buc', 'Zale închise, argint 925, grosime 1 mm, diametrul 5 mm', 'Zale argint 925, sudate, 5.8mm - x10'):
        assert role(t, ['Zale']) == 'closed_ring', t                         # a closed ring cannot be threaded through a closed clasp eye
    for t in ('Zale simple nesudate, otel inoxidabil 304, 6x0.8mm 50 buc', 'Zale argintiu inchis, 6 mm, 1 mm grosime, 100 buc'):
        assert role(t, ['Zale']) == 'jump_ring', t                           # «nesudate» = open; «argintiu închis» = dark silver
    for t, c in (('Ata cerata neagra, 1.5mm, cu inchizatoare, 45cm 1 buc', ['Snur']),
                 ('Fir siliconat galben, pentru coliere cu inchizatoare, 48 cm, grosime 1 mm', ['Fir siliconat']),
                 ('Snur lucios cu inchizatoare si lantisor, 1.5 mm, 45 cm', ['Snur'])):
        assert role(t, c) == 'finished_cord', t
    assert role('Snur cerat 1.5 mm, 10 m', ['Snur']) == 'cord'
    for t in ('Cataramă metalică 25 mm interior', 'Inel carabină 50 mm', 'Închizătoare geantă/poșetă, 39×54 mm',
              'Închizătoare decorativă pentru genți și accesorii 10 mm', 'Carabină rotativă 20 mm'):
        assert role(t, ['Inchizatori metalice']) == 'bag_hardware', t
    assert role('Carabină trifoi', ['Inchizatori metalice'], desc='Carabină pentru genți și brelocuri.') == 'bag_hardware'
    assert role('Carabina argintie 12 mm, 10 buc', ['Inchizatori metalice']) == 'jewelry_clasp'
    assert role('Ramă portofel 8×8,5 cm', ['Baze de bijuterii']) == 'bag_hardware'
    assert role('Inele breloc chei 20mm', ['Pandantive']) == 'bag_hardware'
    assert role('Crimp Beads Rondelle – Oțel 316, 2×1,5 mm', ['Inchizatori si accesorii']) == 'crimp_end'
    assert role('Capete de Fir Bead Tips – Oțel 304, 6×4 mm', ['Inchizatori si accesorii']) == 'finding'
    assert role('Tortițe Franceze cu Buclă Orizontală – Oțel 316, 15×16 mm', ['Inchizatori si accesorii']) == 'earring_hook'
    assert role('Terminatie lant otel inoxidabil 304, 10x3x0.5mm 1 buc', ['Accesorii']) == 'chain'
    assert role('Inchizatoare magnetica pt piele, interior 4 mm, 1 buc', ['Inchizatori']) == 'cord_end'   # a tube for leather: a cord end
    assert role('Inchizatoare lobster 12 mm', ['Inchizatori']) == 'jewelry_clasp'


def test_a_locket_inside_is_no_hole():
    assert 'hole_mm' not in sp('Pandantiv cutiuta gravata', 'pendant', desc='Medalion care se deschide, diametru interior 10 mm.')
    assert sp('Pandantiv inima', 'pendant', desc='Diametru interior 3 mm.')['hole_mm']['mm'] == 3.0


# ---------------------------------------------------------------- shop rows (invented) and engine verdicts
def R(i, t, spec=None, desc='', cats=None):
    return {'id': str(i), 'title': t, 'categories': cats or [], 'spec': spec or {}, 'desc': desc, 'url': 'https://shop.example.test/produs/p%d/' % i}


ROWS = [
    R(1, 'Margele sticla rotunde 8 mm, gaura 1 mm, 50 buc'),
    R(2, 'Margele sticla cehe 6 mm, 30 buc'),
    R(3, 'Margele piatra semipretioasa ametist 6 mm, sir', desc='Pietre naturale, gaura 0,8 - 1 mm.'),
    R(4, 'Margele sticla ovale 12 mm', {'Orificii': '10.5x4mm'}),
    R(5, 'Perle semigaurite 8 mm, 10 buc'),
    R(6, 'Snur cerat 1 mm, 10 m'),
    R(7, 'Snur bumbac cerat, 10 m'),
    R(8, 'Snur piele plat 4x1 mm, 1 m'),
    R(9, 'Sarma siliconata 0,38 mm, 10 m'),
    R(10, 'Sarma siliconata aurie, 10 m'),
    R(11, 'Elastic transparent 0,8 mm, 10 m'),
    R(12, 'Elastic transparent, 10 m'),
    R(13, 'Ace cu cap plat 0,7 x 50 mm, 50 buc'),
    R(14, 'Ace cu cap rotund, 50 buc'),
    R(15, 'Inchizatoare tip lobster 12 mm, dimensiune ochi 2 mm'),
    R(16, 'Inchizatoare toggle argintie'),
    R(17, 'Zale argintii 6 mm, grosime 0,8 mm, 100 buc'),
    R(18, 'Zale aurii 6 mm, diametru interior 4 mm, 100 buc'),
    R(19, 'Crimp tub argintiu 2 mm, diametru interior 1,3 mm, 100 buc'),
    R(20, 'Crimp tub auriu, 100 buc'),
    R(21, 'Capete snur pentru snur de 2 mm, 10 buc'),
    R(22, 'Capete de snur argintii, 10 buc'),
    R(23, 'Fir tricotat lana merinos 100 g, andrele 4-5 mm, croseta 4-5 mm'),
    R(24, 'Fir de tricotat 100% lana, 100 g, 200 m, andrele 3,5 mm'),
    R(25, 'Fir 100% bumbac, 50 g, 125 m, croseta 3 mm'),
    R(26, 'Fir 50% acril 50% lana 100 g 250 m'),
    R(27, 'Margele lemn 10 mm, nu au gaura, 20 buc'),
    R(28, 'Margele Toho 8/0, gaura 1 mm'),
    R(29, 'Pandantiv inima argintiu, gaura 2,5 mm'),
    R(30, 'Zale argintii 6 mm, grosime 0,8 mm, diametru interior 4 mm, 100 buc'),
    R(31, 'Bratara elastica cu cristale, rosu, interior 5.5cm - x1', desc='Bratara cu cristale, elastica, dimensiune cristal: 1.9mm, latime 2mm, '
      'diametru interior 5.5cm.', cats=['Martisoare', 'Bratari gata de purtat']),
    R(32, 'Capete snur pentru snur de 3 mm, 10 buc'),
    R(33, 'Inchizatoare magnetica pt piele, interior 4 mm, 1 buc', cats=['Inchizatori']),
    R(34, 'Zale sudate 6 mm, grosime 1 mm, 100 buc', cats=['Zale']),
    R(35, 'Ata cerata neagra, 1.5mm, cu inchizatoare, 45cm 1 buc', cats=['Snur']),
    R(36, 'Guta elastica 100M', desc='Dimensiune: 0,12mm ; 0,15mm ; 0,50 mm; 0,60 mm; 0,80 mm; 1 mm.', cats=['Elastic']),
    R(37, 'Ace cu bumb, 30x0.6mm, bumb 1.8mm, 50 buc'),
    R(38, 'Inchizatoare magnetica tub, gaura 5 mm, 1 buc', cats=['Inchizatori']),
]
WANT_ROLES = ['bead', 'bead', 'bead', 'bead', 'bead', 'cord', 'cord', 'flat_cord', 'beading_wire', 'beading_wire', 'elastic_cord',
              'elastic_cord', 'headpin', 'headpin', 'jewelry_clasp', 'jewelry_clasp', 'jump_ring', 'jump_ring', 'crimp_end', 'crimp_end',
              'cord_end', 'cord_end', 'knitting_yarn', 'knitting_yarn', 'knitting_yarn', 'knitting_yarn', 'bead', 'seed_bead', 'pendant', 'jump_ring',
              'finished_jewelry', 'cord_end', 'cord_end', 'closed_ring', 'finished_cord', 'elastic_cord',
              'headpin', 'jewelry_clasp']

EXPECT = [   # (row id, buyer, level, rule that decides or None)
    ('5', {'cord_mm': 1.0}, 'block', 'not_strung'),
    ('27', {'wire_mm': 0.5}, 'block', 'not_strung'),
    ('1', {'cord_mm': 0.6}, 'fits', None),
    ('1', {'cord_mm': 0.9}, 'warn', 'bead_cord'),
    ('1', {'cord_mm': 1.2}, 'block', 'bead_cord'),
    ('28', {'cord_mm': 1.2}, 'block', 'bead_cord'),
    ('29', {'cord_mm': 2.0}, 'fits', None),
    ('1', {'wire_mm': 0.38}, 'fits', None),
    ('1', {'wire_mm': 1.2}, 'block', 'bead_wire'),
    ('2', {'cord_mm': 1.0}, 'unknown', 'bead_gap'),
    ('2', {'wire_mm': 0.5}, 'unknown', 'bead_gap_wire'),
    ('3', {'cord_mm': 0.6}, 'fits', None),
    ('3', {'cord_mm': 0.9}, 'warn', 'bead_cord_range'),
    ('3', {'cord_mm': 1.2}, 'block', 'bead_cord_range'),
    ('3', {'wire_mm': 0.5}, 'fits', None),
    ('3', {'wire_mm': 1.2}, 'block', 'bead_wire_range'),
    ('4', {'cord_mm': 3.0}, 'fits', None),
    ('4', {'cord_mm': 5.0}, 'block', 'bead_cord_slot'),                     # thinner than the long side, thicker than the short side
    ('4', {'wire_mm': 0.5}, 'fits', None),
    ('4', {'wire_mm': 5.0}, 'block', 'bead_wire_slot'),
    ('6', {'hole_mm': 2.0}, 'fits', None),
    ('6', {'hole_mm': 0.8}, 'block', 'cord_hole'),
    ('7', {'hole_mm': 2.0}, 'unknown', 'hole_gap_cord'),
    ('8', {'hole_mm': 2.0}, 'unknown', 'flat_cord_hole'),
    ('9', {'hole_mm': 0.8}, 'fits', None),
    ('9', {'hole_mm': 0.3}, 'block', 'wire_hole'),
    ('10', {'hole_mm': 0.8}, 'unknown', 'hole_gap_wire'),
    ('11', {'hole_mm': 2.0}, 'fits', None),
    ('11', {'hole_mm': 0.6}, 'block', 'elastic_hole'),
    ('12', {'hole_mm': 2.0}, 'unknown', 'hole_gap_elastic'),
    ('13', {'hole_mm': 0.8}, 'fits', None),
    ('13', {'hole_mm': 0.5}, 'block', 'headpin_hole'),
    ('14', {'hole_mm': 1.0}, 'unknown', 'hole_gap_headpin'),
    ('6', {'attach_id_mm': 2.0}, 'fits', None),
    ('6', {'attach_id_mm': 1.2}, 'warn', 'cord_clasp'),                     # inside the assumed 0,5 mm margin
    ('6', {'attach_id_mm': 0.8}, 'block', 'cord_clasp'),                    # a 1 mm cord through a 0,8 mm clasp eye
    ('15', {'cord_mm': 1.0}, 'fits', None),
    ('15', {'cord_mm': 1.8}, 'warn', 'clasp_cord'),
    ('15', {'cord_mm': 2.5}, 'block', 'clasp_cord'),
    ('16', {'cord_mm': 1.0}, 'unknown', 'clasp_gap'),
    ('18', {'attach_id_mm': 2.0}, 'unknown', 'attach_gap_ring'),           # no ring wire on the page: it may not pass the eye
    ('30', {'attach_id_mm': 2.0}, 'fits', None),
    ('30', {'attach_id_mm': 3.5}, 'warn', 'jump_ring'),
    ('30', {'attach_id_mm': 0.6}, 'block', 'jump_ring_wire'),
    ('7', {'attach_id_mm': 2.0}, 'unknown', 'attach_gap_cord'),
    ('10', {'attach_id_mm': 2.0}, 'unknown', 'attach_gap_wire'),
    ('12', {'attach_id_mm': 2.0}, 'unknown', 'attach_gap_wire'),
    ('17', {'attach_id_mm': 2.0}, 'fits', None),
    ('17', {'attach_id_mm': 0.6}, 'block', 'jump_ring_wire'),
    ('9', {'attach_id_mm': 2.0}, 'fits', None),
    ('9', {'attach_id_mm': 0.3}, 'block', 'wire_clasp'),
    ('11', {'attach_id_mm': 2.0}, 'fits', None),
    ('11', {'attach_id_mm': 0.5}, 'block', 'elastic_clasp'),
    ('19', {'wire_mm': 0.38, 'strand_mult': 2}, 'fits', None),
    ('19', {'wire_mm': 1.5, 'strand_mult': 2}, 'block', 'crimp_floor'),
    ('19', {'wire_mm': 0.7, 'strand_mult': 4}, 'block', 'crimp_passes'),
    ('19', {'wire_mm': 0.5, 'strand_mult': 6}, 'warn', 'crimp_strands'),
    ('19', {'wire_mm': 0.5}, 'unknown', 'crimp_gap'),                       # how many strands go through: asked, not guessed
    ('20', {'wire_mm': 0.5, 'strand_mult': 2}, 'unknown', 'crimp_gap_prod'),
    ('21', {'cord_mm': 1.0}, 'fits', None),
    ('21', {'cord_mm': 2.5}, 'block', 'cord_end_cord'),
    ('22', {'cord_mm': 1.0}, 'unknown', 'cord_end_gap'),
    ('32', {'cord_mm': 1.0}, 'warn', 'cord_end_thin'),                     # a cord at most a third of the end's inside: glue or double it
    ('32', {'cord_mm': 1.5}, 'fits', None),
    ('31', {'hole_mm': 2.0}, 'unknown', None),                              # a finished bracelet is no elastic cord: no fit
    ('31', {'attach_id_mm': 2.0}, 'unknown', None),
    ('33', {'cord_mm': 0.45}, 'warn', 'cord_end_thin'),                    # a thread far thinner than the leather tube is not held
    ('33', {'cord_mm': 3.0}, 'fits', None),
    ('34', {'attach_id_mm': 2.0}, 'unknown', None),                         # a closed ring never «passes through» a closed eye
    ('35', {'hole_mm': 2.0}, 'unknown', None),                              # a finished cord with a clasp is no stringing cord
    ('35', {'attach_id_mm': 2.0}, 'unknown', None),
    ('36', {'hole_mm': 0.8}, 'unknown', 'hole_gap_elastic'),                # a size list: no diameter, never the first size
    ('23', {'needle_mm': 4.5}, 'fits', None),
    ('23', {'needle_mm': 7.0}, 'warn', 'needle_range'),
    ('24', {'needle_mm': 3.5}, 'fits', None),
    ('24', {'needle_mm': 6.0}, 'warn', 'needle_one'),
    ('26', {'needle_mm': 4.0}, 'unknown', 'needle_gap'),
    ('23', {'hook_mm': 4.5}, 'fits', None),
    ('23', {'hook_mm': 7.0}, 'warn', 'hook_range'),
    ('25', {'hook_mm': 3.0}, 'fits', None),
    ('25', {'hook_mm': 6.0}, 'warn', 'hook_one'),
    ('26', {'hook_mm': 4.0}, 'unknown', 'hook_gap'),
    ('37', {'hole_mm': 2.0}, 'warn', 'headpin_head'),                       # the head is not larger than the hole
    ('37', {'hole_mm': 1.0}, 'fits', None),
    ('38', {'cord_mm': 1.0}, 'warn', 'clasp_tube_thin'),                    # a thread far thinner than the magnetic tube
    ('38', {'cord_mm': 3.0}, 'fits', None),
    ('1', {}, 'unknown', None),                                             # empty buyer: never a fit
]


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
    sp_ = {k: {a: (v.get('mm', v) if isinstance(v, dict) else v) for a, v in m['sp'].items() if not a.endswith('_q')} for k, m in built[2].items()}
    assert sp_['1'] == {'hole_mm': 1.0} and sp_['2'] == {} and sp_['28'] == {'hole_mm': 1.0}
    assert {k: v for k, v in sp_['3']['hole_range'].items() if k != 'q'} == {'lo': 0.8, 'hi': 1.0}
    assert {k: v for k, v in sp_['4']['hole_slot'].items() if k != 'q'} == {'lo': 4.0, 'hi': 10.5} and 'hole_mm' not in sp_['4']
    assert sp_['6'] == {'thickness_mm': 1.0} and sp_['7'] == {} and sp_['8'] == {}   # a flat cord has no diameter
    assert sp_['9'] == {'diameter_mm': 0.38} and sp_['11'] == {'diameter_mm': 0.8} and sp_['13'] == {'headpin_d': 0.7}
    assert sp_['15'] == {'attach_id_mm': 2.0} and sp_['17'] == {'ring_wire_mm': 0.8} and sp_['18'] == {'inner_diameter_mm': 4.0}
    assert sp_['19'] == {'inner_diameter_mm': 1.3} and sp_['21'] == {'inner_diameter_mm': 2.0} and sp_['20'] == {} and sp_['22'] == {}
    assert sp_['31'] == {} and sp_['32'] == {'inner_diameter_mm': 3.0}
    assert sp_['33'] == {'inner_diameter_mm': 4.0} and sp_['34'] == {} and sp_['35'] == {} and sp_['36'] == {}
    assert sp_['37'] == {'headpin_d': 0.6, 'head_d': 1.8} and sp_['38'] == {'attach_id_mm': 5.0, 'tube_mm': 5.0}
    assert sp_['24'] == {'rec_needle1': 3.5} and sp_['25'] == {'rec_hook1': 3.0} and sp_['26'] == {}


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_verdicts_on_shop_rows(pack, built):
    from portmatch.engine import bundle, run
    roles, why, mapped = built
    shop = {'url_base': 'https://shop.example.test/', 'domain': 'shop.example.test', 'pack': MARKET}
    data, _ = make_data.build_data(ROWS, roles, mapped, pack, shop, why)
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, shop))
    assert bundle.check(js)[0] == 0
    url = {r['id']: r['url'][len(shop['url_base']):] for r in ROWS}
    slot = {r['id']: r['slot'] for r in rules_of(pack)}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'engine.js'
        p.write_text(js, encoding='utf-8')
        res = run.evaluate(p, [{'u': url[rid], 'host': h} for rid, h, _, _ in EXPECT])
        for (rid, h, lvl, rule), r in zip(EXPECT, res):
            assert r['lvl'] == lvl, (rid, h, r)
            if rule:
                assert any(x['slot'] == slot[rule] and x['lvl'] == lvl for x in r['parts']), (rid, h, rule, r['parts'])
        empty = run.evaluate(p, [{'u': url[r['id']], 'host': {}} for r in ROWS])
        assert not [x for x in empty if x['lvl'] == 'block']   # an empty buyer never blocks
    assert {r['id'] for r in rules_of(pack)} == {e[3] for e in EXPECT if e[3]}   # every rule has a case on these rows


# ---------------------------------------------------------------- review craft round 4
def test_a_cabochon_seat_is_not_a_hole():
    assert 'hole_mm' not in sp('Link pt cabochon, interior d:10 mm, 10 buc', 'connector')
    assert 'hole_mm' not in sp('Charm pt cabochon, interior d:8 mm', 'pendant')
    assert 'hole_mm' not in sp('Baza pandantiv rotund 25 mm', 'pendant', desc='Patul are un diametru interior de 25 mm si adancimea de 1,8 mm.')
    assert sp('Link pt cabochon, gaura 2 mm', 'connector')['hole_mm']['mm'] == 2.0
    assert sp('Conectori din inox, interior 3.5 mm, 10 buc', 'connector')['hole_mm']['mm'] == 3.5


def test_a_disc_diameter_is_not_a_hole():
    assert 'hole_mm' not in sp('Link banut argint cu 2 gauri 16.50mm grosime 0.3mm', 'connector')
    assert 'hole_mm' not in sp('Link argint banut cu doua gauri 21mm 0.5mm', 'connector')
    assert sp('Link banut cu doua gauri de 2mm', 'connector')['hole_mm']['mm'] == 2.0
    assert sp('Banut cu 2 gauri', 'connector', desc='Dimensiune gauri 1.2mm')['hole_mm']['mm'] == 1.2


def test_a_bead_size_is_not_a_hole_and_disagreeing_holes_are_unknown():
    for t in ('Margele naturale, gaura de 4 mm, 0,8 mm ~86 bucati', 'Margele ochi de tigru, gaura de 3mm, 1mm, 19cm',
              'Bila de margele din silicon cu gaura de 20 mm, 2 mm, 2 pc.', 'Bila de lemn maro ~gaura 18mm ~5.5mm'):
        assert 'hole_mm' not in sp(t, 'bead'), t
    assert 'hole_mm' not in sp('Margele sticla 3mm gaura 1mm 1wt', 'bead', desc='Margele de sticla, gaura de 3 mm, greutate 1 mm.')
    assert 'hole_mm' not in sp('Margele Shamballa 6mm ciclam', 'bead', desc='Margele Shamballa gaura 6mm ciclam 1mm 1buc')
    assert sp('Margele din metal, gaura 1 mm, 10mm, 10 buc', 'bead')['hole_mm']['mm'] == 1.0


def test_a_hole_spec_without_a_unit_above_30_is_unknown():
    assert 'hole_mm' not in sp('Mix perle sticla 4-12 mm', 'bead', {'Orificii': '80'})
    assert sp('Margele lemn', 'bead', {'Orificii': '8'})['hole_mm']['mm'] == 8.0
    assert sp('Margele lemn', 'bead', {'Orificii': '35 mm'})['hole_mm']['mm'] == 35.0


def test_head_pin_head_size_is_read_apart_from_the_wire():
    head = lambda t: (sp(t, 'headpin').get('head_d') or {}).get('mm')
    assert head('Ace cu bumb, 30x0.6mm, bumb 1.8mm') == 1.8
    assert head('Ace cu bila, 40x0.5mm, bila: 1.6mm') == 1.6
    assert head('Ace cu bila, grosime 0.4 mm, diametrul bila 1 mm') == 1.0
    assert head('Ace cap cu model, grosime 0.8 mm, cap diametru 6 mm') == 6.0
    assert head('Ace cu bila 25x0.55mm, diametru bila: 1.8') == 1.8
    assert head('Ace cu cap 0.7 mm, 5 cm') is None and head('Ace cu cap, 0,7 x 50 mm') is None
    assert sp('Ace cu bumb, 30x0.6mm, bumb 1.8mm', 'headpin')['headpin_d']['mm'] == 0.6


def test_a_magnetic_tube_clasp_has_a_tube_size():
    assert sp('Inchizatoare magnetica, gaura 8mm', 'jewelry_clasp')['tube_mm']['mm'] == 8.0
    assert 'tube_mm' not in sp('Inchizatoare lobster, gaura 2 mm', 'jewelry_clasp')


def test_round4_roles(pack):
    rr = pack['role_rules']
    role = lambda t, desc='', cats=None: classify_role.classify_row(R(1, t, desc=desc, cats=cats), rr)[0]
    assert role('Snur pret-a-porter piele naturala, rosu, 1.8mm - x3') == 'finished_cord'
    assert role('Carabine argintie 35x13mm, gaura 8.5mm, 5 bucati') == 'bag_hardware'
    assert role('Carabina metalica stea 12 mm', desc='Latime orificiu de trecere: 12 mm.') == 'bag_hardware'
    assert role('Carabina trifoi', desc='Latime orificiu de trecere: 8 mm.') == 'bag_hardware'
    assert role('Inchizatoare carabina argint 9x6mm') == 'jewelry_clasp'
    assert role('Inchizatoare toggle decorativa') == 'jewelry_clasp'
    assert role('Inchizatoare decorativa') == 'bag_hardware'


def test_not_strung_does_not_block_beads_that_have_a_hole():
    nth = lambda t, role, desc='': 'no_through_hole' in sp(t, role, desc=desc)
    assert not nth('Distantiere Rhinestone cu cristale 6 mm, 10 buc', 'jewelry_blank')
    assert not nth('Margele cabochon rasina trandafir 23mm', 'jewelry_blank', 'gaura 2 mm')
    assert not nth('Distantier otel SLIDE cu rhinestone', 'jewelry_blank')
    assert not nth('Baza pandantiv argint pentru perla 8 mm cu un orificiu', 'jewelry_blank')
    assert not nth('Nasturi cu picior', 'bead', 'Fata decorativa nu are gauri de coasere.')
    assert nth('Cabochon rasina 23 mm', 'jewelry_blank') and nth('Perle Ideal cu un orificiu 8 mm', 'bead')
    assert nth('Margele sticla', 'bead', 'Margelele nu au gauri.')


def test_the_hole_of_a_companion_pearl_is_not_the_findings_hole():
    assert 'hole_mm' not in sp('Tortite cercei argint 925, pentru perle cu o gaura de 4mm', 'earring_hook')
    assert 'hole_mm' not in sp('Baza pandantiv pt perla cu un orificiu 8 mm', 'jewelry_blank')
    assert sp('Tortite cercei argint 925, gaura 2 mm', 'earring_hook')['hole_mm']['mm'] == 2.0


def test_a_setting_keeps_the_hole_its_spec_states():
    got = sp('Conector / link cabochon, 20x13mm, interior: 10mm', 'connector', {'Orificii': '2 mm'})
    assert got['hole_mm']['mm'] == 2.0
    assert sp('Baza cabochon, pandantiv 31x27mm, interior 25mm', 'jewelry_blank', {'Orificii': '3 mm'})['hole_mm']['mm'] == 3.0



@pytest.mark.parametrize('key', ['Număr orificii', 'Nr. orificii', 'Numar gauri', 'Nr găuri', 'Numărul de găuri'])
def test_a_count_of_holes_is_no_hole_size(pack, key):
    """«Număr orificii: 3» says how many holes there are, not how wide they are"""
    row = {'id': '1', 'title': 'Mărgele Cali 3x8 mm', 'desc': key + ': 3', 'spec': {key: '3'}, 'categories': []}
    sp = map_attrs.map_row(row, 'bead', pack['attr_synonyms'])[0]
    assert not {'hole_mm', 'hole_range', 'hole_slot'} & set(sp)
    row['spec'] = {'Orificii': '1,5 mm'}; row['desc'] = ''
    assert map_attrs.map_row(row, 'bead', pack['attr_synonyms'])[0]['hole_mm']['mm'] == 1.5
