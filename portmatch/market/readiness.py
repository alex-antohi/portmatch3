"""Feed readiness: how many product pages carry product markup in the server HTML, and does any page give a fit value as a
structured property. Aggregate and anonymous. Yes/no per page only: no price value is read into the file.

  python -m portmatch.market.readiness <market> [--out PATH]

Source: the newest crawl folder of each shop. The one reader is `product_pages`: it reads the FACT ROWS of the crawl,
`store/crawl/<shop>/<YYYY-MM-DD>/facts.jsonl` (schema/fact_row.schema.json, the `page` block: yes/no markup flags and the names of
additionalProperty entries; no page text). There is no fallback: a crawl folder without `facts.jsonl` is an error.
Default output: `paths.public_dir(market)/feed_readiness.json`. Market-generic: the fit ports and their words come from the pack (`gap.fit_ports`, `attr_synonyms`). Privacy rules: `portmatch.market.common`.
"""
import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from portmatch import paths
from portmatch.extract import page_facts
from portmatch.market import common

SCHEMA_VERSION = 1
NAME = 'feed_readiness'
MIN_PAGES_PER_SHOP = 100
FIELD_ORDER = ('has_product_markup', 'has_product_jsonld', 'has_product_microdata') + tuple(page_facts.READINESS_FIELDS)
FACT_ROWS = 'facts.jsonl'           # fact rows of a crawl (portmatch.extract.crawl.FACT_ROWS)
_DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')

FIT_PROPERTY_DEFINITION = ('A product page counts when a JSON-LD Product lists an additionalProperty whose name (or propertyID) holds a word of a '
                           'fit port of the rule pack: the port id, its label or a synonym key. Microdata gives property names only, not '
                           'their text, so it is not counted here. A generic word of the pack (for example a diameter) can match a property '
                           'that is not a fit value. The value of the property is never read.')


def _norm(s):
    s = unicodedata.normalize('NFKD', str(s).casefold())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s).split())


def fit_words(ctx):
    """normalized words (port id, attrs, label, synonym keys) of the fit ports of the pack"""
    syn = ctx['pack'].get('attr_synonyms') or {}
    words = set()
    for p in ctx['ports']:
        for w in [p['id'], p['label_ro']] + list(p['attrs']):
            words.add(_norm(w))
        for a in p['attrs']:
            words.update(_norm(k) for k in (syn.get(a) or {}).get('keys') or [])
    words.discard('')
    return sorted(words)


def has_fit_property(names, patterns):
    """True when a property name of the page (`markup.fit_property_names`) names a fit port. Yes/no only: no value is read."""
    return any(p.search(_norm(v)) for v in names or [] for p in patterns if isinstance(v, str))


def _newest_crawl(shop, crawl_root, crawl_ids):
    """crawl id (folder name) of the shop, or None when it has no crawl folder"""
    if crawl_ids and shop in crawl_ids:
        return crawl_ids[shop] if (Path(crawl_root) / shop / crawl_ids[shop]).is_dir() else None
    base = Path(crawl_root) / shop
    ids = sorted(d.name for d in base.iterdir() if d.is_dir() and _DATE.match(d.name)) if base.is_dir() else []
    return ids[-1] if ids else None


def _jsonl(path):
    with Path(path).open(encoding='utf-8') as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def product_pages(crawl_folder):
    """Product pages of one crawl folder -> list of {'key', 'markup', 'related', 'related_blocks_found'} (the `page` block of a fact row).
    Reads `facts.jsonl` only; rows without a `page` block are skipped. No `facts.jsonl` -> MarketDataError."""
    f = Path(crawl_folder) / FACT_ROWS
    if not f.is_file():
        raise common.MarketDataError('missing file: %s' % f)
    return [r['page'] for r in _jsonl(f) if isinstance(r.get('page'), dict)]


def _shop_numbers(folder, patterns):
    n = Counter()
    for rec in product_pages(folder):
        m = rec['markup']
        n['pages_total'] += 1
        n['has_product_markup'] += m['has_product_jsonld'] or m['has_product_microdata']
        for k in FIELD_ORDER[1:]:
            n[k] += bool(m[k])
        n['fit_value_as_property'] += has_fit_property(m['fit_property_names'], patterns)
    return n


def feed_readiness(market, shops=None, crawl_root=None, shops_root=None, crawl_ids=None, min_pages=MIN_PAGES_PER_SHOP):
    """The feed-readiness data of a market (pure: reads files, returns a schema-checked dict).
    `min_pages` exists for dry checks only; a published file always uses MIN_PAGES_PER_SHOP (the CLI never changes it)."""
    ctx = common.load_market(market, shops, None, shops_root)
    croot = Path(crawl_root) if crawl_root else paths.CRAWL
    chosen = {s: _newest_crawl(s, croot, crawl_ids) for s in ctx['ids']}
    dates = sorted(c for c in chosen.values() if c)
    ctx['crawl_date_first'] = dates[0] if dates else None
    ctx['crawl_date_last'] = dates[-1] if dates else None
    method = common.method_base(ctx, 'the newest crawl of each shop: fact rows, product pages only (JSON-LD and microdata flags from the server HTML)', [
        'In the server HTML: markup added by a script after the page loads is not seen.',
        'A sample crawl (a cap per category) weighs less than a full one.',
        'Yes/no per page only; no price value is read into this file.',
        'A shop counts only with %d or more product pages; a smaller crawl is a dry run and is not published.' % min_pages])
    method['min_pages_per_shop'] = min_pages
    method['fit_property_definition'] = FIT_PROPERTY_DEFINITION
    doc = common.base_doc(ctx, SCHEMA_VERSION, method)
    doc['headline'] = None
    doc['fields'] = None
    doc['fit_value_as_property'] = None
    reason = common.too_few_shops(ctx)
    if not reason and any(c is None for c in chosen.values()):
        reason = 'a shop of the market has no crawl'
    patterns = [re.compile(r'(?<![a-z0-9])%s(?![a-z0-9])' % re.escape(w)) for w in fit_words(ctx)]
    per = {}
    if not reason:
        for s in ctx['ids']:
            per[s] = _shop_numbers(croot / s / chosen[s], patterns)
            if per[s]['pages_total'] < min_pages:
                reason = 'a crawl is too small (fewer than %d product pages)' % min_pages
                break
    if reason:
        doc['reason'] = reason
        common.validate(doc, NAME)
        return doc

    def pool(key):
        return common.pooled({s: per[s][key] for s in per})
    total = pool('pages_total')
    mk = pool('has_product_markup')
    doc['headline'] = {'pages_total': total, 'pages_with_markup': mk, 'markup_pct': common.pct(mk, total)}
    doc['fields'] = []
    for k in FIELD_ORDER:
        c = mk if k == 'has_product_markup' else pool(k)
        doc['fields'].append({'id': k, 'pages': c, 'pct': common.pct(c, total)})
    c = pool('fit_value_as_property')
    doc['fit_value_as_property'] = {'pages': c, 'pct': common.pct(c, total)}
    doc['publishable'] = True
    common.validate(doc, NAME)
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.market.readiness')
    ap.add_argument('market')
    ap.add_argument('--out', help='default: public/<market>/feed_readiness.json (paths.public_dir)')
    a = ap.parse_args(argv)
    try:
        d = feed_readiness(a.market)
    except Exception as e:
        print('feed_readiness failed: %s' % e, file=sys.stderr)
        return 1
    if not d['publishable']:
        print('NOT publishable: %s' % d['reason'], file=sys.stderr)
        return 2
    out = common.write_public(a.market, NAME, d, a.out or paths.public_dir(a.market) / ('%s.json' % NAME))
    h, m = d['headline'], d['method']
    print('market %s: %d shops, crawled %s .. %s' % (a.market, m['shop_count'], m['crawl_date_first'], m['crawl_date_last']))
    print('product pages %s, with product markup %s (%s%%)' % (h['pages_total'], h['pages_with_markup'], h['markup_pct']))
    print('written: %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
