"""The index of a market's public files: public/<market>/index.json says which known files exist, their schema version,
whether they are publishable and when they were made. The site reads it to learn which files exist; it opens only names it knows.

  python -m portmatch.market.index <market> [--dir PATH]

Run it after the makers (portmatch.market.gap, .funnel, .readiness). Each listed file is checked against its schema first.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from portmatch import paths
from portmatch.market import common

KNOWN = ('market_gap', 'fit_funnel', 'feed_readiness')     # the only names the index may list (and the site may open)


def market_index(market, public_dir=None):
    """The index dict of one market (pure: reads the files in `public_dir`, default public/<market>/)."""
    d = Path(public_dir) if public_dir else paths.public_dir(market)
    files = []
    for name in KNOWN:
        f = d / ('%s.json' % name)
        if not f.is_file():
            continue
        doc = common.jload(f)
        common.validate(doc, name)
        if doc.get('market') != market:
            raise common.MarketDataError('%s names market %r, not %r' % (f.name, doc.get('market'), market))
        files.append({'name': name, 'file': f.name, 'schema_version': doc['schema_version'], 'publishable': bool(doc.get('publishable')),
                      'generated_at': (doc.get('method') or {}).get('generated_at')})
    out = {'schema_version': 1, 'market': market, 'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'files': files}
    common.validate(out, 'public_index')
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.market.index')
    ap.add_argument('market')
    ap.add_argument('--dir', help='default: public/<market>/')
    a = ap.parse_args(argv)
    d = Path(a.dir) if a.dir else paths.public_dir(a.market)
    try:
        idx = market_index(a.market, d)
    except Exception as e:
        print('market index failed: %s' % e, file=sys.stderr)
        return 1
    out = common.write_public(a.market, 'public_index', idx, out=d / 'index.json')
    pub = [f['name'] for f in idx['files'] if f['publishable']]
    print('market %s: %d files, publishable: %s' % (a.market, len(idx['files']), ', '.join(pub) or 'none'))
    print('written: %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
