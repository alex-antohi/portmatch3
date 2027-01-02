"""rows: saved crawl pages -> raw product rows. Hand-made fixtures, no network. Real dry-run snapshots are used only when present."""
import json
import re
from pathlib import Path

import jsonschema
import pytest

from portmatch import paths
from portmatch.extract import rows as R
from portmatch.extract.snapshot import Snapshot
from portmatch.ids import key

FIX = Path(__file__).parent / 'fixtures'
RAW_SCHEMA = json.loads((paths.SCHEMA / 'raw_row.schema.json').read_text(encoding='utf-8'))
REPORT_SCHEMA = json.loads((paths.SCHEMA / 'rows_report.schema.json').read_text(encoding='utf-8'))
CRAWL_SCHEMA = json.loads((paths.SCHEMA / 'shop_crawl.schema.json').read_text(encoding='utf-8'))
U = 'https://shop.test/p/item-77'


def page(name):
    return (FIX / name).read_bytes()


def row_of(name, cfg=None, url=U, final_url=None):
    r, info = R.extract_row(page(name), url, cfg, final_url)
    return r, info


# ---------------------------------------------------------------- number and availability
@pytest.mark.parametrize('raw, want', [
    ('48.97 Lei', 48.97), ('1.234,50', 1234.5), ('1,234.50', 1234.5), ('1 234,5', 1234.5), ('1\xa0234,50 lei', 1234.5),
    ('12,5', 12.5), ('3', 3.0), (7, 7.0), ('1.234.567', 1234567.0), ('free', None), ('', None), (None, None), (True, None)])
def test_parse_number(raw, want):
    assert R.parse_number(raw) == want


@pytest.mark.parametrize('raw, want', [
    ('https://schema.org/InStock', True), ('LimitedAvailability', True), ('available', True), ('last_remaining_items', True),
    ('https://schema.org/OutOfStock', False), ('unavailable', False), ('out of stock', False), ('SoldOut', False),
    ('https://schema.org/BackOrder', None), ('', None), (None, None)])
def test_availability(raw, want):
    assert R.availability(raw) is want


# ---------------------------------------------------------------- JSON-LD
def test_jsonld_graph_picks_the_product_of_this_page():
    r, info = row_of('rows_jsonld_graph.html', url='https://shop.test/p/widget-a')
    assert r['title'] == 'Widget & A'                       # entities unescaped
    assert (r['id'], r['sku'], r['brand']) == ('991', 'W-1', 'Acme')
    assert (r['price'], r['pmax'], r['currency'], r['stock']) == (10.5, 12.0, 'EUR', True)   # lowest and highest offer; one in stock
    assert r['img'] == 'https://shop.test/img/a.jpg'        # ImageObject, made absolute
    assert r['desc'] == 'Line one. | Line two'
    assert r['spec'] == {'Width': '5 mm'}
    assert r['categories'] == ['Tools', 'Drills']           # sorted by position, home and the product (no link) dropped
    assert r['url'] == 'https://shop.test/p/widget-a'       # canonical
    assert info['sources']['price'] == 'jsonld' and info['sources']['categories'] == 'jsonld'
    jsonschema.validate(r, RAW_SCHEMA)


def test_jsonld_other_product_node_is_not_taken_for_this_page():
    r, _ = row_of('rows_jsonld_graph.html', url='https://shop.test/p/other')
    assert (r['sku'], r['price']) == ('O-1', 1.0)


def test_jsonld_product_group_variants_and_aggregate_offer():
    r, _ = row_of('rows_jsonld_group.html')
    assert r['title'] == 'Cord set' and r['id'] == 'G1' and r['sku'] is None
    assert (r['price'], r['pmax'], r['currency']) == (4.0, 9.0, 'RON')
    assert r['desc'] == 'A set. | Second line.'      # newlines of a plain text description become lines
    assert r['variants'] is None and r['options'] == []


def test_jsonld_broken_json_is_ignored():
    html = b'<html><script type="application/ld+json">{oops</script><h1>T</h1><meta property="og:type" content="product"><meta property="product:price:amount" content="2"></html>'
    r, info = R.extract_row(html, U, {})
    assert r['price'] == 2.0 and info['sources']['price'] == 'og'


# ---------------------------------------------------------------- microdata, Open Graph
def test_microdata_product_with_nested_offer_and_brand():
    r, info = row_of('rows_microdata.html', url='https://shop.test/beads/round/5-item-m.html')
    assert (r['title'], r['sku'], r['brand']) == ('Item M', 'SM1', 'Bx')
    assert (r['price'], r['currency'], r['stock']) == (7.25, 'RON', True)
    assert r['img'] == 'https://shop.test/m.jpg' and r['desc'] == 'Soft beads.'
    assert r['categories'] == ['Beads', 'Round']            # the icon-only home crumb is still the first one
    assert r['url'] == 'https://shop.test/beads/round/5-item-m.html'
    assert info['sources']['price'] == 'microdata' and info['sources']['categories'] == 'microdata'
    assert 'REL' not in json.dumps(r)                       # the nested Product scope is not this product


def test_open_graph_product_and_no_price_from_random_numbers():
    r, info = row_of('rows_og.html')
    assert (r['title'], r['price'], r['currency'], r['stock'], r['sku']) == ('Item O', 3.5, 'RON', False, 'O-9')
    assert r['img'] == 'https://shop.test/o.jpg' and r['desc'] == 'About O'
    assert info['sources']['price'] == 'og'


def test_price_is_never_guessed():
    html = b'<html><h1>Item</h1><span class="code">X-1</span><p>Order 0123456789 or pay 55 now</p></html>'
    r, _ = R.extract_row(html, U, {'sku': '.code'})
    assert r['sku'] == 'X-1' and r['price'] is None and r['pmax'] is None and r['price_old'] is None and r['currency'] is None


def test_no_price_and_no_sku_is_not_a_product():
    r, info = row_of('rows_category.html')
    assert r is None and info['skip'] == 'no_product_data'


# ---------------------------------------------------------------- microdata of another product on the page (accessory / related widgets, listings)
MU = 'https://shop.example.test/drills/drill-d1-p100'


def _md_block(name, price, url=None, brand='Bw', img='/i/x.jpg', itemid=None):
    u = '<link itemprop="url" href="%s">' % url if url else ''
    i = ' itemid="%s"' % itemid if itemid else ''
    return ('<div itemscope itemtype="https://schema.org/Product"%s>%s<span itemprop="name">%s</span><span itemprop="brand">%s</span>'
            '<img itemprop="image" src="%s"><div itemprop="offers" itemscope itemtype="https://schema.org/Offer">'
            '<meta itemprop="price" content="%s"><meta itemprop="priceCurrency" content="RON"></div></div>' % (i, u, name, brand, img, price))


def _md_page(h1, *blocks, head='', extra=''):
    return ('<html><head>%s</head><body><h1>%s</h1><span class="code">D-1</span>%s%s'
            '<table class="spec"><tr><td>Power</td><td>701 W</td></tr></table></body></html>' % (head, h1, ''.join(blocks), extra)).encode('utf-8')


def test_microdata_block_whose_url_matches_the_page_wins_over_an_earlier_accessory_block():
    acc = _md_block('Drill bit HSS 4 mm', 1, url='/bits/bit-4-p200', brand='Bb', img='/i/bit.jpg')
    main = _md_block('Drill D1 701 W', 450, url=MU, brand='Dk', img='/i/d1.jpg')
    r, info = R.extract_row(_md_page('Drill D1 701 W', acc, main), MU, {})
    assert (r['title'], r['price'], r['brand'], r['img']) == ('Drill D1 701 W', 450.0, 'Dk', 'https://shop.example.test/i/d1.jpg')
    assert info['sources']['price'] == 'microdata'


def test_microdata_itemid_and_canonical_url_match_the_page():
    acc = _md_block('Drill bit HSS 4 mm', 1, url='/bits/bit-4-p200')
    main = _md_block('Drill D1', 450, itemid='https://shop.example.test/d1')
    head = '<link rel="canonical" href="https://shop.example.test/d1">'
    r, _ = R.extract_row(_md_page('Drill D1', acc, main, head=head), MU + '?ref=x', {})
    assert (r['title'], r['price']) == ('Drill D1', 450.0)


def test_a_canonical_link_to_the_home_page_is_not_the_url_of_a_product():
    head = '<link rel="canonical" href="https://shop.example.test/">'
    r, _ = R.extract_row(_md_page('Drill D1', _md_block('Drill D1', 450), head=head), MU, {})
    assert r['url'] == MU


def test_only_widget_blocks_give_the_h1_and_no_price_brand_or_image_of_another_product():
    widget = '<div class="related-products">%s%s</div>' % (_md_block('Drill bit HSS 4 mm', 1, url='/bits/bit-4-p200'),
                                                             _md_block('Drill bit HSS 5 mm', 2, url='/bits/bit-5-p201'))
    r, info = R.extract_row(_md_page('Drill D1 701 W', widget), MU, {'sku': '.code'})
    assert r['title'] == 'Drill D1 701 W' and info['sources']['title'] == 'default'
    assert (r['price'], r['brand'], r['img'], r['currency']) == (None, None, None, None)
    assert r['spec'] == {'Power': '701 W'}                  # the page's own values stay
    # without a sku the page is not a row: the price stays unknown, it is never taken from the widget
    assert R.extract_row(_md_page('Drill D1 701 W', widget), MU, {})[0] is None


def test_one_block_of_another_url_whose_name_is_not_the_h1_is_not_this_product():
    acc = _md_block('Drill bit HSS 4 mm', 1, url='/bits/bit-4-p200')
    r, _ = R.extract_row(_md_page('Drill D1 701 W', acc), MU, {'sku': '.code'})
    assert (r['title'], r['price'], r['brand']) == ('Drill D1 701 W', None, None)
    # one block whose name holds the h1 is this product, even under a short id url
    r, _ = R.extract_row(_md_page('Drill D1', _md_block('Dk Drill D1 701 W', 450, url='/p/100', brand='Dk')), MU, {})
    assert (r['title'], r['price'], r['brand']) == ('Dk Drill D1 701 W', 450.0, 'Dk')


def test_several_blocks_without_url_first_name_not_the_h1_gives_no_price():
    r, _ = R.extract_row(_md_page('Drill D1', _md_block('Bit kit', 9), _md_block('Case', 5)), MU, {'sku': '.code'})
    assert (r['title'], r['price'], r['brand']) == ('Drill D1', None, None)


def test_a_block_named_as_the_h1_is_this_product_even_after_a_widget_block():
    r, _ = R.extract_row(_md_page('Drill D1', _md_block('Bit kit', 9), _md_block('Drill D1', 450, brand='Dk')), MU, {})
    assert (r['title'], r['price'], r['brand']) == ('Drill D1', 450.0, 'Dk')


def test_one_block_without_url_is_still_read_as_before():
    r, _ = R.extract_row(_md_page('Drill D1 - 701 W, in a case', _md_block('Drill D1', 450, brand='Dk')), MU, {})
    assert (r['title'], r['price'], r['brand']) == ('Drill D1', 450.0, 'Dk')


def test_a_listing_page_is_not_a_product_row():
    items = ''.join(_md_block('Drill bit HSS %d mm' % n, n, url='/bits/bit-%d-p2%02d' % (n, n)) for n in range(3, 8))
    page_ = _md_page('Metal drill bits', '<ul class="products">%s</ul>' % items)
    r, info = R.extract_row(page_, 'https://shop.example.test/bits/metal-c900', {'sku': '.code'})
    assert r is None and info['skip'] == 'no_product_data'


def test_a_product_page_with_a_related_list_is_still_a_row():
    items = ''.join(_md_block('Drill bit HSS %d mm' % n, n, url='/bits/bit-%d-p2%02d' % (n, n)) for n in range(3, 8))
    main = _md_block('Drill D1', 450, url=MU, brand='Dk')
    r, _ = R.extract_row(_md_page('Drill D1', main, '<div class="accessories">%s</div>' % items), MU, {})
    assert (r['title'], r['price'], r['brand']) == ('Drill D1', 450.0, 'Dk')
    r, _ = R.extract_row(_md_page('Drill D1', '<section id="similar-products">%s</section>' % items), MU, {'sku': '.code'})
    assert (r['title'], r['price']) == ('Drill D1', None)


# ---------------------------------------------------------------- generic page defaults
def test_shop_platform_defaults():
    r, info = row_of('rows_woo.html')
    assert (r['title'], r['sku'], r['price'], r['price_old']) == ('Cord 1mm', 'WC-77', 1234.5, 20.0)   # the related block's price is not read
    assert r['spec'] == {'Diameter': '1 mm', 'Colour': 'Red, Blue'}
    assert r['categories'] == ['Cords', 'Wax cord']
    assert r['desc'] == 'Waxed cord. | Good for knots.'          # the tab heading is dropped
    assert r['currency'] is None                                 # nothing says it: stays unknown
    assert info['sources']['price'] == 'default'
    assert R.extract_row(page('rows_woo.html'), U, {'currency': 'RON'})[0]['currency'] == 'RON'


def test_definition_list_spec():
    r, _ = row_of('rows_dl.html', {'sku': '.code'})
    assert r['spec'] == {'Hole': '2 mm', 'Colour': 'Red'} and r['sku'] == 'D-1'


def test_plain_table_spec_only_two_column_tables_outside_the_menu():
    r, _ = row_of('rows_plain_table.html', {'sku': '.code'})
    assert r['spec'] == {'Length': '10 cm', 'Weight': '5 g'}


def test_plain_table_is_used_only_when_nothing_better_exists():
    html = page('rows_woo.html').replace(b'</body>', b'<table><tr><th>Junk</th><td>1</td></tr></table></body>')
    r, _ = R.extract_row(html, U, {})
    assert 'Junk' not in r['spec'] and 'Diameter' in r['spec']


# ---------------------------------------------------------------- the shop's own rows object
SEL = {'title': '#main h1', 'price': ['span.nope', '#main span.price_offer'], 'price_old': '#main span.price_cut', 'sku': '#main .code b',
       'desc_after': '#main > table', 'image': '#main a.lightbox@href', 'stock': '#main .stock', 'stock_out_regex': '(?i)stoc epuizat',
       'breadcrumb': '#main .navigation a', 'id_from_url': r'-(\d+)$', 'currency': 'RON'}


def test_selectors_win_over_jsonld_and_og():
    r, info = row_of('rows_selectors.html', SEL)
    assert r['title'] == 'Item S'                                # config beats LD title and OG title; spaces collapsed
    assert (r['price'], r['price_old'], r['currency']) == (1234.5, 1500.0, 'RON')   # not the LD price 99 EUR, not the side box
    assert r['sku'] == 'S-55' and r['id'] == '77'
    assert r['img'] == 'https://shop.test/big/s.jpg'             # @attr, made absolute
    assert (r['stock'], r['stock_text']) == (False, 'Stoc epuizat')
    assert r['categories'] == ['Cat One', 'Cat Two']
    assert r['desc'] == 'First free line. | Second free line. | Third line'   # text after the table, bare text node included
    assert info['sources']['title'] == 'config' and info['sources']['id'] == 'id_from_url' and info['sources']['desc'] == 'config'


def test_without_selectors_the_same_page_uses_jsonld():
    r, info = row_of('rows_selectors.html')
    assert (r['title'], r['sku'], r['price'], r['currency']) == ('LD title', 'LD-1', 99.0, 'EUR') and info['sources']['title'] == 'jsonld'


def test_stock_in_regex_and_sku_into_spec_and_seller_brand_and_first_crumb():
    cfg = dict(SEL, stock_out_regex='nomatch', stock_in_regex='(?i)epuizat', spec_sku_key='Cod produs', brand_seller_names=['Item-S'],
               brand='h1', breadcrumb_skip_first=False)
    r, _ = row_of('rows_selectors.html', cfg)
    assert r['stock'] is True and r['spec'] == {'Cod produs': 'S-55'}
    assert (r['brand'], r['brand_raw']) == (None, 'Item S')
    assert r['categories'] == ['Home', 'Cat One', 'Cat Two']


def test_json_attr_source():
    cfg = {'json_attr': {'selector': '#pd', 'attr': 'data-p', 'fields': {
        'id': 'id_product', 'title': 'name', 'sku': 'reference', 'price': 'price_amount', 'price_old': 'price_without_reduction',
        'price_old_if': 'has_discount', 'availability': 'availability', 'quantity': 'quantity', 'stock_text': 'availability_message',
        'image': ['cover.large.url', 'cover.bySize.x.url'], 'description': ['description_short', 'description'], 'spec_list': 'features'}},
        'currency': 'RON', 'spec_sku_key': 'Cod produs'}
    r, info = row_of('rows_json_attr.html', cfg)
    assert (r['id'], r['title'], r['sku'], r['price'], r['price_old'], r['currency']) == ('42', 'Item J & K', 'J-1', 4.5, 6.0, 'RON')
    assert r['stock'] is True                                    # availability word wins over quantity 0
    assert r['img'] == 'https://shop.test/j.jpg' and r['desc'] == 'Para 1 | Para 2'
    assert r['spec'] == {'Colour': 'Red, Blue', 'Size': '8/0', 'Cod produs': 'J-1'}
    assert info['sources']['price'] == 'json_attr'
    html = page('rows_json_attr.html').replace(b'&quot;has_discount&quot;: true', b'&quot;has_discount&quot;: false')
    assert R.extract_row(html, U, cfg)[0]['price_old'] is None   # a crossed-out price only when the shop says there is a discount


def test_id_falls_back_to_sku_then_url():
    r, _ = row_of('rows_woo.html')
    assert r['id'] == 'WC-77'
    html = b'<html><h1>T</h1><meta property="og:type" content="product"><meta property="product:price:amount" content="2"></html>'
    assert R.extract_row(html, U, {})[0]['id'] == U


def test_missing_values_stay_missing():
    r, _ = R.extract_row(b'<html><h1>T</h1><meta property="og:type" content="product"><meta property="product:price:amount" content="2"></html>', U, {})
    assert (r['sku'], r['brand'], r['brand_raw'], r['img'], r['currency'], r['stock'], r['stock_text'], r['price_old'], r['pmax']) == (None,) * 9
    assert (r['categories'], r['spec'], r['desc'], r['options'], r['variants']) == ([], {}, '', [], None)
    jsonschema.validate(r, RAW_SCHEMA)


def test_redirected_page_url_comes_from_the_final_url():
    r, _ = R.extract_row(page('rows_og.html'), 'https://shop.test/old', {}, 'https://shop.test/new')
    assert r['url'] == 'https://shop.test/new'


# ---------------------------------------------------------------- schemas
def test_rows_object_is_documented_and_strict():
    props = CRAWL_SCHEMA['properties']['rows']['properties']
    assert all(p.get('description') or p.get('oneOf') for p in props.values())
    assert 'rows' not in CRAWL_SCHEMA['required']
    base = dict(CFG)
    jsonschema.validate(base, CRAWL_SCHEMA)
    bad = dict(base, rows={'title': 'h1', 'nope': 1})
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, CRAWL_SCHEMA)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(dict(base, rows={'json_attr': {'selector': '#x'}}), CRAWL_SCHEMA)


# ---------------------------------------------------------------- build_rows on a fake snapshot
CFG = {'format': 1, 'strategy': 'sitemap_all', 'sitemap': '/s.xml', 'delay_s': 1.0, 'user_agent': None, 'cap': None, 'follow_pages': False,
       'related_selectors': None, 'facet_selectors': None, 'notes': [], 'todo_dry_run': [], 'rows': {'currency': 'RON'}}
GOOD = ('<html><script type="application/ld+json">{"@type":"Product","name":"Item %s","sku":"S%s","offers":{"price":"%s"}}</script></html>')


def res(url, body, status=200, final_url=None):
    return {'url': url, 'final_url': final_url or url, 'status': status, 'body': body if isinstance(body, bytes) else body.encode('utf-8'),
            'content_type': 'text/html', 'fetched_at': '2026-12-02T01:00:00Z'}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, 'CRAWL', tmp_path / 'crawl')
    sd = tmp_path / 'shops' / 's1'
    sd.mkdir(parents=True)
    (sd / 'shop.json').write_text(json.dumps({'origin': 'https://shop.test'}), encoding='utf-8')
    (sd / 'crawl.json').write_text(json.dumps(CFG), encoding='utf-8')
    return tmp_path


def make_snapshot(env, crawl_id='2026-12-02'):
    s = Snapshot('s1', crawl_id, root=env / 'crawl')
    s.save(res('https://shop.test/robots.txt', 'User-agent: *'), 'robots', keep_body=True)
    s.save(res('https://shop.test/p/a-1', GOOD % ('A', '1', '10')), 'product', keep_body=True)
    s.save(res('https://shop.test/p/b-2', GOOD % ('B', '2', '20')), 'product', keep_body=True)
    s.save(res('http://shop.test/p/a-1/', GOOD % ('A again', '1', '11')), 'product', keep_body=True)           # same key as the first
    s.save(res('https://shop.test/p/gone-3', 'not found', status=404), 'product', keep_body=True)
    s.save(res('https://shop.test/p/moved-4', rows_category(), final_url='https://shop.test/cat/four'), 'product', keep_body=True)
    s.save(res('https://shop.test/cat/one', GOOD % ('Listing', '9', '99')), 'listing', keep_body=True)
    return s


def rows_category():
    return page('rows_category.html')


def build(env, **kw):
    return R.build_rows('s1', shops_root=env / 'shops', out=env / 'out' / 'products.jsonl', **kw)


def test_build_rows_end_to_end(env):
    make_snapshot(env)
    rep = build(env)
    rows = [json.loads(ln) for ln in (env / 'out' / 'products.jsonl').read_text(encoding='utf-8').splitlines()]
    assert [r['sku'] for r in rows] == ['S1', 'S2']                       # product lines only; listing ignored; duplicate key once
    assert rows[0]['currency'] == 'RON' and rows[0]['price'] == 10.0 and rows[0]['title'] == 'Item A'
    pg = rep['pages']
    assert pg['product_pages'] == 5 and pg['rows'] == 2
    assert pg['skipped'] == {'status_not_200': 1, 'no_product_data': 1, 'duplicate_key': 1}
    assert {s['reason'] for s in rep['skipped_urls']} == {'status_not_200', 'no_product_data', 'duplicate_key'}
    assert rep['fill']['price'] == 2 and rep['fill']['brand'] == 0 and rep['sources']['price'] == {'jsonld': 2}
    on_disk = json.loads((env / 'out' / 'products.report.json').read_text(encoding='utf-8'))
    assert on_disk == rep
    jsonschema.validate(on_disk, REPORT_SCHEMA)
    assert b'\r' not in (env / 'out' / 'products.jsonl').read_bytes() and (env / 'out' / 'products.report.json').read_bytes().endswith(b'\n')
    v = jsonschema.Draft202012Validator(RAW_SCHEMA)
    assert not any(list(v.iter_errors(r)) for r in rows)


def test_newest_crawl_is_the_default_and_an_id_can_be_named(env):
    make_snapshot(env, '2026-12-01')
    s = Snapshot('s1', '2026-12-03', root=env / 'crawl')
    s.save(res('https://shop.test/p/z-9', GOOD % ('Z', '9', '5')), 'product', keep_body=True)
    assert build(env)['crawl_id'] == '2026-12-03'
    rep = build(env, crawl_id='2026-12-01')
    assert rep['crawl_id'] == '2026-12-01' and rep['pages']['rows'] == 2
    with pytest.raises(ValueError, match='no pages.jsonl'):
        build(env, crawl_id='1999-01-01')


def test_no_crawl_is_an_error(env):
    with pytest.raises(ValueError, match='no crawl found'):
        build(env)


def test_snapshot_is_read_only_and_a_cut_last_line_is_ignored(env):
    s = make_snapshot(env)
    pj = s.dir / 'pages.jsonl'
    with open(pj, 'ab') as f:
        f.write(b'{"url":"https://shop.test/p/cut-5","kind":"prod')      # the crawler is writing this line right now
    before = {p: p.read_bytes() for p in s.dir.rglob('*') if p.is_file()}
    rep = build(env)
    assert rep['pages']['rows'] == 2
    assert {p: p.read_bytes() for p in s.dir.rglob('*') if p.is_file()} == before


def test_rows_are_deterministic(env):
    make_snapshot(env)
    a = build(env)['sha256']
    assert build(env)['sha256'] == a


def test_default_output_path_helper(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, 'ROWS', tmp_path)
    assert paths.rows_path('x') == tmp_path / 'x' / 'products.jsonl'


def test_cli_short_output_and_exit_codes(env, monkeypatch, capsys):
    make_snapshot(env)
    monkeypatch.setattr(paths, 'SHOPS', env / 'shops')
    out = env / 'cli' / 'p.jsonl'
    assert R.main(['s1', '--out', str(out)]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert 2 <= len(lines) <= 10 and lines[-1].startswith('rows: 2 of 5') and (env / 'cli' / 'p.report.json').exists()
    assert R.main(['s1', '--crawl-id', 'nope', '--out', str(out)]) == 2
    assert capsys.readouterr().out.startswith('ERROR')
    Snapshot('s1', '2026-12-09', root=env / 'crawl').save(res('https://shop.test/p/n-1', 'x'), 'product', keep_body=True)
    assert R.main(['s1', '--out', str(out)]) == 3                          # newest crawl has no rows


# ---------------------------------------------------------------- the code has no shop or domain words
def test_no_shop_or_domain_words_in_code():
    bad = re.compile(r'\d{2}m|bead|perle|craft|sewing|\.ro', re.I)
    p = Path(R.__file__)
    assert not bad.search(p.read_text(encoding='utf-8')), bad.search(p.read_text(encoding='utf-8')).group(0)
    assert b'\r\n' not in p.read_bytes()


# ---------------------------------------------------------------- label blocks and a sku inside a label text
LABELS = (b'<html><h1>T</h1><div class="sub"><span>Code: AB-12</span></div><div class="fields">'
          b'<div class="camp" data-id="d"><h3>Description:</h3><div class="md"><p>Para one</p><p>Para two</p></div></div>'
          b'<div class="camp"><h3>Width (mm)*:</h3>\n   350, 400   </div>'
          b'<div class="camp"><h3>Data:</h3><div class="md"><p><b>Material:</b> metal</p></div></div></div>'
          b'<ul><li class="l0 on"><div class="lab"><a href="/a">Cat A</a></div><ul><li class="l1 on"><a class="lab" href="/a/b">Cat B</a></li></ul></li></ul></html>')
LCFG = {'sku': '.sub span', 'sku_regex': r':\s*(\S+)$', 'desc': 'div.camp[data-id="d"] .md', 'spec_table': 'div.fields',
        'spec_row': 'div.camp:not([data-id="d"])', 'spec_row_key': 'h3',
        'breadcrumb': 'li.l0.on > div.lab a, li.l1.on > a.lab', 'breadcrumb_skip_first': False}


def test_label_blocks_sku_regex_and_active_menu_categories():
    r, _ = R.extract_row(LABELS, U, LCFG)
    assert r['sku'] == 'AB-12' and r['price'] is None and r['desc'] == 'Para one | Para two'
    assert r['spec'] == {'Width (mm)*': '350, 400', 'Data': 'Material: metal'}      # the value is the block text without its label
    assert r['categories'] == ['Cat A', 'Cat B']


def test_open_graph_image_alone_is_used_on_a_product_page_without_a_product_tag():
    html = b'<html><head><meta property="og:type" content="website"><meta property="og:title" content="T - Site"><meta property="og:image" content="/i.jpg"></head><body><h1>T</h1><span class="code">C-1</span></body></html>'
    r, info = R.extract_row(html, U, {'sku': '.code'})
    assert r['img'] == 'https://shop.test/i.jpg' and r['title'] == 'T' and info['sources']['img'] == 'og'   # only the image: og:title carries the site name


def test_double_escaped_entities_are_decoded():
    # a shop that escapes HTML twice in its JSON-LD (&amp;quot;) must not leave «&quot;» in the row text
    assert R._strip('Logic&amp;quot; filtrează') == 'Logic" filtrează'
    assert R._clean('a &amp;amp; b') == 'a & b'
    assert R.text_lines('<p>x &amp;quot;y&amp;quot;</p>') == ['x "y"']
    assert R._strip('5 &lt; 6') == '5 < 6'


def test_spec_from_description_lines_needs_a_run_of_key_value_lines():
    html = (b'<html><h1>T</h1><span class="code">C-1</span><div id="d"><p>Intro: this is a long sentence, not a spec line at all here.</p>'
            b'<p>Specs:</p><p>Height: 47U<br/>Load capacity: 1000kg<br/>Colour: black RAL 9005</p><p>Plain closing line.</p><p>Note: one more</p></div>'
            b'<script type="application/ld+json">{"@type":"Product","name":"T","description":"Shipping note.","offers":{"price":"5"}}</script></html>')
    cfg = {'sku': '.code', 'desc': '#d'}
    r, _ = R.extract_row(html, U, cfg)
    assert r['spec'] == {} and r['desc'].startswith('Intro')                      # off by default; the shop's block beats the JSON-LD note
    r, _ = R.extract_row(html, U, dict(cfg, spec_from_desc=True))
    assert r['spec'] == {'Height': '47U', 'Load capacity': '1000kg', 'Colour': 'black RAL 9005'}   # a run of 3 lines; single "Note:" lines stay text
    assert 'Height: 47U' in r['desc']


def test_desc_merge_keeps_the_json_ld_text_the_shop_block_lacks():
    html = (b'<html><h1>T</h1><div id="d"><p>Long block text.</p></div><script type="application/ld+json">'
            b'{"@type":"Product","name":"T","sku":"S","description":"Short facts: 4 fans, 800kg."}</script></html>')
    r, _ = R.extract_row(html, U, {'desc': '#d'})
    assert r['desc'] == 'Long block text.'                                         # default: the block replaces the JSON-LD text
    r, _ = R.extract_row(html, U, {'desc': '#d', 'desc_merge': True})
    assert r['desc'] == 'Long block text. | Short facts: 4 fans, 800kg.'
    html2 = html.replace(b'Short facts: 4 fans, 800kg.', b'Long block text.')
    assert R.extract_row(html2, U, {'desc': '#d', 'desc_merge': True})[0]['desc'] == 'Long block text.'   # not twice


# ---------------------------------------------------------------- fact rows from a saved crawl (task K2 migration parser, K3 last read)
FACT_SCHEMA = json.loads((paths.SCHEMA / 'fact_row.schema.json').read_text(encoding='utf-8'))
LR_SCHEMA = json.loads((paths.SCHEMA / 'last_read.schema.json').read_text(encoding='utf-8'))
DESC = ('<html><script type="application/ld+json">{"@type":"Product","name":"Item %s","sku":"S%s","offers":{"price":"%s"},'
        '"description":"Our best seller. Hole: 2 mm. Phone 0722 123 456."}</script></html>')


def facts_build(env, **kw):
    return R.build_facts('s1', shops_root=env / 'shops', out=env / 'out' / 'facts.jsonl', last_read_out=env / 'out' / 'last_read.json', **kw)


def test_build_facts_from_a_saved_crawl(env):
    s = make_snapshot(env)
    s.save(res('https://shop.test/p/d-5', DESC % ('D', '5', '7')), 'product', keep_body=True)
    s.save(res('https://shop.test/sitemap.xml', '<urlset><url><loc>https://shop.test/p/a-1</loc><lastmod>2026-11-01</lastmod></url></urlset>'), 'other', keep_body=True)
    rep = facts_build(env)
    rows = [json.loads(x) for x in (env / 'out' / 'facts.jsonl').read_text(encoding='utf-8').splitlines()]
    assert [r['sku'] for r in rows] == ['S1', 'S2', 'S5'] and rep['rows'] == 3
    for r in rows:
        jsonschema.validate(r, FACT_SCHEMA)
    assert rows[2]['facts'] == [['Hole: 2 mm.']] and '0722' not in json.dumps(rows) and 'best seller' not in json.dumps(rows)
    lr = json.loads((env / 'out' / 'last_read.json').read_text(encoding='utf-8'))
    jsonschema.validate(lr, LR_SCHEMA)
    assert set(lr['products']) == {'p/a-1', 'p/b-2', 'p/d-5'}
    a1 = lr['products']['p/a-1']
    assert a1['last_read'] == '2026-12-02T01:00:00Z' and a1['status'] == 200 and a1['sitemap_lastmod'] == '2026-11-01' and len(a1['fact_sha256']) == 64
    assert lr['gone']['p/gone-3']['why'] == 'HTTP 404' and lr['gone']['p/moved-4']['why'] == 'redirect to a category'
    assert lr['last_full_crawl'] is None                     # the crawl has no notes: not known to be full
    assert not (s.dir / 'facts.jsonl').exists()             # the saved crawl is read only


def test_build_facts_equals_rows_except_the_description(env):
    make_snapshot(env)
    build(env)
    facts_build(env)
    raw = [json.loads(x) for x in (env / 'out' / 'products.jsonl').read_text(encoding='utf-8').splitlines()]
    fr = [json.loads(x) for x in (env / 'out' / 'facts.jsonl').read_text(encoding='utf-8').splitlines()]
    assert [{k: v for k, v in r.items() if k != 'desc'} for r in raw] == [{k: v for k, v in r.items() if k not in ('facts', 'desc_sha256', 'page')} for r in fr]


def test_build_facts_takes_rows_of_a_facts_only_crawl_and_newer_crawls_win(env):
    make_snapshot(env, '2026-12-01')
    s = Snapshot('s1', '2026-12-03', root=env / 'crawl')
    s.save(res('https://shop.test/p/a-1', GOOD % ('A new', '1', '12')), 'product')         # facts only: no body
    newer = dict(json.loads(json.dumps(FACT_ROW)), title='Item A new', price=12.0)
    (s.dir / 'facts.jsonl').write_text(json.dumps(newer) + '\n', encoding='utf-8')
    rep = facts_build(env)
    rows = [json.loads(x) for x in (env / 'out' / 'facts.jsonl').read_text(encoding='utf-8').splitlines()]
    assert [(r['title'], r['price']) for r in rows] == [('Item A new', 12.0), ('Item B', 20.0)] and rep['crawls'] == ['2026-12-01', '2026-12-03']
    rep = facts_build(env, crawl_id='2026-12-01')
    assert rep['rows'] == 2


FACT_ROW = {'id': 'S1', 'title': 'Item A', 'url': 'https://shop.test/p/a-1', 'price': 10.0, 'pmax': None, 'price_old': None, 'currency': 'RON', 'stock': None,
            'stock_text': None, 'img': None, 'categories': [], 'brand': None, 'brand_raw': None, 'sku': 'S1', 'facts': [], 'desc_sha256': None, 'spec': {},
            'options': [], 'variants': None}


def test_full_crawl_notes_set_last_full_crawl(env):
    s = make_snapshot(env)
    notes = {'format': 2, 'shop': 's1', 'crawl_id': '2026-12-02', 'origin': 'https://shop.test', 'user_agent': 'x', 'delay_s': 1.0,
             'robots': {'status': 200, 'sha256': None, 'text': ''}, 'started_at': '2026-12-02T00:00:00Z', 'finished_at': '2026-12-02T03:00:00Z', 'seconds': 1.0,
             'counts': {'requests': 1, 'pages_saved': 1, 'by_kind': {}, 'by_status': {}}, 'stop': None, 'notes': ['limit none']}
    s.write_notes(notes)
    facts_build(env)
    assert json.loads((env / 'out' / 'last_read.json').read_text(encoding='utf-8'))['last_full_crawl'] == '2026-12-02'


def test_cli_facts_short_output(env, monkeypatch, capsys):
    make_snapshot(env)
    monkeypatch.setattr(paths, 'SHOPS', env / 'shops')
    monkeypatch.setattr(paths, 'ROWS', env / 'rows')
    assert R.main(['s1', '--facts']) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert 2 <= len(lines) <= 10 and lines[-1].startswith('fact rows: 2')
    assert (env / 'rows' / 's1' / 'facts.jsonl').exists() and (env / 'shops' / 's1' / 'last_read.json').exists()


def test_facts_path_helper(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, 'ROWS', tmp_path)
    assert paths.facts_path('x') == tmp_path / 'x' / 'facts.jsonl'
    assert paths.last_read_path('x', tmp_path / 's') == tmp_path / 's' / 'x' / 'last_read.json'


# ---------------------------------------------------------------- one small synthetic page per parser shape (invented shop, example.test)
XU = 'https://www.shop-a.example.test/p/item-1'

SHAPE_JSONLD = (b'<html><head><script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"Widget &amp; co 5mm","sku":"W-5",'
                b'"brand":{"@type":"Brand","name":"Acme"},"image":"/img/w5.jpg","description":"A small widget.",'
                b'"offers":{"@type":"Offer","price":"12,50","priceCurrency":"RON","availability":"https://schema.org/InStock"}}</script></head><body><h1>Widget</h1></body></html>')

SHAPE_WOO = (b'<html><body><nav class="woocommerce-breadcrumb"><a href="/">Home</a> / <a href="/c/a">Alpha</a> / Gizmo</nav>'
             b'<div class="product"><div class="summary entry-summary"><h1 class="product_title">Gizmo</h1><p class="price"><ins><span class="woocommerce-Price-amount amount">'
             b'<bdi>7,00&nbsp;lei</bdi></span></ins></p><span class="sku_wrapper">SKU: <span class="sku">G-1</span></span></div>'
             b'<div id="tab-description"><h2>Description</h2><p>Gizmo text.</p></div>'
             b'<table class="woocommerce-product-attributes shop_attributes"><tr><th>Weight</th><td><p>2 kg</p></td></tr></table></div></body></html>')

SHAPE_PRESTA = (b'<html><body><nav class="breadcrumb"><ol><li><a href="/">Home</a></li><li><a href="/beta">Beta</a></li></ol></nav>'
                b'<h1 class="h1">Sprocket</h1><div class="product-prices"><span class="current-price"><span itemprop="price" content="21.9">21,90 lei</span></span></div>'
                b'<div class="product-reference"><span>S-9</span></div><div class="product-description"><p>Sprocket text.</p></div>'
                b'<section class="product-features"><dl class="data-sheet"><dt class="name">Teeth</dt><dd class="value">12</dd><dt class="name">Pitch</dt><dd class="value">3 mm</dd></dl></section></body></html>')

SHAPE_TABLE = (b'<html><body><h1>Valve</h1><span class="code">V-3</span><table><tr><td>Menu</td></tr></table>'
               b'<table class="spec"><tr><td>Bore</td><td>8 mm</td></tr><tr><td>Length</td><td>30 mm</td></tr></table></body></html>')

SHAPE_RACK = (b'<html><body><h1>Floor rack 47U</h1><span class="code">R-47</span><div id="d"><p>Intro text that is long enough to be a sentence, not a key and value line.</p>'
              b'<p>Height: 47U<br/>Load capacity: 1000kg<br/>Standard: 19 inch</p></div></body></html>')


def test_shape_custom_jsonld():
    r, info = R.extract_row(SHAPE_JSONLD, XU, {})
    assert (r['title'], r['sku'], r['price'], r['currency'], r['stock'], r['brand']) == ('Widget & co 5mm', 'W-5', 12.5, 'RON', True, 'Acme')
    assert r['img'] == 'https://www.shop-a.example.test/img/w5.jpg' and info['sources']['price'] == 'jsonld'
    jsonschema.validate(r, RAW_SCHEMA)


def test_shape_woocommerce():
    r, _ = R.extract_row(SHAPE_WOO, XU, {})
    assert (r['title'], r['sku'], r['price'], r['categories'], r['spec']) == ('Gizmo', 'G-1', 7.0, ['Alpha'], {'Weight': '2 kg'})
    assert r['desc'] == 'Gizmo text.'
    jsonschema.validate(r, RAW_SCHEMA)


def test_shape_prestashop():
    cfg = {'sku': '.product-reference span', 'price': '.current-price [itemprop=price]', 'desc': '.product-description', 'spec_table': 'dl.data-sheet'}
    r, _ = R.extract_row(SHAPE_PRESTA, XU, cfg)
    assert (r['title'], r['sku'], r['price'], r['categories']) == ('Sprocket', 'S-9', 21.9, ['Beta'])
    assert r['spec'] == {'Teeth': '12', 'Pitch': '3 mm'} and r['desc'] == 'Sprocket text.'
    jsonschema.validate(r, RAW_SCHEMA)


def test_shape_spec_table_skips_the_menu_table():
    r, _ = R.extract_row(SHAPE_TABLE, XU, {'sku': '.code', 'spec_table': 'table.spec'})
    assert r['spec'] == {'Bore': '8 mm', 'Length': '30 mm'} and r['price'] is None      # the price stays unknown


def test_shape_rack_sheet_spec_lines_in_the_description():
    cfg = {'sku': '.code', 'desc': '#d', 'spec_from_desc': True}
    r, _ = R.extract_row(SHAPE_RACK, XU, cfg)
    assert r['spec'] == {'Height': '47U', 'Load capacity': '1000kg', 'Standard': '19 inch'}
    assert R.extract_row(SHAPE_RACK, XU, {'sku': '.code', 'desc': '#d'})[0]['spec'] == {}


# ---------------------------------------------------------------- facts of a crawl: pool and in-process give the same rows
def test_build_facts_pool_equals_in_process(env, monkeypatch):
    s = Snapshot('s1', '2026-12-02', root=env / 'crawl')
    for i in range(70):
        s.save(res('https://shop.test/p/n-%d' % i, GOOD % (i, i, 5 + i)), 'product', keep_body=True)
    a = R.build_facts('s1', shops_root=env / 'shops', out=env / 'a.jsonl', last_read_out=env / 'a.json')
    monkeypatch.setattr(R, 'POOL_MIN_PAGES', 10 ** 9)
    b = R.build_facts('s1', shops_root=env / 'shops', out=env / 'b.jsonl', last_read_out=env / 'b.json')
    assert a['rows'] == b['rows'] == 70
    assert (env / 'a.jsonl').read_bytes() == (env / 'b.jsonl').read_bytes()


def _ld_crumbs(*names):
    items = [{'@type': 'ListItem', 'position': i + 1, 'name': n, **({'item': '/c%d' % i} if i < len(names) - 1 else {})} for i, n in enumerate(names)]
    return '<script type="application/ld+json">%s</script>' % json.dumps({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': items})


def _crumb_page(ld, visible=()):
    nav = ''.join('<a href="/c%d">%s</a> ' % (i, n) for i, n in enumerate(visible))
    return ('<html><head>%s<meta property="og:type" content="product"><meta property="product:price:amount" content="10.00"></head><body><nav class="woocommerce-breadcrumb">%s Bead 6 mm</nav><h1>Bead 6 mm</h1></body></html>' % (ld, nav))


def _cats(html):
    return R.extract_row(html.encode('utf-8'), U)[0]['categories']


def test_the_full_breadcrumb_wins_over_a_short_one_of_the_same_page():
    """q03, l02 (2026-12-31): an SEO plugin writes Home > Shop > product, the shop itself writes the full path"""
    short, full = _ld_crumbs('Home', 'Shop', 'Bead 6 mm'), _ld_crumbs('Home', 'Shop', 'Beads', 'Round', 'Bead 6 mm')
    assert _cats(_crumb_page(short + full)) == ['Shop', 'Beads', 'Round']
    assert _cats(_crumb_page(short, ('Home', 'Shop', 'Beads'))) == ['Shop', 'Beads']     # only the visible path is full


def test_a_different_longer_path_does_not_replace_the_first_one():
    assert _cats(_crumb_page(_ld_crumbs('Home', 'Beads', 'Bead 6 mm'), ('Home', 'Offers', 'Winter'))) == ['Beads']
