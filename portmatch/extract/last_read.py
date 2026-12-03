"""last_read: when each product page of a shop was last read (docs/DATA_KEEP_DESIGN.md, Part C).

File: shops/<id>/last_read.json (schema/last_read.schema.json), written by portmatch.extract.crawl and by the
migration parser (portmatch.extract.rows --facts). Keys are product keys (portmatch.ids.key of the url).

A product needs a recrawl (`stale`) when its sitemap <lastmod> is later than its last read, or when the last read is
older than `max_age_days` (crawl.json, default 30). A 304 answer to a conditional GET keeps it fresh.
Products that left the sitemap, redirect to a category or answer 404 / 410 move to `gone`.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jsonschema import Draft202012Validator

from portmatch import paths
from portmatch.ids import key

DEFAULT_MAX_AGE_DAYS = 30
_VALIDATOR = None


def _validator():
    global _VALIDATOR
    if _VALIDATOR is None:
        _VALIDATOR = Draft202012Validator(json.loads((paths.SCHEMA / 'last_read.schema.json').read_text(encoding='utf-8')))
    return _VALIDATOR


def empty(shop):
    return {'format': 1, 'shop': shop, 'last_full_crawl': None, 'products': {}, 'not_products': {}, 'gone': {}}


def load(path, shop):
    """the file, or an empty one when it does not exist"""
    p = Path(path)
    data = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else empty(shop)
    data.setdefault('not_products', {})
    return data


def save(data, path):
    """validate, sort the keys (a stable file) and write"""
    data = dict(data, products=dict(sorted(data['products'].items())), not_products=dict(sorted(data.get('not_products', {}).items())),
                gone=dict(sorted(data['gone'].items())))
    errors = sorted(_validator().iter_errors(data), key=lambda e: list(e.path))
    if errors:
        e = errors[0]
        raise ValueError('last_read.json: %s (at %s)' % (e.message, '/'.join(str(p) for p in e.path) or '.'))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_bytes((json.dumps(data, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    tmp.replace(p)
    return data


def record(data, url, last_read, status, fact_sha256=None, etag=None, last_modified=None, sitemap_lastmod=None):
    """one read of a product page; the product leaves `gone` when it was there"""
    k = key(url)
    old = data['products'].get(k) or {}
    data['products'][k] = {'url': url, 'last_read': last_read, 'status': int(status), 'fact_sha256': fact_sha256,
                           'etag': etag or None, 'last_modified': last_modified or None,
                           'sitemap_lastmod': sitemap_lastmod or old.get('sitemap_lastmod')}
    data['gone'].pop(k, None)
    data.setdefault('not_products', {}).pop(k, None)


def note_other(data, url, last_read):
    """a candidate URL that was read and is not a product page"""
    k = key(url)
    data['products'].pop(k, None)
    data['gone'].pop(k, None)
    data.setdefault('not_products', {})[k] = {'url': url, 'last_read': last_read}


def mark_gone(data, url, day, why):
    """the product left the shop (why: 'left the sitemap', 'redirect to a category', 'HTTP 404', 'HTTP 410')"""
    k = key(url)
    data['products'].pop(k, None)
    data.setdefault('not_products', {}).pop(k, None)
    if k not in data['gone']:
        data['gone'][k] = {'url': url, 'gone_since': day, 'why': why}


def parse_time(text):
    """an ISO date or date-time (a sitemap <lastmod>, a last_read) -> aware UTC datetime; None when unreadable"""
    s = str(text or '').strip()
    if not s:
        return None
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        s += 'T00:00:00+00:00'
    try:
        dt = datetime.fromisoformat(s.replace('Z', '+00:00'))
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def stale_reason(entry, sitemap_lastmod, now, max_age_days=DEFAULT_MAX_AGE_DAYS):
    """why a known product needs a recrawl ('sitemap lastmod is newer', 'older than N days'), or None when it is fresh"""
    read = parse_time(entry.get('last_read'))
    if read is None:
        return 'no last read'
    lm = parse_time(sitemap_lastmod)
    if lm is not None and lm > read:
        return 'sitemap lastmod is newer'
    if now - read > timedelta(days=max_age_days):
        return 'older than %d days' % max_age_days
    return None


def classify(data, sitemap, now, max_age_days=DEFAULT_MAX_AGE_DAYS):
    """sitemap = {product url: lastmod or None} -> {'new': [url], 'stale': [(url, why)], 'fresh': [url], 'gone': [url]}.
    new = not known (a product back from `gone` is new; a known non-product page is not new); gone = in products, not in the sitemap."""
    out = {'new': [], 'stale': [], 'fresh': [], 'gone': []}
    seen = set()
    for url, lm in sitemap.items():
        k = key(url)
        if k in seen:
            continue
        seen.add(k)
        ent = data['products'].get(k) or data.get('not_products', {}).get(k)
        if ent is None:
            out['new'].append(url)
            continue
        why = stale_reason(ent, lm, now, max_age_days)
        if why:
            out['stale'].append((url, why))
        else:
            out['fresh'].append(url)
    out['gone'] = [e['url'] for k, e in data['products'].items() if k not in seen]
    return out
