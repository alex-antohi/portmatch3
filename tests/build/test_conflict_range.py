"""map_attrs `from_conflict` (class R17m, beads 17m fresh crawl): the title and the description give DIFFERENT single figures of one
number («gaura 0.6 mm» in the title, «gaura 0.4mm» in the text). The number stays unknown (a conflict, for the shop admin), but a range
entry that names it in `from_conflict` keeps both page figures as bounds {lo, hi, q, conflict: true}: a rule may block only above the
largest figure (both quotes are on the page) and must not say «fits» or «does not fit» between them."""
from portmatch.build import map_attrs

NUM = r'g[aă]ur\w*\s*(\d+(?:[.,]\d+)?)\s*mm'
SYN = {'hole': {'type': 'number', 'shape': {'mm': '$v', 'q': '$q'}, 'keys': [], 'roles': ['bead'], 're': [NUM]},
       'hole_rng': {'type': 'range', 'shape': {'lo': '$lo', 'hi': '$hi', 'q': '$q'}, 'keys': [], 'roles': ['bead'], 'from_conflict': 'hole',
                    're': [r'g[aă]ur\w*\s*(\d+(?:[.,]\d+)?)\s*-\s*(\d+(?:[.,]\d+)?)\s*mm']}}


def row(title, desc):
    return {'id': '1', 'title': title, 'desc': desc, 'spec': {}}


def test_two_sources_that_disagree_give_bounds_and_keep_the_conflict():
    sp, prov, conf, _ = map_attrs.map_row(row('Briolete rosii, 6 buc, gaura 0.6 mm', 'Briolete rosii, 10 buc, gaura 0.4mm pentru bijuterii.'), 'bead', SYN)
    assert 'hole' not in sp and 'hole' in conf          # the number itself stays unknown, the admin still sees the conflict
    r = sp['hole_rng']
    assert (r['lo'], r['hi'], r['conflict']) == (0.4, 0.6, True)
    assert '0.6 mm' in r['q'] and '0.4mm' in r['q']    # both page quotes
    assert prov['hole_rng'] == 'title+desc (conflict)'


def test_no_bounds_without_a_conflict_or_for_another_role():
    sp = map_attrs.map_row(row('Briolete, gaura 0.6 mm', 'Briolete, gaura 0.6 mm.'), 'bead', SYN)[0]
    assert sp['hole']['mm'] == 0.6 and 'hole_rng' not in sp
    sp = map_attrs.map_row(row('Briolete, gaura 0.6 mm', 'Briolete, gaura 0.4 mm.'), 'cord', SYN)[0]
    assert 'hole_rng' not in sp


def test_several_figures_in_one_source_are_not_bounds():
    sp, _, conf, _ = map_attrs.map_row(row('Capete, gaura 3 mm si gaura 0.7 mm', 'Capete, gaura 3 mm.'), 'bead', SYN)
    assert 'hole' in conf and 'hole_rng' not in sp


def test_a_written_range_wins_over_conflict_bounds():
    sp = map_attrs.map_row(row('Margele, gaura 1-2 mm', 'Margele, gaura 0.8 mm.'), 'bead', SYN)[0]
    assert sp['hole_rng']['lo'] == 1.0 and 'conflict' not in sp['hole_rng']
