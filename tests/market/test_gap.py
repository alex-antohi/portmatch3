"""market_gap: unit tests on small fake build outputs (real craft pack: hole_mm for beads, thickness_mm for cords)."""
import json

import jsonschema
import pytest

from portmatch import paths
from portmatch.market import gap

SCHEMA = json.loads((paths.SCHEMA / 'market_gap.schema.json').read_text(encoding='utf-8'))


def _prod(role, attr, source, value=None):
    return {'id': 'ro/produs/secret-%s' % id(object()), 'url': 'https://www.shop-x.example.test/p', 'title': 'Secret Title', 'price': 12.5,
            'role': role, 'ports': {attr: {'value': value, 'source': source}}}


def _shop(tmp_path, sid, products, crawled='2026-11-29', extra=None):
    d = tmp_path / 'build' / sid / 'data'
    d.mkdir(parents=True)
    (d / 'products.json').write_text(json.dumps({'format': 1, 'site': 'shop-x.example.test', 'pack': 'craft', 'products': products}), encoding='utf-8')
    s = tmp_path / 'shops' / sid
    s.mkdir(parents=True)
    sj = dict({'domain': 'shop-x.example.test', 'name': 'Secret Shop', 'pack': 'craft', 'crawled': crawled, 'note': 'x'}, **(extra or {}))
    (s / 'shop.json').write_text(json.dumps(sj), encoding='utf-8')


@pytest.fixture(autouse=True)
def _small_base(monkeypatch):
    """the fake shops are small: lower the product base; the tests of the base guard set it back"""
    monkeypatch.setattr(gap, 'MIN_PRODUCTS_PER_ROW', 1)


def _beads(n_written, n_missing, source='page'):
    return [_prod('bead', 'hole_mm', source, 2.0) for _ in range(n_written)] + [_prod('bead', 'hole_mm', 'missing') for _ in range(n_missing)]


def _run(tmp_path, ids=None):
    return gap.market_gap('craft', shops=ids, build_root=tmp_path / 'build', shops_root=tmp_path / 'shops')


def _port(out, pid):
    return next((p for p in out['ports'] if p['id'] == pid), None)


def test_missing_count_and_stats(tmp_path):
    _shop(tmp_path, 'a', _beads(5, 5))        # 50 % missing
    _shop(tmp_path, 'b', _beads(8, 2))        # 20 %
    _shop(tmp_path, 'c', _beads(1, 3))        # 75 %
    out = _run(tmp_path)
    assert out['publishable'] and out['reason'] is None
    p = _port(out, 'hole_mm')
    assert p['shops_counted'] == 3 and p['products_should_have'] == 10 + 10 + 4 and p['products_missing'] == 5 + 2 + 3
    assert p['missing_pct_pooled'] == round(100 * 10 / 24, 1)
    assert p['missing_pct_median'] is None and 'missing_pct_min' not in p and 'missing_pct_max' not in p
    assert out['headline']['pairs_total'] == 24 and out['headline']['pairs_missing'] == 10
    assert {r['id'] for r in p['roles']} >= {'bead'} and p['roles'][0]['label_ro']


def test_other_shops_write_it_rule(tmp_path):
    # a, b, c write hole on 10 % only, d on 90 %. Shop d has no other writer >= 20 %: not counted. a, b, c are counted (d writes it).
    for s_ in 'abc':
        _shop(tmp_path, s_, _beads(1, 9))
    _shop(tmp_path, 'd', _beads(9, 1))
    p = _port(_run(tmp_path), 'hole_mm')
    assert p['shops_counted'] == 3 and p['products_should_have'] == 30 and p['products_missing'] == 27


def test_port_with_two_counted_shops_is_not_listed(tmp_path):
    _shop(tmp_path, 'a', _beads(1, 9))
    _shop(tmp_path, 'b', _beads(1, 9))
    _shop(tmp_path, 'c', _beads(9, 1))      # c is not counted: no other shop writes the port. Two counted shops would show their exact values.
    assert _port(_run(tmp_path), 'hole_mm') is None


def test_min_and_max_are_never_published(tmp_path):
    for sid, (w, m) in zip('abcde', [(5, 5), (8, 2), (2, 3), (6, 4), (9, 1)]):
        _shop(tmp_path, sid, _beads(w, m))
    out = _run(tmp_path)
    p = _port(out, 'hole_mm')
    assert p['shops_counted'] == 5 and p['missing_pct_median'] == 40.0
    assert 'missing_pct_min' not in p and 'missing_pct_max' not in p


def test_row_needs_a_product_base(tmp_path, monkeypatch):
    monkeypatch.setattr(gap, 'MIN_PRODUCTS_PER_ROW', 100)
    for s_ in 'abc':
        _shop(tmp_path, s_, _beads(10, 10))          # 60 products should have the port: under 100
    out = _run(tmp_path)
    assert _port(out, 'hole_mm') is None and not out['publishable']
    for s_ in 'abc':
        _shop(tmp_path / 'big', s_, _beads(20, 20))  # 120
    assert _port(gap.market_gap('craft', build_root=tmp_path / 'big' / 'build', shops_root=tmp_path / 'big' / 'shops'), 'hole_mm')


def test_placeholder_label_is_never_published(tmp_path, monkeypatch):
    real = gap.fit_ports
    def fake(pack):
        return [dict(p, label_ro=p['id'].replace('_', ' ')) if p['id'] == 'hole_mm' else p for p in real(pack)]
    monkeypatch.setattr(gap, 'fit_ports', fake)
    for s_ in 'abc':
        _shop(tmp_path, s_, _beads(6, 4) + [_prod('cord', 'thickness_mm', 'page', 1.0), _prod('cord', 'thickness_mm', 'missing')])
    out = _run(tmp_path)
    assert _port(out, 'hole_mm') is None and _port(out, 'thickness_mm')
    assert 'hole mm' not in json.dumps(out['ports'])


def test_port_nobody_writes_is_not_listed(tmp_path):
    for s in 'abc':
        _shop(tmp_path, s, _beads(1, 19))     # 5 % everywhere: below the threshold for every shop
    out = _run(tmp_path)
    assert _port(out, 'hole_mm') is None and not out['publishable'] and out['reason']


def test_unknown_is_never_counted_as_written(tmp_path):
    # 'missing' and a null value are both unknown; 'not_applicable' is neither written nor missing (not a product that should have it)
    prods = [_prod('bead', 'hole_mm', 'missing') for _ in range(6)] + [_prod('bead', 'hole_mm', 'not_applicable') for _ in range(4)] \
        + [_prod('bead', 'hole_mm', 'page', None)] * 2 + [_prod('bead', 'hole_mm', 'inferred', 1.0) for _ in range(2)]
    _shop(tmp_path, 'a', prods)
    _shop(tmp_path, 'b', _beads(9, 1))       # b and c miss one each: shop a alone would give 100 % of the missing count (row dropped)
    _shop(tmp_path, 'c', _beads(9, 1))
    c = gap.shop_counts(prods, gap.fit_ports(gap.load_pack('craft')))
    assert c['hole_mm'] == [10, 8]            # 4 not applicable left out; 2 null values + 6 missing are missing; inferred counts as a value
    p = _port(_run(tmp_path), 'hole_mm')
    assert p['products_should_have'] == 30 and p['products_missing'] == 10


def test_role_must_carry_the_port(tmp_path):
    # a cord has no hole_mm port: its hole_mm entry does not count; thickness_mm counts for cords
    prods = _beads(5, 5) + [_prod('cord', 'hole_mm', 'missing') for _ in range(3)] + [_prod('cord', 'thickness_mm', 'missing')]
    c = gap.shop_counts(prods, gap.fit_ports(gap.load_pack('craft')))
    assert c['hole_mm'] == [10, 5] and c['thickness_mm'] == [1, 1]


def test_optional_port_is_not_a_fit_port():
    ids = {p['id'] for p in gap.fit_ports(gap.load_pack('craft'))}
    assert 'no_through_hole' not in ids and {'hole_mm', 'thickness_mm'} <= ids


def test_fewer_than_three_shops_not_publishable(tmp_path):
    _shop(tmp_path, 'a', _beads(5, 5))
    _shop(tmp_path, 'b', _beads(5, 5))
    out = _run(tmp_path)
    assert out['publishable'] is False and '3' in out['reason'] and out['ports'] == [] and out['headline'] is None
    jsonschema.validate(out, SCHEMA)


def test_cli_refuses_not_publishable(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gap, 'market_gap', lambda market: {'publishable': False, 'reason': 'too few'})
    out = tmp_path / 'x.json'
    assert gap.main(['craft', '--out', str(out)]) == 2 and not out.exists()


def test_anonymous_and_schema_valid(tmp_path):
    for s in 'abc':
        _shop(tmp_path, s, _beads(6, 4) + [_prod('cord', 'thickness_mm', 'page', 1.0)])
    out = _run(tmp_path)
    jsonschema.validate(out, SCHEMA)
    text = json.dumps(out, ensure_ascii=False).lower()
    for bad in ('secret', 'example.test', 'http', 'www.', 'ro/produs', '.ro"', '12.5'):
        assert bad not in text, bad
    for sid in ('"a"', '"b"', '"c"'):          # shop ids never appear as values
        assert sid not in text


def test_crawl_dates(tmp_path):
    _shop(tmp_path, 'a', _beads(5, 5), crawled='2026-11-29')
    _shop(tmp_path, 'b', _beads(5, 5), crawled='2026-11-20')
    _shop(tmp_path, 'c', _beads(5, 5), crawled='2026-12-01', extra={'note': 'crawled 2026-11-15 with tool'})   # a date in the note is never read
    m = _run(tmp_path)['method']
    assert (m['crawl_date_first'], m['crawl_date_last']) == ('2026-11-20', '2026-12-01')
    assert m['shop_count'] == 3 and m['others_write_threshold_pct'] == gap.OTHERS_WRITE_PCT == 20
    assert m['build_commit'] and m['generated_at'] and m['missing_definition']


def test_missing_build_is_a_loud_error(tmp_path):
    _shop(tmp_path, 'a', _beads(5, 5))
    _shop(tmp_path, 'b', _beads(5, 5))
    _shop(tmp_path, 'c', _beads(5, 5))
    (tmp_path / 'build' / 'c' / 'data' / 'products.json').unlink()
    with pytest.raises(gap.MarketGapError):
        _run(tmp_path)


def test_median_only_with_five_counted_shops(tmp_path):
    """with fewer than 5 counted shops the median is the exact value of a single shop, so it is null"""
    for sid, (w, m) in zip('abcde', [(5, 5), (8, 2), (2, 3), (6, 4), (9, 1)]):
        _shop(tmp_path, sid, _beads(w, m))
    out = _run(tmp_path)
    p = _port(out, 'hole_mm')
    assert p['shops_counted'] == 5 and p['missing_pct_median'] == 40.0
    assert out['method']['min_shops_for_spread'] == 5
    jsonschema.validate(out, SCHEMA)
    q = _port(_run(tmp_path, ids=['a', 'b', 'c', 'd']), 'hole_mm')
    assert q['shops_counted'] == 4 and q['missing_pct_median'] is None


def test_median_counts_only_shops_with_five_products(tmp_path):
    """a shop with 1-2 products for a port would weigh as much as a big shop in the median: it counts in the pooled share only"""
    for sid, (w, m) in zip('abcde', [(5, 5), (8, 2), (2, 3), (6, 4), (9, 1)]):
        _shop(tmp_path, sid, _beads(w, m))
    _shop(tmp_path, 'f', _beads(0, 1))       # 1 product, 100 % missing
    _shop(tmp_path, 'g', _beads(0, 4))       # 4 products, 100 % missing
    out = _run(tmp_path)
    p = _port(out, 'hole_mm')
    assert gap.MIN_PRODUCTS_FOR_MEDIAN == 5
    assert p['shops_counted'] == 7 and p['products_should_have'] == 50 and p['products_missing'] == 20
    assert p['missing_pct_pooled'] == round(100 * 20 / 50, 1)
    assert p['missing_pct_median'] == 40.0           # a..e only; with f and g it would be 50.0
    assert any('%d or more products' % gap.MIN_PRODUCTS_FOR_MEDIAN in n for n in out['method']['notes'])
    jsonschema.validate(out, SCHEMA)
    q = _port(_run(tmp_path, ids=['a', 'b', 'c', 'd', 'f', 'g']), 'hole_mm')
    assert q['shops_counted'] == 6 and q['missing_pct_median'] is None   # only 4 shops with 5+ products


def test_romanian_definitions(tmp_path):
    for s in 'abc':
        _shop(tmp_path, s, _beads(6, 4))
    m = _run(tmp_path)['method']
    for k in ('missing_definition_ro', 'fit_definition_ro'):
        assert isinstance(m[k], str) and len(m[k]) > 40
    assert any(ch in m['missing_definition_ro'] + m['fit_definition_ro'] for ch in 'ăâîșț')   # Romanian text, not English
    assert _run(tmp_path)['schema_version'] == 2


def test_product_label_from_the_pack(tmp_path):
    ports = {p['id']: p for p in gap.fit_ports(gap.load_pack('craft'))}
    assert ports['hole_mm']['label_product_ro'] == 'diametrul găurii'          # the pack's neutral, product-side label
    assert ports['hole_mm']['label_ro'] == 'gaura mărgelelor tale'             # the buyer label stays
    pack = {'ports': [{'key': 'x_mm', 'label_ro': 'x tău'}], 'attr_synonyms': {}}
    assert gap.product_labels(pack) == {}                                       # no label_product_ro in the pack: none (null in the file)
    for s in 'abc':
        _shop(tmp_path, s, _beads(6, 4))
    assert _port(_run(tmp_path), 'hole_mm')['label_product_ro'] == 'diametrul găurii'


def test_a_shop_set_up_but_not_crawled_is_not_a_market_shop(tmp_path):
    """a shop with a crawl.json and no raw rows waits for its crawl (dry run failed, or blocked): it is not in the market yet"""
    _shop(tmp_path, 's1', _beads(2, 1))
    (tmp_path / 'shops' / 's1' / 'raw').mkdir()
    (tmp_path / 'shops' / 's1' / 'raw' / 'products.jsonl').write_text('{}\n', encoding='utf-8')
    w = tmp_path / 'shops' / 'w1'
    w.mkdir(parents=True)
    (w / 'shop.json').write_text(json.dumps({'domain': 'w.example.test', 'pack': 'craft'}), encoding='utf-8')
    (w / 'crawl.json').write_text('{}', encoding='utf-8')
    assert gap.market_shops('craft', tmp_path / 'shops') == ['s1']


def test_one_shop_over_85_pct_of_a_row_drops_it(tmp_path):
    """review irrigation 2026-12-11: the 85 % rule of the pooled counts holds for every port row too (should-have and missing counts)"""
    _shop(tmp_path, 'a', _beads(80, 20))    # 100 of 106 products that should have the port: 94 % from one shop
    _shop(tmp_path, 'b', _beads(2, 1))
    _shop(tmp_path, 'c', _beads(2, 1))
    out = _run(tmp_path)
    assert _port(out, 'hole_mm') is None
    assert any('85%' in n for n in out['method']['notes'])


def test_one_shop_over_85_pct_of_the_missing_drops_the_row(tmp_path):
    _shop(tmp_path, 'a', _beads(1, 18))     # 18 of 19 missing products from one shop (should-have 19 / 29 / 29: no shop over 85 %)
    _shop(tmp_path, 'b', _beads(9, 0))
    _shop(tmp_path, 'c', _beads(8, 1))
    assert _port(_run(tmp_path), 'hole_mm') is None


def test_rows_within_the_share_rule_stay(tmp_path):
    _shop(tmp_path, 'a', _beads(40, 40))    # 80 of 100 products (80 %) and 40 of 46 missing (87 %): the missing count fails
    _shop(tmp_path, 'b', _beads(7, 3))
    _shop(tmp_path, 'c', _beads(7, 3))
    assert _port(_run(tmp_path), 'hole_mm') is None
    _shop(tmp_path, 'd', _beads(5, 5))      # 40 of 51 missing (78 %), 80 of 110 products (73 %): published
    p = _port(_run(tmp_path), 'hole_mm')
    assert p['products_should_have'] == 110 and p['products_missing'] == 51


def test_pooled_is_one_rule_for_every_public_file():
    from portmatch.market import common
    assert common.pooled is gap.pooled and common.MAX_SHARE_PCT == gap.MAX_SHARE_PCT == 85
    assert gap.pooled({'a': 86, 'b': 14}) is None and gap.pooled({'a': 85, 'b': 15}) == 100 and gap.pooled({'a': 5, 'b': 0}) is None
    assert gap.pooled({'a': 0, 'b': 0}) == 0
