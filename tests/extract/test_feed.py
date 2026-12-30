"""Tests for portmatch.extract.feed. No network: a fake opener through the real Fetcher (robots, delay and rules apply)."""
import json
from pathlib import Path

import jsonschema
import pytest

from portmatch import paths
from portmatch.extract import feed as FD
from portmatch.extract.fetch import Fetcher

FX = Path(__file__).parent / 'feed_fixtures'
ORIGIN = 'https://shop.example.test'
SCHEMA = jsonschema.Draft202012Validator(json.loads((paths.SCHEMA / 'fact_row.schema.json').read_text(encoding='utf-8')))


def fx(name):
    return (FX / name).read_bytes()


class Net:
    def __init__(self, routes, robots=b'User-agent: *\nDisallow: /private/\n'):
        self.routes = dict(routes)
        self.routes.setdefault(ORIGIN + '/robots.txt', robots)
        self.calls = []

    def opener(self, url, headers, timeout):
        self.calls.append(url)
        body = self.routes.get(url)
        if body is None:
            return 404, url, {}, b''
        return 200, url, {}, body

    def fetcher(self):
        return Fetcher(ORIGIN, opener=self.opener, sleep=lambda s: None, clock=lambda: 0.0)


def by_id(rows):
    return {r['id']: r for r in rows}


def valid(rows):
    for r in rows:
        assert not list(SCHEMA.iter_errors(r)), r['id']


def test_google_rss():
    fmt, raws = FD.parse_feed(fx('google_rss.xml'), ORIGIN)
    assert fmt == 'google_xml'
    rows, dropped = FD.to_fact_rows(raws)
    valid(rows)
    assert dropped == 0 and len(rows) == 2          # the item without a link is not a row
    a = by_id(rows)['A1']
    assert (a['price'], a['price_old'], a['currency']) == (999.0, 1299.5, 'RON')
    assert a['stock'] is True and a['brand'] == 'Acme' and a['categories'] == ['Tools', 'Drills']
    assert a['spec']['gtin'] == '5901234123457' and a['spec']['color'] == 'Blue' and a['spec']['Chuck'] == '13 mm'
    assert a['spec']['custom_label_0'] == 'sale' and a['spec']['mpn'] == 'D-18'
    flat = ' '.join(s for c in a['facts'] for s in c)
    assert 'Voltage: 18 V' in flat and 'Great drill' not in flat and '<' not in flat    # facts only, no prose
    b = by_id(rows)['A2']
    assert b['stock'] is False and b['url'] == ORIGIN + '/p/saw' and b['price'] == 45.0


def test_google_atom_and_preorder_is_unknown():
    rows, _ = FD.to_fact_rows(FD.parse_feed(fx('google_atom.xml'), ORIGIN)[1])
    valid(rows)
    r = rows[0]
    assert r['id'] == 'B1' and r['url'] == ORIGIN + '/p/glove'      # g:id wins over the Atom id
    assert (r['price'], r['currency'], r['stock'], r['stock_text']) == (12.5, 'EUR', None, 'preorder')


def test_csv_with_google_names():
    fmt, raws = FD.parse_feed(fx('catalog.csv'), ORIGIN)
    rows, _ = FD.to_fact_rows(raws)
    valid(rows)
    assert fmt == 'csv'
    c = by_id(rows)
    assert c['C1']['price'] == 1250.0 and c['C1']['spec']['gtin'] == '5901234123457' and c['C1']['categories'] == ['Safety', 'Helmets']
    assert c['C2']['stock'] is False and 'gtin' not in c['C2']['spec']


def test_shopify():
    fmt, raws = FD.parse_feed(fx('shopify.json'), ORIGIN)
    rows, _ = FD.to_fact_rows(raws)
    valid(rows)
    assert fmt == 'shopify'
    m, p = by_id(rows)['101'], by_id(rows)['102']
    assert m['url'] == ORIGIN + '/products/mug' and (m['price'], m['pmax']) == (19.9, 21.9)
    assert m['variants'] == {'Color': ['Red', 'Blue']} and m['sku'] == 'MUG-R' and m['currency'] is None
    assert m['stock'] is True and m['categories'] == ['Kitchen'] and m['spec']['gtin'] == '5901234123457'
    assert p['variants'] is None and p['stock'] is False and p['brand'] is None and p['categories'] == []


def test_woo():
    fmt, raws = FD.parse_feed(fx('woo.json'), ORIGIN)
    rows, _ = FD.to_fact_rows(raws)
    valid(rows)
    assert fmt == 'woo'
    r = rows[0]
    assert r['title'] == 'Lamp & Shade' and (r['price'], r['price_old'], r['currency']) == (45.0, 50.0, 'RON')
    assert r['spec'] == {'Material': 'Metal'} and r['variants'] == {'Size': ['S', 'L']} and r['brand'] == 'Acme'


def test_not_a_feed():
    assert FD.parse_feed(b'<html><body>hi</body></html>')[1] == []
    assert FD.parse_feed(b'{"code":"rest_no_route"}')[1] == []
    assert FD.parse_feed(b'')[1] == []


def test_entity_bomb_refused():
    assert FD.parse_feed(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><rss><item><title>&a;</title><link>/x</link></item></rss>')[1] == []


def test_discovery_shopify_pages_then_stop():
    one = json.loads(fx('shopify.json'))
    page1 = {'products': [dict(one['products'][0], id=i, handle='h%d' % i) for i in range(250)]}
    page2 = {'products': [dict(one['products'][0], id=1000 + i, handle='g%d' % i) for i in range(3)]}
    net = Net({ORIGIN + '/products.json?limit=250&page=1': json.dumps(page1).encode(),
               ORIGIN + '/products.json?limit=250&page=2': json.dumps(page2).encode()})
    rows = FD.read_feed({}, net.fetcher())
    assert len(rows) == 253
    valid(rows)
    assert not any('wp-json' in u for u in net.calls)       # stopped at the first that works
    assert net.calls[0].endswith('/robots.txt')


def test_discovery_page_cap_and_ignored_page_param():
    one = json.loads(fx('shopify.json'))
    full = json.dumps({'products': [dict(one['products'][0], id=i, handle='h%d' % i) for i in range(250)]}).encode()
    net = Net({ORIGIN + '/products.json?limit=250&page=%d' % n: full for n in range(1, 10)})
    assert len(FD.read_feed({}, net.fetcher(), max_pages=3)) == 250     # the same page again = no new ids = stop
    assert sum('products.json' in u for u in net.calls) == 2
    other = {ORIGIN + '/products.json?limit=250&page=%d' % n: json.dumps(
        {'products': [dict(one['products'][0], id=n * 1000 + i, handle='h%d_%d' % (n, i)) for i in range(250)]}).encode() for n in range(1, 10)}
    assert len(FD.read_feed({}, Net(other).fetcher(), max_pages=3)) == 750


def test_discovery_woo_when_no_shopify():
    net = Net({ORIGIN + '/wp-json/wc/store/v1/products?per_page=100&page=1': fx('woo.json')})
    rows = FD.read_feed({}, net.fetcher())
    assert [r['id'] for r in rows] == ['7']


def test_discovery_feed_url_wins_and_robots_listed_feed():
    net = Net({ORIGIN + '/my/feed.xml': fx('google_rss.xml'), ORIGIN + '/products.json?limit=250&page=1': fx('shopify.json')})
    assert len(FD.read_feed({'feed_url': '/my/feed.xml'}, net.fetcher())) == 2
    assert not any('products.json' in u for u in net.calls)
    robots = b'User-agent: *\nSitemap: %s/sitemap.xml\nSitemap: %s/files/google-feed.xml\n' % (ORIGIN.encode(), ORIGIN.encode())
    net = Net({ORIGIN + '/files/google-feed.xml': fx('google_atom.xml')}, robots=robots)
    assert [r['id'] for r in FD.read_feed({}, net.fetcher())] == ['B1']


def test_discovery_feed_inside_sitemap_index():
    robots = b'User-agent: *\nSitemap: %s/sitemap.xml\n' % ORIGIN.encode()
    idx = ('<sitemapindex><sitemap><loc>%s/sitemap_pages.xml</loc></sitemap><sitemap><loc>%s/feeds/merchant.xml</loc></sitemap></sitemapindex>'
           % (ORIGIN, ORIGIN)).encode()
    net = Net({ORIGIN + '/sitemap.xml': idx, ORIGIN + '/feeds/merchant.xml': fx('google_rss.xml')}, robots=robots)
    assert len(FD.read_feed({}, net.fetcher())) == 2


def test_discovery_known_xml_path_and_none():
    net = Net({ORIGIN + '/google-feed.xml': fx('google_rss.xml')})
    assert len(FD.read_feed({}, net.fetcher())) == 2
    net = Net({ORIGIN + '/products.json?limit=250&page=1': b'<html>shop</html>'})
    assert FD.read_feed({}, net.fetcher()) is None


def test_robots_disallow_means_no_request():
    net = Net({ORIGIN + '/google-feed.xml': fx('google_rss.xml')}, robots=b'User-agent: *\nDisallow: /google-feed.xml\n')
    assert FD.read_feed({}, net.fetcher()) is None
    assert ORIGIN + '/google-feed.xml' not in net.calls


def test_other_host_feed_url_is_refused():
    net = Net({'https://other.example.test/feed.xml': fx('google_rss.xml')})
    assert FD.read_feed({'feed_url': 'https://other.example.test/feed.xml'}, net.fetcher()) is None
    assert 'https://other.example.test/feed.xml' not in net.calls


def test_blog_rss_is_no_feed():
    blog = b'<rss><channel><item><title>Post</title><link>/x</link></item></channel></rss>'
    assert FD.read_feed({}, Net({ORIGIN + '/google-feed.xml': blog}).fetcher()) is None


def test_price_parser():
    assert FD.parse_price('1.299,50 RON') == (1299.5, 'RON')
    assert FD.parse_price('RON 12.50') == (12.5, 'RON')
    assert FD.parse_price('1,299.00 USD') == (1299.0, 'USD')
    assert FD.parse_price('12,5') == (12.5, None)
    assert FD.parse_price('abc') == (None, None)


def test_owner_import_cli(tmp_path, monkeypatch, capsys):
    shops = tmp_path / 'shops'
    (shops / 'demo').mkdir(parents=True)
    (shops / 'demo' / 'shop.json').write_text(json.dumps({'origin': ORIGIN}), encoding='utf-8')
    monkeypatch.setattr(paths, 'SHOPS', shops)
    monkeypatch.setattr(paths, 'ROWS', tmp_path / 'rows')
    from portmatch.extract import crawl as C
    monkeypatch.setattr(C, 'load_config', lambda shop, shops_root=None: (ORIGIN, {}))
    out = tmp_path / 'out' / 'facts.jsonl'
    assert FD.main(['demo', '--file', str(FX / 'google_rss.xml'), '--out', str(out)]) == 0
    lines = [json.loads(x) for x in out.read_text(encoding='utf-8').splitlines()]
    assert [r['id'] for r in lines] == ['A1', 'A2']
    valid(lines)
    assert len(capsys.readouterr().out.splitlines()) <= 10
    assert FD.main(['demo', '--file', str(FX / 'google_rss.xml')]) == 0
    assert (tmp_path / 'rows' / 'demo' / 'facts.jsonl').is_file()
    junk = tmp_path / 'x.txt'
    junk.write_text('', encoding='utf-8')
    assert FD.main(['demo', '--file', str(junk), '--out', str(out)]) == 1


def test_woo_terms_as_plain_strings():
    """a live Woo shop (2026-12-10) sends attribute terms as strings, not objects: read them, never crash"""
    p = {'id': 7, 'name': 'Duză 0.4 mm', 'permalink': 'https://w.example.test/p/7', 'prices': {'price': '990', 'currency_code': 'RON'},
         'attributes': [{'name': 'Diametru', 'terms': ['0.4 mm', {'name': '0.6 mm'}, 3]}, {'name': 'Culoare', 'has_variations': True, 'terms': ['roșu']}]}
    r = FD.parse_woo([p], 'https://w.example.test')[0]
    assert r['spec'] == {'Diametru': '0.4 mm, 0.6 mm'} and r['variants'] == {'Culoare': ['roșu']}


def test_listed_feed_tries_are_bounded():
    """Bug (dry run 2026-12-11): a sitemap that holds hundreds of feed-looking page URLs (e.g. /catalog/... product pages)
    made the feed probe GET every one of them. At most FD.MAX_LISTED_TRIES listed URLs are tried."""
    robots = b'User-agent: *\nSitemap: %s/sitemap.xml\n' % ORIGIN.encode()
    pages = ['%s/catalog/product/view/id/%d' % (ORIGIN, i) for i in range(200)]
    sm = ('<urlset>%s</urlset>' % ''.join('<url><loc>%s</loc></url>' % u for u in pages)).encode()
    net = Net({ORIGIN + '/sitemap.xml': sm, **{u: b'<html>item</html>' for u in pages}}, robots=robots)
    assert FD.read_feed({}, net.fetcher()) is None
    assert sum('/catalog/' in u for u in net.calls) == FD.MAX_LISTED_TRIES


def test_csv_with_bare_carriage_returns():
    """Bug (irrigation, 2026-12-31): one lone CR inside a field made the csv module raise «new-line character seen in unquoted field»"""
    head = 'id,title,link,price\n'
    body = head + '1,Racord\r 1/2,https://x.example.test/1,10 RON\n2,Teu 3/4,https://x.example.test/2,12 RON\n'
    rows = FD.parse_csv(body.encode(), 'https://x.example.test')
    assert [r['title'] for r in rows] == ['Racord 1/2', 'Teu 3/4']
    assert len(FD.parse_csv(body.replace('\r', '').replace('\n', '\r').encode(), 'https://x.example.test')) == 2   # an old Mac file: CR ends each line
    assert len(FD.parse_csv(body.replace('\r', '').replace('\n', '\r\n').encode(), 'https://x.example.test')) == 2
