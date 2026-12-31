"""Feed scan on invented shops (*.example.test). No network: one fake opener serves every host."""
import json

import pytest

from portmatch.extract import feed_scan as S

GOOD_GTIN, BAD_GTIN = '4006381333931', '4006381333932'


def shopify(*products):
    return json.dumps({'products': list(products)}).encode()


def sp(handle, title, barcode=None, vendor='Marca', price='10.00', body='<p>Descriere</p>', img=True):
    return {'id': hash(handle) % 10000, 'handle': handle, 'title': title, 'vendor': vendor, 'body_html': body, 'product_type': 'Mărgele',
            'images': [{'src': 'https://a.example.test/%s.jpg' % handle}] if img else [],
            'variants': [{'price': price, 'available': True, 'barcode': barcode, 'sku': handle}]}


def woo(*names):
    return json.dumps([{'id': i, 'name': n, 'permalink': 'https://www.b.example.test/p/%d' % i, 'sku': 'W%d' % i, 'short_description': 'x',
                        'prices': {'price': '1500', 'currency_code': 'RON', 'currency_minor_unit': 2}, 'is_in_stock': True,
                        'images': [{'src': 'https://www.b.example.test/%d.jpg' % i}]} for i, n in enumerate(names, 1)]).encode()


ROUTES = {
    'https://a.example.test/robots.txt': b'User-agent: *\nDisallow: /cart\n',
    'https://a.example.test/products.json?limit=250&page=1': shopify(
        sp('p1', 'Mărgele Miyuki 11/0 aurii', GOOD_GTIN), sp('p2', 'Șnur cerat 1 mm', None, vendor=''),
        sp('p3', 'X' * 160, BAD_GTIN, body='', img=False)),
    'https://b.example.test/robots.txt': (301, 'https://www.b.example.test/robots.txt', b'User-agent: *\n'),
    'https://www.b.example.test/robots.txt': b'User-agent: *\n',
    'https://www.b.example.test/wp-json/wc/store/v1/products?per_page=100&page=1': woo('Cablu UTP cat6 305 m', 'Patch panel 24 porturi'),
    'https://c.example.test/robots.txt': (403, None, b'blocked'),
    'https://d.example.test/robots.txt': b'User-agent: *\n',
    'https://e.example.test/robots.txt': (301, 'https://other.example.test/robots.txt', b''),
}


class Opener:
    def __init__(self, routes=ROUTES):
        self.routes, self.calls = routes, []

    def __call__(self, url, headers, timeout):
        self.calls.append(url)
        r = self.routes.get(url)
        if r is None:
            return 404, url, {}, b''
        if isinstance(r, tuple):
            status, final, body = r
            return status, final or url, {}, body
        return 200, url, {'Content-Type': 'application/json' if url.endswith(('page=1',)) else 'text/plain'}, r


def test_gtin_check_digit():
    assert S.gtin_ok(GOOD_GTIN) and S.gtin_ok('96385074') and not S.gtin_ok(BAD_GTIN)
    assert not S.gtin_ok('abc') and not S.gtin_ok('12345') and not S.gtin_ok(None)


def test_row_issues():
    r = {'title': 'T', 'brand': 'B', 'img': 'i', 'desc': 'd', 'price': 1.0, 'stock': True, 'spec': {'gtin': GOOD_GTIN}}
    assert S.row_issues(r) == []
    assert S.row_issues({'title': 'x' * 151, 'spec': {'gtin': BAD_GTIN}}) == ['bad_gtin', 'no_brand', 'title_over_150', 'no_image',
                                                                               'no_description', 'no_price', 'no_availability']


def test_scan_end_to_end(tmp_path):
    lst = tmp_path / 'list.csv'
    lst.write_text('domain,niche\na.example.test,beads\nb.example.test,network\nc.example.test,beads\nd.example.test,yarn\n'
                   'e.example.test,yarn\nA.example.test,beads\n', encoding='utf-8')
    op = Opener()
    rows, s, out = S.scan(lst, tmp_path / 'out', opener=op, delay=0, sleep=lambda x: None, workers=4)
    by = {r['domain']: r for r in rows}
    assert len(rows) == 5                                                     # the duplicate line is read once
    a = by['a.example.test']
    assert (a['status'], a['kind'], a['source'], a['products_checked']) == ('feed', 'shopify_api', 'shopify', 3)
    assert a['issues'] == {'no_gtin': 1, 'bad_gtin': 1, 'no_brand': 1, 'title_over_150': 1, 'no_image': 1, 'no_description': 1}
    assert a['not_exposed'] == []                                              # some products have each field: a gap is a real gap
    b = by['b.example.test']
    assert (b['status'], b['kind'], b['origin'], b['products_checked']) == ('feed', 'woo_api', 'https://www.b.example.test', 2)
    assert b['not_exposed'] == ['no_gtin', 'no_brand'] and 'no_gtin' not in b['issues']   # the Woo Store API shows no GTIN or brand: unknown, not missing
    assert by['c.example.test']['status'] == 'stop' and '403' in by['c.example.test']['reason']
    assert by['d.example.test']['status'] == 'no_feed'
    assert by['e.example.test']['status'] == 'stop' and 'another host' in by['e.example.test']['reason']
    assert not any('other.example.test' in u for u in op.calls)               # never follows a foreign host
    assert not any(u.startswith('https://c.example.test/') and not u.endswith('robots.txt') for u in op.calls)   # stop = no more requests
    assert s['by_status'] == {'feed': 2, 'stop': 2, 'no_feed': 1} and s['products_checked'] == 5
    assert s['issues_pct']['no_gtin'] == 33.3 and s['issues_pct']['bad_gtin'] == 33.3 and s['shops_with_issue']['no_gtin'] == 1
    assert s['products_with_field']['no_gtin'] == 3     # the base of a share is only the products whose source shows the field
    assert len((out / 'results.jsonl').read_text(encoding='utf-8').splitlines()) == 5
    assert json.loads((out / 'summary.json').read_text(encoding='utf-8'))['shops'] == 5
    assert b'\r\n' not in (out / 'results.jsonl').read_bytes()


def test_merchant_feed_counts_every_gap():
    raws = [{'title': 'T', 'brand': None, 'img': 'i', 'desc': 'd', 'price': 1.0, 'stock': True, 'spec': {}}] * 3
    assert S.shop_issues(raws, 'merchant_feed') == ({'no_gtin': 3, 'no_brand': 3}, [])
    assert S.shop_issues(raws, 'woo_api') == ({}, ['no_gtin', 'no_brand'])


def test_max_products_cuts(tmp_path):
    lst = tmp_path / 'l.csv'
    lst.write_text('domain,niche\na.example.test,beads\n', encoding='utf-8')
    rows, s, _ = S.scan(lst, tmp_path / 'o', max_products=2, opener=Opener(), delay=0, sleep=lambda x: None)
    assert rows[0]['products_checked'] == 2


def test_cli_short(tmp_path, monkeypatch, capsys):
    lst = tmp_path / 'l.csv'
    lst.write_text('domain,niche\nd.example.test,yarn\n', encoding='utf-8')
    real = S.scan
    monkeypatch.setattr(S, 'scan', lambda *a, **k: real(*a, opener=Opener(), delay=0, sleep=lambda x: None))
    assert S.main([str(lst), '--out', str(tmp_path / 'o')]) == 0
    out = capsys.readouterr().out
    assert len(out.splitlines()) <= 10 and 'no_feed 1' in out
    assert S.main([str(tmp_path / 'missing.csv')]) == 2


def test_a_parser_crash_is_an_error_row_not_a_failed_scan(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AttributeError('bad shape')
        yield
    monkeypatch.setattr(S.FEED, 'feed_attempts', boom)
    r = S.scan_shop('d.example.test', 'yarn', opener=Opener(), delay=0, sleep=lambda x: None)
    assert r['status'] == 'error' and 'AttributeError' in r['reason']


def test_an_encode_error_on_one_shop_never_kills_the_scan(tmp_path):
    # one shop's opener raises the error seen in the field; the shop is a stop/error row, the next shop is still scanned
    routes = dict(ROUTES)

    class Bad(Opener):
        def __call__(self, url, headers, timeout):
            if url.startswith('https://z.example.test/'):
                raise UnicodeEncodeError('latin-1', '​', 0, 1, 'ordinal not in range(256)')
            return super().__call__(url, headers, timeout)
    lst = tmp_path / 'list.csv'
    lst.write_text('domain,niche\nz.example.test,coffee\na.example.test,beads\n', encoding='utf-8')
    out = tmp_path / 'out'
    S.scan(lst, out, opener=Bad(routes), delay=0, sleep=lambda x: None, workers=1)
    rows = [json.loads(x) for x in (out / 'results.jsonl').read_text(encoding='utf-8').splitlines()]
    by = {r['domain']: r for r in rows}
    assert by['z.example.test']['status'] in ('stop', 'error') and 'UnicodeEncodeError' not in (by['z.example.test']['reason'] or '')
    assert by['a.example.test']['status'] == 'feed'


def test_a_zero_width_space_in_the_domain_list_is_dropped():
    r = S.scan_shop('​a.example.test​', 'beads', opener=Opener(), delay=0, sleep=lambda x: None)
    assert r['status'] == 'feed' and r['origin'] == 'https://a.example.test'


def test_a_scan_that_is_cut_off_keeps_its_rows_and_asks_no_finished_shop_again(tmp_path, monkeypatch):
    lst, out, asked, real = tmp_path / 'l.csv', tmp_path / 'o', [], S.scan_shop
    lst.write_text('domain,niche\nc.example.test,x\na.example.test,x\n', encoding='utf-8')

    def cut(domain, *a, **k):
        asked.append(domain)
        if domain.startswith('a.') and asked.count(domain) == 1:
            raise KeyboardInterrupt
        return real(domain, *a, **k)
    monkeypatch.setattr(S, 'scan_shop', cut)
    with pytest.raises(KeyboardInterrupt):
        S.scan(lst, out, opener=Opener(), delay=0, sleep=lambda x: None, workers=1)
    assert [json.loads(x)['domain'] for x in (out / S.PARTIAL).read_text(encoding='utf-8').splitlines()] == ['c.example.test']
    rows, _, _ = S.scan(lst, out, opener=Opener(), delay=0, sleep=lambda x: None, workers=1)
    assert asked == ['c.example.test', 'a.example.test', 'a.example.test']      # the shop that stopped is not asked twice
    assert [r['domain'] for r in rows] == ['c.example.test', 'a.example.test'] and not (out / S.PARTIAL).exists()
