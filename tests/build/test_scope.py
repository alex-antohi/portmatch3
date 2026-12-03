"""K1 (docs/DATA_KEEP_DESIGN.md, Part A): a product whose catalogue role is outside the market's scope.json keeps its role, but the
market does not judge it: no ports, never a gift candidate, and the engine answers «nu știm» (as the old catch-all `other` did)."""
import json
import shutil
import tempfile
from pathlib import Path

import pytest

from portmatch.build import classify_role, make_config, make_data, map_attrs
from portmatch.packs import in_scope, load_pack

SHOP = {'url_base': 'https://s.test/', 'domain': 's.test', 'pack': 'craft'}
SPEC = {'Diametru orificiu': '1 mm', 'Material': 'sticla'}
ROWS = [
    {'id': '1', 'title': 'Margele sticla 6 mm', 'url': 'https://s.test/p1', 'categories': [], 'spec': dict(SPEC), 'desc': '', 'price': 5},
    {'id': '2', 'title': 'Fimo Soft alb, nuanta 0', 'url': 'https://s.test/p2', 'categories': [], 'spec': dict(SPEC), 'desc': '', 'price': 9},
    {'id': '3', 'title': 'Felicitare carton cu flori, 7x5.5cm, model 1 1 buc', 'url': 'https://s.test/p3', 'categories': [], 'spec': {}, 'desc': '', 'price': 2},
]


@pytest.fixture(scope='module')
def built():
    pack = load_pack('craft')
    roles, why, _, _ = classify_role.classify_all(ROWS, pack)
    mapped, _ = map_attrs.map_all(ROWS, pack, roles)
    data, _ = make_data.build_data(ROWS, roles, mapped, pack, SHOP, why)
    return pack, roles, mapped, data


def test_roles_and_scope(built):
    pack, roles, _, _ = built
    assert roles == {'1': 'bead', '2': 'modelling_clay', '3': 'greeting_card'}
    assert 'bead' in in_scope(pack) and not {'modelling_clay', 'greeting_card'} & in_scope(pack)


def test_out_of_scope_product_has_no_ports_and_is_no_gift(built):
    _, _, _, data = built
    P = {p['u']: p for p in data['P']}
    assert P['p1']['sp'], 'the in-scope bead reads its hole (else this test proves nothing)'
    for u in ('p2', 'p3'):
        assert P[u]['sp'] == {} and not P[u]['finished'] and not P[u]['needsHost'] and 'var' not in P[u] and 'cf' not in P[u]
    assert data['ROLE']['modelling_clay'] == 'Pastă și lut de modelaj (FIMO)'   # the catalogue name, never the English id
    assert data['ROLE']['greeting_card'] == 'Felicitări'


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
def test_engine_says_unknown_for_an_out_of_scope_product(built):
    from portmatch.engine import bundle, run
    pack, _, _, data = built
    js = bundle.bundle(data, pack, make_config.build_config(data, pack, SHOP))
    hosts = [{'cord_mm': 0.45}, {'cord_mm': 3.0}, {'hole_mm': 0.8}]
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp); (d / 'data').mkdir()
        (d / 'data_site.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        (d / 'data' / 'engine.js').write_text(js, encoding='utf-8')
        res = run.evaluate(d / 'data' / 'engine.js', [{'u': u, 'host': h} for u in ('p1', 'p2', 'p3') for h in hosts])
    by = {}
    for (u, _), r in zip([(u, h) for u in ('p1', 'p2', 'p3') for h in hosts], res):
        by.setdefault(u, []).append(r['lvl'])
    assert 'block' in by['p1']                      # the bead is judged: a 3 mm cord does not pass a 1 mm hole
    assert by['p2'] == ['unknown'] * len(hosts)     # «nu știm», never a fit answer
    assert by['p3'] == ['unknown'] * len(hosts)
