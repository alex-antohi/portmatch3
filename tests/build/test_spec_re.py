"""map_attrs `spec_re`: number regexes read ONLY in the spec value of a matching key, never in the title or the description.
A bare «1.75 mm» line of a description is a filament diameter, not the smallest nozzle; under the key «Diametru minim duză» the same
bare value is the smallest nozzle (3dprint review round 1: 343 filaments got min_nozzle 1.75 from a bare description line)."""
from portmatch.build import map_attrs

ENTRY = {'min_d': {'type': 'number', 'shape': {'v': '$v', 'q': '$q'}, 'keys': ['diametru minim duza'], 'roles': ['thing'], 'no_bare_number': True,
                   're': [r'minim\w*\s*(\d[.,]\d{1,2})\s*mm'],
                   'spec_re': [r'^\s*(\d[.,]\d{1,2})\s*mm\s*$']},
         'span': {'type': 'range', 'shape': {'lo': '$lo', 'hi': '$hi', 'q': '$q'}, 'keys': ['temperatura pat'], 'roles': ['thing'],
                  're': [r'\bpat\w*[^|\d]{0,20}?(\d{2,3})\s*[-–]\s*(\d{2,3})\s*°?\s*c\b'],
                  'spec_re': [r'^\s*(\d{2,3})\s*[-–]\s*(\d{2,3})\s*°?\s*c?\s*$']}}


def row(spec=None, desc='', title='Piesa'):
    return {'id': '1', 'title': title, 'desc': desc, 'spec': spec or {}}


def test_spec_re_reads_the_value_of_a_matching_key():
    sp = map_attrs.map_row(row({'Diametru minim duza': '0,6 mm', 'Temperatura pat': '60-80 °C'}), 'thing', ENTRY)[0]
    assert sp['min_d']['v'] == 0.6 and (sp['span']['lo'], sp['span']['hi']) == (60, 80)


def test_spec_re_never_reads_a_bare_description_line_or_the_title():
    sp = map_attrs.map_row(row({}, 'Diametru 1.75 mm | 230-250 °C | 1.75 mm', 'Filament 1.75 mm'), 'thing', ENTRY)[0]
    assert 'min_d' not in sp and 'span' not in sp


def test_spec_re_never_reads_the_value_of_another_key():
    sp = map_attrs.map_row(row({'Diametru': '1.75 mm', 'Temperatura printare': '230-250 °C'}), 'thing', ENTRY)[0]
    assert 'min_d' not in sp and 'span' not in sp


def test_the_common_re_still_reads_everywhere():
    sp = map_attrs.map_row(row({}, 'Recomandăm o duză de minim 0,6 mm. Temperatura patului 70-90 °C.'), 'thing', ENTRY)[0]
    assert sp['min_d']['v'] == 0.6 and sp['span']['lo'] == 70


def test_title_re_reads_only_the_title():
    entry = {'n': {'type': 'number', 'shape': {'v': '$v', 'q': '$q'}, 'keys': ['numar'], 'roles': ['thing'], 'no_bare_number': True,
                   'title_re': [r'\bpas\b.*?\b(\d{2})e\b']}}
    assert map_attrs.map_row(row({}, '', 'Lant pas 325 64E'), 'thing', entry)[0]['n']['v'] == 64
    assert 'n' not in map_attrs.map_row(row({'Numar': 'pas 325 64E'}, 'pas 325 64E', 'Lant'), 'thing', entry)[0]
