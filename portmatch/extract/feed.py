"""feed: read a shop's product feed instead of one page per second (gameplan row G).

`read_feed(shop_cfg, fetcher) -> list[fact row] | None` is the API the crawl uses. It looks for a feed and stops at the first that
works (GET only, through the given Fetcher: it applies robots.txt, the delay and the stop rules):
  1. `shop_cfg['feed_url']` when set;
  2. feed URLs named in robots.txt (Sitemap lines) or in the sitemap index it points to;
  3. Shopify          /products.json?limit=250&page=N
  4. WooCommerce      /wp-json/wc/store/v1/products?per_page=100&page=N
  5. known Google Shopping / Facebook catalogue paths.
Parsers: Google Shopping XML (RSS and Atom, `g:` namespace), Facebook catalogue XML (same fields), Shopify JSON, Woo Store API JSON,
CSV with the Google field names. `parse_feed(body, origin)` auto-detects the format (also used for a file the owner sent).
Rows are FACT rows (schema/fact_row.schema.json): the description goes through facts.fact_row, so only fact text stays.
A value the feed does not give is null (a currency a Shopify feed does not state stays null). Rows that fail the schema are dropped.

CLI (owner import):  python -m portmatch.extract.feed <shop> --file PATH [--origin URL] [--out PATH]
                     python -m portmatch.extract.feed <shop>            (discover and read online; run by a person only)
No shop name and no domain word belongs in this file.
"""
from __future__ import annotations

import argparse
import csv
import html as htmllib
import io
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

import jsonschema

from portmatch import paths
from portmatch.extract import facts as F
from portmatch.extract.discover import body_text
from portmatch.extract.fetch import CrawlStop, FetchError, UrlRefused, clean_url

GNS = 'http://base.google.com/ns/1.0'
MAX_PAGES = 100
MAX_LISTED_TRIES = 5     # feed-looking URLs from robots.txt / its sitemap tried at most (a sitemap of product pages can hold hundreds)
MAX_SPEC = 200
SHOPIFY_PATH = '/products.json?limit=250&page=%d'
SHOPIFY_LIMIT = 250
WOO_PATH = '/wp-json/wc/store/v1/products?per_page=100&page=%d'
WOO_LIMIT = 100
XML_PATHS = ('/feed/google', '/google-feed.xml', '/google_feed.xml', '/google-merchant.xml', '/feeds/google.xml', '/feeds/products.xml',
             '/facebook-feed.xml', '/feed/facebook', '/facebook_feed.xml', '/product-feed.xml', '/productfeed.xml', '/products.xml',
             '/merchant-feed.xml', '/feed/products.xml')
_FEED_NAME = re.compile(r'feed|merchant|shopping|catalog|facebook|fb[_-]|products?\.(?:xml|csv|json)', re.I)
_ROBOTS_SITEMAP = re.compile(r'^\s*sitemap\s*:\s*(\S+)', re.I | re.M)
_LOC = re.compile(r'<loc>\s*(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?\s*</loc>', re.S | re.I)
_NUM = re.compile(r'\d[\d.,\s ]*')
_CUR = re.compile(r'\b([A-Z]{3})\b')
_SCHEMA = None


# ---------------------------------------------------------------- small readers
def _s(v):
    """any scalar -> clean one-line text, or None"""
    if v is None or isinstance(v, (dict, list, bool)):
        return None
    t = re.sub(r'\s+', ' ', htmllib.unescape(str(v))).strip()
    return t or None


def _plain(v):
    """text that must hold no markup (a title, a name): tags out"""
    t = _s(v)
    return _s(re.sub(r'<[^>]*>', ' ', t)) if t else None


def parse_price(text):
    """'1.299,50 RON' / 'RON 12.50' / 12 -> (float or None, currency or None)"""
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text), None
    t = _s(text)
    if not t:
        return None, None
    m = _NUM.search(t)
    if not m:
        return None, None
    num = m.group(0).strip().replace(' ', '').replace(' ', '')
    if ',' in num and '.' in num:
        dec = ',' if num.rfind(',') > num.rfind('.') else '.'
        num = num.replace('.' if dec == ',' else ',', '').replace(dec, '.')
    elif ',' in num:
        num = num.replace(',', '.') if re.search(r',\d{1,2}$', num) and num.count(',') == 1 else num.replace(',', '')
    elif num.count('.') > 1:
        num = num.replace('.', '')
    try:
        val = float(num)
    except ValueError:
        return None, None
    c = _CUR.search(t[:m.start()] + ' ' + t[m.end():])
    return val, c.group(1) if c else None


def _stock(text):
    """availability text -> (bool or None, text). preorder / backorder / unknown words stay null: not a yes, not a no"""
    t = _s(text)
    if not t:
        return None, None
    k = re.sub(r'[\s_-]+', '', t.lower())
    if k in ('instock', 'available', 'true', 'limitedavailability', 'onlineonly'):
        return True, t
    if k in ('outofstock', 'soldout', 'unavailable', 'discontinued', 'false', 'outofstockonline'):
        return False, t
    return None, t


def _absurl(url, origin):
    u = clean_url(_s(url))
    if not u:
        return None
    return urllib.parse.urljoin(origin + '/', u) if origin else u


def _cats(text):
    """'A > B > C' -> ['A', 'B', 'C']; a bare number (a Google category id) is no name"""
    t = _s(text)
    if not t or t.isdigit():
        return []
    return [c for c in (_s(p) for p in re.split(r'\s*>\s*', t)) if c and not c.isdigit()]


def _put(spec, key, value):
    k, v = _s(key), _s(value)
    if k and v and k not in spec:
        spec[k] = v[:MAX_SPEC]


def _raw(**kw):
    row = {'id': None, 'title': None, 'url': None, 'price': None, 'pmax': None, 'price_old': None, 'currency': None, 'stock': None,
           'stock_text': None, 'img': None, 'categories': [], 'brand': None, 'brand_raw': None, 'sku': None, 'desc': '', 'spec': {},
           'options': [], 'variants': None}
    row.update(kw)
    return row


# ---------------------------------------------------------------- Google Shopping / Facebook / CSV: one field map
_SPEC_FIELDS = ('size', 'material', 'color', 'colour', 'pattern', 'gender', 'age_group', 'condition', 'size_type', 'size_system', 'multipack',
                'is_bundle', 'energy_efficiency_class', 'product_type_detail', 'capacity', 'power', 'weight', 'product_weight')


def _google_row(d, origin):
    """a dict of Google field names (lower case, no `g:`) -> a raw row, or None when it has no title or no link"""
    title, url = _plain(d.get('title') or d.get('name')), _absurl(d.get('link') or d.get('url'), origin)
    if not title or not url:
        return None
    price, cur = parse_price(d.get('price'))
    sale, cur2 = parse_price(d.get('sale_price'))
    old = None
    if sale is not None and price is not None and sale < price:
        price, old = sale, price
    elif price is None and sale is not None:
        price = sale
    stock, stock_text = _stock(d.get('availability'))
    spec = {}
    for k in _SPEC_FIELDS:
        _put(spec, k, d.get(k))
    for k in sorted(d):
        if re.fullmatch(r'custom_label_\d', k):
            _put(spec, k, d[k])
    _put(spec, 'gtin', d.get('gtin') or d.get('ean') or d.get('upc') or d.get('isbn'))
    _put(spec, 'mpn', d.get('mpn'))
    for item in d.get('product_detail_items') or []:
        _put(spec, item[0], item[1])
    desc = _s(re.sub(r'<[^>]*>', ' | ', htmllib.unescape(str(d.get('description') or d.get('summary') or d.get('content') or ''))))
    hl = [h for h in (_s(x) for x in d.get('product_highlight_items') or []) if h]
    desc = ' | '.join([x for x in [desc] + hl if x])
    pid = _s(d.get('id')) or _s(d.get('sku')) or _s(d.get('mpn')) or url
    brand = _plain(d.get('brand'))
    cats = _cats(d.get('product_type')) or _cats(d.get('google_product_category') or d.get('fb_product_category'))
    return _raw(id=pid, title=title, url=url, price=price, price_old=old, currency=cur or cur2, stock=stock, stock_text=stock_text,
                img=_absurl(d.get('image_link') or d.get('image'), origin), categories=cats, brand=brand, brand_raw=brand,
                sku=_s(d.get('sku')), desc=desc, spec=spec)


def _local(tag):
    ns, _, name = tag[1:].partition('}') if tag.startswith('{') else ('', '', tag)
    return ns, name.lower()


def parse_google_xml(body, origin=None):
    """Google Shopping / Facebook catalogue XML, RSS or Atom -> raw rows"""
    text = body_text(body)
    if re.search(r'<!ENTITY', text):
        return []                       # no entity tricks in a feed
    try:
        root = ET.fromstring(text.encode('utf-8'))
    except ET.ParseError:
        return []
    out = []
    for el in root.iter():
        if _local(el.tag)[1] not in ('item', 'entry'):
            continue
        d, g = {}, set()
        for ch in el:
            ns, name = _local(ch.tag)
            if name == 'link' and not (ch.text or '').strip() and ch.get('href'):
                val = ch.get('href')
            else:
                val = ch.text
            if name == 'product_detail':
                sub = {_local(c.tag)[1]: c.text for c in ch}
                d.setdefault('product_detail_items', []).append((sub.get('attribute_name'), sub.get('attribute_value')))
                continue
            if name == 'product_highlight':
                d.setdefault('product_highlight_items', []).append(val)
                continue
            if ns == GNS:
                d[name] = val
                g.add(name)
            elif name not in g:
                d.setdefault(name, val)
        r = _google_row(d, origin)
        if r:
            out.append(r)
    return out


def parse_csv(body, origin=None):
    """CSV (or TSV, ';') with Google field names in the first line -> raw rows"""
    text = body_text(body).lstrip('﻿').replace('\r\n', '\n')
    text = text.replace('\r', ' ' if '\n' in text else '\n')     # a lone CR inside a field stops the csv module; a file with CR only is an old Mac file
    head = text.split('\n', 1)[0]
    delim = max((',', '\t', ';', '|'), key=head.count)
    rd = csv.reader(io.StringIO(text), delimiter=delim)
    try:
        cols = [re.sub(r'^g:', '', c.strip().lower()).replace(' ', '_') for c in next(rd)]
    except StopIteration:
        return []
    out = []
    for rec in rd:
        d = {c: v for c, v in zip(cols, rec) if v.strip()}
        r = _google_row(d, origin) if d else None
        if r:
            out.append(r)
    return out


# ---------------------------------------------------------------- Shopify
def _shopify_row(p, origin):
    handle, title = _s(p.get('handle')), _plain(p.get('title'))
    if not handle or not title:
        return None
    vs = [v for v in p.get('variants') or [] if isinstance(v, dict)]
    prices = [parse_price(v.get('price'))[0] for v in vs]
    prices = [x for x in prices if x is not None]
    olds = [parse_price(v.get('compare_at_price'))[0] for v in vs]
    olds = [x for x in olds if x]
    avail = [v.get('available') for v in vs if isinstance(v.get('available'), bool)]
    spec, variants = {}, {}
    for o in p.get('options') or []:
        name, vals = _s(o.get('name')), [x for x in (_s(v) for v in o.get('values') or []) if x]
        if name and vals and not (name.lower() == 'title' and vals == ['Default Title']):
            variants[name] = vals
    _put(spec, 'gtin', next((v.get('barcode') for v in vs if _s(v.get('barcode'))), None))
    imgs = p.get('images') or []
    img = (imgs[0].get('src') if imgs and isinstance(imgs[0], dict) else None) or (p.get('image') or {}).get('src')
    vendor = _plain(p.get('vendor'))
    sku = next((_s(v.get('sku')) for v in vs if _s(v.get('sku'))), None)
    low = min(prices) if prices else None
    old = min((x for x in olds if low is not None and x > low), default=None) if len(prices) == 1 else None
    pid = _s(p.get('id'))
    return _raw(id=pid or sku or handle, title=title, url=urllib.parse.urljoin((origin or '') + '/', 'products/' + handle),
                price=low, pmax=max(prices) if prices and max(prices) != low else None, price_old=old,
                stock=(any(avail) if avail else None), stock_text=None, img=_s(img),
                categories=[c for c in [_s(p.get('product_type'))] if c], brand=vendor, brand_raw=vendor, sku=sku,
                desc=_s(re.sub(r'<[^>]*>', ' | ', htmllib.unescape(str(p.get('body_html') or '')))) or '', spec=spec,
                variants=variants or None)


def parse_shopify(data, origin=None):
    prods = data.get('products') if isinstance(data, dict) else None
    out = []
    for p in prods or []:
        r = _shopify_row(p, origin) if isinstance(p, dict) else None
        if r:
            out.append(r)
    return out


# ---------------------------------------------------------------- WooCommerce Store API
def _woo_row(p, origin):
    title, url = _plain(p.get('name')), _absurl(p.get('permalink'), origin)
    if not title or not url:
        return None
    pr = p.get('prices') if isinstance(p.get('prices'), dict) else {}
    try:
        div = 10 ** int(pr.get('currency_minor_unit', 2))
    except (TypeError, ValueError):
        div = 100

    def money(v):
        try:
            return round(int(str(v)) / div, 4) if _s(v) else None
        except ValueError:
            return None
    rng = pr.get('price_range') if isinstance(pr.get('price_range'), dict) else None
    price, pmax = money(pr.get('price')), None
    if rng:
        lo, hi = money(rng.get('min_amount')), money(rng.get('max_amount'))
        price, pmax = (lo if lo is not None else price), (hi if hi is not None and hi != lo else None)
    reg = money(pr.get('regular_price'))
    old = reg if reg is not None and price is not None and reg > price and not rng else None
    spec, variants = {}, {}
    for a in p.get('attributes') or []:
        if not isinstance(a, dict):
            continue
        name = _s(a.get('name'))     # a term is {name: ...} or, in some shops, a plain string
        terms = [x for x in (_s(t.get('name')) if isinstance(t, dict) else (_s(t) if isinstance(t, str) else None) for t in a.get('terms') or []) if x]
        if not name or not terms:
            continue
        if a.get('has_variations'):
            variants[name] = terms
        else:
            _put(spec, name, ', '.join(terms))
    brands = [x for x in (_s(b.get('name')) for b in p.get('brands') or [] if isinstance(b, dict)) if x]
    imgs = p.get('images') or []
    cats = [c for c in (_s(x.get('name')) for x in p.get('categories') or [] if isinstance(x, dict)) if c]
    stock = p.get('is_in_stock') if isinstance(p.get('is_in_stock'), bool) else None
    desc = ' | '.join(x for x in (_s(re.sub(r'<[^>]*>', ' | ', htmllib.unescape(str(p.get(k) or '')))) for k in ('short_description', 'description')) if x)
    sku = _s(p.get('sku'))
    return _raw(id=_s(p.get('id')) or sku or url, title=title, url=url, price=price, pmax=pmax, price_old=old,
                currency=_s(pr.get('currency_code')), stock=stock, img=_s(imgs[0].get('src')) if imgs and isinstance(imgs[0], dict) else None,
                categories=cats, brand=brands[0] if brands else None, brand_raw=brands[0] if brands else None, sku=sku, desc=desc,
                spec=spec, variants=variants or None)


def parse_woo(data, origin=None):
    out = []
    for p in data if isinstance(data, list) else []:
        r = _woo_row(p, origin) if isinstance(p, dict) else None
        if r:
            out.append(r)
    return out


# ---------------------------------------------------------------- auto-detect
def parse_feed(body, origin=None):
    """bytes of a feed in any supported format -> (format name, raw rows). ('', []) when it is no product feed."""
    text = body_text(body).lstrip('﻿').lstrip()
    if not text:
        return '', []
    if text[0] in '{[':
        try:
            data = json.loads(text)
        except ValueError:
            return '', []
        rows = parse_shopify(data, origin)
        if rows:
            return 'shopify', rows
        rows = parse_woo(data, origin)
        return ('woo', rows) if rows else ('', [])
    if text[0] == '<':
        if re.match(r'<!doctype html|<html', text, re.I):
            return '', []
        rows = parse_google_xml(body, origin)
        return ('google_xml', rows) if rows else ('', [])
    rows = parse_csv(body, origin)
    return ('csv', rows) if rows else ('', [])


def _schema():
    global _SCHEMA
    if _SCHEMA is None:
        _SCHEMA = jsonschema.Draft202012Validator(json.loads((paths.SCHEMA / 'fact_row.schema.json').read_text(encoding='utf-8')))
    return _SCHEMA


def to_fact_rows(raws, cues=None):
    """raw rows -> (fact rows valid against the schema, one per id, order kept; number dropped)"""
    cues = cues or F.Cues()
    out, seen, dropped = [], set(), 0
    for r in raws:
        try:
            fr = F.fact_row(r, cues)
        except Exception:      # a malformed row must not stop the feed
            dropped += 1
            continue
        if fr['id'] in seen or next(_schema().iter_errors(fr), None):
            dropped += 1
            continue
        seen.add(fr['id'])
        out.append(fr)
    return out, dropped


# ---------------------------------------------------------------- discovery
def _cfg_get(cfg, key):
    return (cfg or {}).get(key) if hasattr(cfg or {}, 'get') else None


def _get(fetcher, url):
    """body of a 200 answer, or None (refused, failed, not found). CrawlStop is NOT caught: the caller stops."""
    try:
        res = fetcher.fetch(url)
    except (UrlRefused, FetchError):
        return None
    return res.body if res.status == 200 and res.body else None


def _paged(fetcher, tmpl, limit, parser, origin, max_pages):
    """read page 1, 2, ... of a JSON feed until a short or repeated page. [] when page 1 is no feed"""
    raws, seen = [], set()
    for n in range(1, max_pages + 1):
        body = _get(fetcher, tmpl % n)
        if body is None:
            break
        try:
            data = json.loads(body_text(body))
        except ValueError:
            break
        rows = parser(data, origin)
        new = [r for r in rows if r['id'] not in seen]
        if not new:
            break
        seen.update(r['id'] for r in new)
        raws += new
        count = len(data.get('products', [])) if isinstance(data, dict) else len(data)
        if count < limit:
            break
    return raws


def _listed_feeds(fetcher, origin):
    """feed-looking URLs named in robots.txt, or inside a sitemap index that robots.txt names (at most 3 sitemap reads; at most MAX_LISTED_TRIES URLs)"""
    text = getattr(fetcher, 'robots_text', None)
    if text is None and hasattr(fetcher, 'load_robots'):
        try:
            fetcher.load_robots()
        except FetchError:
            pass
        text = getattr(fetcher, 'robots_text', None)
    urls, reads = [], 0
    for sm in _ROBOTS_SITEMAP.findall(text or ''):
        if _FEED_NAME.search(sm) and 'sitemap' not in sm.lower().rsplit('/', 1)[-1]:
            urls.append(sm)
        elif reads < 3:
            reads += 1
            body = _get(fetcher, sm)
            if body:
                urls += [u for u in (clean_url(htmllib.unescape(m)) for m in _LOC.findall(body_text(body)))
                         if _FEED_NAME.search(u) and 'sitemap' not in u.lower().rsplit('/', 1)[-1]]
    seen = set()
    return [u for u in urls if not (u in seen or seen.add(u)) and urllib.parse.urlsplit(u).netloc.lower() == urllib.parse.urlsplit(origin).netloc.lower()][:MAX_LISTED_TRIES]


def feed_attempts(shop_cfg, fetcher, max_pages=MAX_PAGES):
    """Lazily try every feed source in order; yields (source label, raw rows) for each source that gave rows.
    Labels: 'feed_url', 'listed' (named in robots.txt or a sitemap), 'shopify', 'woo', or a known XML path. GET only, through `fetcher`;
    a source is requested only when the caller asks for the next one. CrawlStop from the fetcher is not caught."""
    origin = fetcher.origin

    def single(url):
        body = _get(fetcher, url)
        rows = parse_feed(body, origin)[1] if body else []
        return rows if any(r['price'] is not None for r in rows) else []     # a blog RSS has items, but no prices: no feed
    attempts = []
    if _cfg_get(shop_cfg, 'feed_url'):
        attempts.append(('feed_url', lambda: single(_cfg_get(shop_cfg, 'feed_url'))))
    attempts.append(('listed', lambda: next(filter(None, (single(u) for u in _listed_feeds(fetcher, origin))), [])))
    attempts.append(('shopify', lambda: _paged(fetcher, SHOPIFY_PATH, SHOPIFY_LIMIT, parse_shopify, origin, max_pages)))
    attempts.append(('woo', lambda: _paged(fetcher, WOO_PATH, WOO_LIMIT, parse_woo, origin, max_pages)))
    for path in XML_PATHS:
        attempts.append((path, lambda path=path: single(path)))
    for label, run in attempts:
        raws = run()
        if raws:
            yield label, raws


def read_feed(shop_cfg, fetcher, max_pages=MAX_PAGES, cues=None, market=None):
    """The product feed of a shop as fact rows, or None when there is no feed. GET only, through `fetcher`.
    `shop_cfg` may hold `feed_url`. `cues` (facts.Cues) or `market` (pack name) decide what a description fact is.
    CrawlStop from the fetcher is not caught: a stop is a stop."""
    cues = cues or F.load_cues(market or _cfg_get(shop_cfg, 'pack'))
    for _label, raws in feed_attempts(shop_cfg, fetcher, max_pages):
        rows, _dropped = to_fact_rows(raws, cues)
        if rows:
            return rows
    return None


# ---------------------------------------------------------------- CLI
def write_rows(rows, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + '.tmp')
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n')
    tmp.replace(out)


def import_file(path, origin=None, cues=None):
    """a feed file of the owner -> (format, fact rows, number dropped)"""
    fmt, raws = parse_feed(Path(path).read_bytes(), origin)
    rows, dropped = to_fact_rows(raws, cues)
    return fmt, rows, dropped


def main(argv=None, opener=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.extract.feed', description='Read the product feed of one shop (read-only).')
    ap.add_argument('shop')
    ap.add_argument('--file', help='a feed file the owner sent (XML, JSON or CSV); no request is made')
    ap.add_argument('--origin', help='https://host, for relative links in a file (default: origin of shop.json)')
    ap.add_argument('--out', help='output fact rows file (default: paths.facts_path(shop))')
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    from portmatch.extract import crawl as _crawl
    from portmatch.extract.fetch import DEFAULT_USER_AGENT, Fetcher
    try:
        shop_origin, cfg = _crawl.load_config(a.shop)
    except ValueError as e:
        shop_origin, cfg = None, {}
        if not (a.file and a.origin):
            print('config error: %s' % str(e)[:300])
            return 2
    origin = a.origin or shop_origin
    market = _crawl.shop_market(a.shop)
    out = a.out or paths.facts_path(a.shop)
    try:
        if a.file:
            fmt, rows, dropped = import_file(a.file, origin, F.load_cues(market))
        else:
            fetcher = Fetcher(origin, user_agent=cfg.get('user_agent') or DEFAULT_USER_AGENT, delay=cfg.get('delay_s', 1.0), opener=opener)
            rows, dropped, fmt = read_feed(cfg, fetcher, market=market), 0, 'online'
    except CrawlStop as e:
        print('stopped: %s' % e.reason)
        return 3
    except OSError as e:
        print('cannot read: %s' % e)
        return 2
    if not rows:
        print('no feed rows found (%s)' % (a.file or origin))
        return 1
    write_rows(rows, out)
    print('shop %s: %d fact rows (%s), %d dropped -> %s' % (a.shop, len(rows), fmt, dropped, out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
