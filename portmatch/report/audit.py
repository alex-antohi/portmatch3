#!/usr/bin/env python3
"""Free audit of a NEW shop: sample crawl -> fact rows in raw/ -> build -> owner report. One command.

  python -m portmatch.report.audit <shop> --origin https://host --market craft [--sitemap /sitemap.xml] [--sample 50] [--out DIR]
  python -m portmatch.report.audit <shop> [--sample 50]          (shop folder already has shop.json and crawl.json)

Steps:
  1. a shop folder with no shop.json gets shop.json (schema/shop.schema.json) and a default crawl.json (schema/shop_crawl.schema.json):
     strategy sitemap_all, a page is a product only with a JSON-LD Product, 1 s delay;
  2. crawl: feed first, else a seeded sample of N sitemap URLs (default 50);
  3. the crawl's fact rows become shops/<shop>/raw/products.jsonl;
  4. build (build cache: build + export) and the owner report (portmatch.report.owner): a first report WITHOUT AI answers;
     the AI steps that follow (portmatch next <id>, answer the jobs, report again): docs/HANDOFF.md «Free audit of a new shop».
An old shop (raw/ already has rows) is refused: old shops are never crawled or parsed again (AGENTS.md).
A sample of sitemap URLs may hold category or blog pages: they are fetched, fail the product test, and are not rows.
"""
import argparse, json, shutil, sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import jsonschema

from portmatch import paths
from portmatch.extract import crawl as C
from portmatch.report import owner

DEFAULT_SAMPLE = 50
EXIT_OK, EXIT_USAGE, EXIT_CRAWL, EXIT_NO_ROWS, EXIT_BUILD = 0, 2, 3, 4, 5


class AuditError(Exception):
    def __init__(self, msg, code=EXIT_USAGE):
        super().__init__(msg)
        self.code = code


def _schema(name):
    return json.loads((paths.SCHEMA / name).read_text(encoding='utf-8'))


def _write_json(path, obj, schema):
    jsonschema.validate(obj, _schema(schema))
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


def new_shop(shop, origin, market, sitemap='/sitemap.xml', today=None):
    """shop.json + default crawl.json for a shop that has none. AuditError when the origin is not http(s)://host"""
    u = urlsplit(origin or '')
    if u.scheme not in ('http', 'https') or not u.netloc or u.path not in ('', '/'):
        raise AuditError('origin must be https://host, got %r' % origin)
    if not market or not paths.pack_dir(market).is_dir():
        raise AuditError('no pack for market %r' % market)
    origin = '%s://%s' % (u.scheme, u.netloc.lower())
    d = paths.shop_dir(shop)
    d.mkdir(parents=True, exist_ok=True)
    day = (today or date.today()).isoformat()
    _write_json(d / 'shop.json', {'domain': u.netloc.lower(), 'name': u.netloc.lower(), 'origin': origin, 'url_base': origin + '/', 'currency': 'RON',
                                  'pack': market, 'crawled': day, 'note': 'Free audit sample, made by portmatch.report.audit on %s.' % day}, 'shop.schema.json')
    _write_json(d / 'crawl.json', {'format': 1, 'strategy': 'sitemap_all', 'sitemap': sitemap, 'product_test': 'jsonld_product', 'delay_s': 1.0,
                                   'user_agent': None, 'cap': None, 'follow_pages': False, 'related_selectors': None, 'facet_selectors': None,
                                   'notes': ['Default config of portmatch.report.audit (%s): every sitemap URL is a candidate; JSON-LD Product decides.' % day],
                                   'todo_dry_run': []}, 'shop_crawl.schema.json')


def audit(shop, origin=None, market=None, sitemap='/sitemap.xml', sample=DEFAULT_SAMPLE, out=None, crawl_kw=None):
    """run the free audit of one new shop; returns a summary dict. AuditError (with .code) on a stop."""
    d = paths.shop_dir(shop)
    raw = d / 'raw'
    if raw.is_dir() and any(raw.glob('*.jsonl')):
        raise AuditError('%s already has raw rows: an old shop is never crawled again' % shop)
    if not (d / 'shop.json').is_file():
        if not origin:
            raise AuditError('new shop %s: give --origin and --market' % shop)
        new_shop(shop, origin, market, sitemap)
    if sample < 1:
        raise AuditError('sample must be 1 or more')
    s = C.crawl(shop, sample=sample, full_under=0, **(crawl_kw or {}))     # a quick sample even of a small shop
    if s['exit'] != C.EXIT_OK:
        raise AuditError('crawl stopped: %s' % ((s.get('stop') or {}).get('reason') or 'exit %s' % s['exit']), EXIT_CRAWL)
    facts = Path(s['dir']) / C.FACT_ROWS
    if not facts.is_file() or not facts.stat().st_size:
        raise AuditError('crawl found no product rows (%d requests)' % s['requests'], EXIT_NO_ROWS)
    raw.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(facts, raw / 'products.jsonl')
    from portmatch.build.cache import cached_build
    try:
        build_dir = cached_build(shop)
    except Exception as e:      # a build error of a new shop's rows: report it, keep the rows
        raise AuditError('build failed: %s' % str(e)[:300], EXIT_BUILD)
    out = Path(out) if out else owner.out_dir(shop)
    r = owner.write_report(shop, build_dir, out)
    return {'shop': shop, 'feed': s['feed'], 'requests': s['requests'], 'fact_rows': s['fact_rows'], 'products_read': r['products_read'],
            'gaps': len(r['gaps']), 'questions': len(r['questions']), 'fixes': len(r['fix_list']), 'report': str(out / 'report.html')}


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.report.audit', description=__doc__.split('\n')[0])
    ap.add_argument('shop')
    ap.add_argument('--origin', help='https://host of a new shop')
    ap.add_argument('--market', help='pack of a new shop (craft, network)')
    ap.add_argument('--sitemap', default='/sitemap.xml', help='sitemap path of a new shop (default /sitemap.xml)')
    ap.add_argument('--sample', type=int, default=DEFAULT_SAMPLE, help='products to read (default %d)' % DEFAULT_SAMPLE)
    ap.add_argument('--out', help='report folder (default store/report/<shop>)')
    a = ap.parse_args(argv)
    try:
        r = audit(a.shop, a.origin, a.market, a.sitemap, a.sample, a.out)
    except AuditError as e:
        print('audit %s: %s' % (a.shop, e))
        return e.code
    print('audit %s: %s, %d requests, %d rows, %d products in the build' % (
        r['shop'], 'feed' if r['feed'] else 'pages', r['requests'], r['fact_rows'], r['products_read']))
    print('gap rows: %d | question groups: %d | fixes: %d' % (r['gaps'], r['questions'], r['fixes']))
    print('report: %s' % r['report'])
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
