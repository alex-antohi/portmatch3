"""feed_readiness: unit tests on fake crawl folders (real craft pack). No network; nothing under store/.
Small synthetic crawls: 10 product pages per shop and `min_pages=10` (the public floor of 100 is checked on its own).
Crawl folders hold fact rows (`facts.jsonl`, `page` block)."""
import json
import re

import jsonschema
import pytest

from portmatch import paths
from portmatch.extract import facts as fact_rows
from portmatch.market import readiness

SCHEMA = json.loads((paths.SCHEMA / 'feed_readiness.schema.json').read_text(encoding='utf-8'))
FACT_ROW_SCHEMA = json.loads((paths.SCHEMA / 'fact_row.schema.json').read_text(encoding='utf-8'))
FACTS_SCHEMA = json.loads((paths.SCHEMA / 'crawl_page_facts.schema.json').read_text(encoding='utf-8'))
PRICE = 4321.99
MIN = 10
ORIG = readiness.feed_readiness
BASE_ROW = fact_rows.fact_row({'id': 'x', 'title': 'T', 'url': 'https://www.shop-x.example.test/p', 'desc': '', 'spec': {}, 'options': [], 'categories': []}, fact_rows.Cues())


def _line(kind='product', markup='jsonld', full=True, fit_prop=None, other_prop=False, md_props=None):
    """one page_facts line. markup: 'jsonld' | 'microdata' | None"""
    node = {'@context': 'https://schema.org', '@type': 'Product', 'name': 'Secret Title', 'url': 'https://www.shop-x.example.test/p'}
    if full:
        node.update({'image': ['https://www.shop-x.example.test/i.jpg'], 'description': 'Secret text', 'sku': 's1',
                     'offers': {'@type': 'Offer', 'priceCurrency': 'RON', 'price': PRICE, 'availability': 'https://schema.org/InStock'}})
    props = []
    if fit_prop:
        props.append({'@type': 'PropertyValue', 'name': fit_prop, 'value': '4 mm'})
    if other_prop:
        props.append({'@type': 'PropertyValue', 'name': 'Culoare', 'value': 'rosu'})
    if props:
        node['additionalProperty'] = props
    d = {'key': 'secret-key', 'url': 'https://www.shop-x.example.test/p', 'kind': kind,
         'jsonld': [node] if markup == 'jsonld' else [], 'jsonld_types': ['Product'] if markup == 'jsonld' else [], 'jsonld_errors': 0,
         'has_microdata_product': markup == 'microdata' or md_props is not None,
         'microdata_product_props': sorted(md_props if md_props is not None else (['name', 'offers', 'price'] if markup == 'microdata' else [])),
         'og_type': None, 'related': [], 'facets': []}
    return d


def _shop(tmp_path, sid, lines, crawl_id='2026-12-02'):
    """fact rows (facts.jsonl) with the page block of each product page"""
    d = tmp_path / 'crawl' / sid / crawl_id
    d.mkdir(parents=True)
    rows = [dict(BASE_ROW, page=fact_rows.page_info(x)) for x in lines if x['kind'] == 'product']
    (d / 'facts.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in rows), encoding='utf-8', newline='\n')
    s = tmp_path / 'shops' / sid
    if not s.exists():
        s.mkdir(parents=True)
        (s / 'shop.json').write_text(json.dumps({'domain': 'shop-x.example.test', 'name': 'Secret Shop', 'pack': 'craft',
                                                 'crawled': '2020-01-01', 'note': 'x'}), encoding='utf-8')


def _mixed(k=1):
    """per shop (x k): 10 product pages: 4 jsonld full (1 fit prop, 1 other prop), 2 jsonld bare, 2 microdata, 2 no markup; + 3 non-product pages
    = 10 product pages when k = 1"""
    ls = []
    for _ in range(k):
        ls += [_line(fit_prop='Diametru orificiu'), _line(other_prop=True), _line(), _line(),
               _line(full=False), _line(full=False), _line(markup='microdata'), _line(markup='microdata'),
               _line(markup=None), _line(markup=None)]
        ls += [_line(kind='listing'), _line(kind='other'), _line(kind='listing', fit_prop='Diametru orificiu')]
    return ls


def _run(tmp_path, **kw):
    kw.setdefault('min_pages', MIN)
    return readiness.feed_readiness('craft', crawl_root=tmp_path / 'crawl', shops_root=tmp_path / 'shops', **kw)


def _field(out, fid):
    return next(f for f in out['fields'] if f['id'] == fid)


def _three(tmp_path, k=1):
    for s in 'abc':
        _shop(tmp_path, s, _mixed(k))


def test_exact_counts(tmp_path):
    _three(tmp_path)
    out = _run(tmp_path)
    assert out['publishable'] and out['reason'] is None
    jsonschema.validate(out, SCHEMA)
    assert out['headline'] == {'pages_total': 30, 'pages_with_markup': 24, 'markup_pct': 80.0}
    assert [f['id'] for f in out['fields']][:3] == ['has_product_markup', 'has_product_jsonld', 'has_product_microdata']
    assert _field(out, 'has_product_markup')['pages'] == 24
    assert _field(out, 'has_product_jsonld')['pages'] == 18 and _field(out, 'has_product_jsonld')['pct'] == 60.0
    assert _field(out, 'has_product_microdata')['pages'] == 6
    assert _field(out, 'name')['pages'] == 24 and _field(out, 'sku')['pages'] == 12
    assert _field(out, 'offers')['pages'] == 18 and _field(out, 'price_present')['pages'] == 18   # jsonld 12 + microdata 6
    assert _field(out, 'price_currency')['pages'] == 12 and _field(out, 'availability')['pages'] == 12
    assert _field(out, 'additional_property')['pages'] == 6
    assert _field(out, 'gtin')['pages'] == 0 and _field(out, 'brand')['pages'] == 0
    assert out['fit_value_as_property'] == {'pages': 3, 'pct': 10.0}     # listing pages are not counted
    assert out['method']['min_pages_per_shop'] == MIN
    assert out['method']['crawl_date_first'] == out['method']['crawl_date_last'] == '2026-12-02'   # from the folder, not shop.json


def test_newest_crawl_folder_chosen(tmp_path):
    _three(tmp_path)
    _shop(tmp_path, 'a', [_line(markup=None)] * 10, crawl_id='2026-11-01')      # older: ignored
    _shop(tmp_path, 'b', [_line(markup=None)] * 10, crawl_id='2026-12-09')      # newer: used
    out = _run(tmp_path)
    assert out['method']['crawl_date_first'] == '2026-12-02' and out['method']['crawl_date_last'] == '2026-12-09'
    assert out['headline']['pages_total'] == 30 and out['headline']['pages_with_markup'] == 16   # b gives none now
    out = _run(tmp_path, crawl_ids={'b': '2026-12-02'})
    assert out['headline']['pages_with_markup'] == 24
    assert out['method']['crawl_date_last'] == '2026-12-02'


def test_small_crawl_not_publishable(tmp_path):
    _three(tmp_path)
    _shop(tmp_path, 'd', [_line()] * 5)
    out = _run(tmp_path, shops=['a', 'b', 'd'])
    assert not out['publishable'] and out['reason'] == 'a crawl is too small (fewer than 10 product pages)'
    assert out['headline'] is None and out['fields'] is None and out['fit_value_as_property'] is None
    jsonschema.validate(out, SCHEMA)
    assert _run(tmp_path, shops=['a', 'b', 'd'], min_pages=5)['publishable']        # dry-check parameter only


def test_shop_without_crawl(tmp_path):
    _three(tmp_path)
    s = tmp_path / 'shops' / 'd'
    s.mkdir()
    (s / 'shop.json').write_text(json.dumps({'pack': 'craft'}), encoding='utf-8')
    out = _run(tmp_path)
    assert not out['publishable'] and out['reason'] == 'a shop of the market has no crawl'
    assert not re.search(r'"d"', json.dumps(out))
    jsonschema.validate(out, SCHEMA)


def test_fewer_than_3_shops(tmp_path):
    for s in 'ab':
        _shop(tmp_path, s, _mixed())
    out = _run(tmp_path)
    assert not out['publishable'] and out['reason'] and out['headline'] is None
    jsonschema.validate(out, SCHEMA)


def test_dominance_hides_counts(tmp_path):
    _shop(tmp_path, 'a', _mixed(20))
    _shop(tmp_path, 'b', _mixed())
    _shop(tmp_path, 'c', _mixed())
    out = _run(tmp_path)
    assert out['publishable']
    assert out['headline'] == {'pages_total': None, 'pages_with_markup': None, 'markup_pct': None}
    assert all(f['pages'] is None and f['pct'] is None for f in out['fields'] if f['id'] in ('has_product_markup', 'name', 'offers'))
    jsonschema.validate(out, SCHEMA)


def test_zero_counts_publish_as_zero(tmp_path):
    for s in 'abc':
        _shop(tmp_path, s, [_line()] * 10)
    out = _run(tmp_path)
    assert _field(out, 'gtin') == {'id': 'gtin', 'pages': 0, 'pct': 0.0}
    assert out['fit_value_as_property'] == {'pages': 0, 'pct': 0.0}
    assert _field(out, 'has_product_markup')['pct'] == 100.0


def _names(line):
    return fact_rows.page_info(line)['markup']['fit_property_names']


def test_fit_property_matching(tmp_path):
    ctx = readiness.common.load_market('craft', shops=[], shops_root=tmp_path)
    pats = [re.compile(r'(?<![a-z0-9])%s(?![a-z0-9])' % re.escape(w)) for w in readiness.fit_words(ctx)]
    assert readiness.has_fit_property(_names(_line(fit_prop='Diametru orificiu')), pats)
    assert readiness.has_fit_property(_names(_line(fit_prop='Orificiu (mm)')), pats)
    assert readiness.has_fit_property(_names(_line(fit_prop='GĂURA')), pats)
    assert not readiness.has_fit_property(_names(_line(other_prop=True)), pats)
    assert not readiness.has_fit_property(_names(_line(markup='microdata', md_props=['additionalProperty'])), pats)


def test_page_facts_file_is_ignored(tmp_path):
    """no fallback: a crawl folder is read from facts.jsonl only"""
    _three(tmp_path)
    d = tmp_path / 'crawl' / 'a' / '2026-12-02'
    (d / 'page_facts.jsonl').write_text(''.join(json.dumps(_line(markup=None)) + '\n' for _ in range(10)), encoding='utf-8')   # ignored
    assert _run(tmp_path)['headline']['pages_with_markup'] == 24
    (d / 'facts.jsonl').write_text(json.dumps(BASE_ROW) + '\n', encoding='utf-8')       # fact rows without a page block: no page, no fallback
    out = _run(tmp_path)
    assert not out['publishable'] and 'too small' in out['reason']
    (d / 'facts.jsonl').unlink()
    with pytest.raises(readiness.common.MarketDataError, match='missing file'):
        _run(tmp_path)


def test_crawl_folder_without_any_file_is_an_error(tmp_path):
    _three(tmp_path)
    (tmp_path / 'crawl' / 'a' / '2026-12-02' / 'facts.jsonl').unlink()
    with pytest.raises(readiness.common.MarketDataError, match='missing file'):
        _run(tmp_path)


def test_fact_row_with_page_block_is_schema_valid():
    jsonschema.validate(dict(BASE_ROW, page=fact_rows.page_info(_line(fit_prop='Diametru orificiu'))), FACT_ROW_SCHEMA)
    jsonschema.validate(_line(), FACTS_SCHEMA)


def test_no_secret_and_no_price_in_dump(tmp_path):
    _three(tmp_path)
    dump = json.dumps(_run(tmp_path), ensure_ascii=False)
    for secret in ('secret', 'Secret', 'https://', 'www.', '4321', 'RON'):
        assert secret not in dump
    assert not re.search(r'"(?:a|b|c)"', dump)


def _main(tmp_path, monkeypatch, *args):
    """the CLI in this process (a thin wrapper of feed_readiness), on the fake crawl folders"""
    orig = ORIG
    monkeypatch.setattr(readiness, 'feed_readiness', lambda m: orig(m, crawl_root=tmp_path / 'crawl', shops_root=tmp_path / 'shops', min_pages=MIN))
    return readiness.main(['craft', *args])


def test_cli_ok_and_not_publishable(tmp_path, monkeypatch, capsys):
    _three(tmp_path)
    out = tmp_path / 'o' / 'feed_readiness.json'
    assert _main(tmp_path, monkeypatch, '--out', str(out)) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) <= 3
    assert b'\r\n' not in out.read_bytes()
    jsonschema.validate(json.loads(out.read_text(encoding='utf-8')), SCHEMA)
    (tmp_path / 'shops' / 'c' / 'shop.json').unlink()
    out2 = tmp_path / 'o2' / 'feed_readiness.json'
    assert _main(tmp_path, monkeypatch, '--out', str(out2)) == 2 and not out2.exists()


def test_cli_default_output_is_the_public_dir(tmp_path, monkeypatch):
    _three(tmp_path)
    monkeypatch.setattr(paths, 'PUBLIC', tmp_path / 'public')
    assert _main(tmp_path, monkeypatch) == 0
    f = paths.public_dir('craft') / 'feed_readiness.json'
    assert f == tmp_path / 'public' / 'craft' / 'feed_readiness.json'
    jsonschema.validate(json.loads(f.read_text(encoding='utf-8')), SCHEMA)


def test_no_market_word_in_code():
    src = (paths.ROOT / 'portmatch' / 'market' / 'readiness.py').read_text(encoding='utf-8').lower()
    for w in ('bead', 'mărgel', 'margel', 'cord', 'hole'):
        assert w not in src, w
