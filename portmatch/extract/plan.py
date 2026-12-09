"""plan: what a refresh crawl of a shop would read (docs/DATA_KEEP_DESIGN.md, Part C).

    python -m portmatch.extract.plan <shop> [--saved] [--crawl-id ID] [--max-age-days N] [--out PATH]

From the newest sitemap of the shop (a read-only GET of robots.txt and the sitemap pages, through the one Fetcher)
or, with --saved, from the sitemap.json of a saved crawl (no request at all), and shops/<shop>/last_read.json:
  new   = a sitemap URL we never read (a known non-product page is not new);
  stale = sitemap <lastmod> later than the last read, or the last read older than max_age_days (crawl.json, default 30);
  gone  = a product of last_read.json that left the sitemap.
The request count of a refresh crawl (`python -m portmatch.extract.crawl <shop> --refresh`) = robots.txt + sitemap
pages + new + stale. Prints at most ~10 lines; the URL lists go to --out (JSON).
Exit codes: 0 done, 2 bad config or no sitemap, 3 stopped (robots.txt or the shop said stop).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import jsonschema

from portmatch import paths
from portmatch.extract import crawl as C
from portmatch.extract import last_read as LR
from portmatch.extract.discover import discover
from portmatch.extract.fetch import DEFAULT_USER_AGENT, CrawlStop, Fetcher

SITEMAP_STRATEGIES = ('sitemap_all', 'sitemap_regex')


class _Counting:
    """the discovery's fetcher: counts the sitemap pages it reads"""

    def __init__(self, fetcher):
        self.fetcher, self.pages = fetcher, 0

    def fetch(self, url):
        self.pages += 1
        return self.fetcher.fetch(url)


def live_sitemap(origin, cfg, opener=None, sleep=time.sleep, clock=time.monotonic):
    """-> ({product candidate url: lastmod}, sitemap pages read). Raises CrawlStop."""
    if cfg['strategy'] not in SITEMAP_STRATEGIES:
        raise ValueError('strategy %s has no sitemap: use --saved (sitemap.json of a crawl)' % cfg['strategy'])
    fetcher = Fetcher(origin, user_agent=cfg.get('user_agent') or DEFAULT_USER_AGENT, delay=cfg['delay_s'], opener=opener, sleep=sleep, clock=clock)
    fetcher.load_robots()
    counting = _Counting(fetcher)
    stats = {}
    urls = [u for u, kind in discover(counting, cfg, origin, None, stats) if kind == 'product']
    lm = stats.get('lastmod') or {}
    return {u: lm.get(u) for u in urls}, counting.pages


def plan(shop, saved=False, crawl_id=None, opener=None, now=None, shops_root=None, sleep=time.sleep, clock=time.monotonic, max_age_days=None):
    """-> report dict (counts, request count, URL lists under 'details')"""
    now = now or datetime.now(timezone.utc)
    origin, cfg = C.load_config(shop, shops_root)
    age = max_age_days or C.max_age_days(cfg)
    if saved:
        sitemap = C.load_sitemap(shop, crawl_id)
        if sitemap is None:
            raise ValueError('no saved sitemap.json for %s%s (a crawl writes it)' % (shop, ' crawl %s' % crawl_id if crawl_id else ''))
        base = paths.CRAWL / shop
        source = 'saved crawl %s' % (crawl_id or sorted(p.name for p in base.iterdir() if (p / C.SITEMAP).is_file())[-1])
        pages = None
    else:
        sitemap, pages = live_sitemap(origin, cfg, opener, sleep, clock)
        source = 'shop sitemap'
    lr = LR.load(paths.last_read_path(shop, shops_root), shop)
    c = LR.classify(lr, sitemap, now, age)
    why = Counter(w for _, w in c['stale'])
    return {'shop': shop, 'source': source, 'at': now.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'max_age_days': age,
            'last_full_crawl': lr.get('last_full_crawl'), 'in_sitemap': len(sitemap), 'known': len(lr['products']),
            'new': len(c['new']), 'stale': len(c['stale']), 'fresh': len(c['fresh']), 'gone': len(c['gone']),
            'stale_why': dict(sorted(why.items())), 'sitemap_requests': pages,
            'requests': 1 + (pages or 0) + len(c['new']) + len(c['stale']),
            'details': {'new': c['new'], 'stale': [list(x) for x in c['stale']], 'gone': c['gone']}}


def format_plan(r):
    """at most 10 short lines"""
    why = ', '.join('%s %d' % kv for kv in r['stale_why'].items())
    sm = '%d sitemap pages' % r['sitemap_requests'] if r['sitemap_requests'] is not None else 'sitemap pages not counted (saved)'
    return [
        'shop %s, %s, at %s' % (r['shop'], r['source'], r['at']),
        'last full crawl: %s; max age %d days' % (r['last_full_crawl'], r['max_age_days']),
        'products in sitemap %d, known %d' % (r['in_sitemap'], r['known']),
        'new %d, stale %d%s, fresh %d, gone %d' % (r['new'], r['stale'], ' (%s)' % why if why else '', r['fresh'], r['gone']),
        'refresh crawl: about %d requests (robots.txt + %s + new + stale)' % (r['requests'], sm),
    ]


def main(argv=None, **kw):
    ap = argparse.ArgumentParser(prog='python -m portmatch.extract.plan', description='new / stale / gone products and the request count of a refresh crawl')
    ap.add_argument('shop')
    ap.add_argument('--saved', action='store_true', help='use the sitemap.json of a saved crawl: no request')
    ap.add_argument('--crawl-id', default=None, help='with --saved: which crawl (default the newest with a sitemap.json)')
    ap.add_argument('--max-age-days', type=int, default=None, help='default crawl.json max_age_days, else 30')
    ap.add_argument('--out', default=None, help='details (URL lists) as JSON')
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        r = plan(a.shop, saved=a.saved, crawl_id=a.crawl_id, max_age_days=a.max_age_days, **kw)
    except ValueError as e:
        print('ERROR: %s' % str(e)[:300])
        return 2
    except CrawlStop as e:
        print('STOP: %s' % e.reason[:200])
        return 3
    lines = format_plan(r)
    if a.out:
        jsonschema.validate(r, json.loads((paths.SCHEMA / 'refresh_plan.schema.json').read_text(encoding='utf-8')))
        p = Path(a.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((json.dumps(r, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        lines.insert(-1, 'details: %s' % p)
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main())
