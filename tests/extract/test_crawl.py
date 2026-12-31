"""Tests for portmatch.extract.crawl. No network: a fake opener serves canned robots.txt, sitemaps and pages."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import jsonschema
import pytest

from portmatch import paths
from portmatch.extract import crawl as C
from portmatch.extract.snapshot import Snapshot

REAL_READ_FEED = C._read_feed
ORIGIN = 'https://shop.example'
NIGHT = datetime(2026, 12, 2, 1, 0, tzinfo=timezone.utc)      # 03:00 in Bucharest
DAY = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)       # 14:00 in Bucharest
ROBOTS = b'User-agent: *\nDisallow: /private/\n'
PRODUCT = b'<html><script type="application/ld+json">{"@type":"Product","name":"x","sku":"1"}</script></html>'
PLAIN = b'<html><body>about us</body></html>'


def sitemap(*urls):
    return ('<urlset>%s</urlset>' % ''.join('<url><loc>%s</loc></url>' % u for u in urls)).encode()


class Shop:
    """fake opener: routes url -> body bytes | (status, body) | Exception. Records every request."""

    def __init__(self, routes, robots=ROBOTS):
        self.routes = dict(routes)
        if robots is not None:
            self.routes.setdefault(ORIGIN + '/robots.txt', robots)
        self.calls = []

    def __call__(self, url, headers, timeout):
        self.calls.append(url)
        r = self.routes.get(url)
        if isinstance(r, Exception):
            raise r
        if r is None:
            return 404, url, {}, b''
        status, body = r if isinstance(r, tuple) else (200, r)
        return status, url, {'Content-Type': 'text/html'}, body


def cfg_all(**kw):
    c = {'format': 1, 'strategy': 'sitemap_all', 'sitemap': '/sm.xml', 'product_test': 'jsonld_product', 'delay_s': 0, 'user_agent': None, 'cap': None,
         'follow_pages': False, 'related_selectors': None, 'facet_selectors': None, 'notes': [], 'todo_dry_run': []}
    c.update(kw)
    return c


def cfg_regex(**kw):
    return cfg_all(strategy='sitemap_regex', product_test=None, product_url_regex=r'/p\d+$', listing_url_regex=r'/c\d+$', **kw)


@pytest.fixture(autouse=True)
def no_feed(monkeypatch):
    """task G's feed reader is not under test here: no feed unless a test sets one"""
    monkeypatch.setattr(C, '_read_feed', lambda shop_cfg, fetcher: None)


@pytest.fixture
def env(tmp_path, monkeypatch):
    """shops root with shop `s1`, and PORTMATCH2_CRAWL (paths.CRAWL) in a temp folder"""
    monkeypatch.setattr(paths, 'CRAWL', tmp_path / 'crawl')
    root = tmp_path / 'shops'

    def make(cfg):
        (root / 's1').mkdir(parents=True, exist_ok=True)
        (root / 's1' / 'shop.json').write_text(json.dumps({'origin': ORIGIN, 'name': 'S'}), encoding='utf-8')
        (root / 's1' / 'crawl.json').write_text(json.dumps(cfg), encoding='utf-8')
        return root
    make.root = root
    make.crawl = tmp_path / 'crawl'
    return make


def run(env, cfg, routes, **kw):
    root = env(cfg)
    shop = Shop(routes, **{k: kw.pop(k) for k in ('robots',) if k in kw})
    kw.setdefault('now', NIGHT)
    kw.setdefault('crawl_id', '2026-12-02')
    kw.setdefault('full', True)
    kw.setdefault('full_under', 0)      # the sample tests use tiny shops; test_small_shop_* checks the real threshold
    s = C.crawl('s1', opener=shop, shops_root=root, sleep=lambda s: None, **kw)
    return s, shop


def jl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines()]


def products(n, url_fmt='/p%d'):
    return {ORIGIN + url_fmt % i: PRODUCT for i in range(1, n + 1)}


def test_full_fake_run(env):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1', ORIGIN + '/p2', ORIGIN + '/about'), ORIGIN + '/p1': PRODUCT, ORIGIN + '/p2': PRODUCT, ORIGIN + '/about': PLAIN}
    s, shop = run(env, cfg_all(), routes)
    assert s['exit'] == 0 and s['products_saved'] == 2 and s['products_requested'] == 3 and s['stop'] is None
    d = env.crawl / 's1' / '2026-12-02'
    assert s['dir'] == str(d)
    pages = jl(d / 'pages.jsonl')
    assert {p['url']: p['kind'] for p in pages} == {ORIGIN + '/robots.txt': 'robots', ORIGIN + '/sm.xml': 'other', ORIGIN + '/p1': 'product',
                                                      ORIGIN + '/p2': 'product', ORIGIN + '/about': 'other'}
    facts = jl(d / 'page_facts.jsonl')
    assert [f['url'] for f in facts] == [ORIGIN + '/p1', ORIGIN + '/p2'] and 'Product' in facts[0]['jsonld_types']
    notes = Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()      # write_notes validated the schema
    assert notes['stop'] is None and notes['robots']['status'] == 200 and 'private' in notes['robots']['text']
    assert notes['counts']['by_kind'] == {'robots': 1, 'other': 2, 'product': 2} and notes['user_agent'] == C.DEFAULT_USER_AGENT
    assert not (paths.STORE / 'crawl' / 's1' / '2026-12-02').exists()      # never the shared store


def test_the_fact_row_keeps_the_markup_flags_of_the_page(env):
    """the page has a JSON-LD Product: the flag in the fact row says so (it was read from an already reduced block and was always false)"""
    run(env, cfg_all(), {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1'), ORIGIN + '/p1': PRODUCT})
    row = jl(env.crawl / 's1' / '2026-12-02' / 'facts.jsonl')[0]
    assert row['page']['markup']['has_product_jsonld'] is True


def test_limit_counts_only_products(env):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/c1', ORIGIN + '/p1', ORIGIN + '/c2', ORIGIN + '/p2', ORIGIN + '/p3'), **products(3)}
    s, shop = run(env, cfg_regex(fetch_listings=True), routes, limit=2)
    assert s['products_saved'] == 2 and ORIGIN + '/p3' not in shop.calls
    assert ORIGIN + '/c1' in shop.calls and ORIGIN + '/c2' in shop.calls      # listings are extra
    assert s['other_pages'] == 4                                              # robots + sitemap + 2 listings


def test_custom_user_agent_and_delay(env):
    seen = []
    root = env(cfg_regex(user_agent='portmatch-research/2 (read-only; test)', delay_s=2.5))

    def op(url, headers, timeout):
        seen.append(headers['User-Agent'])
        return (200, url, {}, ROBOTS) if url.endswith('robots.txt') else (200, url, {}, sitemap())
    s = C.crawl('s1', crawl_id='x', now=NIGHT, opener=op, shops_root=root, sleep=lambda s: None)
    assert set(seen) == {'portmatch-research/2 (read-only; test)'}
    assert Snapshot('s1', 'x', root=env.crawl).read_notes()['delay_s'] == 2.5


def test_resume_skips_seen_and_rereads_robots(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 5)]), **products(4)}
    s1, shop1 = run(env, cfg_regex(), routes, limit=2)
    assert s1['products_saved'] == 2
    s2, shop2 = run(env, cfg_regex(), routes, limit=0)
    assert s2['products_saved'] == 2 and s2['exit'] == 0
    assert shop2.calls.count(ORIGIN + '/robots.txt') == 1                  # robots.txt read again on resume
    assert ORIGIN + '/p1' not in shop2.calls and ORIGIN + '/p2' not in shop2.calls
    assert shop2.calls.count(ORIGIN + '/sm.xml') == 1                      # facts only: no body kept, the sitemap is read again
    notes = Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()
    assert notes['counts']['by_kind']['product'] == 4 and any('resumed' in n for n in notes['notes'])
    assert len(jl(env.crawl / 's1' / '2026-12-02' / 'page_facts.jsonl')) == 4


def test_resume_with_non_ascii_url(env):
    u = ORIGIN + '/p1-é'
    routes = {ORIGIN + '/sm.xml': sitemap(u), ORIGIN + '/p1-%C3%A9': PRODUCT}
    cfg = cfg_regex()
    cfg['product_url_regex'] = r'/p1'
    run(env, cfg, routes)
    s2, shop2 = run(env, cfg, routes)
    assert s2['products_saved'] == 0 and ORIGIN + '/p1-%C3%A9' not in shop2.calls


def test_crawlstop_mid_run(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 6)]), ORIGIN + '/p1': PRODUCT, ORIGIN + '/p2': PRODUCT, ORIGIN + '/p3': (403, b'no')}
    s, shop = run(env, cfg_regex(), routes)
    assert s['exit'] == 3 and s['products_saved'] == 2
    assert s['stop']['url'] == ORIGIN + '/p3' and '403' in s['stop']['reason']
    assert ORIGIN + '/p4' not in shop.calls and ORIGIN + '/p5' not in shop.calls
    notes = Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()
    assert notes['stop']['url'] == ORIGIN + '/p3' and notes['finished_at']
    assert len(jl(env.crawl / 's1' / '2026-12-02' / 'page_facts.jsonl')) == 2


def test_stop_on_robots_whole_site_disallow(env):
    s, shop = run(env, cfg_regex(), {}, robots=b'User-agent: *\nDisallow: /\n')
    assert s['exit'] == 3 and shop.calls == [ORIGIN + '/robots.txt']
    notes = Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()
    assert notes['stop']['reason'].startswith('robots.txt disallows') and 'Disallow: /' in notes['robots']['text']


def test_refused_counted_by_reason(env):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/private/p1', ORIGIN + '/cart/p2', ORIGIN + '/p3', 'https://shop.example/search/p4'), ORIGIN + '/p3': PRODUCT}
    cfg = cfg_regex()
    cfg['product_url_regex'] = r'/p\d+$'
    s, shop = run(env, cfg, routes)
    assert s['products_saved'] == 1 and s['exit'] == 0
    assert s['refused'] == {'disallowed by robots.txt': 1, 'search, cart, account or form URL': 2}
    assert not any('/private/' in c or '/cart/' in c or '/search/' in c for c in shop.calls)
    notes = Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()
    assert any(n.startswith('refused') for n in notes['notes'])


def test_five_fetch_errors_in_a_row_stop(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 8)]), **{ORIGIN + '/p%d' % i: (500, b'x') for i in range(1, 8)}}
    s, shop = run(env, cfg_regex(), routes)
    assert s['exit'] == 3 and s['stop']['reason'] == 'too many errors in a row' and s['errors'] == 5
    assert ORIGIN + '/p6' not in shop.calls
    assert Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()['stop']['reason'] == 'too many errors in a row'


def test_errors_not_in_a_row_do_not_stop(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 12)]), **products(11)}
    for i in (1, 2, 3, 4, 6, 7, 8, 9):
        routes[ORIGIN + '/p%d' % i] = (500, b'x')
    s, _ = run(env, cfg_regex(), routes)
    assert s['exit'] == 0 and s['errors'] == 8 and s['products_saved'] == 3


def test_cut_chunked_body_is_counted_and_the_crawl_goes_on(env):
    """Bug (real crawl, 2026-12-11): http.client.IncompleteRead on one page crashed the whole crawl"""
    import http.client
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 4)]), **products(3)}
    routes[ORIGIN + '/p2'] = http.client.IncompleteRead(b'<html>part', 500)
    s, shop = run(env, cfg_regex(), routes)
    assert s['exit'] == 0 and s['errors'] == 1 and s['products_saved'] == 2 and ORIGIN + '/p3' in shop.calls


def many_other_routes(n_other, n_prod=3):
    urls = [ORIGIN + '/o%d' % i for i in range(n_other)] + [ORIGIN + '/p%d' % i for i in range(1, n_prod + 1)]
    return {ORIGIN + '/sm.xml': sitemap(*urls), **{u: PLAIN for u in urls if '/o' in u}, **products(n_prod)}


def test_request_cap_default_stops_cleanly(env):
    s, shop = run(env, cfg_all(), many_other_routes(200), limit=5)      # cap 3*5+10 = 25
    assert s['exit'] == 0 and s['capped'] and s['cap'] == 25
    assert len(shop.calls) == 25 and s['products_saved'] == 0
    d = env.crawl / 's1' / '2026-12-02'
    notes = Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()
    assert notes['stop']['reason'] == 'request cap reached' and (d / 'page_facts.jsonl').exists()
    assert any('request cap 25 (reached)' in n for n in notes['notes'])
    assert 'request cap 25' in C.format_summary(s)[-2]


def test_request_cap_counts_robots_and_retries(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 9)]), **{ORIGIN + '/p%d' % i: (500, b'x') for i in range(1, 9)}}
    s, shop = run(env, cfg_regex(), routes, max_requests=8)      # robots 1 + sitemap 1 + p1 x3 + p2 x3 = 8
    assert s['capped'] and len(shop.calls) == 8 and shop.calls[0].endswith('/robots.txt') and s['errors'] == 2


def test_request_cap_explicit_overrides_and_limit0_has_none(env):
    routes = many_other_routes(40)
    s, shop = run(env, cfg_all(), routes, limit=5, max_requests=1000)
    assert s['products_saved'] == 3 and not s['capped'] and s['cap'] == 1000
    s, shop = run(env, cfg_all(), routes, limit=0, crawl_id='b', refresh=False)
    assert s['cap'] is None and not s['capped'] and len(shop.calls) == 1 + 1 + 43
    s, shop = run(env, cfg_all(), routes, limit=0, crawl_id='c', max_requests=10, refresh=False)
    assert s['capped'] and len(shop.calls) == 10


def test_cli_max_requests_flag(env, capsys):
    root = env(cfg_all())
    code = C.main(['s1', '--crawl-id', 'k', '--limit', '5', '--max-requests', '6'], opener=Shop(many_other_routes(50)), now=DAY, shops_root=root, sleep=lambda s: None)
    out = capsys.readouterr().out.splitlines()
    assert code == 0 and len(out) <= 10 and 'request cap 6 reached' in out[-2]


def prio_sitemap(items):
    return ('<urlset>%s</urlset>' % ''.join('<url><loc>%s</loc><priority>%s</priority></url>' % (u, p) for u, p in items)).encode()


def prio_routes():
    items = [(ORIGIN + '/info', '0.6'), (ORIGIN + '/blog1', '0.6'), (ORIGIN + '/cat1', '0.8'), (ORIGIN + '/p1', '0.9'), (ORIGIN + '/cat2', '0.80'),
             (ORIGIN + '/p2', '0.90'), (ORIGIN + '/p3', '0.9'), (ORIGIN + '/x', None)]
    return {ORIGIN + '/sm.xml': prio_sitemap(items), ORIGIN + '/cat1': PLAIN, ORIGIN + '/cat2': PLAIN, **products(3)}


def test_priority_skips_others_and_defers_listings_in_limited_run(env):
    s, shop = run(env, cfg_all(product_priority=['0.9'], listing_priority=['0.8']), prio_routes(), limit=2)
    assert s['products_saved'] == 2 and s['listings_deferred'] == 2       # cat1 and cat2 come before p2
    assert shop.calls == [ORIGIN + '/robots.txt', ORIGIN + '/sm.xml', ORIGIN + '/p1', ORIGIN + '/p2']
    assert s['skipped_by_priority'] == 2 and any('skipped by priority' in n for n in Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()['notes'])
    assert 'skipped by priority: 2' in ' | '.join(C.format_summary(s))


def test_priority_full_run_fetches_listings_and_never_skipped(env):
    s, shop = run(env, cfg_all(product_priority=['0.9'], listing_priority=['0.8']), prio_routes(), limit=0)
    assert s['products_saved'] == 3 and s['skipped_by_priority'] == 3 and s['listings_deferred'] == 0
    for u in ('/info', '/blog1', '/x'):
        assert ORIGIN + u not in shop.calls
    assert ORIGIN + '/cat1' in shop.calls and ORIGIN + '/cat2' in shop.calls
    kinds = {p['url']: p['kind'] for p in jl(env.crawl / 's1' / '2026-12-02' / 'pages.jsonl')}
    assert kinds[ORIGIN + '/cat1'] == 'listing'


def test_priority_fetch_listings_config_in_limited_run(env):
    s, shop = run(env, cfg_all(product_priority=['0.9'], listing_priority=['0.8'], fetch_listings=True), prio_routes(), limit=3)
    assert ORIGIN + '/cat1' in shop.calls and s['listings_deferred'] == 0


def test_priority_candidate_still_confirmed_by_product_test(env):
    routes = prio_routes()
    routes[ORIGIN + '/p2'] = PLAIN
    s, _ = run(env, cfg_all(product_priority=['0.9']), routes, limit=0)
    assert s['products_saved'] == 2


def test_bucharest_time_summer_and_winter():
    u = lambda *a: datetime(*a, tzinfo=timezone.utc)
    assert C.bucharest_local(u(2026, 7, 1, 12)).hour == 15 and C.bucharest_local(u(2026, 12, 1, 12)).hour == 14
    # switch days: last Sunday of March 2026 is the 29th, of October the 25th (01:00 UTC)
    assert C.bucharest_local(u(2026, 3, 29, 0, 59)).hour == 2 and C.bucharest_local(u(2026, 3, 29, 1, 0)).hour == 4
    assert C.bucharest_local(u(2026, 10, 25, 0, 59)).hour == 3 and C.bucharest_local(u(2026, 10, 25, 1, 0)).hour == 3


def test_default_crawl_id_is_bucharest_date(env):
    s, _ = run(env, cfg_regex(), {ORIGIN + '/sm.xml': sitemap()}, now=datetime(2026, 12, 2, 22, 30, tzinfo=timezone.utc), crawl_id=None)
    assert s['crawl_id'] == '2026-12-03'


def test_cli_short_output_and_exit_codes(env, capsys):
    root = env(cfg_regex())
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/private/p1', ORIGIN + '/p2'), ORIGIN + '/p2': PRODUCT}
    code = C.main(['s1', '--crawl-id', 'cli', '--limit', '5'], opener=Shop(routes), now=DAY, shops_root=root, sleep=lambda s: None)
    out = capsys.readouterr().out.splitlines()
    assert code == 0 and 0 < len(out) <= 10 and out[-2] == 'done' and 'products saved 1 / requested 1' in out[1]
    code = C.main(['s1', '--crawl-id', 'cli2', '--allow-day'], opener=Shop(routes), now=DAY, shops_root=root, sleep=lambda s: None)
    out = capsys.readouterr().out.splitlines()
    assert code == 0 and len(out) <= 10      # a full run in the day starts; --allow-day is accepted and does nothing
    code = C.main(['nope'], shops_root=root)
    assert code == 2 and len(capsys.readouterr().out.splitlines()) <= 10
    routes[ORIGIN + '/p2'] = (429, b'slow down')
    code = C.main(['s1', '--crawl-id', 'cli3', '--limit', '5', '--no-refresh'], opener=Shop(routes), now=DAY, shops_root=root, sleep=lambda s: None)
    out = capsys.readouterr().out.splitlines()
    assert code == 3 and any(l.startswith('STOP') for l in out) and len(out) <= 10


def test_menu_strategy_end_to_end(env):
    cfg = cfg_all(strategy='menu_listing', product_test=None, cap=2, home_path='/', menu_link_regex=r'<a class="m" href="(?P<path>[^"]+)">(?P<count>\d+)',
                  product_link_regex=r'href="(?P<url>https://shop\.example/p\d+)"')
    del cfg['sitemap']
    routes = {ORIGIN + '/': '<a class="m" href="/c1">9</a><a class="m" href="/c2">9</a>'.encode(),
              ORIGIN + '/c1': ' '.join('<a href="%s/p%d">x</a>' % (ORIGIN, i) for i in (1, 2, 3)).encode(),
              ORIGIN + '/c2': ('<a href="%s/p4">x</a>' % ORIGIN).encode(), **products(4)}
    s, shop = run(env, cfg, routes)
    assert s['products_saved'] == 3 and ORIGIN + '/p3' not in shop.calls           # cap 2 per category
    kinds = {p['url']: p['kind'] for p in jl(env.crawl / 's1' / '2026-12-02' / 'pages.jsonl')}
    assert kinds[ORIGIN + '/c1'] == 'listing' and kinds[ORIGIN + '/']  == 'other'


def test_config_errors(env):
    root = env(cfg_all(strategy='sitemap_regex'))                        # product_url_regex missing
    with pytest.raises(ValueError, match='product_url_regex'):
        C.load_config('s1', root)
    root = env(cfg_all(follow_pages=True, strategy='menu_listing', menu_link_regex='x', product_link_regex='y'))
    with pytest.raises(ValueError, match='next_page_regex'):
        C.load_config('s1', root)
    root = env(cfg_all(strategy='sitemap_regex', product_url_regex='('))
    with pytest.raises(ValueError, match='regex'):
        C.load_config('s1', root)


def test_no_shop_or_domain_words_in_code():
    bad = re.compile(r'prestashop|bead|perle|craft|sewing|\.ro', re.I)
    for name in ('discover.py', 'crawl.py'):
        text = (Path(C.__file__).parent / name).read_text(encoding='utf-8')
        assert not bad.search(text), (name, bad.search(text).group(0))
        assert b'\r\n' not in (Path(C.__file__).parent / name).read_bytes()


# ---- listing facts (T9) ----
LISTING = (b'<html><div id="flt"><p class="gt">Culoare</p><ul><li>a</li><li>b</li></ul></div>'
           b'<div id="related_x"><a href="https://shop.example/p9">p9</a></div></html>')
FACETS = {'container': {'id_prefix': 'flt'}, 'group_title_css': '.gt'}
RELATED = {'blocks': [{'id_prefix': 'related_x', 'kind': 'similar'}]}


def _regex_run(env, **kw):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/c1', ORIGIN + '/p1'), ORIGIN + '/c1': LISTING, ORIGIN + '/p1': PRODUCT}
    return run(env, cfg_regex(fetch_listings=True, **kw), routes)


def _facts_path(env):
    return env.crawl / 's1' / '2026-12-02' / 'page_facts.jsonl'


def test_listing_pages_get_facts_with_facets(env):
    _regex_run(env, facet_selectors=FACETS, related_selectors=RELATED)
    by = {f['url']: f for f in jl(_facts_path(env))}
    assert by[ORIGIN + '/c1']['kind'] == 'listing'
    assert by[ORIGIN + '/c1']['facets'] == ['Culoare'] and by[ORIGIN + '/c1']['facet_values_count'] == {'Culoare': 2}
    assert by[ORIGIN + '/c1']['related'] == [] and by[ORIGIN + '/c1']['related_blocks_found'] == []     # no related on listings
    assert by[ORIGIN + '/p1']['kind'] == 'product' and by[ORIGIN + '/p1']['facets'] == []


def test_listing_without_selectors_still_gets_a_line(env):
    _regex_run(env)
    by = {f['url']: f for f in jl(_facts_path(env))}
    assert by[ORIGIN + '/c1']['facets'] == [] and by[ORIGIN + '/c1']['kind'] == 'listing'


def test_product_lines_unchanged_by_facets(env):
    _regex_run(env, facet_selectors=FACETS)
    n = 0
    for d in jl(_facts_path(env)):
        if d['kind'] == 'product':
            n += 1
            assert list(d) == ['key', 'url', 'kind', 'jsonld', 'jsonld_types', 'jsonld_errors', 'has_microdata_product',
                               'microdata_product_props', 'og_type', 'related', 'related_blocks_found', 'facets']
            assert d['facets'] == []
    assert n == 1


# ---- facts only and last read (tasks K2, K3) ----
FACT_SCHEMA = json.loads((paths.SCHEMA / 'fact_row.schema.json').read_text(encoding='utf-8'))
LR_SCHEMA = json.loads((paths.SCHEMA / 'last_read.schema.json').read_text(encoding='utf-8'))


def product_page(name, desc='A lovely thing. Width: 5 mm. Call 0722 123 456 or mail me@shop.example.'):
    return ('<html><script type="application/ld+json">{"@type":"Product","name":"%s","sku":"%s","description":"%s",'
            '"offers":{"price":"3"}}</script><p>long prose here</p></html>' % (name, name, desc)).encode('utf-8')


def lastmod_sitemap(items):
    return ('<urlset>%s</urlset>' % ''.join('<url><loc>%s</loc>%s</url>' % (u, '<lastmod>%s</lastmod>' % lm if lm else '') for u, lm in items)).encode()


class Validators(Shop):
    """fake shop that answers with an ETag and a 304 to a matching If-None-Match"""

    def __init__(self, routes, robots=ROBOTS):
        super().__init__(routes, robots)
        self.sent = {}

    def __call__(self, url, headers, timeout):
        self.sent[url] = dict(headers)
        if headers.get('If-None-Match') == '"e-%s"' % url:
            self.calls.append(url)
            return 304, url, {'ETag': '"e-%s"' % url}, b''
        status, final, hdrs, body = super().__call__(url, headers, timeout)
        return status, final, dict(hdrs, ETag='"e-%s"' % url), body


def jl_lr(env):
    return json.loads((env.root / 's1' / 'last_read.json').read_text(encoding='utf-8'))


def test_default_run_keeps_facts_not_pages(env):
    routes = {ORIGIN + '/sm.xml': lastmod_sitemap([(ORIGIN + '/p1', '2026-11-20'), (ORIGIN + '/p2', None)]),
              ORIGIN + '/p1': product_page('One'), ORIGIN + '/p2': product_page('Two')}
    s, _ = run(env, cfg_regex(), routes)
    d = env.crawl / 's1' / '2026-12-02'
    assert s['fact_rows'] == 2 and not (d / 'pages').exists()
    assert all(p['file'] is None for p in jl(d / 'pages.jsonl'))
    rows = jl(d / 'facts.jsonl')
    for r in rows:
        jsonschema.validate(r, FACT_SCHEMA)
        assert 'desc' not in r and r['facts'] == [['Width: 5 mm.']]
    raw = (d / 'facts.jsonl').read_text(encoding='utf-8') + (d / 'pages.jsonl').read_text(encoding='utf-8')
    assert 'prose' not in raw and 'lovely' not in raw and '0722' not in raw and '@' not in raw
    lr = jl_lr(env)
    jsonschema.validate(lr, LR_SCHEMA)
    p1 = lr['products']['p1']
    assert p1['status'] == 200 and p1['last_read'] == '2026-12-02T01:00:00Z' and p1['sitemap_lastmod'] == '2026-11-20' and p1['etag'] is None
    assert len(p1['fact_sha256']) == 64 and lr['last_full_crawl'] == '2026-12-02' and lr['gone'] == {}
    sm = json.loads((d / 'sitemap.json').read_text(encoding='utf-8'))
    assert sm['complete'] and sm['products'] == {ORIGIN + '/p1': '2026-11-20', ORIGIN + '/p2': None}
    assert 'last read' in ' '.join(C.format_summary(s)) and len(C.format_summary(s)) <= 10


def test_404_and_redirect_to_a_category_are_gone(env):
    cat = b'<html><h1>All things</h1></html>'

    class Redirect(Shop):
        def __call__(self, url, headers, timeout):
            if url == ORIGIN + '/p3':
                self.calls.append(url)
                return 200, ORIGIN + '/c1', {'Content-Type': 'text/html'}, cat
            return super().__call__(url, headers, timeout)
    root = env(cfg_regex())
    shop = Redirect({ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1', ORIGIN + '/p2', ORIGIN + '/p3'), ORIGIN + '/p1': product_page('One')})
    s = C.crawl('s1', crawl_id='g', opener=shop, shops_root=root, sleep=lambda s: None, now=NIGHT)
    lr = jl_lr(env)
    assert set(lr['products']) == {'p1'} and s['gone'] == 2
    assert lr['gone']['p2'] == {'url': ORIGIN + '/p2', 'gone_since': '2026-12-02', 'why': 'HTTP 404'}
    assert lr['gone']['p3']['why'] == 'redirect to a category'


def test_full_run_moves_products_that_left_the_sitemap_to_gone_but_a_limited_run_does_not(env):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1', ORIGIN + '/p2'), **{ORIGIN + '/p%d' % i: product_page('N%d' % i) for i in (1, 2, 3)}}
    run(env, cfg_regex(), routes)
    routes[ORIGIN + '/sm.xml'] = sitemap(ORIGIN + '/p1', ORIGIN + '/p3')
    run(env, cfg_regex(), routes, crawl_id='lim', limit=1, refresh=False)                  # limited: nobody is gone
    assert set(jl_lr(env)['products']) == {'p1', 'p2'} and jl_lr(env)['last_full_crawl'] == '2026-12-02'
    run(env, cfg_regex(), routes, crawl_id='full', now=datetime(2026, 12, 9, 1, 0, tzinfo=timezone.utc), refresh=False)
    lr = jl_lr(env)
    assert set(lr['products']) == {'p1', 'p3'} and lr['gone']['p2']['why'] == 'left the sitemap' and lr['gone']['p2']['gone_since'] == '2026-12-09'
    assert lr['last_full_crawl'] == '2026-12-09'


def test_refresh_requests_only_new_and_stale_and_a_304_is_unchanged(env):
    items = [(ORIGIN + '/p1', '2026-11-01'), (ORIGIN + '/p2', '2026-11-01'), (ORIGIN + '/p3', '2026-11-01')]
    routes = {ORIGIN + '/sm.xml': lastmod_sitemap(items), **{ORIGIN + '/p%d' % i: product_page('N%d' % i) for i in (1, 2, 3, 4)}}
    root = env(cfg_regex())
    C.crawl('s1', crawl_id='a', opener=Validators(routes), shops_root=root, sleep=lambda s: None, now=NIGHT)
    assert jl_lr(env)['products']['p1']['etag'] == '"e-%s/p1"' % ORIGIN
    # a week later: p2 changed (newer lastmod), p4 is new, p1 and p3 are fresh
    items = [(ORIGIN + '/p1', '2026-11-01'), (ORIGIN + '/p2', '2026-12-05'), (ORIGIN + '/p3', '2026-11-01'), (ORIGIN + '/p4', None)]
    routes[ORIGIN + '/sm.xml'] = lastmod_sitemap(items)
    shop = Validators(routes)
    week = datetime(2026, 12, 9, 1, 0, tzinfo=timezone.utc)
    s = C.crawl('s1', crawl_id='b', opener=shop, shops_root=root, sleep=lambda s: None, now=week, refresh=True)
    assert [c for c in shop.calls if '/p' in c] == [ORIGIN + '/p2', ORIGIN + '/p4']
    assert shop.sent[ORIGIN + '/p2']['If-None-Match'] == '"e-%s/p2"' % ORIGIN and 'If-None-Match' not in shop.sent[ORIGIN + '/p4']
    assert s['unchanged_skipped'] == 2 and s['unchanged_304'] == 1 and s['fact_rows'] == 1
    lr = jl_lr(env)
    assert lr['products']['p2']['status'] == 304 and lr['products']['p2']['last_read'] == '2026-12-09T01:00:00Z'
    assert lr['products']['p2']['fact_sha256'] == jl_lr(env)['products']['p2']['fact_sha256'] and lr['products']['p2']['sitemap_lastmod'] == '2026-12-05'
    assert lr['products']['p1']['last_read'] == '2026-12-02T01:00:00Z' and 'p4' in lr['products']
    assert lr['last_full_crawl'] == '2026-12-02'                            # a refresh is not a full crawl
    assert 'unchanged skipped 2, 304 1' in ' '.join(C.format_summary(s))


def test_refresh_rereads_products_older_than_max_age(env):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1'), ORIGIN + '/p1': product_page('One')}
    root = env(cfg_regex())
    C.crawl('s1', crawl_id='a', opener=Shop(routes), shops_root=root, sleep=lambda s: None, now=NIGHT)
    shop = Shop(routes)
    s = C.crawl('s1', crawl_id='b', opener=shop, shops_root=root, sleep=lambda s: None, now=datetime(2027, 1, 5, 1, 0, tzinfo=timezone.utc), refresh=True)
    assert ORIGIN + '/p1' in shop.calls and s['fact_rows'] == 1


def test_rejected_candidates_are_known_not_products(env):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1', ORIGIN + '/about'), ORIGIN + '/p1': product_page('One'), ORIGIN + '/about': PLAIN}
    run(env, cfg_all(), routes)
    lr = jl_lr(env)
    jsonschema.validate(lr, LR_SCHEMA)
    assert set(lr['products']) == {'p1'} and set(lr['not_products']) == {'about'} and lr['gone'] == {}


# ---- feed first, sample, refresh by default, progress saving (task D) ----
def _feed_row(i):
    return {'id': 'f%d' % i, 'title': 'T%d' % i, 'url': ORIGIN + '/p%d' % i, 'price': 3.0, 'pmax': None, 'price_old': None, 'currency': 'RON',
            'stock': True, 'stock_text': None, 'img': None, 'categories': [], 'brand': None, 'brand_raw': None, 'sku': None, 'facts': [],
            'desc_sha256': None, 'spec': {}, 'options': [], 'variants': None}


def test_feed_rows_replace_page_discovery(env, monkeypatch):
    seen = {}
    monkeypatch.setattr(C, '_read_feed', lambda cfg, fetcher: seen.update(cfg=cfg, fetcher=fetcher) or [_feed_row(i) for i in (1, 2)])
    s, shop = run(env, cfg_regex(), {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1')})
    assert shop.calls == [ORIGIN + '/robots.txt'] and s['feed'] and s['fact_rows'] == 2 and s['exit'] == 0
    assert seen['cfg']['origin'] == ORIGIN and seen['cfg']['shop'] == 's1' and seen['fetcher'].origin == ORIGIN
    d = env.crawl / 's1' / '2026-12-02'
    assert [r['id'] for r in jl(d / 'facts.jsonl')] == ['f1', 'f2'] and not (d / 'sitemap.json').exists()
    lr = jl_lr(env)
    jsonschema.validate(lr, LR_SCHEMA)
    assert set(lr['products']) == {'p1', 'p2'} and lr['last_full_crawl'] is None


def test_feed_none_or_missing_module_crawls_pages(env, monkeypatch):
    monkeypatch.setattr(C, '_read_feed', REAL_READ_FEED)       # the real one, with no feed module
    import importlib
    real = importlib.import_module

    def no_module(name, *a):
        if name == 'portmatch.extract.feed':
            raise ModuleNotFoundError(name=name)
        return real(name, *a)
    monkeypatch.setattr(importlib, 'import_module', no_module)
    s, _ = run(env, cfg_regex(), {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1'), ORIGIN + '/p1': PRODUCT})
    assert not s['feed'] and s['products_saved'] == 1


def test_sample_is_seeded_random_and_a_sampled_run_is_not_complete(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 31)]), **products(30)}
    s1, shop1 = run(env, cfg_regex(), routes, sample=5, full=False, crawl_id='a', refresh=False)
    s2, shop2 = run(env, cfg_regex(), routes, sample=5, full=False, crawl_id='b', refresh=False)
    got1 = [c for c in shop1.calls if re.search(r'/p\d+$', c)]
    assert len(got1) == 5 and got1 == [c for c in shop2.calls if re.search(r'/p\d+$', c)]
    assert got1 != [ORIGIN + '/p%d' % i for i in range(1, 6)] and s1['sampled'] and s1['products_saved'] == 5
    lr = jl_lr(env)
    assert len(lr['products']) == 5 and lr['gone'] == {} and lr['last_full_crawl'] is None     # nobody is gone after a sample
    sm = json.loads((env.crawl / 's1' / 'a' / 'sitemap.json').read_text(encoding='utf-8'))
    assert len(sm['products']) == 30 and not sm['complete']


def test_full_reads_every_product_and_small_sitemap_is_not_sampled(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 9)]), **products(8)}
    s, _ = run(env, cfg_regex(), routes, sample=3, full=True)
    assert s['products_saved'] == 8 and not s['sampled']
    s, _ = run(env, cfg_regex(), routes, sample=50, full=False, crawl_id='b', refresh=False)
    assert s['products_saved'] == 8 and not s['sampled']


def test_small_shop_is_read_whole_and_a_big_one_is_sampled(env):
    """Alex 2026-12-10: up to FULL_UNDER product candidates a shop is read whole (a sample of a small shop only adds error)"""
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 31)]), **products(30)}
    s, _ = run(env, cfg_regex(), routes, sample=5, full=False, full_under=40, crawl_id='a', refresh=False)
    assert s['products_saved'] == 30 and not s['sampled']
    s, _ = run(env, cfg_regex(), routes, sample=5, full=False, full_under=20, crawl_id='b', refresh=False)
    assert s['products_saved'] == 5 and s['sampled']
    s, _ = run(env, cfg_regex(), routes, sample=5, full=False, full_under=None, crawl_id='c', refresh=False)     # None = C.FULL_UNDER
    assert C.FULL_UNDER == 1500 and s['products_saved'] == 30 and not s['sampled']


def test_small_feed_is_kept_whole(env, monkeypatch):
    monkeypatch.setattr(C, '_read_feed', lambda cfg, fetcher: [_feed_row(i) for i in range(1, 21)])
    s, _ = run(env, cfg_regex(), {}, sample=4, full=False, full_under=50)
    assert s['fact_rows'] == 20 and not s['sampled']


def test_sample_cuts_a_feed(env, monkeypatch):
    monkeypatch.setattr(C, '_read_feed', lambda cfg, fetcher: [_feed_row(i) for i in range(1, 21)])
    s, _ = run(env, cfg_regex(), {}, sample=4, full=False)
    assert s['fact_rows'] == 4 and s['sampled']


def test_big_run_starts_any_time(env):
    """no night window (Alex, 2026-12-10): the owner starts a crawl when he wants"""
    s, shop = run(env, cfg_regex(), {ORIGIN + '/sm.xml': sitemap()}, full=False, now=DAY)       # default sample 500
    assert s['exit'] == 0 and shop.calls
    s, shop = run(env, cfg_regex(), {ORIGIN + '/sm.xml': sitemap()}, limit=0, now=DAY, crawl_id='c')   # full run
    assert s['exit'] == 0 and shop.calls
    assert not hasattr(C, 'in_night_window') and not hasattr(C, 'EXIT_TIME')


def test_repeat_crawl_refreshes_by_default_and_no_refresh_rereads(env):
    routes = {ORIGIN + '/sm.xml': sitemap(ORIGIN + '/p1'), ORIGIN + '/p1': product_page('One')}
    run(env, cfg_regex(), routes)
    s, shop = run(env, cfg_regex(), routes, crawl_id='b')
    assert ORIGIN + '/p1' not in shop.calls and s['refresh'] and s['unchanged_skipped'] == 1
    s, shop = run(env, cfg_regex(), routes, crawl_id='c', refresh=False)
    assert ORIGIN + '/p1' in shop.calls and not s['refresh']
    first, shop = run(env, cfg_regex(), routes, crawl_id='d', now=NIGHT.replace(year=2027), refresh=None)
    assert ORIGIN + '/p1' in shop.calls                                   # older than 30 days


def test_last_read_is_saved_as_the_crawl_goes(env, monkeypatch):
    monkeypatch.setattr(C, 'SAVE_EVERY', 2)
    n = 5
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, n + 1)]), **{ORIGIN + '/p%d' % i: product_page('N%d' % i) for i in range(1, n + 1)}}
    saves = []
    real = C.LR.save
    monkeypatch.setattr(C.LR, 'save', lambda data, path: saves.append(len(data['products'])) or real(data, path))
    run(env, cfg_regex(), routes)
    assert saves == [2, 4, 5]                    # every 2 products and once at the end
    # a killed run: the third product raises KeyboardInterrupt after two saves; the file keeps the first 2
    saves.clear()
    (env.root / 's1' / 'last_read.json').unlink()
    killed = Shop(routes)

    def op(url, headers, timeout):
        if url == ORIGIN + '/p3':
            raise KeyboardInterrupt
        return killed(url, headers, timeout)
    with pytest.raises(KeyboardInterrupt):
        C.crawl('s1', crawl_id='k', opener=op, shops_root=env.root, sleep=lambda s: None, now=NIGHT, full=True)
    assert set(jl_lr(env)['products']) >= {'p1', 'p2'}


def test_cli_no_keep_pages_flag(env):
    with pytest.raises(SystemExit):
        C.main(['s1', '--keep-pages'])


# ---- gone only on a real 404 / 410 in a sampled or refresh run ----
def _gone_setup(env, n=4):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, n + 1)]), **{ORIGIN + '/p%d' % i: product_page('N%d' % i) for i in range(1, n + 1)}}
    run(env, cfg_regex(), routes, crawl_id='first')
    assert len(jl_lr(env)['products']) == n
    return routes


def test_refresh_run_does_not_mark_gone_by_absence_from_the_sitemap(env):
    routes = _gone_setup(env)
    routes[ORIGIN + '/sm.xml'] = sitemap(ORIGIN + '/p1', ORIGIN + '/p2')          # p3, p4 not listed this time
    s, _ = run(env, cfg_regex(), routes, crawl_id='again', refresh=True)
    assert s['gone'] == 0 and jl_lr(env)['gone'] == {} and set(jl_lr(env)['products']) == {'p1', 'p2', 'p3', 'p4'}


def test_sampled_run_with_a_failed_sitemap_child_marks_nobody_gone(env):
    routes = _gone_setup(env)
    routes[ORIGIN + '/sm.xml'] = ('<sitemapindex><sitemap><loc>%s/sm1.xml</loc></sitemap><sitemap><loc>%s/sm2.xml</loc></sitemap></sitemapindex>' % (ORIGIN, ORIGIN)).encode()
    routes[ORIGIN + '/sm1.xml'] = sitemap(ORIGIN + '/p1', ORIGIN + '/p2')
    routes[ORIGIN + '/sm2.xml'] = (500, b'')                                       # child sitemap fails: p3, p4 are only missing from the run
    s, _ = run(env, cfg_regex(), routes, crawl_id='again', refresh=False)
    assert s['gone'] == 0 and jl_lr(env)['gone'] == {}
    s, _ = run(env, cfg_regex(), routes, crawl_id='again2', refresh=True, full=False, sample=10)
    assert s['gone'] == 0 and jl_lr(env)['gone'] == {}


def test_refresh_run_marks_gone_only_the_real_404(env):
    routes = _gone_setup(env)
    routes[ORIGIN + '/p2'] = (404, b'')
    redirected = Shop(routes)

    def op(url, headers, timeout):
        if url == ORIGIN + '/p3':                    # a redirect to another URL with a page the parser cannot read: not a 404
            redirected.calls.append(url)
            return 200, ORIGIN + '/p3-new', {'Content-Type': 'text/html'}, PLAIN
        return redirected(url, headers, timeout)
    s = C.crawl('s1', crawl_id='again', opener=op, shops_root=env.root, sleep=lambda s: None, now=datetime(2027, 1, 20, 1, 0, tzinfo=timezone.utc), full=False, sample=3)
    lr = jl_lr(env)
    assert set(lr['gone']) == {'p2'} and lr['gone']['p2']['why'] == 'HTTP 404' and s['gone'] == 1 and 'p3' in lr['products']


# ---- samples keep the held-out products ----
def _golden(env, *cases):
    gd = env.root / 's1' / 'golden'
    gd.mkdir(parents=True, exist_ok=True)
    (gd / 'set.json').write_text(json.dumps({'site': 's1', 'hosts': {}, 'cases': [{'id': 'g%d' % i, 'product': p, 'expect': ['block']} for i, p in enumerate(cases)]}), encoding='utf-8')


def test_sample_takes_the_held_out_products_first(env):
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 31)]), **products(30)}
    env(cfg_regex())
    _golden(env, ORIGIN + '/p7', 'https://other.example.test/P22/', 'p29', 'https://shop.example/p999')      # by url, by key (other host, case, slash), by slug; one not in the shop
    seeded, _ = run(env, cfg_regex(), routes, sample=5, full=False, crawl_id='a', refresh=False)
    got = {k for k in jl_lr(env)['products']}
    assert {'p7', 'p22', 'p29'} <= got and len(got) == 5 and seeded['sampled']
    _, shop2 = run(env, cfg_regex(), routes, sample=5, full=False, crawl_id='b', refresh=False)
    assert {ORIGIN + '/p7', ORIGIN + '/p22', ORIGIN + '/p29'} <= set(shop2.calls) and ORIGIN + '/p999' not in shop2.calls      # the same pick every run


def test_sample_smaller_than_the_held_out_set_still_keeps_all_of_them(env):
    env(cfg_regex())
    _golden(env, ORIGIN + '/p3', ORIGIN + '/p4', ORIGIN + '/p5')
    routes = {ORIGIN + '/sm.xml': sitemap(*[ORIGIN + '/p%d' % i for i in range(1, 21)]), **products(20)}
    s, _ = run(env, cfg_regex(), routes, sample=2, full=False, refresh=False)
    assert {'p3', 'p4', 'p5'} <= set(jl_lr(env)['products'])


def test_feed_url_regex_keeps_only_the_matching_feed_rows(env, monkeypatch):
    """a general shop: the rows of other goods are left out BEFORE the sample is drawn; the notes say how many"""
    monkeypatch.setattr(C, '_read_feed', lambda cfg, fetcher: [_feed_row(i) for i in range(1, 21)])
    s, shop = run(env, cfg_all(feed_url_regex=r'/p1\d$'), {}, sample=5, full=False)
    d = env.crawl / 's1' / '2026-12-02'
    rows = jl(d / 'facts.jsonl')
    assert len(rows) == 5 and all(re.search(r'/p1\d$', r['url']) for r in rows)
    assert 'feed_url_regex kept 10 of 20 feed rows' in (d / 'crawl_notes.json').read_text(encoding='utf-8')


def test_a_bad_feed_url_regex_is_a_config_error(env):
    with pytest.raises(ValueError, match='bad regex in feed_url_regex'):
        run(env, cfg_all(feed_url_regex='('), {})


def test_sample_cuts_a_feed_but_keeps_the_held_out_rows(env, monkeypatch):
    env(cfg_regex())
    _golden(env, ORIGIN + '/p9', 'p15')
    monkeypatch.setattr(C, '_read_feed', lambda cfg, fetcher: [_feed_row(i) for i in range(1, 21)])
    s, _ = run(env, cfg_regex(), {}, sample=4, full=False)
    ids = {r['id'] for r in jl(env.crawl / 's1' / '2026-12-02' / 'facts.jsonl')}
    assert s['fact_rows'] == 4 and {'f9', 'f15'} <= ids and s['sampled']


# ---- the summary line ----
def test_summary_line_has_requests_rows_seconds_and_stop_reason(env, monkeypatch):
    monkeypatch.setattr(C, '_read_feed', lambda cfg, fetcher: [_feed_row(i) for i in (1, 2)])
    s, _ = run(env, cfg_regex(), {})
    text = ' '.join(C.format_summary(s))
    assert s['requests'] == 1 and 'requested 0' not in text and 'requests sent 1' in text and 'rows saved 2' in text and re.search(r'\d+(\.\d+)? s\b', text)
    line = C.one_line(s)
    assert 'requests 1' in line and 'rows 2' in line and re.search(r'\d+(\.\d+)?s\b', line) and line.endswith('done')
    assert 'STOP' in C.one_line(dict(s, stop={'reason': 'boom', 'url': None, 'at': 'x'}))


def test_held_out_matches_by_shop_product_id(env):
    env(cfg_regex())
    _golden(env, ORIGIN + '/index.php?route=product/product&product_id=28018', ORIGIN + '/cat/55-some-slug.html')
    m = C.held_out_matcher('s1', env.root)
    assert m(ORIGIN + '/index.php?route=product/product&product_id=28018') and m(ORIGIN + '/other/55-new-slug.html')
    assert not m(ORIGIN + '/index.php?route=product/product&product_id=280') and not m(ORIGIN + '/cat/56-some-slug.html')


def index_of_nested_sitemaps(n_children, n_grand=3):
    """a sitemap index of n children, each an index of n_grand sitemaps that hold only non-product pages"""
    def idx(*urls):
        return ('<sitemapindex>%s</sitemapindex>' % ''.join('<sitemap><loc>%s</loc></sitemap>' % u for u in urls)).encode()
    routes = {ORIGIN + '/sm.xml': idx(*[ORIGIN + '/sm-%d.xml' % i for i in range(n_children)])}
    for i in range(n_children):
        routes[ORIGIN + '/sm-%d.xml' % i] = idx(*[ORIGIN + '/sm-%d-%d.xml' % (i, j) for j in range(n_grand)])
        for j in range(n_grand):
            routes[ORIGIN + '/sm-%d-%d.xml' % (i, j)] = sitemap(ORIGIN + '/info-%d-%d' % (i, j))
    return routes


def test_request_cap_holds_in_nested_sitemap_indexes(env):
    s, shop = run(env, cfg_regex(), index_of_nested_sitemaps(60), max_requests=12, full=False, sample=20)
    assert s['capped'] and len(shop.calls) == 12 and s['exit'] == 0
    assert 'discovery' in C.format_summary(s)[-2]


def test_request_cap_holds_in_feed_probing_of_a_shop_with_no_product_pages(env, monkeypatch):
    """Bug (dry run 2026-12-11, --max-requests 150): 729 requests, the stop came only at the first discovery GET.
    The feed probe got the bare fetcher, so its GETs (robots-listed sitemap, feed-looking URLs, known feed paths) were not capped."""
    monkeypatch.setattr(C, '_read_feed', REAL_READ_FEED)
    feedish = [ORIGIN + '/catalog/product/view/id/%d' % i for i in range(300)]
    routes = {ORIGIN + '/sm.xml': sitemap(*feedish), **{u: PLAIN for u in feedish}}
    robots = ROBOTS + ('Sitemap: %s/sm.xml\n' % ORIGIN).encode()
    s, shop = run(env, cfg_regex(), routes, robots=robots, max_requests=15, full=False, sample=20)
    assert s['capped'] and len(shop.calls) <= 15 and s['exit'] == 0 and s['products_saved'] == 0
    notes = Snapshot('s1', '2026-12-02', root=env.crawl).read_notes()
    assert notes['stop']['reason'] == 'request cap reached' and notes['counts']['requests'] == len(shop.calls)
    assert any('feed' in n for n in notes['notes'] if 'cap' in n) and 'feed' in C.format_summary(s)[-2]
