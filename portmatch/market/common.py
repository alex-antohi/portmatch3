"""Shared helpers for the public market files (market_gap, fit_funnel, feed_readiness, index). Market-generic; reads build outputs only.

Privacy rules every public file keeps (docs/MARKET_DATA_DESIGN.md):
- a market needs MIN_SHOPS shops or more;
- counts are pooled over shops; a pooled count is published only when MIN_CONTRIB shops or more add to it and no shop gives more
  than MAX_SHARE_PCT of it (`pooled` returns None otherwise);
- the median needs SPREAD_MIN_SHOPS shops or more; min and max are never published (they are the value of one shop);
- a per-port row needs MIN_SHOPS_PER_ROW shops or more and a base of MIN_PRODUCTS_PER_ROW products or more;
- when a count is hidden, a second count of the same sum is hidden too (`hide_derivable`), so it cannot be computed by subtraction;
- a label that is the key with spaces is a placeholder and is never published (`is_placeholder_label`).
"""
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import jsonschema

from portmatch import paths
from portmatch.build import views
from portmatch.market import gap
from portmatch.packs import load_pack

MIN_SHOPS = gap.MIN_SHOPS
MIN_CONTRIB = 2
MAX_SHARE_PCT = 85
SPREAD_MIN_SHOPS = 5
MIN_SHOPS_PER_ROW = gap.MIN_SHOPS_PER_PORT
MIN_PRODUCTS_PER_ROW = gap.MIN_PRODUCTS_PER_ROW
is_placeholder_label = gap.is_placeholder_label


class MarketDataError(Exception):
    pass


def jload(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise MarketDataError('missing file: %s' % path)


def load_market(market, shops=None, build_root=None, shops_root=None):
    """{market, pack, ids, bdir, ports, crawl_date_first, crawl_date_last}. `bdir(shop)` is the shop's build folder."""
    pack = load_pack(market)
    sroot = Path(shops_root) if shops_root else paths.SHOPS
    ids = list(shops) if shops is not None else gap.market_shops(market, sroot)
    bdir = (lambda s: Path(build_root) / s) if build_root else paths.build_dir
    dates = sorted(d for d in (gap.crawl_date(jload(sroot / s / 'shop.json')) for s in ids) if d)
    return {'market': market, 'pack': pack, 'ids': ids, 'bdir': bdir, 'ports': gap.fit_ports(pack),
            'crawl_date_first': dates[0] if dates else None, 'crawl_date_last': dates[-1] if dates else None}


def _git_short():
    try:
        r = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=str(paths.ROOT), capture_output=True, text=True, timeout=20)
        return r.stdout.strip() or 'unknown'
    except Exception:
        return 'unknown'


def method_base(ctx, data_source, notes=()):
    """The method fields every public file shares; the caller adds its own definitions."""
    return {'shop_count': len(ctx['ids']), 'crawl_date_first': ctx['crawl_date_first'], 'crawl_date_last': ctx['crawl_date_last'],
            'min_shops': MIN_SHOPS, 'min_contributing_shops': MIN_CONTRIB, 'max_shop_share_pct': MAX_SHARE_PCT,
            'spread_min_shops': SPREAD_MIN_SHOPS, 'data_source': data_source, 'build_commit': _git_short(),
            'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'notes': ['Aggregate only: no shop, domain, product or price is named.',
                      'A count is shown only when %d or more shops add to it and no shop gives more than %d%% of it.' % (MIN_CONTRIB, MAX_SHARE_PCT)]
            + list(notes)}


def base_doc(ctx, schema_version, method):
    """The top fields every public file shares. Not publishable until the caller says so."""
    return {'schema_version': schema_version, 'market': ctx['market'], 'market_name_ro': ctx['pack'].get('name_ro') or ctx['market'],
            'publishable': False, 'reason': None, 'method': method}


def too_few_shops(ctx):
    """the reason text when the market has too few shops, else None"""
    n = len(ctx['ids'])
    return 'fewer than %d shops in the market (%d): not publishable' % (MIN_SHOPS, n) if n < MIN_SHOPS else None


def pooled(per_shop):
    """Sum of {shop: count}, or None when it would show one shop's number: fewer than MIN_CONTRIB shops add to it, or one shop
    gives more than MAX_SHARE_PCT of it. A total of 0 is published (it reveals nothing)."""
    vals = [int(v) for v in per_shop.values()]
    total = sum(vals)
    if total == 0:
        return 0
    if sum(1 for v in vals if v > 0) < MIN_CONTRIB or max(vals) * 100 > MAX_SHARE_PCT * total:
        return None
    return total


def hide_derivable(values, identities):
    """`values`: {name: count or None (hidden)}. `identities`: [(total name, [part names])]: total = sum of parts.
    When exactly one member of an identity is hidden it can be computed by subtraction, so the smallest visible member is hidden too.
    Repeats until no identity has exactly one hidden member. Returns a new dict."""
    out = dict(values)
    changed = True
    while changed:
        changed = False
        for total, parts in identities:
            names = [n for n in [total] + list(parts) if n in out]
            hidden = [n for n in names if out[n] is None]
            if len(hidden) == 1:
                visible = [n for n in names if out[n] is not None]
                if visible:
                    out[min(visible, key=lambda n: (out[n], n))] = None
                    changed = True
    return out


def pct(a, b):
    """a / b in percent, 1 decimal; None when either is None or b is 0"""
    if a is None or b in (None, 0):
        return None
    return round(100.0 * a / b, 1)


def read_matches(build_dir):
    """(reference buyer count, matches list) of one shop: the matches view (build/views.py)"""
    if not (Path(build_dir) / 'data' / 'products.json').exists():
        raise MarketDataError('not a build folder: %s' % build_dir)
    d = views.matches(build_dir)
    return len(d.get('buyers') or []), d.get('matches') or []


def validate(doc, name):
    jsonschema.validate(doc, jload(paths.SCHEMA / ('%s.schema.json' % name)))


STAMPS = ('generated_at', 'build_commit')


def _stable(doc):
    """`doc` without the stamp fields (top level and `method`)"""
    d = {k: v for k, v in doc.items() if k not in STAMPS}
    if isinstance(d.get('method'), dict):
        d['method'] = {k: v for k, v in d['method'].items() if k not in STAMPS}
    return d


def write_public(market, name, doc, out=None):
    """Check `doc` against schema/<name>.schema.json, then write it (LF, UTF-8). Default path: public/<market>/<name>.json.
    Stable files: an existing file is left as it is when only `generated_at` and `build_commit` differ."""
    validate(doc, name)
    p = Path(out) if out else paths.public_dir(market) / ('%s.json' % name)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.is_file():
        try:
            if _stable(json.loads(p.read_text(encoding='utf-8'))) == _stable(doc):
                return p
        except ValueError:
            pass
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return p
