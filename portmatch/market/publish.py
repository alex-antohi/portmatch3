"""Publish the public files of a market from the current cached build of each of its shops.

    python -m portmatch.market.publish <market>

Builds live in the build cache (store/cache/build/<shop>/<key>/<shop>), not in store/shops/. This tool builds or reuses each shop
of the market (build.cache.cached_build), copies the builds into one folder, then writes market_gap, fit_funnel, value_sources, feed_readiness
(shops whose newest crawl has a facts.jsonl) and index into public/<market>/. A file that is not publishable is not written,
and an older copy of it is removed: a public folder never shows a number that the current code refuses.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

from portmatch import paths
from portmatch.build import cache
from portmatch.market import common, funnel, gap, index, readiness, sources


def gather_builds(shops, root):
    """the current cached build of every shop -> <root>/<shop> (a fresh copy)"""
    root = Path(root)
    for s in shops:
        if (root / s).exists():
            shutil.rmtree(root / s)
        cache.copy_build(s, root, src=cache.cached_build(s))
    return root


def readiness_shops(shops, crawl_root=None):
    """shops whose newest crawl folder has fact rows (old crawls without facts.jsonl cannot be read)"""
    croot = Path(crawl_root or paths.CRAWL)
    out = []
    for s in shops:
        c = readiness._newest_crawl(s, croot, None)
        if c and (croot / s / c / readiness.FACT_ROWS).is_file():
            out.append(s)
    return out


def _put(market, name, doc, reason=''):
    """write a publishable doc; else remove the old file and say why"""
    if doc and doc['publishable']:
        return str(common.write_public(market, name, doc))
    (paths.public_dir(market) / (name + '.json')).unlink(missing_ok=True)
    return 'not publishable: %s' % (doc['reason'] if doc else reason)


def publish(market, work=None):
    """write the public files of `market`; returns {name: path or 'not publishable: <reason>'}"""
    shops = gap.market_shops(market)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        root = gather_builds(shops, tmp)
        out = {}
        for name, doc in (('market_gap', gap.market_gap(market, build_root=root)), ('fit_funnel', funnel.fit_funnel(market, build_root=root)),
                          ('value_sources', sources.value_sources(market, build_root=root))):
            out[name] = _put(market, name, doc)
    rs = readiness_shops(shops)
    doc = readiness.feed_readiness(market, shops=rs) if rs else None
    out['feed_readiness'] = _put(market, 'feed_readiness', doc, 'no shop has fact rows in its crawl')
    d = paths.public_dir(market)
    out['index'] = str(common.write_public(market, 'public_index', index.market_index(market, d), out=d / 'index.json'))
    out['shops'] = len(shops)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.market.publish')
    ap.add_argument('market')
    a = ap.parse_args(argv)
    try:
        r = publish(a.market)
    except Exception as e:
        print('publish failed: %s' % e, file=sys.stderr)
        return 1
    print('market %s: %d shops' % (a.market, r.pop('shops')))
    for k, v in r.items():
        print('%s: %s' % (k, v))
    return 0


if __name__ == '__main__':
    sys.exit(main())
