"""Free audit pipeline on an invented shop (no network: a fake opener serves robots, sitemap and product pages)."""
import json
import uuid
from datetime import datetime, timezone

import pytest

from portmatch import paths
from portmatch.extract import crawl as C
from portmatch.report import audit as A

ORIGIN = 'https://perle-noi.example.test'
DAY = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)      # 14:00 in Bucharest: a day run


def page(i):
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': 'Mărgele de sticlă %d mm, 50 buc' % (4 + i), 'sku': 'S%d' % i,
          'image': ORIGIN + '/img/%d.jpg' % i, 'description': 'Mărgele rotunde de sticlă, gaură 1 mm.',
          'offers': {'@type': 'Offer', 'price': '%d.50' % (5 + i), 'priceCurrency': 'RON', 'availability': 'https://schema.org/InStock'}}
    return ('<html><head><title>p</title><script type="application/ld+json">%s</script></head><body><h1>%s</h1></body></html>'
            % (json.dumps(ld, ensure_ascii=False), ld['name'])).encode('utf-8')


class Opener:
    def __init__(self, n=6):
        urls = [ORIGIN + '/p%d' % i for i in range(1, n + 1)] + [ORIGIN + '/despre']
        self.routes = {ORIGIN + '/robots.txt': b'User-agent: *\nDisallow: /cos/\n',
                       ORIGIN + '/sitemap.xml': ('<urlset>%s</urlset>' % ''.join('<url><loc>%s</loc></url>' % u for u in urls)).encode(),
                       ORIGIN + '/despre': b'<html><body>despre noi</body></html>'}
        self.routes.update({ORIGIN + '/p%d' % i: page(i) for i in range(1, n + 1)})
        self.calls = []

    def __call__(self, url, headers, timeout):
        self.calls.append(url)
        body = self.routes.get(url)
        return (404, url, {}, b'') if body is None else (200, url, {'Content-Type': 'text/html'}, body)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    """conftest points PORTMATCH2_DATA at a temp copy of the fixture shops; the build runs in a child process that reads it"""
    monkeypatch.setattr(paths, 'CRAWL', tmp_path / 'crawl')
    monkeypatch.setattr(C, '_read_feed', lambda shop_cfg, fetcher: None)
    return tmp_path


def sid(env, name):
    """a shop id no other test (or xdist worker) uses: one per test, kept on the tmp folder"""
    ids = _IDS.setdefault(str(env), {})
    return ids.setdefault(name, '%s-%s' % (name, uuid.uuid4().hex[:8]))


_IDS = {}


def kw(opener):
    return {'opener': opener, 'now': DAY, 'sleep': lambda s: None, 'crawl_id': '2026-12-09'}


def test_new_shop_end_to_end(env):
    op = Opener()
    s = sid(env, 'new1')
    r = A.audit(s, ORIGIN, 'craft', sample=50, out=env / 'out', crawl_kw=kw(op))
    assert r['feed'] is False and r['fact_rows'] == 6 and r['products_read'] == 6
    assert (env / 'out' / 'report.html').is_file() and json.loads((env / 'out' / 'report.json').read_text(encoding='utf-8'))['shop'] == s
    shop = json.loads((paths.shop_dir(s) / 'shop.json').read_text(encoding='utf-8'))
    assert shop['origin'] == ORIGIN and shop['pack'] == 'craft'
    assert len((paths.shop_dir(s) / 'raw' / 'products.jsonl').read_text(encoding='utf-8').splitlines()) == 6
    assert all(u.startswith(ORIGIN) for u in op.calls) and not any('/cos/' in u for u in op.calls)


def test_old_shop_refused_without_a_request(env):
    s = sid(env, 'old1')
    raw = paths.shop_dir(s) / 'raw'
    raw.mkdir(parents=True)
    (raw / 'products.jsonl').write_text('{}\n', encoding='utf-8')
    op = Opener()
    with pytest.raises(A.AuditError) as e:
        A.audit(s, ORIGIN, 'craft', crawl_kw=kw(op))
    assert 'old shop' in str(e.value) and op.calls == []
    assert (raw / 'products.jsonl').read_text(encoding='utf-8') == '{}\n'


@pytest.mark.parametrize('args', [dict(origin=None, market='craft'), dict(origin='https://x.example.test/shop', market='craft'),
                                  dict(origin=ORIGIN, market='nope'), dict(origin=ORIGIN, market='craft', sample=51)])
def test_bad_input_sends_nothing(env, args):
    op = Opener()
    with pytest.raises(A.AuditError):
        A.audit(sid(env, 'new2'), crawl_kw=kw(op), **args)
    assert op.calls == []


def test_no_product_pages(env):
    op = Opener(n=0)
    with pytest.raises(A.AuditError) as e:
        A.audit(sid(env, 'new3'), ORIGIN, 'craft', out=env / 'out', crawl_kw=kw(op))
    assert e.value.code == A.EXIT_NO_ROWS and not (paths.shop_dir(sid(env, 'new3')) / 'raw').exists()


def test_cli_short(env, monkeypatch, capsys):
    op = Opener()
    real = C.crawl
    monkeypatch.setattr(C, 'crawl', lambda shop, **k: real(shop, **{**k, **kw(op)}))
    assert A.main([sid(env, 'new4'), '--origin', ORIGIN, '--market', 'craft', '--out', str(env / 'o')]) == 0
    out = capsys.readouterr().out
    assert len(out.splitlines()) <= 10 and 'pages' in out and '6 rows' in out
