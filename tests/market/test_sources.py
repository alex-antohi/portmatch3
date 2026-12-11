"""value_sources: unit tests on small fake build outputs (real craft pack: hole_mm for beads, thickness_mm for cords)."""
import json
import re

import jsonschema
import pytest

from portmatch import paths
from portmatch.market import common, sources

SCHEMA = json.loads((paths.SCHEMA / 'value_sources.schema.json').read_text(encoding='utf-8'))


def _prod(role, attr, source, where=None, value=2.0):
    p = {'id': 'ro/produs/secret-id', 'url': 'https://www.secret-shop.example/p', 'title': 'Secret Title', 'price': 12.5, 'role': role,
         'ports': {attr: {'value': None if source in ('missing', 'not_applicable') else value, 'source': source}}}
    if where is not None:
        p['ports'][attr]['where'] = where
    return p


def _shop(tmp_path, sid, products, conflicts=(), crawled='2026-11-29'):
    d = tmp_path / 'build' / sid / 'data'
    d.mkdir(parents=True)
    (d / 'products.json').write_text(json.dumps({'format': 1, 'site': 'secret-shop.example', 'pack': 'craft', 'products': products}), encoding='utf-8')
    items = [{'id': 'c%d' % i, 'type': 'conflict', 'audience': 'owner', 'fields': [{'attr': a}], 'products': [{'u': u, 't': 'Secret Title'}]}
             for i, (a, u) in enumerate(conflicts)]
    (tmp_path / 'build' / sid / 'review_queue.json').write_text(json.dumps({'format': 1, 'items': items}), encoding='utf-8')
    s = tmp_path / 'shops' / sid
    s.mkdir(parents=True)
    (s / 'shop.json').write_text(json.dumps({'domain': 'secret-shop.example', 'name': 'Secret Shop', 'pack': 'craft', 'crawled': crawled, 'note': 'x'}), encoding='utf-8')


def _vals(n_spec=0, n_title=0, n_desc=0, n_missing=0):
    return ([_prod('bead', 'hole_mm', 'page', 'spec: Gaura (key map x, y)') for _ in range(n_spec)]
            + [_prod('bead', 'hole_mm', 'page', 'title') for _ in range(n_title)]
            + [_prod('bead', 'hole_mm', 'page', 'desc') for _ in range(n_desc)]
            + [_prod('bead', 'hole_mm', 'missing') for _ in range(n_missing)])


def _run(tmp_path, ids=None):
    return sources.value_sources('craft', shops=ids, build_root=tmp_path / 'build', shops_root=tmp_path / 'shops')


def _place(doc, pid, rows='places'):
    return next(p for p in doc[rows] if p['id'] == pid)


def test_where_parsing():
    f = sources.place_of
    assert f('page', 'spec: X (key map a, b)') == 'spec' and f('page', 'spec') == 'spec'
    assert f('page', 'variants: S / M') == 'variants' and f('page', 'title') == 'title' and f('page', 'desc') == 'desc'
    assert f('page', 'spec (learned)') == 'spec'
    assert f('page', None) == 'other' and f('page', '') == 'other' and f('page', 'page') == 'other' and f('page', 'bogus: x') == 'other'
    assert f('ai_read', 'title') == 'ai_read' and f('inferred', None) == 'inferred' and f('owner', None) == 'owner'


def test_exact_place_counts(tmp_path):
    ps = _vals(n_spec=2, n_title=3, n_desc=4, n_missing=5) + [_prod('bead', 'hole_mm', 'ai_read'), _prod('bead', 'hole_mm', 'inferred'),
                                                             _prod('bead', 'hole_mm', 'page'), _prod('bead', 'hole_mm', 'not_applicable'),
                                                             _prod('bead', 'hole_mm', 'page', 'variants: a, b')]
    _shop(tmp_path, 'a', ps)
    _shop(tmp_path, 'b', ps)
    _shop(tmp_path, 'c', ps)
    d = _run(tmp_path)
    assert d['publishable'] and d['reason'] is None
    h = d['headline']
    assert h['values_total'] == 3 * 13 and h['free_text_values'] == 3 * 7 and h['structured_values'] == 3 * 3
    assert h['free_text_pct'] == round(100 * 21 / 39, 1)
    got = {p['id']: p['values'] for p in d['places']}
    assert got == {'spec': 6, 'title': 9, 'desc': 12, 'variants': 3, 'ai_read': 3, 'inferred': 3, 'owner': 0, 'other': 3}
    assert _place(d, 'title')['pct'] == round(100 * 9 / 39, 1)
    assert d['ports'] == []                    # fewer than 5 shops: no per-port rows
    jsonschema.validate(d, SCHEMA)


def test_conflicts_count_only_fit_ports(tmp_path):
    cf = [('hole_mm', 'p1'), ('hole_mm', 'p1'), ('thickness_mm', 'p2'), ('colour', 'p3')]      # p1 once; colour is no fit port
    _shop(tmp_path, 'a', _vals(n_title=5), conflicts=cf)
    _shop(tmp_path, 'b', _vals(n_title=5), conflicts=cf)
    _shop(tmp_path, 'c', _vals(n_title=5))
    d = _run(tmp_path)
    assert d['conflicts']['products_conflicting'] == 4


def test_conflict_item_filters(tmp_path):
    _shop(tmp_path, 'a', _vals(n_title=5))
    _shop(tmp_path, 'b', _vals(n_title=5))
    _shop(tmp_path, 'c', _vals(n_title=5))
    q = tmp_path / 'build' / 'a' / 'review_queue.json'
    base = {'fields': [{'attr': 'hole_mm'}], 'products': [{'u': 'x'}]}
    q.write_text(json.dumps({'items': [dict(base, type='missing', audience='owner'), dict(base, type='conflict', audience='portmatch'),
                                       dict(base, type='conflict', audience='owner')]}), encoding='utf-8')
    assert sources.shop_conflicts(json.loads(q.read_text(encoding='utf-8')), {'hole_mm'}) == 1


def test_dominance_gives_null(tmp_path):
    _shop(tmp_path, 'a', _vals(n_title=90, n_spec=10))
    _shop(tmp_path, 'b', _vals(n_title=2))
    _shop(tmp_path, 'c', _vals(n_desc=2))
    d = _run(tmp_path)
    assert d['publishable']
    assert d['headline']['values_total'] is None and d['headline']['free_text_pct'] is None      # 100 of 104 from shop a
    assert _place(d, 'title')['values'] is None and _place(d, 'title')['pct'] is None      # shop a gives 90 of 92
    assert _place(d, 'spec')['values'] is None                                              # one shop adds to it
    assert _place(d, 'desc')['values'] is None
    assert _place(d, 'owner')['values'] == 0
    assert d['headline']['structured_values'] is None and d['headline']['free_text_values'] is None
    assert d['conflicts']['products_conflicting'] == 0
    jsonschema.validate(d, SCHEMA)


def test_null_total_gives_null_percent(tmp_path):
    _shop(tmp_path, 'a', _vals(n_title=95))
    _shop(tmp_path, 'b', _vals(n_title=1))
    _shop(tmp_path, 'c', _vals(n_title=1))
    d = _run(tmp_path)
    h = d['headline']
    assert h['values_total'] is None and h['free_text_pct'] is None
    assert all(p['pct'] is None for p in d['places'])


def test_ports_only_with_five_shops(tmp_path):
    for s in 'abcde':
        _shop(tmp_path, s, _vals(n_spec=8, n_title=12, n_desc=4) + [_prod('cord', 'thickness_mm', 'page', 'desc', 1.0) for _ in range(2)])
    d = _run(tmp_path)
    assert d['method']['shop_count'] == 5
    pid = {p['id']: p for p in d['ports']}
    h = pid['hole_mm']
    assert h['values'] == 120 and h['label_ro'] and {x['id']: x['values'] for x in h['places']}['title'] == 60
    assert 'thickness_mm' not in pid        # 10 values: under the row minimum of products, as in the gap file
    jsonschema.validate(d, SCHEMA)


def test_port_row_needs_three_shops_with_values(tmp_path):
    for s in 'abcde':
        _shop(tmp_path, s, _vals(n_title=60) if s in 'ab' else _vals(n_missing=5))
    d = _run(tmp_path)
    assert d['publishable'] and 'hole_mm' not in {p['id'] for p in d['ports']}


def test_a_hidden_place_cannot_be_computed_from_the_total(tmp_path):
    _shop(tmp_path, 'a', _vals(n_title=10, n_spec=5))
    _shop(tmp_path, 'b', _vals(n_title=10))
    _shop(tmp_path, 'c', _vals(n_title=10))
    d = _run(tmp_path)
    assert _place(d, 'spec')['values'] is None                      # one shop adds to it
    hidden = [p for p in d['places'] if p['values'] is None]
    assert d['headline']['values_total'] is None or len(hidden) >= 2
    s = d['headline']['structured_values']
    assert s is None or _place(d, 'variants')['values'] is None
    assert all(p['pct'] is None for p in hidden)
    jsonschema.validate(d, SCHEMA)


def test_fewer_than_three_shops_not_publishable(tmp_path):
    _shop(tmp_path, 'a', _vals(n_title=5))
    _shop(tmp_path, 'b', _vals(n_title=5))
    d = _run(tmp_path)
    assert d['publishable'] is False and '3' in d['reason'] and d['headline'] is None and d['places'] == [] and d['ports'] == []
    jsonschema.validate(d, SCHEMA)


def test_cli_refuses_not_publishable(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sources, 'value_sources', lambda market: {'publishable': False, 'reason': 'too few'})
    out = tmp_path / 'x.json'
    assert sources.main(['craft', '--out', str(out)]) == 2 and not out.exists()


def test_cli_writes_short_output(tmp_path, monkeypatch, capsys):
    for s in 'abc':
        _shop(tmp_path, s, _vals(n_spec=1, n_title=4, n_desc=3))
    doc = _run(tmp_path)
    monkeypatch.setattr(sources, 'value_sources', lambda market: doc)
    out = tmp_path / 'o' / 'v.json'
    assert sources.main(['craft', '--out', str(out)]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) <= 3
    raw = out.read_bytes()
    assert b'\r\n' not in raw and json.loads(raw)['market'] == 'craft'


def test_cli_error_exit_1(tmp_path, monkeypatch, capsys):
    def boom(market):
        raise common.MarketDataError('missing file')
    monkeypatch.setattr(sources, 'value_sources', boom)
    assert sources.main(['craft', '--out', str(tmp_path / 'x.json')]) == 1 and not (tmp_path / 'x.json').exists()


def test_missing_queue_is_a_loud_error(tmp_path):
    for s in 'abc':
        _shop(tmp_path, s, _vals(n_title=5))
    (tmp_path / 'build' / 'c' / 'review_queue.json').unlink()
    with pytest.raises(common.MarketDataError):
        _run(tmp_path)


def test_anonymous(tmp_path):
    for s in 'abc':
        _shop(tmp_path, s, _vals(n_spec=3, n_title=4, n_desc=4), conflicts=[('hole_mm', 'secret-product-u')])
    d = _run(tmp_path)
    text = json.dumps(d, ensure_ascii=False).lower()
    for bad in ('secret', 'shop.example', 'http', 'www.', 'ro/produs', '12.5', 'secret-id', 'secret-product-u'):
        assert bad not in text, bad
    for sid in ('"a"', '"b"', '"c"'):
        assert sid not in text


def test_method_text(tmp_path):
    for s in 'abc':
        _shop(tmp_path, s, _vals(n_title=4, n_desc=4))
    m = _run(tmp_path)['method']
    assert m['shop_count'] == 3 and m['build_commit'] and m['crawl_date_first'] == '2026-11-29'
    assert 'first' in m['place_definition'] and 'spec' in m['place_order'] and 'title' in m['place_order']
    assert 'crawler' in m['crawler_note'] and 'filter' in m['structured_note'] and 'never' in m['spec_table_note']


def test_no_market_word_in_code():
    src = (paths.ROOT / 'portmatch' / 'market' / 'sources.py').read_text(encoding='utf-8').lower()
    for w in ('bead', 'mărgel', 'margel', 'cord', 'hole', 'thread', 'needle', 'fabric', 'craft', 'wheel', 'car '):
        assert not re.search(r'\b%s' % re.escape(w), src), w
