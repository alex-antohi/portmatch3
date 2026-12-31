#!/usr/bin/env python3
"""Feed scan: does each shop of a list have a public product feed, and how good is it? Counts only, no product data kept.

  python -m portmatch.extract.feed_scan <list.csv> [--max-products 500] [--workers 16] [--out DIR]

<list.csv> has the columns `domain` and `niche` (a plain list in the data folder, paths.SCAN; never in git).
Each shop: robots.txt first (one host twin step: domain <-> www.domain when robots.txt redirects there; any other host is a stop),
then feed.feed_attempts (named feeds, Shopify, WooCommerce, known XML paths) through ONE polite Fetcher: GET only, robots.txt, 1 s delay,
a hard stop on 403/429/bot checks. Shops run in parallel, one thread per host.
Checks on up to --max-products products of the first feed found: no_gtin, bad_gtin (check digit), no_brand, title_over_150, no_image,
no_description, no_price, no_availability (Google Merchant Center product data specification). A field a platform catalogue
shows for no product of a shop is `not_exposed` (unknown, not missing) and leaves the base of that share.
Output (default paths.SCAN/<date>/): results.jsonl (schema/feed_scan_row.schema.json) and summary.json (schema/feed_scan_summary.schema.json).
«no public feed found» is not «no feed»: many shops send a private feed link to Google.
"""
import argparse, csv, json, re, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

import jsonschema

from portmatch import paths
from portmatch.extract import feed as FEED
from portmatch.extract.fetch import DEFAULT_USER_AGENT, CrawlStop, Fetcher, clean_url

MAX_PRODUCTS = 500
MAX_PAGES = 5                 # Shopify 250 / Woo 100 per page: enough pages for MAX_PRODUCTS
TITLE_MAX = 150
ISSUE_SHOP_SHARE = 0.10       # a shop "has" an issue when at least 10% of its checked products have it
ISSUES = ('no_gtin', 'bad_gtin', 'no_brand', 'title_over_150', 'no_image', 'no_description', 'no_price', 'no_availability')
KIND = {'shopify': 'shopify_api', 'woo': 'woo_api'}
FIELD_ISSUES = ('no_gtin', 'no_brand', 'no_image', 'no_description', 'no_price', 'no_availability')   # issues that mean «the field is empty»
BASE = {'bad_gtin': 'no_gtin'}            # bad_gtin is a share of the products whose source shows a GTIN
_OTHER_HOST = re.compile(r'redirect to another host \(([^)]+)\)')
PARTIAL = 'results.partial.jsonl'


def gtin_ok(code):
    """GTIN-8/12/13/14 with a right check digit"""
    c = re.sub(r'[\s-]', '', str(code or ''))
    if not re.fullmatch(r'\d{8}|\d{12,14}', c):
        return False
    digits = [int(x) for x in c[:-1]][::-1]
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(digits))
    return (10 - total % 10) % 10 == int(c[-1])


def row_issues(r):
    """the issues of one raw feed row (feed.parse_* shape)"""
    gtin = (r.get('spec') or {}).get('gtin')
    out = []
    if not gtin:
        out.append('no_gtin')
    elif not gtin_ok(gtin):
        out.append('bad_gtin')
    if not r.get('brand'):
        out.append('no_brand')
    if len(r.get('title') or '') > TITLE_MAX:
        out.append('title_over_150')
    if not r.get('img'):
        out.append('no_image')
    if not (r.get('desc') or '').strip():
        out.append('no_description')
    if r.get('price') is None:
        out.append('no_price')
    if r.get('stock') is None:
        out.append('no_availability')
    return out


def shop_issues(raws, kind):
    """(issue counts, not exposed) of one shop. A platform catalogue (shopify_api, woo_api) that gives a field to NO product does not
    show that field (the public Woo Store API has no GTIN; Shopify's public JSON has no barcode): that is unknown, not missing, so the
    issue goes to `not_exposed`. A merchant feed has every field in its format: an empty field there is a real gap."""
    n = Counter(i for r in raws for i in row_issues(r))
    hidden = [k for k in FIELD_ISSUES if kind != 'merchant_feed' and raws and n[k] == len(raws)]
    if 'no_gtin' in hidden:
        n['bad_gtin'] = 0
    return {k: n[k] for k in ISSUES if n[k] and k not in hidden}, hidden


def _twin(a, b):
    a, b = a.lower(), b.lower()
    return a == 'www.' + b or b == 'www.' + a


def open_shop(domain, opener=None, delay=1.0, sleep=time.sleep):
    """a Fetcher whose robots.txt is read; follows only a domain <-> www.domain redirect of robots.txt. CrawlStop otherwise."""
    host = clean_url(domain).lower().strip().strip('/')
    for _ in range(2):
        f = Fetcher('https://' + host, user_agent=DEFAULT_USER_AGENT, delay=delay, opener=opener, sleep=sleep)
        try:
            f.load_robots()
            return f
        except CrawlStop as e:
            m = _OTHER_HOST.search(e.reason or '')
            if not (m and _twin(m.group(1), host)) or m.group(1).lower() == host:
                raise
            host = m.group(1).lower()
    raise CrawlStop('redirect loop between %s and its www twin' % domain)


def scan_shop(domain, niche=None, max_products=MAX_PRODUCTS, opener=None, delay=1.0, sleep=time.sleep):
    """one result row (schema/feed_scan_row.schema.json). Never raises for a shop problem."""
    t0, f = time.monotonic(), None
    row = {'domain': domain, 'niche': niche, 'origin': None, 'status': 'no_feed', 'source': None, 'kind': None, 'products_checked': 0,
           'issues': {}, 'not_exposed': [], 'requests': 0, 'seconds': 0.0, 'reason': None}
    try:
        f = open_shop(domain, opener, delay, sleep)
        row['origin'] = f.origin
        found = next(FEED.feed_attempts({}, f, max_pages=MAX_PAGES), None)
        if found:
            label, raws = found
            raws = raws[:max_products]
            kind = KIND.get(label, 'merchant_feed')
            issues, hidden = shop_issues(raws, kind)
            row.update(status='feed', source=label, kind=kind, products_checked=len(raws), issues=issues, not_exposed=hidden)
    except CrawlStop as e:
        row.update(status='stop', reason=(e.reason or 'stop')[:200])
    except Exception as e:      # network, or a feed shape no parser expects: this shop is an error row, the scan goes on
        row.update(status='error', reason=('%s: %s' % (type(e).__name__, e))[:200])
    row['requests'] = getattr(f, 'requests_sent', 0) if f else 0
    row['seconds'] = round(time.monotonic() - t0, 1)
    return row


def summarize(rows, list_name, now=None):
    """pooled shares: the base of each issue is only the products of shops whose source shows that field"""
    feeds = [r for r in rows if r['status'] == 'feed']
    pooled, base = Counter(), Counter()
    for r in feeds:
        pooled.update(r['issues'])
        for k in ISSUES:
            if BASE.get(k, k) not in r['not_exposed']:
                base[k] += r['products_checked']
    return {'format': 1, 'scanned_at': (now or datetime.now(timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ'), 'list': list_name, 'shops': len(rows),
            'by_status': dict(Counter(r['status'] for r in rows)), 'by_kind': dict(Counter(r['kind'] for r in feeds)),
            'products_checked': sum(r['products_checked'] for r in feeds),
            'products_with_field': {k: base[k] for k in ISSUES},
            'issues_pct': {k: round(100.0 * pooled[k] / base[k], 1) for k in ISSUES if base[k]},
            'shops_with_issue': {k: sum(1 for r in feeds if r['products_checked'] and r['issues'].get(k, 0) >= ISSUE_SHOP_SHARE * r['products_checked'])
                                 for k in ISSUES}}


def read_list(path):
    with open(path, encoding='utf-8', newline='') as fh:
        rows = [(clean_url(r['domain']).lower(), (r.get('niche') or '').strip() or None) for r in csv.DictReader(fh) if clean_url(r.get('domain') or '')]
    seen = set()
    return [(d, n) for d, n in rows if not (d in seen or seen.add(d))]


def _schema(name):
    return json.loads((paths.SCHEMA / name).read_text(encoding='utf-8'))


def scan(list_path, out=None, max_products=MAX_PRODUCTS, workers=16, opener=None, delay=1.0, sleep=time.sleep, now=None):
    """scan every shop of the list; writes results.jsonl and summary.json into `out`; returns (rows, summary, out).
    Each finished shop is saved at once (PARTIAL), so a scan that is cut off goes on from there"""
    shops = read_list(list_path)
    now = now or datetime.now(timezone.utc)
    out = Path(out) if out else paths.SCAN / now.strftime('%Y-%m-%d')
    out.mkdir(parents=True, exist_ok=True)
    part, lock, done = out / PARTIAL, Lock(), {}
    if part.exists():       # an earlier run on this folder was cut off: its finished shops are not asked again
        for line in part.read_text(encoding='utf-8').splitlines():
            try:
                r = json.loads(line)
            except ValueError:      # a line cut in the middle
                continue
            done[r['domain']] = r

    def one(shop):
        if shop[0] in done:
            return done[shop[0]]
        r = scan_shop(shop[0], shop[1], max_products, opener, delay, sleep)
        with lock, open(part, 'a', encoding='utf-8', newline='\n') as fh:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n')
        return r
    with ThreadPoolExecutor(max(1, min(workers, len(shops) or 1))) as ex:
        rows = list(ex.map(one, shops))
    rs, ss = _schema('feed_scan_row.schema.json'), _schema('feed_scan_summary.schema.json')
    for r in rows:
        jsonschema.validate(r, rs)
    summary = summarize(rows, Path(list_path).name, now)
    jsonschema.validate(summary, ss)
    with open(out / 'results.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n')
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    part.unlink(missing_ok=True)
    return rows, summary, out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.extract.feed_scan', description=__doc__.split('\n')[0])
    ap.add_argument('list', help='CSV with columns domain, niche')
    ap.add_argument('--max-products', type=int, default=MAX_PRODUCTS)
    ap.add_argument('--workers', type=int, default=16, help='shops at once (one thread per host)')
    ap.add_argument('--out', help='output folder (default paths.SCAN/<date>)')
    a = ap.parse_args(argv)
    try:
        rows, s, out = scan(a.list, a.out, a.max_products, a.workers)
    except (OSError, KeyError) as e:
        print('cannot read the list: %s' % e)
        return 2
    print('shops %d: %s' % (s['shops'], ', '.join('%s %d' % kv for kv in sorted(s['by_status'].items()))))
    print('feeds by kind: %s' % (', '.join('%s %d' % kv for kv in sorted(s['by_kind'].items())) or 'none'))
    print('products checked: %d' % s['products_checked'])
    if s['issues_pct']:
        print('issues (pooled %%): %s' % ', '.join('%s %.1f' % (k, v) for k, v in s['issues_pct'].items() if v))
    print('requests: %d' % sum(r['requests'] for r in rows))
    print('written: %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
