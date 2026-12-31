"""Read-only crawl of one shop (plan: docs/CRAWL_PLAN.md, sections B, E and "Lead decisions"; docs/DATA_KEEP_DESIGN.md, Parts B and C).

    python -m portmatch.extract.crawl <shop> [--sample N | --full] [--full-under N] [--limit N] [--crawl-id YYYY-MM-DD] [--no-refresh]

Inputs: shops/<shop>/shop.json (`origin`, `pack`) and shops/<shop>/crawl.json (schema/shop_crawl.schema.json).
Output: store/crawl/<shop>/<crawl id>/ (pages.jsonl index, page_facts.jsonl, facts.jsonl, sitemap.json, crawl_notes.json)
and shops/<shop>/last_read.json (schema/last_read.schema.json).

Feed first: before page discovery the crawl calls portmatch.extract.feed.read_feed(shop_cfg, fetcher). A list of fact rows
is used as the result (no page is read); None (or no feed module) means: crawl pages.
Sample: `--sample N` (default 500) takes N product URLs by a seeded random choice from the sitemap (the same choice every
run for the same sitemap). It also cuts a feed to N rows. A shop with at most `--full-under` (default 1500) product candidates
or feed rows is read whole: a sample of a small shop only adds error (Alex, 2026-12-10). `--full` reads everything.
`--limit N` (first N) wins over the sample.
Facts only: each page body is parsed IN MEMORY (rows.extract_row -> facts.fact_row, page_facts) and dropped. No page body is written.
Last read (task K3): every product read updates last_read.json (status, fact hash, ETag, Last-Modified, sitemap lastmod).
404 / 410 / a redirect to a page with no product -> `gone`. A run that ends without stop, cap or limit moves products
the discovery no longer finds to `gone`; a full (not refresh) such run sets `last_full_crawl`.
Refresh is the default when shops/<shop>/last_read.json has products (`--no-refresh` turns it off): only new and stale
products are requested (last_read.stale_reason); a stale product with an ETag or a Last-Modified gets a conditional GET,
and a 304 counts as unchanged (last_read updated, nothing parsed). last_read.json is saved every 50 products and at the
stop, so a killed run keeps its progress.

Rules kept here:
- ONE Fetcher. robots.txt is read at the start of every run (so a resume re-reads it) and saved as kind `robots`.
- Resume = a URL already in pages.jsonl is skipped. Discovery pages (sitemaps, home, listings) already saved
  are read from the snapshot, not from the shop.
- `--limit N` = at most N product pages per run. Sitemap, robots and non-product requests are extra. Sitemap listing
  pages are fetched only when limit is 0 or crawl.json has `fetch_listings: true` (else counted as deferred).
- CrawlStop = stop the whole run at once (exit 3). UrlRefused = skip and count by reason.
  FetchError = skip and count; 5 in a row = stop.
- No time guard (Alex, 2026-12-10): a run of any size starts when the owner starts it.
- Request cap: `--max-requests N` (default 3*limit+10 when limit > 0, none when limit is 0) counts EVERY request the
  fetcher sends, in every phase (robots.txt, feed probe, sitemaps, listings, products, retries). The Fetcher itself
  holds the cap: the request past it is never sent. At the cap the run ends cleanly (exit 0, notes.stop reason
  'request cap reached'; a note and the summary name the phase: robots, feed probe, discovery or pages).
- crawl_notes.json is written at the end and on every stop.

Exit codes: 0 done, 2 bad config or usage, 3 stopped.
"""
from __future__ import annotations

import argparse
import importlib
import json
import random
import re
import sys
import time
import urllib.parse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from jsonschema import Draft202012Validator

from portmatch import paths
from portmatch.extract import facts as F
from portmatch.extract import last_read as LR
from portmatch.extract.discover import discover
from portmatch.extract.fetch import DEFAULT_USER_AGENT, CrawlStop, FetchError, Fetcher, RequestCapReached, UrlRefused, safe_url
from portmatch.extract.page_facts import page_facts
from portmatch.extract.snapshot import Snapshot
from portmatch.ids import key as product_key

EXIT_OK, EXIT_CONFIG, EXIT_STOP = 0, 2, 3
MAX_ERRORS_IN_ROW = 5
DEFAULT_SAMPLE = 500
FULL_UNDER = 1500        # a shop with at most this many product candidates is read whole, not sampled
SAVE_EVERY = 50          # last_read.json is saved after this many products
FACTS = 'page_facts.jsonl'
FACT_ROWS = 'facts.jsonl'     # fact rows of the crawl (schema/fact_row.schema.json)
SITEMAP = 'sitemap.json'      # product candidate URLs + <lastmod> (schema/crawl_sitemap.schema.json)


# ---- time guard ----
def _last_sunday(year, month):
    d = date(year, month, 31)          # March and October both have 31 days
    return d - timedelta(days=(d.weekday() + 1) % 7)


def bucharest_local(utc_dt):
    """Local Bucharest time of an aware (or naive = UTC) datetime, by the EU summer-time rule:
    UTC+3 from the last Sunday of March 01:00 UTC to the last Sunday of October 01:00 UTC, else UTC+2.
    No tz database needed: zoneinfo has no 'Europe/Bucharest' in this venv on Windows (tzdata is missing)."""
    u = utc_dt.replace(tzinfo=timezone.utc) if utc_dt.tzinfo is None else utc_dt.astimezone(timezone.utc)
    start = datetime(u.year, 3, _last_sunday(u.year, 3).day, 1, tzinfo=timezone.utc)
    end = datetime(u.year, 10, _last_sunday(u.year, 10).day, 1, tzinfo=timezone.utc)
    return u + timedelta(hours=3 if start <= u < end else 2)


def _as_now(now):
    """`now`: None, an aware datetime, or a callable returning one -> a callable"""
    if now is None:
        return lambda: datetime.now(timezone.utc)
    if callable(now):
        return now
    return lambda: now


# ---- config ----
def load_config(shop, shops_root=None):
    """-> (origin, crawl config). ValueError when a file is missing or wrong."""
    sd = Path(shops_root) / shop if shops_root else paths.shop_dir(shop)
    try:
        origin = json.loads((sd / 'shop.json').read_text(encoding='utf-8'))['origin']
        cfg = json.loads((sd / 'crawl.json').read_text(encoding='utf-8'))
    except (OSError, KeyError, ValueError) as e:
        raise ValueError('cannot read shop.json origin or crawl.json of %s: %s' % (shop, e)) from e
    schema = json.loads((paths.SCHEMA / 'shop_crawl.schema.json').read_text(encoding='utf-8'))
    errors = sorted(Draft202012Validator(schema).iter_errors(cfg), key=lambda e: list(e.path))
    if errors:
        raise ValueError('crawl.json of %s: %s (at %s)' % (shop, errors[0].message, '/'.join(str(p) for p in errors[0].path) or '.'))
    for k in ('product_url_regex', 'listing_url_regex', 'menu_link_regex', 'product_link_regex', 'next_page_regex', 'feed_url_regex'):
        if cfg.get(k):
            try:
                re.compile(cfg[k])
            except re.error as e:
                raise ValueError('crawl.json of %s: bad regex in %s: %s' % (shop, k, e)) from e
    if cfg['follow_pages'] and not cfg.get('next_page_regex'):
        raise ValueError('crawl.json of %s: follow_pages needs next_page_regex' % shop)
    return origin, cfg


def shop_market(shop, shops_root=None):
    """the pack (market) named in shop.json, or None"""
    sd = Path(shops_root) / shop if shops_root else paths.shop_dir(shop)
    try:
        return json.loads((sd / 'shop.json').read_text(encoding='utf-8')).get('pack')
    except (OSError, ValueError):
        return None


def max_age_days(cfg):
    return int(cfg.get('max_age_days') or LR.DEFAULT_MAX_AGE_DAYS)


# ---- fetch guard: counts, 5 errors in a row = stop, resume cache for discovery pages ----
class _Guard:
    def __init__(self, fetcher, snap):
        self.fetcher, self.snap = fetcher, snap
        self.refused = Counter()
        self.errors = []
        self.streak = 0

    def fetch(self, url, etag=None, last_modified=None):
        try:
            res = self.fetcher.fetch(url, etag, last_modified) if (etag or last_modified) else self.fetcher.fetch(url)
        except UrlRefused as e:
            self.refused[e.reason] += 1
            raise
        except FetchError as e:
            self.errors.append(str(e))
            self.streak += 1
            if self.streak >= MAX_ERRORS_IN_ROW:
                raise CrawlStop('too many errors in a row', url) from e
            raise
        self.streak = 0
        return res


class _Discovery:
    """the fetcher of the discovery strategies; `failed` = a discovery page was refused, failed or not HTTP 200, so the candidate list may be short"""

    def __init__(self, guard, phase):
        self.guard = guard
        self.failed = False
        self.phase = phase      # {'now': name}: the phase a request cap stop names

    def fetch(self, url, *a):
        self.phase['now'] = 'discovery'
        try:
            res = self.guard.fetch(url, *a)
        except (UrlRefused, FetchError):
            self.failed = True
            raise
        if res.status != 200:
            self.failed = True
        return res


def _utc(dt):
    return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _facts_line(kind, body, url, cfg, facts=None):
    """one page_facts.jsonl line (bytes) of a product or listing page (`facts`: the page facts dict when already made)"""
    if kind == 'product':
        facts = dict(facts) if facts is not None else page_facts(body, url, 'product', cfg.get('related_selectors'))
        if not facts['facet_values_count']:
            del facts['facet_values_count']
    else:
        facts = page_facts(body, url, 'listing', None, cfg.get('facet_selectors'))
    return (json.dumps(facts, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')


def _append(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'ab') as f:
        f.write(data)


class _Reader:
    """facts-only mode: parse a fetched page in memory, write the fact row and the page facts, update last_read; drop the body"""

    def __init__(self, shop, snap, cfg, market, lr, strict=False):
        from portmatch.extract.rows import extract_row      # rows imports this module: import at use
        self.extract_row = extract_row
        self.strict = strict        # a sampled, limited or refresh run: `gone` only on a real 404 / 410 of the URL
        self.snap, self.cfg, self.lr = snap, cfg, lr
        self.rows_cfg = cfg.get('rows') or {}
        self.cues = F.load_cues(market)
        self.rows = 0
        self.gone = 0

    def listing(self, url, res):
        if res.status == 200 and res.body:
            _append(self.snap.dir / FACTS, _facts_line('listing', res.body, url, self.cfg))

    def product(self, url, res, kind, lastmod):
        day = res.fetched_at[:10]
        if res.status in (404, 410):
            LR.mark_gone(self.lr, url, day, 'HTTP %d' % res.status)
            self.gone += 1
            return
        if res.status != 200:
            return
        row = pf = None
        if kind == 'product' and res.body:
            pf = page_facts(res.body, url, 'product', self.cfg.get('related_selectors'))   # made once: page_facts.jsonl and the fact row's page block
            _append(self.snap.dir / FACTS, _facts_line('product', res.body, url, self.cfg, pf))
            row, _ = self.extract_row(res.body, url, self.rows_cfg, res.final_url)
        known = product_key(url) in self.lr['products']
        if row is None and not self.strict and product_key(res.final_url or url) != product_key(url) and (kind == 'product' or known):
            LR.mark_gone(self.lr, url, day, 'redirect to a category')
            self.gone += 1
            return
        if kind != 'product':            # the product test said no: a known candidate, not a product
            LR.note_other(self.lr, url, res.fetched_at)
            return
        sha = None
        if row is not None:
            fr = F.fact_row(row, self.cues, F.page_info(pf) if pf is not None else None)
            sha = F.fact_sha(fr)
            _append(self.snap.dir / FACT_ROWS, (json.dumps(fr, ensure_ascii=False) + '\n').encode('utf-8'))
            self.rows += 1
        LR.record(self.lr, url, res.fetched_at, 200, sha, res.etag, res.last_modified, lastmod)


def _kind_after_fetch(cfg, url, res):
    """kind of a fetched candidate product"""
    if res.status != 200:
        return 'other'
    if cfg.get('product_test') == 'jsonld_product':
        facts = page_facts(res.body, url, 'other')
        return 'product' if 'Product' in facts['jsonld_types'] else 'other'
    return 'product'


def held_out_matcher(shop, shops_root=None):
    """-> f(url) -> True when the url is a held-out product of the shop's golden sets (shops/<shop>/golden/*.json, `cases[].product`).
    Same match as measure.golden.find_product, on the key (ids.key): equal key, the case's path or slug is the end of the url's key,
    or the shop's numeric product id is the same. A case that is a title text cannot match an URL (no page is read yet)."""
    from portmatch.measure.golden import ID_RX, PATH_ID_RX     # one implementation of the id patterns
    sd = Path(shops_root) / shop if shops_root else paths.shop_dir(shop)
    full, bare, ids = set(), set(), set()
    for fp in sorted((sd / 'golden').glob('*.json')) if (sd / 'golden').is_dir() else []:
        try:
            cases = json.loads(fp.read_text(encoding='utf-8')).get('cases') or []
        except (OSError, ValueError, AttributeError):
            continue
        for c in cases:
            prod = c.get('product') if isinstance(c, dict) else None
            if not isinstance(prod, str) or not prod.strip():
                continue
            m, kc = ID_RX.search(prod), product_key(prod)
            if m:
                ids.add(m.group(1))
            pid = PATH_ID_RX.search(kc)
            if pid:
                ids.add(pid.group(1))
            if '/' not in kc and not re.search(r'\s', kc):
                bare.add(kc)
            if kc and not re.search(r'\s', kc):
                parts = kc.split('/')
                full.update('/'.join(parts[i:]) for i in range(len(parts)))
    if not (full or bare or ids):
        return lambda url: False

    def match(url):
        ku = product_key(url)
        if not ku:
            return False
        parts = ku.split('/')
        if ku in full or any(x in bare for x in ('/'.join(parts[i:]) for i in range(1, len(parts)))):
            return True
        m, pid = ID_RX.search(url or ''), PATH_ID_RX.search(ku)
        return bool((m and m.group(1) in ids) or (pid and pid.group(1) in ids))
    return match


def sample_urls(urls, n, seed, keep=None):
    """n of the urls by a seeded random choice (the same urls for the same input); all of them when there are n or fewer.
    `keep(url) -> bool`: the urls it accepts (the held-out products) are taken first, whatever n is; the random fill takes the rest up to n."""
    urls = sorted(set(urls))
    if n <= 0 or len(urls) <= n:
        return urls
    first = [u for u in urls if keep(u)] if keep else []
    rest = [u for u in urls if u not in set(first)]
    return sorted(first + random.Random(seed).sample(rest, max(0, min(len(rest), n - len(first)))))


def _read_feed(shop_cfg, fetcher):
    """the feed rows (task G: portmatch.extract.feed.read_feed) or None; imported at use, a missing module means no feed"""
    try:
        mod = importlib.import_module('portmatch.extract.feed')
    except ModuleNotFoundError as e:
        if e.name != 'portmatch.extract.feed':
            raise
        return None
    return mod.read_feed(shop_cfg, fetcher)


def crawl(shop, crawl_id=None, limit=0, opener=None, now=None, shops_root=None, root=None,
          sleep=time.sleep, clock=time.monotonic, max_requests=None, refresh=None, sample=DEFAULT_SAMPLE, full=False, full_under=None):
    """Crawl one shop. Returns a summary dict (key `exit` = the exit code). `opener`, `now`, `sleep`, `clock`
    are for tests; `root` replaces the snapshot base folder (tests may use PORTMATCH2_CRAWL instead).
    refresh: request only new and stale products; None (default) = yes when last_read.json already has products.
    sample / full / full_under: see the module doc (`limit` > 0 wins over both); full_under None = FULL_UNDER, 0 = always sample."""
    clock_now = _as_now(now)
    t0 = clock_now()
    origin, cfg = load_config(shop, shops_root)
    crawl_id = crawl_id or bucharest_local(t0).date().isoformat()
    sample_n = 0 if (full or limit) else max(0, int(sample or 0))
    cut_above = max(sample_n, FULL_UNDER if full_under is None else max(0, int(full_under)))   # sample only above this size
    summary = {'shop': shop, 'crawl_id': crawl_id, 'limit': limit, 'sample': sample_n, 'feed': False, 'sampled': False, 'exit': EXIT_OK, 'products_saved': 0, 'products_requested': 0,
               'other_pages': 0, 'refused': {}, 'errors': 0, 'stop': None, 'skipped_by_priority': 0, 'listings_deferred': 0, 'cap': None, 'capped': None, 'cap_phase': None, 'dir': None, 'requests': 0,
               'seconds': 0.0, 'refresh': refresh, 'unchanged_skipped': 0, 'unchanged_304': 0, 'fact_rows': 0, 'gone': 0, 'last_read': None}

    snap = Snapshot(shop, crawl_id, root=root)
    summary['dir'] = str(snap.dir)
    lr_path = paths.last_read_path(shop, shops_root)
    lr = LR.load(lr_path, shop)
    if refresh is None:
        refresh = bool(lr['products'])
    summary['refresh'] = refresh
    market = shop_market(shop, shops_root)
    reader = _Reader(shop, snap, cfg, market, lr, strict=bool(refresh or limit))
    keep = held_out_matcher(shop, shops_root) if sample_n else None
    age = max_age_days(cfg)
    ua = cfg.get('user_agent') or DEFAULT_USER_AGENT
    cap = max_requests if max_requests is not None else (3 * limit + 10 if limit > 0 else None)
    fetcher = Fetcher(origin, user_agent=ua, delay=cfg['delay_s'], opener=opener, sleep=sleep, clock=clock, now=lambda: clock_now(), max_requests=cap)
    guard = _Guard(fetcher, snap)
    phase = {'now': 'robots'}
    disc = _Discovery(guard, phase)
    stop = None
    capped = None
    limited = False
    sampled = False
    feed_used = False
    feed_kept = None
    since_save = 0
    resumed = len(snap)
    seen_skipped = 0
    stats = {}
    deferred = 0
    found = {}            # product candidate url -> sitemap lastmod (every one the discovery gave)
    stamp = lambda: _utc(clock_now())

    def on_page(url, res, kind):
        if snap.save(res, kind) and kind == 'listing':
            reader.listing(url, res)

    try:
        try:
            fetcher.load_robots()
        except CrawlStop as e:
            stop = {'reason': e.reason, 'url': e.url, 'at': stamp()}
        except RequestCapReached as e:
            capped = {'reason': e.reason, 'url': e.url, 'at': stamp()}
        if fetcher.robots_text is not None and fetcher.robots_status is not None:
            snap.save({'url': origin + '/robots.txt', 'final_url': origin + '/robots.txt', 'status': fetcher.robots_status,
                       'body': fetcher.robots_text.encode('utf-8'), 'content_type': 'text/plain', 'fetched_at': stamp()}, 'robots')
        if stop is None and capped is None:
            try:
                phase['now'] = 'feed probe'
                rows = _read_feed(dict(cfg, shop=shop, origin=origin, pack=market), fetcher)
                if rows is not None:
                    feed_used = True
                    if cfg.get('feed_url_regex'):   # a general shop: only the rows of our market, before the sample is drawn
                        rx, all_rows = re.compile(cfg['feed_url_regex']), len(rows)
                        rows = [r for r in rows if rx.search(r.get('url') or '')]
                        feed_kept = 'feed_url_regex kept %d of %d feed rows' % (len(rows), all_rows)
                    if sample_n and len({r.get('url') for r in rows}) > cut_above:
                        by_url = {}
                        for r in sorted(rows, key=lambda r: r.get('url') or ''):
                            by_url.setdefault(r.get('url'), r)
                        rows = [by_url[u] for u in sample_urls(list(by_url), sample_n, shop, keep)]
                        sampled = reader.strict = True
                    day = stamp()
                    for fr in rows:
                        _append(snap.dir / FACT_ROWS, (json.dumps(fr, ensure_ascii=False) + '\n').encode('utf-8'))
                        LR.record(lr, fr['url'], day, 200, F.fact_sha(fr))
                        reader.rows += 1
                else:
                    items = discover(disc, cfg, origin, on_page, stats)
                    if sample_n:        # a seeded random sample of the product candidates (the rest of the items pass as they are)
                        items = list(items)
                        cands = [u for u, k in items if k == 'product']
                        for u in cands:
                            found[u] = (stats.get('lastmod') or {}).get(u)
                        sampled = len(set(cands)) > cut_above
                        chosen = set(sample_urls(cands, sample_n, shop, keep)) if sampled else set(cands)
                        reader.strict = reader.strict or sampled
                        items = [(u, k) for u, k in items if k != 'product' or u in chosen]
                    for url, kind in items:
                        if kind == 'product' and limit and summary['products_saved'] >= limit:
                            limited = True
                            break
                        if kind == 'listing' and (limit or sample_n) and not cfg.get('fetch_listings') and cfg['strategy'] != 'menu_listing':
                            deferred += 1
                            continue
                        lastmod = (stats.get('lastmod') or {}).get(url)
                        if kind == 'product':
                            found[url] = lastmod
                        if snap.seen(safe_url(urllib.parse.urljoin(origin + '/', url))):
                            seen_skipped += 1
                            continue
                        ent = lr['products'].get(product_key(url)) if kind == 'product' and refresh else None
                        if ent is not None and not LR.stale_reason(ent, lastmod, t0, age):
                            summary['unchanged_skipped'] += 1
                            continue
                        try:
                            phase['now'] = 'pages'
                            res = guard.fetch(url, ent and ent.get('etag'), ent and ent.get('last_modified'))
                        except UrlRefused:
                            continue          # no request was sent
                        except FetchError:
                            summary['products_requested'] += kind == 'product'
                            continue
                        summary['products_requested'] += kind == 'product'
                        if kind == 'product' and res.status == 304 and ent is not None:
                            snap.save(res, 'product')
                            LR.record(lr, url, res.fetched_at, 304, ent.get('fact_sha256'), res.etag or ent.get('etag'),
                                      res.last_modified or ent.get('last_modified'), lastmod)
                            summary['unchanged_304'] += 1
                            since_save += 1
                        else:
                            final = _kind_after_fetch(cfg, url, res) if kind == 'product' else kind
                            if snap.save(res, final) and final == 'product':
                                summary['products_saved'] += 1
                            if kind == 'product':
                                reader.product(url, res, final, lastmod)
                                since_save += 1
                            elif kind == 'listing':
                                reader.listing(url, res)
                        if since_save >= SAVE_EVERY and fetcher.robots_status is not None:
                            LR.save(lr, lr_path)           # a killed run keeps its progress
                            since_save = 0
            except CrawlStop as e:
                stop = {'reason': e.reason, 'url': e.url, 'at': stamp()}
            except RequestCapReached as e:
                capped = {'reason': e.reason, 'url': e.url, 'at': stamp()}
    finally:
        snap.dir.mkdir(parents=True, exist_ok=True)       # the page facts were written page by page; the file exists even when no page gave one
        (snap.dir / FACTS).touch()
        complete = stop is None and capped is None and not limited and not sampled and not feed_used and fetcher.robots_status is not None and not disc.failed
        if complete and not refresh:         # absence from the discovery means `gone` only after a full, clean, not-refresh run
            keys = {product_key(u) for u in found}
            why = 'left the listings' if cfg['strategy'] == 'menu_listing' else 'left the sitemap'
            for k, e in list(lr['products'].items()):
                if k not in keys:
                    LR.mark_gone(lr, e['url'], t0.strftime('%Y-%m-%d'), why)
                    reader.gone += 1
            lr['last_full_crawl'] = t0.astimezone(timezone.utc).strftime('%Y-%m-%d')
        if fetcher.robots_status is not None:
            LR.save(lr, lr_path)
            summary['last_read'] = str(lr_path)
            if not feed_used:
                _write_sitemap(snap, shop, crawl_id, found, complete)
        t1 = clock_now()
        lines = [ln for ln, _ in snap.iter_pages()]
        by_kind = Counter(ln['kind'] for ln in lines)
        by_status = Counter(str(ln['status']) for ln in lines)
        notes = ['limit %d product pages' % limit if limit else 'limit none']
        notes.append('facts only: no page body kept')
        if feed_kept:
            notes.append(feed_kept)
        if feed_used:
            notes.append('feed used: %d rows%s' % (reader.rows, ' (sample %d)' % sample_n if sampled else ''))
        elif sampled:
            notes.append('sample: %d product URLs out of %d candidates (seeded random)' % (sample_n, len(found)))
        if refresh:
            notes.append('refresh: %d unchanged skipped, %d unchanged (304)' % (summary['unchanged_skipped'], summary['unchanged_304']))
        if cap:
            notes.append('request cap %d%s' % (cap, ' (reached) during the %s' % phase['now'] if capped else ''))
        if resumed:
            notes.append('resumed: %d pages were already saved; %d URLs skipped as seen' % (resumed, seen_skipped))
        if stats.get('skipped_by_priority'):
            notes.append('skipped by priority (not fetched): %d' % stats['skipped_by_priority'])
        if deferred:
            notes.append('listing pages deferred (limited run): %d' % deferred)
        if guard.refused:
            notes.append('refused (no request sent): ' + '; '.join('%s x%d' % kv for kv in guard.refused.most_common()))
        if guard.errors:
            notes.append('%d fetch errors, first: %s' % (len(guard.errors), guard.errors[0]))
        notes.append('requests counted by the fetcher include robots.txt and retries')
        robots_ok = fetcher.robots_status is not None
        snap.write_notes({
            'format': 2, 'shop': shop, 'crawl_id': crawl_id, 'origin': origin, 'user_agent': ua, 'delay_s': fetcher.min_interval,
            'robots': {'status': fetcher.robots_status if robots_ok else None, 'sha256': fetcher.robots_sha256, 'text': fetcher.robots_text},
            'started_at': _utc(t0), 'finished_at': _utc(t1), 'seconds': round(max(0.0, (t1 - t0).total_seconds()), 1),
            'counts': {'requests': fetcher.requests_sent, 'pages_saved': len(lines), 'by_kind': dict(by_kind), 'by_status': dict(by_status)},
            'stop': stop or capped, 'notes': notes,
        })
    summary.update(
        skipped_by_priority=stats.get('skipped_by_priority', 0), listings_deferred=deferred, stop=stop, cap=cap, capped=capped, cap_phase=phase['now'] if capped else None, exit=EXIT_STOP if stop else EXIT_OK, feed=feed_used, sampled=sampled, refused=dict(guard.refused), errors=len(guard.errors),
        other_pages=sum(n for k, n in by_kind.items() if k != 'product'), requests=fetcher.requests_sent, fact_rows=reader.rows, gone=reader.gone,
        seconds=round(max(0.0, (t1 - t0).total_seconds()), 1))
    return summary


_SITEMAP_V = None


def _write_sitemap(snap, shop, crawl_id, found, complete):
    """sitemap.json of the crawl: the product candidate URLs and their <lastmod> (merged with the file of an earlier run of the same crawl id)"""
    global _SITEMAP_V
    if _SITEMAP_V is None:
        _SITEMAP_V = Draft202012Validator(json.loads((paths.SCHEMA / 'crawl_sitemap.schema.json').read_text(encoding='utf-8')))
    p = snap.dir / SITEMAP
    old = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}
    products = dict(old.get('products') or {})
    products.update(found)
    data = {'format': 1, 'shop': shop, 'crawl_id': crawl_id, 'complete': bool(complete or old.get('complete')), 'products': products}
    errors = list(_SITEMAP_V.iter_errors(data))
    if errors:
        raise ValueError('sitemap.json: %s' % errors[0].message)
    snap.dir.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(data, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))


def load_sitemap(shop, crawl_id=None):
    """{url: lastmod} of the sitemap.json of a crawl (default: the newest crawl that has one); None when there is none"""
    base = paths.CRAWL / shop
    ids = sorted(p.name for p in base.iterdir() if (p / SITEMAP).is_file()) if base.is_dir() else []
    if crawl_id is None and ids:
        crawl_id = ids[-1]
    if crawl_id not in ids:
        return None
    return json.loads((base / crawl_id / SITEMAP).read_text(encoding='utf-8'))['products']


def format_summary(s):
    """at most 10 short lines"""
    top = ', '.join('%s x%d' % kv for kv in sorted(s['refused'].items(), key=lambda kv: -kv[1])[:3])
    lim = ' (limit %d)' % s['limit'] if s['limit'] else ''
    return [
        'shop %s, crawl id %s' % (s['shop'], s['crawl_id']),
        ('feed rows %d%s' % (s['fact_rows'], ', sample %d' % s['sample'] if s.get('sampled') else '')) if s.get('feed')
        else 'products saved %d / requested %d%s%s' % (s['products_saved'], s['products_requested'], lim, ', sample %d' % s['sample'] if s.get('sampled') else ''),
        'other pages (sitemap, listing, robots, non-product): %d' % s['other_pages'],
        'refused: %d%s' % (sum(s['refused'].values()), ' (%s)' % top if top else ''),
        'errors: %d' % s['errors'],
        'skipped by priority: %d, listings deferred: %d' % (s['skipped_by_priority'], s['listings_deferred']),
        'requests sent %d, rows saved %d, time %.1f s' % (s.get('requests', 0), s.get('fact_rows', 0), s.get('seconds', 0.0)),
        'fact rows %d, gone %d%s; last read: %s' % (s.get('fact_rows', 0), s.get('gone', 0), (', unchanged skipped %d, 304 %d' % (s['unchanged_skipped'], s['unchanged_304'])) if s.get('refresh') else '', s.get('last_read')),
        ('STOP: %s' % s['stop']['reason'][:160]) if s['stop'] else ('done (stopped cleanly: request cap %d reached during the %s)' % (s['cap'], s.get('cap_phase') or 'run') if s.get('capped') else 'done'),
        'dir: %s' % s['dir'],
    ]


def one_line(s):
    """one line for crawl_many"""
    how = 'feed' if s.get('feed') else ('sample %d' % s['sample'] if s.get('sampled') else 'pages')
    state = 'STOP %s' % s['stop']['reason'][:80] if s['stop'] else ('cap reached' if s.get('capped') else 'done')
    return '%s: %s, rows %d, requests %d, unchanged %d, gone %d, errors %d, %.1fs, %s' % (
        s['shop'], how, s['fact_rows'], s['requests'], s['unchanged_skipped'] + s['unchanged_304'], s['gone'], s['errors'], s.get('seconds', 0.0), state)


def main(argv=None, **kw):
    ap = argparse.ArgumentParser(prog='python -m portmatch.extract.crawl', description='Read-only snapshot crawl of one shop.')
    ap.add_argument('shop')
    ap.add_argument('--limit', type=int, default=0, help='at most N product pages (0 = all)')
    ap.add_argument('--crawl-id', default=None, help='YYYY-MM-DD; use the same id to resume')
    ap.add_argument('--max-requests', type=int, default=None, help='hard cap on all requests of the run (default 3*limit+10; none when limit is 0)')
    ap.add_argument('--sample', type=int, default=DEFAULT_SAMPLE, help='seeded random sample of N product URLs (default %d)' % DEFAULT_SAMPLE)
    ap.add_argument('--full', action='store_true', help='read every product (no sample)')
    ap.add_argument('--full-under', type=int, default=None, help='read a shop whole when it has at most N product candidates (default %d; 0 = always sample)' % FULL_UNDER)
    ap.add_argument('--no-refresh', action='store_true', help='read every product again (default: refresh when last_read.json exists)')
    ap.add_argument('--refresh', action='store_true', help='kept for old scripts: refresh is the default')
    ap.add_argument('--oneline', action='store_true', help='print one summary line (used by crawl_many)')
    ap.add_argument('--allow-day', action='store_true', help='no effect (kept for old scripts): there is no night window')
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        s = crawl(a.shop, crawl_id=a.crawl_id, limit=a.limit, max_requests=a.max_requests,
                  refresh=False if a.no_refresh else (True if a.refresh else None), sample=a.sample, full=a.full, full_under=a.full_under, **kw)
    except ValueError as e:
        print('config error: %s' % str(e)[:300])
        return EXIT_CONFIG
    print(one_line(s) if a.oneline else '\n'.join(format_summary(s)))
    return s['exit']


if __name__ == '__main__':
    sys.exit(main())
