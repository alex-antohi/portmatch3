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


# Bug (3dprint round 2, 2026-12-11): a range port was asked as one «number», so «190-215 °C» came back as 190 and the export kept a bare
# number with no lo/hi (no verdict). A range port is now asked and checked as a range: «lo-hi», or one number when the page states one.
RPACK = {'attr_synonyms': {
    'heat_c': {'type': 'range', 'shape': {'lo': '$lo', 'hi': '$hi', 'q': '$q'},
               're': [r'(?<![\d.,])(\d{2,3})\s*[-–]\s*(\d{2,3})\s*(?:°\s*c|c)\b']},
    'span_cm': {'type': 'range', 'shape': {'lo': '$lo', 'hi': '$hi', 'q': '$q'}, 'unit_in': {'m': 100.0},
                're': [r'(?<![\d.,])(\d{1,3}(?:[.,]\d+)?)\s*[-–]\s*(\d{1,3}(?:[.,]\d+)?)\s*(?=m\b)']},
    'gap_mm': {'type': 'range', 'shape': {'lo': '$lo', 'hi': '$hi', 'q': '$q'}}}}
RFIELDS = CR.port_fields(['heat_c', 'span_cm', 'gap_mm'], RPACK)


def _r(ports, text):
    return CR.verify({'ports': ports}, RFIELDS, text, RPACK)


def test_a_range_port_is_asked_as_a_range():
    assert {f['attr']: f['kind'] for f in RFIELDS} == {'heat_c': 'range', 'span_cm': 'range', 'gap_mm': 'range'}


def test_a_range_answer_the_pack_reads_is_checked():
    ok, drop = _r([{'attr': 'heat_c', 'value': '190-215', 'quote': 'Temperatura: 190-215 °C'}], 'Spec: Temperatura: 190-215 °C')
    assert drop == [] and ok['heat_c'] == {'value': [190.0, 215.0], 'quote': 'Temperatura: 190-215 °C', 'check': 'checked'}
    ok, drop = _r([{'attr': 'heat_c', 'value': '190 – 215', 'quote': 'Temperatura: 190-215 °C'}], 'Spec: Temperatura: 190-215 °C')
    assert drop == [] and ok['heat_c']['value'] == [190.0, 215.0]


def test_one_number_of_a_written_range_is_dropped():
    """the old bug: «190-215 °C» answered as 190 is never kept (it would be a range the quote does not say)"""
    ok, drop = _r([{'attr': 'heat_c', 'value': '190', 'quote': 'Temperatura: 190-215 °C'}], 'Spec: Temperatura: 190-215 °C')
    assert ok == {} and drop and drop[0][0] == 'heat_c'
    ok, drop = _r([{'attr': 'heat_c', 'value': '180-215', 'quote': 'Temperatura: 190-215 °C'}], 'Spec: Temperatura: 190-215 °C')
    assert ok == {} and drop and drop[0][0] == 'heat_c'


def test_a_range_keeps_the_pack_unit():
    ok, drop = _r([{'attr': 'span_cm', 'value': '50-120', 'quote': 'lungime 0,5-1,2 m'}], 'lungime 0,5-1,2 m')
    assert drop == [] and ok['span_cm']['value'] == [50.0, 120.0] and ok['span_cm']['check'] == 'checked'


def test_one_number_the_page_states_is_a_single_reading():
    ok, drop = _r([{'attr': 'heat_c', 'value': '210', 'quote': 'temperatura recomandata 210 °C'}], 'temperatura recomandata 210 °C')
    assert drop == [] and ok['heat_c'] == {'value': [210.0], 'quote': 'temperatura recomandata 210 °C', 'check': 'quoted'}


def test_range_numbers_must_be_in_the_quote_when_the_pack_reads_nothing():
    ok, drop = _r([{'attr': 'gap_mm', 'value': '2-4', 'quote': 'distanta 2 pana la 4 mm'}], 'distanta 2 pana la 4 mm')
    assert drop == [] and ok['gap_mm'] == {'value': [2.0, 4.0], 'quote': 'distanta 2 pana la 4 mm', 'check': 'quoted'}
    ok, drop = _r([{'attr': 'gap_mm', 'value': '200-220', 'quote': '210 ± 10'}], '210 ± 10')   # computed bounds are not on the page
    assert ok == {} and drop == [('gap_mm', 'a number is not in the quote')]


def test_a_reversed_or_unreadable_range_is_dropped():
    ok, drop = _r([{'attr': 'gap_mm', 'value': '4-2', 'quote': 'distanta 2 pana la 4 mm'}], 'distanta 2 pana la 4 mm')
    assert ok == {} and drop and drop[0][0] == 'gap_mm'
    ok, drop = _r([{'attr': 'gap_mm', 'value': 'mic', 'quote': 'distanta 2 pana la 4 mm'}], 'distanta 2 pana la 4 mm')
    assert ok == {} and drop and drop[0][0] == 'gap_mm'


def test_job_key_changes_only_for_jobs_with_a_range_port():
    """stored reads of jobs with no range port stay cached; a job with a range port is asked again with the range question"""
    import hashlib
    num = CR.port_fields(['size_cm'], PACK)
    assert CR.job_key('p1', 'text', num) == hashlib.sha1('p1|text|1'.encode('utf-8')).hexdigest()[:16]
    assert CR.job_key('p1', 'text', num + RFIELDS[:1]) != CR.job_key('p1', 'text', num)


def test_a_centimetre_number_proves_a_millimetre_value_and_never_itself():
    pack = {'attr_synonyms': {'depth_mm': {'type': 'number', 'to': 'mm', 're': [r'(?<![\d.,])(\d{2,3})\s?mm\b']}, 'span_mm': {'type': 'range', 'to': 'mm', 're': []}}}
    fields = CR.port_fields(['depth_mm', 'span_mm'], pack); page = 'Spec: Adancime maxima: 16.5 cm | Deschidere: 2 - 3,5 cm'
    v = lambda a, x, q: CR.verify({'ports': [{'attr': a, 'value': x, 'quote': q}]}, fields, page, pack)
    assert v('depth_mm', 165, 'Adancime maxima: 16.5 cm')[0]['depth_mm']['value'] == 165
    assert v('depth_mm', 16.5, 'Adancime maxima: 16.5 cm')[0] == {}   # 16.5 mm is not what the page says
    assert v('span_mm', '20-35', 'Deschidere: 2 - 3,5 cm')[0]['span_mm']['value'] == [20, 35]


def test_a_number_with_a_leading_zero_proves_no_value():
    """«Rulment 07204» is a code of its own; 7204 is another bearing"""
    assert CR.written_numbers({}, 'Rulment 07204') == []
    assert CR.written_numbers({}, 'SL 045020') == []
    assert CR.written_numbers({}, 'gaura 0,5 mm, cod 7204') == [0.5, 7204.0]
    assert CR.written_numbers({}, '0 - 10 bar') == [0.0, 10.0]
    assert CR.written_numbers({}, '05*16*7') == [5.0, 16.0, 7.0]
