"""page_facts: offline facts from hand-made HTML fixtures."""
import json
import re
from pathlib import Path

import jsonschema
import pytest

from portmatch import paths
from portmatch.extract.page_facts import page_facts, product_readiness

FIX = Path(__file__).parent / 'fixtures'


def _facts(name, url='https://shop.example/Item-1/', kind='product'):
    return page_facts((FIX / name).read_bytes(), url, kind)


def test_product_jsonld_complete():
    f = _facts('product_jsonld.html')
    assert f['key'] == 'item-1' and f['kind'] == 'product'
    assert f['jsonld_types'] == ['Product'] and f['jsonld_errors'] == 0
    assert f['og_type'] == 'product' and f['has_microdata_product'] is False
    assert f['related'] == [] and f['facets'] == []
    r = product_readiness(f)
    assert r.pop('has_product_microdata') is False
    assert all(r.values()), r


def test_graph_product_and_breadcrumb():
    f = _facts('graph.html')
    assert f['jsonld_types'] == ['BreadcrumbList', 'Product', 'Thing']
    r = product_readiness(f)
    assert r['has_product_jsonld'] and r['name'] and r['offers'] and r['price_present'] and r['price_currency']
    assert not r['gtin'] and not r['availability'] and not r['image']


def test_list_of_blocks_and_several_scripts():
    f = _facts('list_blocks.html')
    assert f['jsonld_types'] == ['Organization', 'Product', 'WebSite']
    assert len(f['jsonld']) == 3


def test_broken_json_skipped_and_counted():
    f = _facts('broken.html')
    assert f['jsonld_errors'] == 1
    assert [n['name'] for n in f['jsonld']] == ['Ok']


def test_no_block():
    f = _facts('none.html', kind='other')
    assert f['jsonld'] == [] and f['jsonld_types'] == [] and f['og_type'] is None
    assert not any(product_readiness(f).values())


def test_microdata_product():
    f = _facts('microdata.html')
    assert f['has_microdata_product'] is True and f['jsonld'] == []
    r = product_readiness(f)
    assert r['has_product_microdata'] and not r['has_product_jsonld']
    for k in ('name', 'image', 'sku', 'gtin', 'brand', 'offers', 'price_present', 'price_currency', 'availability'):
        assert r[k], k
    assert not r['mpn'] and not r['description'] and not r['additional_property']


def test_og_product_type_only():
    f = page_facts(b'<html><head><meta property="og:type" content="og:product"></head></html>', 'https://s.example/p', 'product')
    assert f['og_type'] == 'og:product'


def test_readiness_has_only_booleans_and_no_price_value():
    for name, price in (('product_jsonld.html', '12345.67'), ('microdata.html', '777.25')):
        r = product_readiness(_facts(name))
        assert all(isinstance(v, bool) for v in r.values())
        blob = json.dumps(r)
        for digits in re.findall(r'\d+', price):
            assert digits not in blob
        assert r['price_present'] is True


def test_schema_validation():
    f = _facts('product_jsonld.html')
    schema = json.loads((paths.SCHEMA / 'crawl_page_facts.schema.json').read_text(encoding='utf-8'))
    jsonschema.validate(f, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(dict(f, kind='nope'), schema)
    with pytest.raises(ValueError):
        page_facts(b'<html></html>', 'https://s.example/p', 'nope')


def test_bom_and_comment_wrapped_json():
    f = _facts('wrapped.html')
    assert f['jsonld_errors'] == 0
    assert sorted(n['name'] for n in f['jsonld']) == ['C', 'W']
    assert _facts('bom_inside.html')['jsonld'][0]['name'] == 'Bom'


def test_bom_at_file_start():
    raw = b'\xef\xbb\xbf' + (FIX / 'product_jsonld.html').read_bytes()
    assert page_facts(raw, 'https://s.example/p', 'product')['jsonld_types'] == ['Product']


def test_key_null_when_url_empty():
    assert page_facts(b'<html></html>', '', 'other')['key'] is None


# ---- related blocks (T6) ----
SEL = {
    'blocks': [
        {'id_prefix': 'stfeaturedslider_container', 'title_ro': 'Produse similare', 'kind': 'similar'},
        {'id_prefix': 'crossselling_products_container', 'title_ro': 'Cumparati impreuna', 'kind': 'bought_together'},
    ],
    'exclude_id_prefixes': ['stbestsellers_container'],
    'note': 'x',
}
RURL = 'https://www.shop.example/cat-a/7-produs-z.html'
H = 'https://www.shop.example/cat-a/'


def _rel(name, sel=SEL, url=RURL):
    return page_facts((FIX / name).read_bytes(), url, 'product', sel)


def test_related_both_blocks():
    f = _rel('t6_both_blocks.html')
    assert f['related_blocks_found'] == ['similar', 'bought_together']
    assert [(r['block'], r['href']) for r in f['related']] == (
        [('similar', H + '%d-produs-%d.html' % (i, i)) for i in (11, 12, 13)]
        + [('bought_together', H + '%d-produs-%d.html' % (i, i)) for i in (21, 22)])
    assert f['related'][0]['key'] == 'cat-a/11-produs-11.html'
    assert f['facets'] == []


def test_related_bestsellers_excluded():
    f = _rel('t6_bestsellers_only.html')
    assert f['related'] == [] and f['related_blocks_found'] == []
    f = _rel('t6_both_blocks.html')
    assert not any('-produs-9' in r['href'] for r in f['related'])


def test_related_offhost_dups_self_query_fragment():
    f = _rel('t6_offhost_dups.html')
    hrefs = [r['href'] for r in f['related']]
    assert hrefs == [H + '31-produs-31.html', H + '32-produs-32.html', H + '33-produs-33.html', H + '35-produs-e.html']
    assert all(r['block'] == 'similar' for r in f['related'])


def test_related_dedupe_is_per_block():
    html = (b'<div id="stfeaturedslider_container_a"><a href="/p/1-a.html">a</a></div>'
            b'<div id="crossselling_products_container"><a href="/p/1-a.html">a</a></div>')
    f = page_facts(html, 'https://s.example/x', 'product', SEL)
    assert [(r['block'], r['key']) for r in f['related']] == [('similar', 'p/1-a.html'), ('bought_together', 'p/1-a.html')]


def test_related_block_found_without_links():
    f = page_facts(b'<div id="stfeaturedslider_container_a"><p>empty</p></div>', 'https://s.example/x', 'product', SEL)
    assert f['related'] == [] and f['related_blocks_found'] == ['similar']


def test_related_nested_in_excluded_ignored():
    html = b'<div id="stbestsellers_container_a"><div id="stfeaturedslider_container_b"><a href="/p/1-a.html">a</a></div></div>'
    f = page_facts(html, 'https://s.example/x', 'product', SEL)
    assert f['related'] == [] and f['related_blocks_found'] == []


def test_related_selectors_none_gives_empty():
    raw = (FIX / 't6_both_blocks.html').read_bytes()
    for sel in (None, {'blocks': []}):
        f = page_facts(raw, RURL, 'product', sel)
        assert f['related'] == [] and f['related_blocks_found'] == []
    assert page_facts(raw, RURL, 'product')['related'] == []


def test_related_css_variant():
    sel = {'blocks': [{'css': 'section.rel-box', 'kind': 'similar'}], 'exclude_id_prefixes': []}
    f = _rel('t6_css_block.html', sel)
    assert [r['key'] for r in f['related']] == ['cat-a/41-produs-a.html', 'cat-a/42-produs-b.html']
    assert f['related_blocks_found'] == ['similar']


def test_related_block_needs_exactly_one_selector():
    for bad in ({'kind': 'k'}, {'kind': 'k', 'id_prefix': 'a', 'css': 'b'}):
        with pytest.raises(ValueError):
            page_facts(b'<html></html>', RURL, 'product', {'blocks': [bad]})


def test_related_schema_validation():
    f = _rel('t6_both_blocks.html')
    schema = json.loads((paths.SCHEMA / 'crawl_page_facts.schema.json').read_text(encoding='utf-8'))
    jsonschema.validate(f, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(dict(f, related=[{'block': 'similar', 'href': 'x'}]), schema)


SHOP_CFG = {'format': 1, 'strategy': 'sitemap_all', 'sitemap': '/s.xml', 'delay_s': 1.0, 'user_agent': None, 'cap': None, 'follow_pages': False,
            'related_selectors': {'blocks': [{'id_prefix': 'rel_', 'kind': 'similar'}]}, 'facet_selectors': None, 'notes': [], 'todo_dry_run': []}


def test_crawl_json_validates_and_a_block_needs_an_id_or_css():
    schema = json.loads((paths.SCHEMA / 'shop_crawl.schema.json').read_text(encoding='utf-8'))
    jsonschema.validate(SHOP_CFG, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(dict(SHOP_CFG, related_selectors={'blocks': [{'kind': 'k'}]}), schema)


# ---- facets (T9) ----
FURL = 'https://www.shop.example/cat/'
FACET_A = {'container': {'id_prefix': 'search_filters'}, 'group_title_css': '.facet-title', 'option_css': '.facet-label'}
FACET_B = {'container': {'css': '.widget_layered_nav'}, 'group_title_css': '.widgettitle', 'note': 'li is the default option'}
FACET_C = {'container': {'css': '#sidebar'}, 'group_title_css': '.box_title', 'option_css': '.box_content li'}


def _fac(name, sel, kind='listing'):
    return page_facts((FIX / name).read_bytes(), FURL, kind, None, sel)


def test_facets_faceted_block():
    f = _fac('t9_faceted_block.html', FACET_A)
    assert f['facets'] == ['Culoare', 'Diametru (mm)', 'Material']      # normalized, deduped, document order
    assert f['facet_values_count'] == {'Culoare': 3, 'Diametru (mm)': 2, 'Material': 0}      # first count of a repeated name
    assert f['related'] == []


def test_facets_layered_nav_default_option_li():
    f = _fac('t9_layered_nav.html', FACET_B)
    assert f['facets'] == ['Culoare', 'Diametru']
    assert f['facet_values_count'] == {'Culoare': 2, 'Diametru': 4}      # search and recent-posts widgets are not containers


def test_facets_no_filter_block():
    f = _fac('t9_no_filters.html', FACET_A)
    assert f['facets'] == [] and f['facet_values_count'] == {}


def test_facets_empty_box_has_titles_and_zero_options():
    f = _fac('t9_empty_box.html', FACET_C)
    assert f['facets'] == ['Culori', 'Marime'] and f['facet_values_count'] == {'Culori': 0, 'Marime': 0}


def test_facets_selectors_none_gives_empty():
    for sel in (None, {}):
        f = _fac('t9_faceted_block.html', sel)
        assert f['facets'] == [] and f['facet_values_count'] == {}
    assert page_facts((FIX / 't9_faceted_block.html').read_bytes(), FURL, 'listing')['facets'] == []


def test_facets_container_missing_gives_empty():
    f = _fac('t9_faceted_block.html', dict(FACET_A, container={'id_prefix': 'no_such_box'}))
    assert f['facets'] == [] and f['facet_values_count'] == {}
    f = _fac('t9_faceted_block.html', dict(FACET_A, container={'css': '.no-such-class'}))
    assert f['facets'] == []


def test_facets_container_needs_exactly_one_selector():
    for bad in ({}, {'id_prefix': 'a', 'css': 'b'}):
        with pytest.raises(ValueError):
            _fac('t9_faceted_block.html', dict(FACET_A, container=bad))


def test_facets_flat_titles_in_one_parent_split_by_position():
    html = (b'<div id="f"><h4 class="t">A</h4><ul><li>1</li><li>2</li></ul><h4 class="t">B</h4><ul><li>3</li></ul>'
            b'<h4 class="t">  </h4><ul><li>skip</li></ul></div>')
    f = page_facts(html, FURL, 'listing', None, {'container': {'id_prefix': 'f'}, 'group_title_css': '.t'})
    assert f['facets'] == ['A', 'B'] and f['facet_values_count'] == {'A': 2, 'B': 1}


def test_facets_hold_counts_only():
    f = _fac('t9_faceted_block.html', FACET_A)
    text = json.dumps(f, ensure_ascii=False)
    assert 'Rosu' not in text and 'Albastru' not in text and '(12)' not in text


def test_facets_schema_validation():
    schema = json.loads((paths.SCHEMA / 'crawl_page_facts.schema.json').read_text(encoding='utf-8'))
    f = _fac('t9_faceted_block.html', FACET_A)
    jsonschema.validate(f, schema)
    old = {k: v for k, v in f.items() if k != 'facet_values_count'}      # an old line has no such field
    jsonschema.validate(old, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(dict(f, facet_values_count={'Culoare': -1}), schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(dict(f, facet_values_count={'Culoare': 'x'}), schema)


def test_facet_selectors_config_schema():
    schema = json.loads((paths.SCHEMA / 'shop_crawl.schema.json').read_text(encoding='utf-8'))
    cfg = SHOP_CFG
    for ok in (FACET_A, FACET_B, FACET_C, None):
        jsonschema.validate(dict(cfg, facet_selectors=ok), schema)
    for bad in ({'group_title_css': 'x'}, {'container': {'css': 'a'}}, {'container': {}, 'group_title_css': 'x'},
                {'container': {'id_prefix': 'a', 'css': 'b'}, 'group_title_css': 'x'}, dict(FACET_A, extra=1), dict(FACET_A, option_css='')):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(dict(cfg, facet_selectors=bad), schema)
