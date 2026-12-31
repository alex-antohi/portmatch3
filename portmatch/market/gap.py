"""Market gap: per port that matters for fit, the share of products that do NOT state it, counted only where other shops of the
market do state it. Aggregate and anonymous. Data only.

  python -m portmatch.market.gap <market> [--out PATH]

Source: the shops' build outputs `<build dir>/data/products.json` (after the build and the export). Each product carries, per port
attribute, a value and a source: page / ai_read / inferred / owner (a value), missing (no value from any source), not_applicable
(the port does not exist for this product). `review_queue.json` is NOT read: it lists the same missing values as questions, but it
also holds other item kinds and its format is still changing; products.json is the complete, stable record.
"""
import argparse
import json
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import jsonschema

from portmatch import paths
from portmatch.build.ports import market_ports
from portmatch.packs import load_pack

SCHEMA_VERSION = 2            # 2: *_definition_ro, label_product_ro, spread null under MIN_SHOPS_FOR_SPREAD
MIN_SHOPS = 3                 # a market with fewer shops is not published
OTHERS_WRITE_PCT = 20         # port P counts for shop S only if one OTHER shop states P on at least this % of its products that should have P
MIN_SHOPS_PER_PORT = 3        # a port with fewer counted shops would show the exact values of single shops: it is left out
MIN_PRODUCTS_PER_ROW = 100    # a port row with fewer products that should have it is noise: it is left out
MIN_SHOPS_FOR_SPREAD = 5      # the median with fewer counted shops is the exact value of a single shop: null. Min and max are never published (null).
MIN_PRODUCTS_FOR_MEDIAN = 5   # a counted shop enters the per-shop median only with this many products that should have the port (pooled: all)
MIN_CONTRIB = 2               # a pooled count needs this many shops that add to it (else it is one shop's number)
MAX_SHARE_PCT = 85            # a pooled count where one shop gives more than this share is one shop's number: not published
HAS_VALUE = ('page', 'ai_read', 'inferred', 'owner')
SOURCE_FILE = 'data/products.json'

MISSING_DEFINITION = ('A product is missing a port when, after the build and the export, it has no value for that port from any source '
                      '(shop spec table, title, description, the shop category or page address where the market pack reads them, AI read, inference, owner answer). '
                      'Unknown stays unknown: nothing is guessed.')
FIT_DEFINITION = ('A port matters for fit when an engine rule of the market pack reads it. A product should have the port when its role '
                  'is a role that carries the port in the pack. Attributes that read one value (for example hole mm and hole range) are one port. '
                  'Optional ports (a flag that exists only when the page writes it) are not counted.')
MISSING_DEFINITION_RO = ('Unui produs îi lipsește o valoare de potrivire când, după ce citim pagina lui, nu găsim valoarea în nicio sursă: '
                         'tabelul de specificații al magazinului, titlul, descrierea, categoria magazinului sau adresa paginii (unde regulile pieței le citesc), citirea cu AI, deducția din alte valori sau răspunsul magazinului. '
                         'Ce nu știm rămâne necunoscut: nu ghicim nimic.')
FIT_DEFINITION_RO = ('O valoare contează pentru potrivire când o regulă de potrivire a acestei piețe o folosește. '
                     'Un produs ar trebui să aibă valoarea când regulile pieței o cer pentru tipul lui de produs. '
                     'Valorile care spun același lucru în forme diferite se numără o singură dată. '
                     'Valorile opționale, care există doar când pagina le scrie, nu se numără.')


class MarketGapError(Exception):
    pass


def _jload(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise MarketGapError('missing file: %s' % path)


def market_shops(market, shops_root=None):
    """ids of the shops whose shop.json names this market's pack. A shop set up for a crawl (crawl.json) with no raw rows yet
    (its dry run failed, or the shop blocks us) waits for its crawl: it is not a market shop."""
    root = shops_root or paths.SHOPS
    out = []
    for d in sorted(root.iterdir()) if root.is_dir() else []:
        f = d / 'shop.json'
        if (d / 'crawl.json').is_file() and not any((d / 'raw').glob('*.jsonl')):
            continue
        if f.is_file() and json.loads(f.read_text(encoding='utf-8')).get('pack') == market:
            out.append(d.name)
    return out


def crawl_date(shop_json):
    """YYYY-MM-DD from the structured field `crawled` (schema/shop.schema.json); None when it is absent or not a date"""
    c = shop_json.get('crawled')
    return c if isinstance(c, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', c) else None


def product_labels(pack):
    """{port key: label_product_ro}: the pack's neutral label of a port, for a page about products (label_ro speaks to a buyer)"""
    return {p['key']: p['label_product_ro'] for p in pack.get('ports') or [] if isinstance(p, dict) and p.get('key') and p.get('label_product_ro')}


def fit_ports(pack):
    """The ports that matter for fit: [{id, attrs: {attr: roles}, roles, label_ro, label_product_ro}], from the engine rules of the pack,
    optional ports left out. label_product_ro is None when the pack has none."""
    syn = pack.get('attr_synonyms') or {}
    plabels = product_labels(pack)
    optional = set(pack.get('port_optional') or [])
    labels = {p['key']: p.get('label_ro') for p in pack.get('ports') or [] if isinstance(p, dict) and p.get('key')}
    groups = {}
    for p in market_ports(pack)['ports']:
        a = p['attr']
        if a in optional:
            continue
        g = groups.setdefault((syn.get(a) or {}).get('port') or a, {})
        g.setdefault(a, set()).update(p['roles'])
    out = []
    for pid in sorted(groups):
        attrs = groups[pid]
        label = labels.get(pid) or next((labels[a] for a in sorted(attrs) if labels.get(a)), None) or pid.replace('_', ' ')
        plabel = plabels.get(pid) or next((plabels[a] for a in sorted(attrs) if plabels.get(a)), None)
        out.append({'id': pid, 'attrs': {a: sorted(r) for a, r in sorted(attrs.items())},
                    'roles': sorted(set().union(*attrs.values())), 'label_ro': label, 'label_product_ro': plabel})
    return out


def is_placeholder_label(label, key):
    """True when `label` is empty or is the key with spaces (a label nobody wrote): never published"""
    return not label or ' '.join(str(label).lower().split()) == key.replace('_', ' ').lower()


def role_label(pack, role):
    for t in pack.get('types') or []:
        if t.get('id') == '%s.%s' % (pack.get('domain'), role):
            return t.get('name_ro') or role
    return role


def shop_counts(products, ports):
    """{port id: [should_have, missing]} for one shop"""
    out = {p['id']: [0, 0] for p in ports}
    for pr in products:
        role, pv = pr.get('role'), pr.get('ports') or {}
        for p in ports:
            srcs = [(pv[a].get('source'), pv[a].get('value')) for a, roles in p['attrs'].items() if role in roles and a in pv]
            srcs = [s for s in srcs if s[0] != 'not_applicable']
            if not srcs:
                continue
            c = out[p['id']]
            c[0] += 1
            if not any(s in HAS_VALUE and v is not None for s, v in srcs):
                c[1] += 1
    return out


def pooled(per_shop):
    """Sum of {shop: count}, or None when it would show one shop's number: fewer than MIN_CONTRIB shops add to it, or one shop
    gives more than MAX_SHARE_PCT of it. A total of 0 is published (it reveals nothing). Every public file uses this rule."""
    vals = [int(v) for v in per_shop.values()]
    total = sum(vals)
    if total == 0:
        return 0
    if sum(1 for v in vals if v > 0) < MIN_CONTRIB or max(vals) * 100 > MAX_SHARE_PCT * total:
        return None
    return total


def _pct(a, b):
    return round(100.0 * a / b, 1)


def _git_short():
    try:
        r = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=str(paths.ROOT), capture_output=True, text=True, timeout=20)
        return r.stdout.strip() or 'unknown'
    except Exception:
        return 'unknown'


def market_gap(market, shops=None, build_root=None, shops_root=None):
    """The market-gap data of a market (pure: reads files, returns a dict). `shops`: shop ids (default: every shop of the market);
    `build_root`: folder holding <shop>/data/products.json (default: paths.build_dir); `shops_root`: folder holding <shop>/shop.json."""
    pack = load_pack(market)
    sroot = Path(shops_root) if shops_root else paths.SHOPS
    ids = list(shops) if shops is not None else market_shops(market, sroot)
    bdir = (lambda s: Path(build_root) / s) if build_root else paths.build_dir
    ports = fit_ports(pack)
    method = {'shop_count': len(ids), 'crawl_date_first': None, 'crawl_date_last': None,
              'missing_definition': MISSING_DEFINITION, 'fit_definition': FIT_DEFINITION,
              'missing_definition_ro': MISSING_DEFINITION_RO, 'fit_definition_ro': FIT_DEFINITION_RO,
              'others_write_threshold_pct': OTHERS_WRITE_PCT, 'min_shops_per_port': MIN_SHOPS_PER_PORT,
              'min_shops_for_spread': MIN_SHOPS_FOR_SPREAD,
              'data_source': 'product records of each shop after the build and the export (%s); the review queue is not used' % SOURCE_FILE,
              'build_commit': _git_short(), 'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
              'notes': ['Percentages are shares of products that should have the port; each shop counts once in the median.',
                        'A shop enters the median of a port only with %d or more products that should have the port; the pooled share counts every counted shop.' % MIN_PRODUCTS_FOR_MEDIAN,
                        'The median is given only when %d or more such shops are counted for the port; with fewer it would be the value of a single shop (null). Min and max are not published.' % MIN_SHOPS_FOR_SPREAD,
                        'A port is listed only when %d or more shops are counted and %d or more products should have it.' % (MIN_SHOPS_PER_PORT, MIN_PRODUCTS_PER_ROW),
                        'A shop counts for a port only when at least one other shop states the port on %d%% or more of its products that should have it.' % OTHERS_WRITE_PCT,
                        'A port is left out when one shop gives more than %d%% of its products that should have it or of its missing products, or fewer than %d shops add to either count (the row would show one shop).' % (MAX_SHARE_PCT, MIN_CONTRIB),
                        'Aggregate only: no shop, domain, product or price is named.']}
    out = {'schema_version': SCHEMA_VERSION, 'market': market, 'market_name_ro': pack.get('name_ro') or market, 'publishable': False,
           'reason': None, 'headline': None, 'ports': [], 'method': method}
    if len(ids) < MIN_SHOPS:
        out['reason'] = 'fewer than %d shops in the market (%d): not publishable' % (MIN_SHOPS, len(ids))
        jsonschema.validate(out, _jload(paths.SCHEMA / 'market_gap.schema.json'))
        return out
    dates = sorted(d for d in (crawl_date(_jload(sroot / s / 'shop.json')) for s in ids) if d)
    if dates:
        method['crawl_date_first'], method['crawl_date_last'] = dates[0], dates[-1]
    counts = {s: shop_counts(_jload(bdir(s) / 'data' / 'products.json')['products'], ports) for s in ids}
    rows, tot_pairs, tot_missing = [], 0, 0
    for p in ports:
        pid = p['id']
        share = {s: counts[s][pid][1] / counts[s][pid][0] for s in ids if counts[s][pid][0]}   # missing share per shop
        counted = [s for s in share if any((1 - share[o]) * 100 >= OTHERS_WRITE_PCT for o in share if o != s)]
        if len(counted) < MIN_SHOPS_PER_PORT or is_placeholder_label(p['label_ro'], pid):
            continue
        n = pooled({s: counts[s][pid][0] for s in counted})
        miss = pooled({s: counts[s][pid][1] for s in counted})
        if n is None or miss is None or n < MIN_PRODUCTS_PER_ROW:   # one shop's number, or noise: the row is left out
            continue
        sh = [100.0 * share[s] for s in counted if counts[s][pid][0] >= MIN_PRODUCTS_FOR_MEDIAN]
        spread = len(sh) >= MIN_SHOPS_FOR_SPREAD
        rows.append({'id': pid, 'label_ro': p['label_ro'], 'label_product_ro': p['label_product_ro'],
                     'roles': [{'id': r, 'label_ro': role_label(pack, r)} for r in p['roles']],
                     'shops_counted': len(counted), 'products_should_have': n, 'products_missing': miss,
                     'missing_pct_pooled': _pct(miss, n),
                     'missing_pct_median': round(statistics.median(sh), 1) if spread else None
                     })
        tot_pairs += n
        tot_missing += miss
    rows.sort(key=lambda r: (-r['missing_pct_pooled'], r['id']))
    out['ports'] = rows
    out['headline'] = {'pairs_total': tot_pairs, 'pairs_missing': tot_missing, 'missing_pct': _pct(tot_missing, tot_pairs) if tot_pairs else 0.0,
                       'ports_listed': len(rows)}
    out['publishable'] = bool(rows)
    if not rows:
        out['reason'] = 'no port is stated by enough shops'
    jsonschema.validate(out, _jload(paths.SCHEMA / 'market_gap.schema.json'))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.market.gap')
    ap.add_argument('market')
    ap.add_argument('--out', help='default: public/<market>/market_gap.json')
    a = ap.parse_args(argv)
    try:
        d = market_gap(a.market)
    except Exception as e:
        print('market_gap failed: %s' % e, file=sys.stderr)
        return 1
    if not d['publishable']:
        print('NOT publishable: %s' % d['reason'], file=sys.stderr)
        return 2
    from portmatch.market import common     # late import: common imports this module
    out = common.write_public(a.market, 'market_gap', d, a.out)     # stable file: unchanged content keeps the old bytes
    h, m = d['headline'], d['method']
    print('market %s: %d shops, crawled %s .. %s' % (a.market, m['shop_count'], m['crawl_date_first'], m['crawl_date_last']))
    print('headline: %.1f%% of %d fit-relevant (product, port) pairs are missing (%d ports listed)' % (h['missing_pct'], h['pairs_total'], h['ports_listed']))
    print('written: %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
