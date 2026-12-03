"""facts: description -> fact cells (whole sentences), raw row -> fact row (task K2). Synthetic text only: no shop text."""
import hashlib
import json
import re
from pathlib import Path

import jsonschema
import pytest

from portmatch import paths
from portmatch.build import map_attrs
from portmatch.extract import facts as F
from portmatch.packs import load_pack

FACT_SCHEMA = json.loads((paths.SCHEMA / 'fact_row.schema.json').read_text(encoding='utf-8'))
CUES = F.Cues(units=['buc'], cues=[r'\bfara gaur\w*', r'\bnu se poate insira\b'], context=[r'\bbaza\b'], connectors=['acesta', 'pentru'])


def flat(cells):
    return [s for c in cells for s in c]


def test_number_with_unit_kept_prose_dropped():
    desc = 'Beautiful item for every day, loved by everyone. | Size 12,5 mm wide. | Made with care in a small workshop.'
    assert F.snippets(desc, CUES) == [['Size 12,5 mm wide.']]


def test_key_value_lines_kept():
    desc = 'Material: sticla | Culoare - rosu | A long story about how this was made by hand at home.'
    assert F.snippets(desc, CUES) == [['Material: sticla'], ['Culoare - rosu']]


def test_whole_sentences_of_one_cell_stay_one_cell():
    desc = 'O piatră frumoasă. Este fără gaură, pentru aplicat. Nu se poate înșira pe fir.'
    assert F.snippets(desc, CUES) == [['O piatră frumoasă.', 'Este fără gaură, pentru aplicat.', 'Nu se poate înșira pe fir.']]   # a cue keeps its cell up to it
    assert F.row_desc({'facts': F.snippets('Lat 5 mm. Text liber. | Material: x', CUES)}) == 'Lat 5 mm. | Material: x'


def test_pack_units_and_generic_units():
    assert F.snippets('Set de 10 buc in cutie', CUES) == [['Set de 10 buc in cutie']]
    assert F.snippets('Pachet cu 10 bucati', F.Cues()) == []                 # «buc» is a pack unit, not generic
    assert F.snippets('Greutate 25g, 2x3 cm, 5V 2A, 100%', F.Cues()) == [['Greutate 25g, 2x3 cm, 5V 2A, 100%']]
    assert F.snippets('Model 2024 nou', F.Cues()) == []                       # a bare number is no fact


def test_long_sentence_keeps_its_start_up_to_the_last_fact_piece_never_mid_word():
    s = 'Fiind un dulap de podea, acesta asigura stabilitate si acces usor la echipamente, oferind o capacitate de incarcare de 800 kg, ' \
        'ideala pentru servere si alte dispozitive din camera tehnica, cu ventilatie buna, cu usi din sticla, cu panouri laterale demontabile.'
    assert len(s) > 200
    cells = F.snippets(s, CUES)
    assert len(cells) == 1 and all(len(p) <= 200 for p in cells[0])
    assert cells[0][0].startswith('Fiind un dulap de podea') and '800 kg' in ' '.join(cells[0])
    assert all(s.find(p) >= 0 and (s.find(p) == 0 or s[s.find(p) - 1] == ' ') for p in cells[0])      # pieces end at word bounds
    assert 'demontabile' not in ' '.join(cells[0])                                                    # the tail after the last fact goes


def test_connector_keeps_the_sentence_before():
    desc = 'Un dulap de podea pentru servere. Acesta are o sarcina de 60 kg. Culoarea este gri.'
    assert F.snippets(desc, CUES) == [['Un dulap de podea pentru servere.', 'Acesta are o sarcina de 60 kg.']]


def test_context_words_keep_their_sentence_in_a_kept_cell_only():
    desc = 'Baza de metal, culoare bronz. Este din aliaj. Forma ce se poate lipi are caseta de 18 mm. | Baza ieftina, fara alt fapt.'
    assert F.snippets(desc, CUES) == [['Baza de metal, culoare bronz.', 'Forma ce se poate lipi are caseta de 18 mm.']]


@pytest.mark.parametrize('text', [
    'Suna la 0722 123 456 pentru 5 mm', 'Tel: +40 722 123 456, 5 mm', 'Telefon 0040-722-123-456 5 mm', 'fix 021.123.4567 5 mm',
    'Scrie-ne la vanzari@shop.example pentru 5 mm'])
def test_contact_details_removed(text):
    out = ' '.join(flat(F.snippets(text, CUES)))
    assert '5 mm' in out
    assert not re.search(r'\d{3}[\s.-]?\d{3}[\s.-]?\d{3}', out) and '@' not in out


def test_measurements_are_not_taken_for_phones():
    assert F.snippets('Dimensiuni 100 x 200 x 300 mm', CUES) == [['Dimensiuni 100 x 200 x 300 mm']]
    assert F.strip_contacts('EAN 5901234123457') == 'EAN 5901234123457'


def test_html_never_kept():
    assert F.snippets('<b>Width</b>: 5 mm <br/>', CUES) == [['Width: 5 mm']]


def test_duplicate_cells_once_and_order_kept():
    assert F.snippets('5 mm | 6 mm | 5 mm', CUES) == [['5 mm'], ['6 mm']]


# ---- a fact never changes meaning because its context was cut (same port values from the fact row as from the desc row)
CASES = [
    ('craft', 'jewelry_blank', 'Baza de pandantiv cu cabochon, metal bronz. Este fabricata din aliaj pe baza de zinc. '
                               'Forma cabochonului ce se poate lipi este rotunda, avand caseta de 18 - 20 mm. Alegeti modelul dorit.'),
    ('craft', 'jewelry_blank', 'Ac de brosa din fier, cu siguranta, pentru brose. | Lungime totala 75 - 80 mm, diametru floare 26 mm, grosime ac 1 mm. '
                               'Platoul interior al florii se poate folosi uneori si ca un cabochon. | Pret pe 1 bucata.'),
    ('craft', 'pendant', 'Pandantiv din piatra in forma de bagheta. Bagheta nu are gaura pentru agatat, dar se poate purta ca talisman. | Inaltime 40 mm.'),
    ('craft', 'pendant', 'Piatra roz este naturala. Bagheta nu are gaura pentru agatat, dar se poate purta ca talisman. Atentie: casanta! | Inaltime 40 mm.'),
    ('network', 'network_cable', 'Cablul este proiectat pentru retele rapide. Conductorul solid din cupru de 23 AWG contribuie la o performanta stabila. | Lungime 305 m.'),
    ('network', 'rack', 'Dulap de podea pentru birouri si spatii tehnice. Fiind un dulap de podea, acesta asigura stabilitate si acces usor la '
                        'echipamente, oferind o capacitate de incarcare de 800 kg, ideala pentru servere, switch-uri, patch panel-uri si alte dispozitive. '
                        '| Este livrat in 3 pachete de 15 kg, 24 kg si 30 kg.'),
]


@pytest.mark.parametrize('market, role, desc', CASES)
def test_fact_row_maps_like_the_desc_row(market, role, desc):
    pack = load_pack(market)
    syn, nouns = pack['attr_synonyms'], pack.get('other_nouns')
    row = {'id': 'x1', 'title': 'Produs de proba', 'desc': desc, 'spec': {}}
    fr = F.fact_row(dict(row, url='https://shop.test/x1'), F.load_cues(market))
    values = lambda r: {k: ({a: b for a, b in v.items() if a != 'q'} if isinstance(v, dict) else v) for k, v in map_attrs.map_row(r, role, syn, nouns)[0].items() if not k.endswith('_q')}
    assert values(dict(row, desc=F.row_desc(fr))) == values(row)


RAW = {'id': '7', 'title': 'Item', 'url': 'https://shop.test/p/7', 'price': 1.0, 'pmax': None, 'price_old': None, 'currency': 'RON', 'stock': True,
       'stock_text': None, 'img': 'https://shop.test/7.jpg', 'categories': ['A'], 'brand': None, 'brand_raw': None, 'sku': 'S7',
       'desc': 'Nice. | Width: 5 mm | Call 0722 123 456', 'spec': {'Contact': 'info@shop.example', 'Width': '5 mm'}, 'options': [], 'variants': None}


def test_fact_row_shape():
    r = F.fact_row(RAW, CUES)
    jsonschema.validate(r, FACT_SCHEMA)
    assert 'desc' not in r and r['facts'] == [['Width: 5 mm']]
    assert r['desc_sha256'] == hashlib.sha256(RAW['desc'].encode('utf-8')).hexdigest()
    assert list(r)[list(r).index('facts') + 1] == 'desc_sha256'
    assert '@' not in json.dumps(r['spec']) and r['spec']['Width'] == '5 mm'
    assert F.fact_row(dict(RAW, desc=''), CUES)['desc_sha256'] is None


def test_fact_sha_is_stable():
    r = F.fact_row(RAW, CUES)
    assert F.fact_sha(r) == F.fact_sha(json.loads(json.dumps(r))) and len(F.fact_sha(r)) == 64


def test_row_desc_reads_facts_or_desc():
    assert F.row_desc({'desc': 'a | b', 'facts': [['x']]}) == 'a | b'
    assert F.row_desc({'facts': [['5 mm.', 'Width 6 mm.'], ['Material: x']]}) == '5 mm. Width 6 mm. | Material: x'
    assert F.row_desc({'desc': None}) == '' and F.row_desc({}) == '' and F.row_desc({'facts': []}) == ''


@pytest.mark.parametrize('market', ['craft', 'network'])
def test_pack_fact_cues_valid_and_load(market):
    p = paths.pack_dir(market) / 'fact_cues.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    jsonschema.validate(d, json.loads((paths.SCHEMA / 'pack_fact_cues.schema.json').read_text(encoding='utf-8')))
    for rx in d['cues'] + d.get('context', []):
        re.compile(rx)
    assert b'\r\n' not in p.read_bytes()
    c = F.load_cues(market)
    assert c.units and c.cues and c.connector_rx


def test_craft_cues_keep_the_no_hole_facts():
    c = F.load_cues('craft')
    assert F.snippets('O piatră frumoasă. Nu are gaură. Nu poate fi înșirată. Culoare frumoasa.', c) == [['O piatră frumoasă.', 'Nu are gaură.', 'Nu poate fi înșirată.']]


def test_unknown_market_gives_generic_cues():
    c = F.load_cues(None)
    assert c.cues == [] and F.snippets('5 mm', c) == [['5 mm']]


def test_no_shop_or_domain_words_in_code():
    bad = re.compile(r'17m|19m|21m|2\dm|n0\d|margele|prestashop|bead|perle|craft|sewing|cribo|gaur|insira|rack|cabochon', re.I)
    p = Path(F.__file__)
    assert not bad.search(p.read_text(encoding='utf-8')), bad.search(p.read_text(encoding='utf-8')).group(0)
    assert b'\r\n' not in p.read_bytes()


# ---- the page block of a fact row (task K4): yes/no markup flags and related links, no page text
PAGE = {'key': 'p7', 'url': 'https://shop.test/p/7', 'kind': 'product', 'jsonld_errors': 0, 'og_type': None,
        'jsonld': [{'@type': 'Product', 'name': 'Item', 'description': 'Long secret prose', 'sku': 'S7', 'offers': {'@type': 'Offer', 'price': 9.5},
                    'additionalProperty': [{'@type': 'PropertyValue', 'name': 'Diametru orificiu', 'value': '4 mm secret'},
                                           {'propertyID': 'Culoare', 'value': 'rosu'}, {'name': 'Diametru orificiu', 'value': 'x'}, {'value': 'no name'}]}],
        'has_microdata_product': True, 'microdata_product_props': ['name', 'price'],
        'related': [{'block': 'similar', 'href': 'https://shop.test/p/8', 'key': 'p8'}, {'block': 'similar', 'href': 'https://shop.test/x', 'key': None}],
        'related_blocks_found': ['similar']}


def test_fact_row_without_page_is_unchanged():
    r = F.fact_row(RAW, CUES)
    assert 'page' not in r and F.fact_row(RAW, CUES, None) == r and F.fact_row(RAW, CUES, page=None) == r


def test_fact_row_page_block_holds_flags_and_links_only():
    r = F.fact_row(RAW, CUES, PAGE)
    jsonschema.validate(r, FACT_SCHEMA)
    pg = r['page']
    assert pg['key'] == 'p7' and pg['related_blocks_found'] == ['similar']
    assert pg['related'] == [{'block': 'similar', 'href': 'https://shop.test/p/8', 'key': 'p8'}, {'block': 'similar', 'href': 'https://shop.test/x', 'key': None}]
    m = pg['markup']
    assert m['has_product_jsonld'] is True and m['has_product_microdata'] is True
    assert m['sku'] is True and m['gtin'] is False and m['price_present'] is True and m['additional_property'] is True
    assert m['fit_property_names'] == ['Culoare', 'Diametru orificiu']       # names only, once each, sorted; no value
    dump = json.dumps(pg)
    assert 'secret' not in dump and 'rosu' not in dump and '9.5' not in dump
    assert {k: v for k, v in r.items() if k != 'page'} == F.fact_row(RAW, CUES)


def test_page_block_flags_equal_page_facts_readiness():
    from portmatch.extract import page_facts as PF
    m = F.page_info(PAGE)['markup']
    ready = PF.product_readiness(PAGE)
    assert {k: m[k] for k in ready} == ready


def test_page_block_caps_names_and_keeps_empty_pages_valid():
    node = {'@type': 'Product', 'additionalProperty': [{'name': 'n%d' % i + 'x' * 100} for i in range(80)]}
    names = F.page_info(dict(PAGE, jsonld=[node]))['markup']['fit_property_names']
    assert len(names) <= F.MAX_PROPERTY_NAMES and all(len(n) <= F.MAX_NAME for n in names)
    bare = {'key': None, 'jsonld': [], 'has_microdata_product': False, 'microdata_product_props': [], 'related': [], 'related_blocks_found': []}
    r = F.fact_row(RAW, CUES, bare)
    jsonschema.validate(r, FACT_SCHEMA)
    assert r['page']['markup']['fit_property_names'] == [] and not any(v for k, v in r['page']['markup'].items() if k != 'fit_property_names')
