"""craft pack value reads from the 17m fresh crawl (classes R17m-4): what the page states is read, what it does not state stays unknown."""
from portmatch.packs import load_pack
from portmatch.build import map_attrs

SYN = load_pack('craft')['attr_synonyms']


def sp(title, role, desc=''):
    return map_attrs.map_row({'id': '1', 'title': title, 'desc': desc, 'spec': {}}, role, SYN)[0]


def test_interior_is_not_the_hole_when_the_page_names_the_hole():
    s = sp('Margele metal elefant, 1.5 cm interior 6 mm, gaura 1 mm, 6 buc', 'bead')
    assert s['hole_mm']['mm'] == 1.0
    assert sp('Margele metal, interior 2 mm, 6 buc', 'bead')['hole_mm']['mm'] == 2.0


def test_a_title_cut_at_the_unit_is_mm_but_a_cut_figure_is_not_read():
    assert sp('Sfere din ochi de pisica div culori, 8 mm, cca 24 buc, gaura 1 m', 'bead')['hole_mm']['mm'] == 1.0
    assert sp('Cristale biconice albastru mat din sticla-cca.92 buc,4 mm,g: 1m', 'bead')['hole_mm']['mm'] == 1.0
    assert 'hole_mm' not in sp('Pietre tip brioleta ochi de tigru, cca 8-10 mm, 10 buc, gaura 1', 'bead')
    assert 'hole_mm' not in sp('Cristale sticla fatetate rotunde, 4 mm, 98 buc, g:0.', 'bead')


def test_jump_ring_wire_thickness():
    assert sp('Zale argintiu inchis, 6 mm, 1 mm grosime, 100 buc', 'jump_ring')['ring_wire_mm']['mm'] == 1.0
    assert sp('Zale din inox de 4 mm, grosime 0.7 mm, 100buc', 'jump_ring')['ring_wire_mm']['mm'] == 0.7
    assert 'ring_wire_mm' not in sp('Zale argintii (anouri) - 9 mm, 50 buc, grosime 13 mm', 'jump_ring')   # a typo, not a value
    assert 'ring_wire_mm' not in sp('Zale argintii 6 mm, 100 buc', 'jump_ring')
    assert 'ring_wire_mm' not in sp('Snur cerat, grosime 1 mm', 'cord')
