"""K2: the build reads fact rows (`facts`, no `desc`) where it read `desc`; old raw rows (with `desc`) read as before."""
import json

from portmatch.ai import claude_read
from portmatch.build import classify_role, map_attrs, normalize

BASE = {'id': '1', 'title': 'Item one', 'url': 'https://shop.test/p/1', 'price': 3.0, 'pmax': None, 'price_old': None, 'currency': 'RON', 'stock': True,
        'stock_text': None, 'img': 'https://shop.test/1.jpg', 'categories': ['A'], 'brand': None, 'brand_raw': None, 'sku': 'S1', 'spec': {'Width': '5 mm'},
        'options': [], 'variants': None}
FACT = dict(BASE, facts=[['Hole: 2 mm'], ['Culoare - rosu']], desc_sha256=None)
OLD = dict(BASE, desc='Nice thing. | Hole: 2 mm | Culoare - rosu')


def _norm(tmp_path, row):
    (tmp_path / 'products.jsonl').write_text(json.dumps(row) + '\n', encoding='utf-8')
    out, _ = normalize.normalize_dir(tmp_path, {'origin': 'https://shop.test'})
    return out[0]


def test_normalize_reads_facts_as_desc(tmp_path):
    r = _norm(tmp_path, FACT)
    assert r['desc'] == 'Hole: 2 mm | Culoare - rosu'
    assert r['spec']['Culoare'] == 'rosu'                          # «Key - value» fact lines still give spec


def test_normalize_old_row_unchanged(tmp_path):
    assert _norm(tmp_path, OLD)['desc'] == OLD['desc']
    assert _norm(tmp_path, dict(BASE, desc=''))['desc'] == ''


def test_page_text_readers_take_facts():
    assert classify_role.page_text(FACT) == classify_role.page_text(dict(BASE, desc='Hole: 2 mm | Culoare - rosu'))
    assert 'Description: Hole: 2 mm | Culoare - rosu' in claude_read.page_text(FACT)
    assert claude_read.page_text(OLD).endswith('Description: ' + OLD['desc'])


def test_map_attrs_reads_facts():
    import inspect
    for fn in (map_attrs.extract_attr, map_attrs.unread_lists):
        src = inspect.getsource(fn)
        assert 'row_desc(row)' in src and "row.get('desc')" not in src


def test_a_category_page_that_repeats_a_product_is_no_product(tmp_path):
    rows = [dict(FACT, id='lamps', url='https://shop.test/lamps'), dict(FACT, id='lamps/one', url='https://shop.test/lamps/one.html'),
            dict(FACT, id='two', url='https://shop.test/two', title='Item two'), dict(FACT, id='three', url='https://shop.test/three', price=9.0)]
    (tmp_path / 'products.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    out, rep = normalize.normalize_dir(tmp_path, {'origin': 'https://shop.test'})
    assert [r['id'] for r in out] == ['lamps/one', 'two', 'three']   # a product at a one-part path with its own title or price stays
    assert rep['dropped'] == {'listing_page': 1}
