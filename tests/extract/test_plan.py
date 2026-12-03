"""plan: how many products are new, stale or gone, and the request count of a refresh crawl (task K3). No network: fakes."""
import json
from datetime import datetime, timezone

import pytest

from portmatch import paths
from portmatch.extract import crawl as C
from portmatch.extract import last_read as LR
from portmatch.extract import plan as P

ORIGIN = 'https://shop.example'
NOW = datetime(2026, 12, 9, 1, 0, tzinfo=timezone.utc)
ROBOTS = b'User-agent: *\nDisallow: /private/\n'


def lastmod_sitemap(items):
    return ('<urlset>%s</urlset>' % ''.join('<url><loc>%s</loc>%s</url>' % (u, '<lastmod>%s</lastmod>' % lm if lm else '') for u, lm in items)).encode()


class Shop:
    def __init__(self, routes):
        self.routes = dict(routes)
        self.routes.setdefault(ORIGIN + '/robots.txt', ROBOTS)
        self.calls = []

    def __call__(self, url, headers, timeout):
        self.calls.append(url)
        r = self.routes.get(url)
        if r is None:
            return 404, url, {}, b''
        return 200, url, {'Content-Type': 'text/html'}, r


def cfg(**kw):
    c = {'format': 1, 'strategy': 'sitemap_regex', 'sitemap': '/sm.xml', 'product_url_regex': r'/p\d+$', 'delay_s': 0, 'user_agent': None, 'cap': None,
         'follow_pages': False, 'related_selectors': None, 'facet_selectors': None, 'notes': [], 'todo_dry_run': []}
    c.update(kw)
    return c


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, 'CRAWL', tmp_path / 'crawl')
    root = tmp_path / 'shops'
    (root / 's1').mkdir(parents=True)
    (root / 's1' / 'shop.json').write_text(json.dumps({'origin': ORIGIN}), encoding='utf-8')
    (root / 's1' / 'crawl.json').write_text(json.dumps(cfg()), encoding='utf-8')
    lr = LR.empty('s1')
    LR.record(lr, ORIGIN + '/p1', '2026-12-02T01:00:00Z', 200)                           # fresh
    LR.record(lr, ORIGIN + '/p2', '2026-12-02T01:00:00Z', 200)                           # stale: newer lastmod
    LR.record(lr, ORIGIN + '/p3', '2026-10-01T01:00:00Z', 200)                           # stale: older than 30 days
    LR.record(lr, ORIGIN + '/p9', '2026-12-02T01:00:00Z', 200)                           # gone: left the sitemap
    LR.note_other(lr, ORIGIN + '/p7', '2026-12-02T01:00:00Z')                            # a known non-product: not new
    LR.save(lr, root / 's1' / 'last_read.json')
    return tmp_path


ITEMS = [(ORIGIN + '/p1', '2026-11-01'), (ORIGIN + '/p2', '2026-12-05T10:00:00+02:00'), (ORIGIN + '/p3', None), (ORIGIN + '/p4', None),
         (ORIGIN + '/p5', '2026-12-01'), (ORIGIN + '/p7', None)]


def test_plan_from_the_shop_sitemap(env):
    shop = Shop({ORIGIN + '/sm.xml': lastmod_sitemap(ITEMS)})
    rep = P.plan('s1', opener=shop, now=NOW, shops_root=env / 'shops', sleep=lambda s: None)
    assert shop.calls == [ORIGIN + '/robots.txt', ORIGIN + '/sm.xml']              # GET of robots.txt and the sitemap only
    assert (rep['new'], rep['stale'], rep['fresh'], rep['gone']) == (2, 2, 2, 1)
    assert rep['stale_why'] == {'sitemap lastmod is newer': 1, 'older than 30 days': 1}
    assert rep['requests'] == 1 + 1 + 2 + 2 and rep['sitemap_requests'] == 1
    assert rep['details']['new'] == [ORIGIN + '/p4', ORIGIN + '/p5'] and rep['details']['gone'] == [ORIGIN + '/p9']


def test_plan_max_age(env):
    rep = P.plan('s1', opener=Shop({ORIGIN + '/sm.xml': lastmod_sitemap(ITEMS)}), now=NOW, shops_root=env / 'shops', sleep=lambda s: None, max_age_days=100)
    assert rep['stale'] == 1 and rep['max_age_days'] == 100
    assert C.max_age_days({}) == 30 and C.max_age_days({'max_age_days': 7}) == 7     # crawl.json `max_age_days`, default 30


def test_plan_from_a_saved_sitemap_sends_no_request(env):
    d = env / 'crawl' / 's1' / '2026-12-02'
    d.mkdir(parents=True)
    (d / 'sitemap.json').write_text(json.dumps({'format': 1, 'shop': 's1', 'crawl_id': '2026-12-02', 'complete': True,
                                                 'products': {u: lm for u, lm in ITEMS}}), encoding='utf-8')

    def no_net(*a):
        raise AssertionError('no request allowed')
    rep = P.plan('s1', saved=True, opener=no_net, now=NOW, shops_root=env / 'shops')
    assert (rep['new'], rep['stale'], rep['gone']) == (2, 2, 1) and rep['sitemap_requests'] is None and rep['source'] == 'saved crawl 2026-12-02'


def test_plan_needs_a_sitemap(env):
    with pytest.raises(ValueError, match='saved'):
        P.plan('s1', saved=True, now=NOW, shops_root=env / 'shops')
    (env / 'shops' / 's1' / 'crawl.json').write_text(json.dumps(cfg(strategy='menu_listing', menu_link_regex='x', product_link_regex='y')), encoding='utf-8')
    with pytest.raises(ValueError, match='sitemap'):
        P.plan('s1', now=NOW, shops_root=env / 'shops')


def test_cli_short_and_details_to_out(env, monkeypatch, capsys):
    out = env / 'plan.json'
    code = P.main(['s1', '--out', str(out)], opener=Shop({ORIGIN + '/sm.xml': lastmod_sitemap(ITEMS)}), now=NOW, shops_root=env / 'shops', sleep=lambda s: None)
    lines = capsys.readouterr().out.strip().splitlines()
    assert code == 0 and 3 <= len(lines) <= 10 and any('new 2' in ln for ln in lines) and 'refresh crawl' in lines[-1]
    d = json.loads(out.read_text(encoding='utf-8'))
    assert d['details']['stale'][0][0] == ORIGIN + '/p2'
    assert P.main(['nope'], shops_root=env / 'shops') == 2


def test_no_shop_or_domain_words_in_code():
    import re
    from pathlib import Path
    bad = re.compile(r'17m|19m|21m|2\dm|n0\d|margele|prestashop|bead|craft|cribo', re.I)
    for mod in (P, LR):
        text = Path(mod.__file__).read_text(encoding='utf-8')
        assert not bad.search(text), bad.search(text).group(0)
        assert b'\r\n' not in Path(mod.__file__).read_bytes()
