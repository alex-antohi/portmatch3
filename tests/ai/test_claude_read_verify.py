"""claude_read.verify: the code checks of a page reader answer. Generic, on an invented pack (no market words):
the quote match folds diacritics (ș/ş, ț/ţ, ă, â, î) on both sides; an enum pattern written without diacritics reads a quote with them;
a number the pack's own pattern reads from the quote (with its unit, «1 kW» = 1000 W) must be the number the reader returned."""
from portmatch.ai import claude_read as CR

PACK = {'attr_synonyms': {
    'tint': {'type': 'enum', 'enum': {'both': [r'\bdulce\s+si\s+sarata\b'], 'grey': [r'\bgri\b']}},
    'power_w': {'type': 'number', 'to': 'W', 'unit_in': {'kw': 1000.0},
                're': [r'(?<![\d.,])(\d{1,4})\s?(?:w|watt)\b', r'(?<![\d.,])(\d{1,2}(?:[.,]\d{1,3})?)\s?(?=kw\b)']},
    'size_cm': {'type': 'number', 'to': 'cm', 're': [r'(?<![\d.,])(\d{1,3})\s?cm\b']}}}
FIELDS = CR.port_fields(['tint', 'power_w', 'size_cm'], PACK)


def _v(ports, text):
    return CR.verify({'ports': ports}, FIELDS, text, PACK)


def test_quote_with_diacritics_matches_a_page_without_them():
    ok, drop = _v([{'attr': 'tint', 'value': 'both', 'quote': 'Pentru apă dulce și sărată'}], 'Title: X\nSpec: Utilizare: pentru apa dulce si sarata')
    assert drop == [] and ok['tint']['value'] == 'both'


def test_page_with_cedilla_letters_matches_a_quote_with_comma_letters():
    page = 'Description: Potrivită pentru apă dulce şi sărată, ţinută în cutie'   # ş, ţ with a cedilla (old Romanian encoding)
    ok, drop = _v([{'attr': 'tint', 'value': 'both', 'quote': 'apă dulce și sărată, ținută'}], page)   # ș, ț with a comma below
    assert drop == [] and ok['tint']['value'] == 'both'


def test_enum_pattern_without_diacritics_reads_a_quote_with_them():
    ok, drop = _v([{'attr': 'tint', 'value': 'both', 'quote': 'apă dulce și sărată'}], 'apă dulce și sărată')
    assert ok['tint']['check'] == 'checked'
    ok, drop = _v([{'attr': 'tint', 'value': 'grey', 'quote': 'apă dulce și sărată'}], 'apă dulce și sărată')
    assert ok == {} and drop and drop[0][0] == 'tint'   # the pack reads «both» from the quote, never «grey»


def test_a_quote_that_is_not_on_the_page_is_still_dropped():
    ok, drop = _v([{'attr': 'tint', 'value': 'both', 'quote': 'apă dulce și sărată'}], 'apă dulce')
    assert ok == {} and drop == [('tint', 'the quote is not in the page text')]


def test_a_number_with_its_unit_is_read_by_the_pack_pattern():
    ok, drop = _v([{'attr': 'power_w', 'value': '1000', 'quote': 'Putere: 1 kW'}], 'Spec: Putere: 1 kW')
    assert drop == [] and ok['power_w']['value'] == 1000 and ok['power_w']['check'] == 'checked'
    ok, drop = _v([{'attr': 'power_w', 'value': '1', 'quote': 'Putere: 1 kW'}], 'Spec: Putere: 1 kW')
    assert ok == {} and drop and drop[0][0] == 'power_w'   # «1 kW» is never 1 W


def test_a_number_the_pack_does_not_read_stays_quoted():
    ok, drop = _v([{'attr': 'size_cm', 'value': '40', 'quote': 'lungime 40'}], 'lungime 40')
    assert drop == [] and ok['size_cm'] == {'value': 40.0, 'quote': 'lungime 40', 'check': 'quoted'}
    ok, drop = _v([{'attr': 'size_cm', 'value': '41', 'quote': 'lungime 40'}], 'lungime 40')
    assert ok == {} and drop == [('size_cm', 'the number is not in the quote')]
