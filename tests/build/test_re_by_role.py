"""map_attrs `re_by_role` (class B22m, beads 22m): for one role, its own number regexes are read INSTEAD of `re` (like `enum_by_role` for enums).
A crimp tube's «gaură 1,2 mm» is its inside diameter; the same words on a cord end name its loop, not its channel.
A ring blank's «interior 17 mm» is a finger size: a role may read only «gaură», never «interior»."""
from portmatch.build import map_attrs

ENTRY = {'inner': {'type': 'number', 'shape': {'mm': '$v', 'q': '$q'}, 'keys': [], 'roles': ['crimp_end', 'cord_end', 'jewelry_blank'],
                   're': [r'interior\w*\s*(\d+(?:[.,]\d+)?)\s*mm'],
                   're_by_role': {'crimp_end': [r'interior\w*\s*(\d+(?:[.,]\d+)?)\s*mm', r'g[aă]ur\w*\s*(\d+(?:[.,]\d+)?)\s*mm'],
                                  'jewelry_blank': [r'g[aă]ur\w*\s*(\d+(?:[.,]\d+)?)\s*mm']}}}


def row(desc):
    return {'id': '1', 'title': 'Piesa', 'desc': desc, 'spec': {}}


def test_role_regex_reads_for_its_role_only():
    d = 'Dimensiuni aproximative: diametru 2 mm, gaură 1.2 mm.'
    assert map_attrs.map_row(row(d), 'crimp_end', ENTRY)[0]['inner']['mm'] == 1.2
    assert 'inner' not in map_attrs.map_row(row(d), 'cord_end', ENTRY)[0]


def test_the_common_regex_reads_for_a_role_without_its_own():
    d = 'Dimensiuni: interior 1.5 mm.'
    assert map_attrs.map_row(row(d), 'cord_end', ENTRY)[0]['inner']['mm'] == 1.5
    assert map_attrs.map_row(row(d), 'crimp_end', ENTRY)[0]['inner']['mm'] == 1.5


def test_role_regexes_replace_the_common_ones():
    assert 'inner' not in map_attrs.map_row(row('Baza inel reglabil, interior 17 mm.'), 'jewelry_blank', ENTRY)[0]
    assert map_attrs.map_row(row('Baza pandantiv, gaură 2.5 mm.'), 'jewelry_blank', ENTRY)[0]['inner']['mm'] == 2.5
