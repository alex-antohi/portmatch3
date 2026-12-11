"""URL discovery strategies for a read-only crawl (plan: docs/CRAWL_PLAN.md, section B).

Each strategy is a generator `strategy(fetcher, cfg, origin, on_page=None)` that yields `(url, kind)`.
- `fetcher` needs only `.fetch(url) -> FetchResult` (the real Fetcher, a guard around it, or a fake in tests).
- `cfg` is the shop's crawl config (shops/<id>/crawl.json, schema/shop_crawl.schema.json).
- `kind` is `product` | `listing` | `other`.
- `on_page(url, result, kind)` is called for every page the strategy itself reads (sitemaps, the home page,
  listing pages), so the caller can save them. Kind there is `other` or `listing`.

Strategies:
- `sitemap_all`: every <loc> of the sitemap in `cfg.sitemap` (index and gz handled). All are CANDIDATE products
  (kind `product`): the caller decides the real kind after the fetch (a page with a JSON-LD Product is a product).
- `sitemap_regex`: sitemap (index -> child sitemaps), a URL that matches `product_url_regex` is `product`, one that
  matches `listing_url_regex` is `listing`, others are dropped.
- `menu_listing`: the home page menu (`menu_link_regex`) -> category listing pages -> product links
  (`product_link_regex`), at most `cap` per category (null = no cap). `follow_pages` (default false) follows
  `next_page_regex` links; it needs the owner's yes.

Priority filter (sitemap strategies, optional): `product_priority` and `listing_priority` are lists of <priority>
values. When either is set, a loc whose priority is in `product_priority` is a product candidate, one in
`listing_priority` is a listing, and every other loc is skipped (never fetched; counted in
`stats['skipped_by_priority']`). Unset = the strategy's normal rule. Priorities compare as numbers ("0.90" = "0.9").

Sitemap <lastmod> values of page entries go to `stats['lastmod']` ({loc: text}) when the caller gives `stats`.

Regex groups: a link regex has a group named `url` (absolute URL) or `path` (joined to the origin). `menu_link_regex`
may have a group `count`: a category with count 0 is skipped. Links to another host are dropped.
No shop name and no domain word belongs in this file: they live in the config.
"""
from __future__ import annotations

import gzip
import html
import re
import urllib.parse

from portmatch.extract.fetch import FetchError, UrlRefused, clean_url

MAX_SITEMAP_DEPTH = 3
_LOC = re.compile(r'<loc>\s*(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?\s*</loc>', re.S | re.I)


def body_text(body):
    """bytes -> text; gzip bytes (a .gz sitemap, or a body that is still gzip) are unpacked first"""
    body = body or b''
    if body[:2] == b'\x1f\x8b':
        try:
            body = gzip.decompress(body)
        except (OSError, EOFError):
            pass
    return body.decode('utf-8', errors='replace')


def parse_sitemap(xml):
    """-> (is a sitemap index, locs in order, unescaped)"""
    is_index = bool(re.search(r'<sitemapindex\b', xml, re.I))
    return is_index, [u for u in (clean_url(html.unescape(m.group(1))) for m in _LOC.finditer(xml)) if u]


_ENTRY = re.compile(r'<(?:url|sitemap)(?=[\s>])[^>]*>(.*?)</(?:url|sitemap)>', re.S | re.I)
_PRIO = re.compile(r'<priority>\s*([^<\s]+)\s*</priority>', re.I)
_LASTMOD = re.compile(r'<lastmod>\s*([^<\s]+)\s*</lastmod>', re.I)


def parse_lastmods(xml):
    """-> {loc: lastmod text} for the entries of a sitemap that have a <lastmod>"""
    out = {}
    for m in _ENTRY.finditer(xml):
        loc, lm = _LOC.search(m.group(1)), _LASTMOD.search(m.group(1))
        if loc and lm and loc.group(1).strip():
            out[clean_url(html.unescape(loc.group(1)))] = lm.group(1)
    return out


def parse_entries(xml):
    """-> (is a sitemap index, [(loc, priority string or None)] in order)"""
    is_index = bool(re.search(r'<sitemapindex\b', xml, re.I))
    out = []
    for m in _ENTRY.finditer(xml):
        loc = _LOC.search(m.group(1))
        u = clean_url(html.unescape(loc.group(1))) if loc else ''
        if u:
            pr = _PRIO.search(m.group(1))
            out.append((u, pr.group(1) if pr else None))
    return is_index, out


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _prio_in(value, wanted):
    n = _num(value)
    return n is not None and any(_num(w) == n for w in wanted or [])


def _host(url):
    return urllib.parse.urlsplit(url).netloc.lower()


def same_host(url, origin):
    return _host(url) == _host(origin)


def _get(fetcher, url, on_page, kind):
    """one page for discovery: None when refused, failed or not HTTP 200. A CrawlStop is NOT caught."""
    try:
        res = fetcher.fetch(url)
    except (UrlRefused, FetchError):
        return None
    if on_page:
        on_page(url, res, kind)
    return res if res.status == 200 else None


def _locs(fetcher, url, origin, on_page, visited, depth=0, stats=None):
    """every page <loc> under a sitemap URL (index -> children), same host only. stats['lastmod'] gets {loc: <lastmod>} of page entries"""
    if url in visited or depth > MAX_SITEMAP_DEPTH:
        return
    visited.add(url)
    res = _get(fetcher, url, on_page, 'other')
    if res is None:
        return
    xml = body_text(res.body)
    is_index, entries = parse_entries(xml)
    if stats is not None and not is_index:
        lm = parse_lastmods(xml)
        if lm:
            stats.setdefault('lastmod', {}).update(lm)
    for loc, prio in entries:
        if not same_host(loc, origin):
            continue
        if is_index:
            yield from _locs(fetcher, loc, origin, on_page, visited, depth + 1, stats)
        else:
            yield loc, prio


def _is_root(url, origin):
    p = urllib.parse.urlsplit(url)
    return p.path in ('', '/') and not p.query


def _by_priority(cfg, prio, stats):
    """kind from the priority filter; None = skip. Only called when a filter is set."""
    if _prio_in(prio, cfg.get('product_priority')):
        return 'product'
    if _prio_in(prio, cfg.get('listing_priority')):
        return 'listing'
    if stats is not None:
        stats['skipped_by_priority'] = stats.get('skipped_by_priority', 0) + 1
    return None


def _filtered(cfg):
    return bool(cfg.get('product_priority') or cfg.get('listing_priority'))


def sitemap_all(fetcher, cfg, origin, on_page=None, stats=None):
    seen = set()
    start = urllib.parse.urljoin(origin + '/', cfg['sitemap'])
    for loc, prio in _locs(fetcher, start, origin, on_page, set(), stats=stats):
        if loc in seen or _is_root(loc, origin):
            continue
        seen.add(loc)
        kind = _by_priority(cfg, prio, stats) if _filtered(cfg) else 'product'
        if kind:
            yield loc, kind


def sitemap_regex(fetcher, cfg, origin, on_page=None, stats=None):
    prod = re.compile(cfg['product_url_regex'])
    lst = re.compile(cfg['listing_url_regex']) if cfg.get('listing_url_regex') else None
    seen = set()
    start = urllib.parse.urljoin(origin + '/', cfg['sitemap'])
    for loc, prio in _locs(fetcher, start, origin, on_page, set(), stats=stats):
        if loc in seen:
            continue
        if _filtered(cfg):
            kind = _by_priority(cfg, prio, stats)
            if kind is None:
                continue
        elif prod.search(loc):
            kind = 'product'
        elif lst and lst.search(loc):
            kind = 'listing'
        else:
            continue
        seen.add(loc)
        yield loc, kind


def _link(groups, origin):
    """absolute same-host URL from a regex match (group `path` or `url`), or None"""
    if groups.get('path'):
        return urllib.parse.urljoin(origin + '/', clean_url(html.unescape(groups['path'])))
    v = clean_url(html.unescape(groups.get('url') or ''))
    return v if v and same_host(v, origin) else None


def _section(text, start, end):
    if start and start in text:
        text = text.split(start, 1)[1]
    if end and end in text:
        text = text.split(end, 1)[0]
    return text


def menu_listing(fetcher, cfg, origin, on_page=None, stats=None):
    if cfg.get('follow_pages') and not cfg.get('next_page_regex'):
        raise ValueError('follow_pages needs next_page_regex')
    home = urllib.parse.urljoin(origin + '/', cfg.get('home_path') or '/')
    res = _get(fetcher, home, on_page, 'other')
    if res is None:
        return
    menu = re.compile(cfg['menu_link_regex'], re.S)
    prod = re.compile(cfg['product_link_regex'], re.S)
    nxt = re.compile(cfg['next_page_regex'], re.S) if cfg.get('next_page_regex') else None
    cap = cfg.get('cap')
    cats, seen_cat = [], set()
    for m in menu.finditer(body_text(res.body)):
        g = m.groupdict()
        if g.get('count') is not None and int(g['count']) == 0:
            continue
        url = _link(g, origin)
        if url and url not in seen_cat:
            seen_cat.add(url)
            cats.append(url)
    seen_prod = set()
    for cat in cats:
        links, page, visited = [], cat, set()
        while page and page not in visited:
            visited.add(page)
            r = _get(fetcher, page, on_page, 'listing')
            if r is None:
                break
            whole = body_text(r.body)
            text = _section(whole, cfg.get('listing_start_marker'), cfg.get('listing_end_marker'))
            for m in prod.finditer(text):
                u = _link(m.groupdict(), origin)
                if u and u not in links:
                    links.append(u)
            if (cap and len(links) >= cap) or not cfg.get('follow_pages'):
                break
            n = nxt.search(whole)
            page = _link(n.groupdict(), origin) if n else None
        for u in (links[:cap] if cap else links):
            if u not in seen_prod:
                seen_prod.add(u)
                yield u, 'product'


STRATEGIES = {'sitemap_all': sitemap_all, 'sitemap_regex': sitemap_regex, 'menu_listing': menu_listing}


def discover(fetcher, cfg, origin, on_page=None, stats=None):
    """run the strategy named in cfg['strategy']"""
    try:
        fn = STRATEGIES[cfg['strategy']]
    except KeyError:
        raise ValueError('unknown strategy: %r' % cfg.get('strategy')) from None
    return fn(fetcher, cfg, origin, on_page, stats)
