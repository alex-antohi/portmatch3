"""A pack `veto` on an enum attribute: a word that says the value does not apply as written gives unknown and a note, as for numbers.
Before 2026-12-31 the build read `veto` only on number and range attributes: on an enum the pack word had no effect and no error."""
from portmatch.build.map_attrs import map_row

SYN = {'iface': {'type': 'enum', 'keys': ['interfata'], 'enum': {'sata': [r'\bsata\b'], 'nvme': [r'\bnvme\b']},
                 'veto': [{'name': 'sas', 're': r'\bsas\b(?!\s?/\s?sata)'}]}}


def read(title, spec=None, desc=''):
    sp, _, _, notes = map_row({'title': title, 'spec': spec or {}, 'desc': desc, 'description': desc}, 'drive', SYN)
    return sp.get('iface'), [n[1] for n in notes]


def test_no_veto_word_keeps_the_value():
    assert read('Disc X100 SATA 1TB') == ('sata', [])


def test_veto_word_in_the_title():
    assert read('Disc X100 SAS 1TB', {'Interfata': 'SATA'}) == (None, ['sas'])


def test_veto_word_in_the_matching_spec_value():
    assert read('Disc X100 1TB', {'Interfata': 'SAS 12G, conector tip SATA'}) == (None, ['sas'])


def test_veto_word_in_another_spec_line_does_not_count():
    assert read('Disc X100 1TB', {'Interfata': 'SATA', 'Accesorii': 'cablu SAS'}) == ('sata', [])


def test_the_exception_in_the_veto_regex_holds():
    assert read('Disc X100 SATA, sertar SAS/SATA') == ('sata', [])
