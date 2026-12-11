"""Tests for portmatch.extract.discover. No network: a fake fetcher with canned pages."""
import gzip

import pytest

from portmatch.extract.discover import discover, parse_sitemap
from portmatch.extract.fetch import CrawlStop, FetchResult, UrlRefused

O = 'https://shop.example'


def xml(*locs, index=False):
    root = 'sitemapindex' if index else 'urlset'
    tag = 'sitemap' if index else 'url'
    body = ''.join('<%s><loc>%s</loc></%s>' % (tag, l, tag) for l in locs)
    return ('<?xml version="1.0"?><%s xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</%s>' % (root, body, root)).encode()


class Fake:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        v = self.pages.get(url)
        if isinstance(v, Exception):
            raise v
        if v is None:
            return FetchResult(url, url, 404, '2026-12-02T01:00:00Z', b'', 'text/html')
        return FetchResult(url, url, 200, '2026-12-02T01:00:00Z', v if isinstance(v, bytes) else v.encode(), 'text/html')


def run(strategy, pages, **cfg):
    f = Fake(pages)
    saved = []
    cfg = dict(cfg, strategy=strategy)
    out = list(discover(f, cfg, O, lambda u, r, k: saved.append((u, k))))
    return out, f, saved


def test_parse_sitemap_cdata_and_entities():
    is_index, locs = parse_sitemap('<urlset><url><loc><![CDATA[ https://a/x?a=1&amp;b=2 ]]></loc></url></urlset>')
    assert not is_index and locs == ['https://a/x?a=1&b=2']


def test_sitemap_all_dedupe_offhost_root_dropped():
    pages = {O + '/sm.xml': xml(O + '/', O + '/a', O + '/b', O + '/a', 'https://other.example/c', 'http://shop.example/d')}
    out, f, saved = run('sitemap_all', pages, sitemap='/sm.xml')
    assert out == [(O + '/a', 'product'), (O + '/b', 'product'), ('http://shop.example/d', 'product')]
    assert saved == [(O + '/sm.xml', 'other')]


def test_sitemap_gz():
    pages = {O + '/sm.xml.gz': gzip.compress(xml(O + '/a', O + '/b'))}
    out, _, _ = run('sitemap_all', pages, sitemap='/sm.xml.gz')
    assert [u for u, _ in out] == [O + '/a', O + '/b']


def test_sitemap_index_with_regex_split():
    pages = {
        O + '/idx.xml': xml(O + '/s1.xml', O + '/s2.xml.gz', 'https://other.example/s3.xml', index=True),
        O + '/s1.xml': xml(O + '/cat/1-item.html', O + '/12-category', O + '/about'),
        O + '/s2.xml.gz': gzip.compress(xml(O + '/cat/2-item.html', O + '/cat/1-item.html')),
    }
    out, f, saved = run('sitemap_regex', pages, sitemap='/idx.xml', product_url_regex=r'/\d+-[^/]+\.html$', listing_url_regex=r'/\d+-[^/.]+$')
    assert out == [(O + '/cat/1-item.html', 'product'), (O + '/12-category', 'listing'), (O + '/cat/2-item.html', 'product')]
    assert 'https://other.example/s3.xml' not in f.calls
    assert [k for _, k in saved] == ['other'] * 3


def test_sitemap_regex_without_listing_regex_drops_others():
    pages = {O + '/idx.xml': xml(O + '/a/1-x.html', O + '/12-cat')}
    out, _, _ = run('sitemap_regex', pages, sitemap='/idx.xml', product_url_regex=r'\.html$', listing_url_regex=None)
    assert out == [(O + '/a/1-x.html', 'product')]


def test_sitemap_loop_is_cut():
    pages = {O + '/a.xml': xml(O + '/b.xml', index=True), O + '/b.xml': xml(O + '/a.xml', index=True)}
    out, f, _ = run('sitemap_all', pages, sitemap='/a.xml')
    assert out == [] and f.calls == [O + '/a.xml', O + '/b.xml']


def test_missing_sitemap_yields_nothing():
    out, _, _ = run('sitemap_all', {}, sitemap='/nope.xml')
    assert out == []


MENU = ('<a href="https://www.shop.example/c/aaa-1" title="A"><span>Aaa</span> (3)</a>'
        '<a href="https://www.shop.example/c/bbb-2" title="B"><span>Bbb</span> (2)</a>'
        '<a href="https://www.shop.example/c/ccc-3" title="C"><span>Ccc</span> (0)</a>'
        '<a href="https://www.shop.example/c/aaa-1" title="A"><span>Aaa</span> (3)</a>')


def listing(*urls, tail=''):
    links = ''.join('<a href="%s">p</a>' % u for u in urls)
    return '<div>side <a href="%s/p/side-9">s</a></div><!--L-->%s<div id="bottom">%s</div>' % (O, links, tail)


MCFG = dict(
    home_path='/', menu_link_regex=r'<a href="https?://www\.shop\.example(?P<path>/c/[a-z0-9\-]+-\d+)"[^>]*>\s*<span>.*?</span>\s*\((?P<count>\d+)\)',
    product_link_regex=r'href="(?P<url>https?://shop\.example/p/[^"]+-\d+)"', listing_start_marker='<!--L-->', listing_end_marker='<div id="bottom">',
    cap=None, follow_pages=False)


def menu_pages():
    return {
        O + '/': MENU,
        O + '/c/aaa-1': listing(O + '/p/a-1', O + '/p/a-2', O + '/p/a-3', O + '/p/a-1', 'https://evil.example/p/x-7', tail='<a href="%s/p/b-9">z</a>' % O),
        O + '/c/bbb-2': listing(O + '/p/a-2', O + '/p/b-5'),
    }


def test_menu_listing_all_dedupe_offhost_markers_zero_count():
    out, f, saved = run('menu_listing', menu_pages(), **MCFG)
    assert out == [(O + '/p/a-1', 'product'), (O + '/p/a-2', 'product'), (O + '/p/a-3', 'product'), (O + '/p/b-5', 'product')]
    assert O + '/c/ccc-3' not in f.calls          # count 0
    assert f.calls.count(O + '/c/aaa-1') == 1      # menu link seen twice, fetched once
    assert saved == [(O + '/', 'other'), (O + '/c/aaa-1', 'listing'), (O + '/c/bbb-2', 'listing')]


def test_menu_listing_cap_per_category():
    out, _, _ = run('menu_listing', menu_pages(), **dict(MCFG, cap=2))
    assert [u for u, _ in out] == [O + '/p/a-1', O + '/p/a-2', O + '/p/b-5']


def test_menu_listing_follow_pages_off_reads_first_page_only():
    pages = menu_pages()
    pages[O + '/c/aaa-1'] += '<a class="next" href="/c/aaa-1?page=2">n</a>'
    _, f, _ = run('menu_listing', pages, **dict(MCFG, next_page_regex=r'class="next" href="(?P<path>[^"]+)"'))
    assert O + '/c/aaa-1?page=2' not in f.calls


def test_menu_listing_follow_pages_on_and_cap_stops_it():
    pages = menu_pages()
    pages[O + '/c/aaa-1'] += '<a class="next" href="/c/aaa-1?page=2">n</a>'
    pages[O + '/c/aaa-1?page=2'] = listing(O + '/p/a-8', O + '/p/a-9')
    cfg = dict(MCFG, follow_pages=True, next_page_regex=r'class="next" href="(?P<path>[^"]+)"')
    out, f, _ = run('menu_listing', pages, **cfg)
    assert O + '/p/a-9' in [u for u, _ in out]
    out2, f2, _ = run('menu_listing', pages, **dict(cfg, cap=2))
    assert O + '/c/aaa-1?page=2' not in f2.calls


def test_menu_listing_follow_pages_needs_next_regex():
    with pytest.raises(ValueError):
        run('menu_listing', menu_pages(), **dict(MCFG, follow_pages=True))


def test_refused_listing_is_skipped_and_stop_propagates():
    pages = menu_pages()
    pages[O + '/c/aaa-1'] = UrlRefused('disallowed by robots.txt', O + '/c/aaa-1')
    out, _, _ = run('menu_listing', pages, **MCFG)
    assert [u for u, _ in out] == [O + '/p/a-2', O + '/p/b-5']
    pages[O + '/c/bbb-2'] = CrawlStop('HTTP 429')
    with pytest.raises(CrawlStop):
        run('menu_listing', pages, **MCFG)


def test_unknown_strategy():
    with pytest.raises(ValueError):
        discover(Fake({}), {'strategy': 'nope'}, O)


def psm(*items):
    return ('<urlset>%s</urlset>' % ''.join('<url><loc>%s</loc>%s</url>' % (u, '<priority>%s</priority>' % p if p else '') for u, p in items)).encode()


ITEMS = [(O + '/a', '0.9'), (O + '/b', '0.6'), (O + '/c', '0.8'), (O + '/d', '0.90'), (O + '/e', None), (O + '/f', '0.7')]


def test_priority_filter_sitemap_all():
    stats = {}
    f = Fake({O + '/sm.xml': psm(*ITEMS)})
    out = list(discover(f, {'strategy': 'sitemap_all', 'sitemap': '/sm.xml', 'product_priority': ['0.9'], 'listing_priority': ['0.8']}, O, None, stats))
    assert out == [(O + '/a', 'product'), (O + '/c', 'listing'), (O + '/d', 'product')]
    assert stats == {'skipped_by_priority': 3}


def test_priority_filter_only_product_set_skips_the_rest():
    stats = {}
    f = Fake({O + '/sm.xml': psm(*ITEMS)})
    out = list(discover(f, {'strategy': 'sitemap_all', 'sitemap': '/sm.xml', 'product_priority': ['0.9']}, O, None, stats))
    assert [u for u, _ in out] == [O + '/a', O + '/d'] and stats['skipped_by_priority'] == 4


def test_priority_filter_in_index_and_regex_strategy():
    pages = {O + '/idx.xml': xml(O + '/s1.xml', index=True), O + '/s1.xml': psm((O + '/x/1', '0.9'), (O + '/x/2', '0.5'), (O + '/y', '0.8'))}
    out, _, _ = run('sitemap_regex', pages, sitemap='/idx.xml', product_url_regex='NOMATCH', product_priority=['0.9'], listing_priority=['0.8'])
    assert out == [(O + '/x/1', 'product'), (O + '/y', 'listing')]


def test_no_priority_config_keeps_old_behaviour():
    out, _, _ = run('sitemap_all', {O + '/sm.xml': psm(*ITEMS)}, sitemap='/sm.xml')
    assert len(out) == 6 and {k for _, k in out} == {'product'}


def test_sitemap_lastmod_goes_to_stats():
    xml = ('<urlset><url><loc>%s/a</loc><lastmod>2026-11-20</lastmod></url><url><loc>%s/b</loc></url></urlset>' % (O, O)).encode()
    stats = {}
    out = list(discover(Fake({O + '/sm.xml': xml}), {'strategy': 'sitemap_all', 'sitemap': '/sm.xml'}, O, None, stats))
    assert [u for u, _ in out] == [O + '/a', O + '/b'] and stats == {'lastmod': {O + '/a': '2026-11-20'}}


def test_parse_sitemap_drops_zero_width_characters():
    from portmatch.extract.discover import parse_entries
    xml = '<urlset><url><loc>https://a.example.test/​p/1</loc></url><url><loc>﻿https://a.example.test/p/2&#8203;</loc></url></urlset>'
    assert parse_sitemap(xml)[1] == ['https://a.example.test/p/1', 'https://a.example.test/p/2']
    assert [u for u, _ in parse_entries(xml)[1]] == ['https://a.example.test/p/1', 'https://a.example.test/p/2']
