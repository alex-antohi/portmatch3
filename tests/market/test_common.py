"""market.common: privacy rule, shared loading and the schema-checked writer."""
import json

import jsonschema
import pytest

from portmatch.build import views
from portmatch.market import common, gap


def _shop(tmp_path, sid, crawled='2026-11-29', matches=None):
    s = tmp_path / 'shops' / sid
    s.mkdir(parents=True)
    (s / 'shop.json').write_text(json.dumps({'domain': 'secret.example', 'name': 'Secret', 'pack': 'craft', 'crawled': crawled, 'note': 'x'}), encoding='utf-8')
    d = tmp_path / 'build' / sid / 'data'
    d.mkdir(parents=True)
    (d / 'products.json').write_text(json.dumps({'format': 1, 'site': 'secret.example', 'pack': 'craft', 'products': []}), encoding='utf-8')
    if matches is not None:
        (d / 'fake_matches.json').write_text(json.dumps(matches), encoding='utf-8')


def test_pooled_hides_one_shop_numbers():
    assert common.pooled({'a': 5, 'b': 5, 'c': 0}) == 10
    assert common.pooled({'a': 7, 'b': 0, 'c': 0}) is None        # one shop adds to it
    assert common.pooled({'a': 86, 'b': 14}) is None              # one shop gives more than 85 %
    assert common.pooled({'a': 85, 'b': 15}) == 100               # 85 % exactly is allowed
    assert common.pooled({'a': 0, 'b': 0}) == 0


def test_pct():
    assert common.pct(1, 3) == 33.3
    assert common.pct(None, 3) is None and common.pct(1, 0) is None


def test_load_market_and_method(tmp_path):
    _shop(tmp_path, 'a', '2026-11-30')
    _shop(tmp_path, 'b', '2026-11-29')
    ctx = common.load_market('craft', build_root=tmp_path / 'build', shops_root=tmp_path / 'shops')
    assert ctx['ids'] == ['a', 'b'] and (ctx['crawl_date_first'], ctx['crawl_date_last']) == ('2026-11-29', '2026-11-30')
    assert ctx['bdir']('a') == tmp_path / 'build' / 'a' and ctx['ports']
    assert common.too_few_shops(ctx)
    m = common.method_base(ctx, 'x')
    assert m['shop_count'] == 2 and m['max_shop_share_pct'] == 85 and m['generated_at'].endswith('Z')
    doc = common.base_doc(ctx, 1, m)
    assert doc['publishable'] is False and doc['market'] == 'craft' and doc['market_name_ro']


def test_read_matches(tmp_path, monkeypatch):
    monkeypatch.setattr(views, 'matches', lambda b, ai_backends=None: json.loads((b / 'data' / 'fake_matches.json').read_text(encoding='utf-8')))   # fake shop: no engine
    _shop(tmp_path, 'a', matches={'format': 2, 'site': 'a', 'buyers': {'x': {}, 'y': {}}, 'matches': [{'product': 'p', 'buyer': 'x', 'verdict': 'fits', 'reason': ''}]})
    n, m = common.read_matches(tmp_path / 'build' / 'a')
    assert n == 2 and m[0]['verdict'] == 'fits'
    with pytest.raises(common.MarketDataError):
        common.read_matches(tmp_path / 'build' / 'nope')


def test_write_public_checks_schema(tmp_path):
    _shop(tmp_path, 'a')
    good = gap.market_gap('craft', build_root=tmp_path / 'build', shops_root=tmp_path / 'shops')   # 1 shop: valid, not publishable
    p = common.write_public('craft', 'market_gap', good, out=tmp_path / 'o' / 'g.json')
    raw = p.read_bytes()
    assert b'\r\n' not in raw and json.loads(raw)['market'] == 'craft'
    with pytest.raises(jsonschema.ValidationError):
        common.write_public('craft', 'market_gap', {'schema_version': 1}, out=tmp_path / 'o' / 'bad.json')
    assert not (tmp_path / 'o' / 'bad.json').exists()


def test_hide_derivable_hides_a_second_count():
    ident = [('total', ['x', 'y', 'z'])]
    assert common.hide_derivable({'total': 10, 'x': 5, 'y': 3, 'z': 2}, ident) == {'total': 10, 'x': 5, 'y': 3, 'z': 2}      # none hidden
    out = common.hide_derivable({'total': 10, 'x': 5, 'y': None, 'z': 2}, ident)
    assert out['y'] is None and sum(v is None for v in out.values()) == 2 and out['x'] == 5       # smallest visible count goes too
    out = common.hide_derivable({'total': None, 'x': 5, 'y': 3, 'z': 2}, ident)
    assert out['total'] is None and out['z'] is None and out['x'] == 5 and out['y'] == 3
    both = {'total': None, 'x': None, 'y': 3, 'z': 2}
    assert common.hide_derivable(both, ident) == both                                              # two hidden: not computable


def test_hide_derivable_cascades():
    ident = [('a', ['b', 'c']), ('b', ['d', 'e'])]
    out = common.hide_derivable({'a': 9, 'b': 5, 'c': None, 'd': 3, 'e': 2}, ident)
    for name, parts in ident:
        assert sum(out[k] is None for k in [name] + parts) != 1, out


def test_placeholder_label():
    assert common.is_placeholder_label('ring wire mm', 'ring_wire_mm')
    assert common.is_placeholder_label('Ring Wire MM', 'ring_wire_mm')
    assert common.is_placeholder_label(None, 'x_mm') and common.is_placeholder_label('', 'x_mm')
    assert not common.is_placeholder_label('diametrul firului', 'ring_wire_mm')


def test_guard_constants():
    assert common.MIN_SHOPS_PER_ROW == 3 and common.MIN_PRODUCTS_PER_ROW == 100
