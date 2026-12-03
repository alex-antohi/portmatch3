"""Fit funnel: how many products can be checked for fit, how many have no value, how many get an answer. Aggregate and anonymous.

  python -m portmatch.market.funnel <market> [--out PATH]

Source: each shop's build outputs `data/products.json` (role, port source and value) and the matches view (verdicts, `build/views.py`).
Market-generic: the fit ports come from the pack through `gap.fit_ports`. Privacy rules: see `portmatch.market.common`.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

from portmatch.market import common, gap

SCHEMA_VERSION = 1
NAME = 'fit_funnel'
ROLE_UNKNOWN = 'uncertain'
FUNNEL_SUMS = [('products_total', ['products_role_unknown', 'products_no_fit_port', 'products_checkable'])]    # published counts that add up
CHECK_SUMS = [('decided', ['fits', 'warn', 'block'])]
ANSWER_VERDICTS = ('fits', 'warn', 'block')     # `unknown` is never counted: it mixes "not related" with "missing"

CHECKABLE_DEFINITION = ('A product is checkable when its role carries one or more fit ports of the rule pack and the port is not '
                        'marked not applicable for it. A product with an unknown role, or a role that carries no fit port, is not checkable.')
NO_VALUE_DEFINITION = ('A checkable product has no value when none of its fit ports has a value from any source (page, AI read, inference, '
                       'owner). It has all values when every fit port that applies has a value.')
ANSWER_DEFINITION = ('A product has an answer when it has a value for at least one fit port and at least one reference buyer case gives it '
                     'a verdict fits, warn or block. Verdict counts cover only products with a value.')


def _product_state(pr, ports):
    """(kind, has_some, has_all) of one product. kind: 'role_unknown' | 'no_fit_port' | 'checkable'"""
    if pr.get('role') == ROLE_UNKNOWN:
        return 'role_unknown', False, False
    role, pv = pr.get('role'), pr.get('ports') or {}
    flags = []                                         # one flag per port that applies: has a value?
    for p in ports:
        srcs = [(pv[a].get('source'), pv[a].get('value')) for a, roles in p['attrs'].items() if role in roles and a in pv]
        srcs = [s for s in srcs if s[0] != 'not_applicable']
        if srcs:
            flags.append(any(s in gap.HAS_VALUE and v is not None for s, v in srcs))
    if not flags:
        return 'no_fit_port', False, False
    return 'checkable', any(flags), all(flags)


def _shop_numbers(products, matches, ports):
    n = defaultdict(int)
    with_value = set()
    for pr in products:
        kind, some, every = _product_state(pr, ports)
        n['products_total'] += 1
        if kind != 'checkable':
            n['products_%s' % kind] += 1
            continue
        n['products_checkable'] += 1
        n['products_all_values' if every else 'products_no_value' if not some else 'products_some_values'] += 1
        if some:
            with_value.add(pr.get('id'))
    verdicts = defaultdict(set)
    for m in matches:
        if m.get('product') in with_value and m.get('verdict') in ANSWER_VERDICTS:
            verdicts[m['product']].add(m['verdict'])
            n['verdict_%s' % m['verdict']] += 1
    n['products_with_answer'] = len(verdicts)
    n['verdict_decided'] = sum(n['verdict_%s' % v] for v in ANSWER_VERDICTS)
    return n


def fit_funnel(market, shops=None, build_root=None, shops_root=None):
    """The fit-funnel data of a market (pure: reads files, returns a schema-checked dict)."""
    ctx = common.load_market(market, shops, build_root, shops_root)
    method = common.method_base(ctx, 'product records and matches of each shop after the build and the export (data/products.json and the matches view of build/views.py)', [
        'Each shop counts by its crawled products: a capped crawl (a sample per category) weighs less than a full one.',
        'A missing value is unknown. It never means that the product does not fit.',
        'products_no_fit_port means that the rule pack has no fit check for this type of product. It does not mean the type needs none.'])
    method['checkable_definition'] = CHECKABLE_DEFINITION
    method['no_value_definition'] = NO_VALUE_DEFINITION
    method['answer_definition'] = ANSWER_DEFINITION
    doc = common.base_doc(ctx, SCHEMA_VERSION, method)
    doc['funnel'] = None
    doc['checks'] = None
    reason = common.too_few_shops(ctx)
    if reason:
        doc['reason'] = reason
        common.validate(doc, NAME)
        return doc
    per, buyers = {}, set()
    for s in ctx['ids']:
        bd = ctx['bdir'](s)
        prods = common.jload(Path(bd) / 'data' / 'products.json').get('products') or []
        nb, matches = common.read_matches(bd)
        buyers.add(nb)
        per[s] = _shop_numbers(prods, matches, ctx['ports'])
    if len(buyers) != 1:
        raise common.MarketDataError('shops have different reference buyer counts: %s' % sorted(buyers))

    def pool(key):
        return common.pooled({s: per[s][key] for s in per})
    f = {k: pool(k) for k in ('products_total', 'products_role_unknown', 'products_no_fit_port', 'products_checkable',
                              'products_no_value', 'products_all_values', 'products_with_answer')}
    f = common.hide_derivable(f, FUNNEL_SUMS)
    f['no_value_pct'] = common.pct(f['products_no_value'], f['products_checkable'])    # needs both counts: hidden when either is
    doc['funnel'] = f
    c = common.hide_derivable({'fits': pool('verdict_fits'), 'warn': pool('verdict_warn'), 'block': pool('verdict_block'), 'decided': pool('verdict_decided')}, CHECK_SUMS)
    doc['checks'] = dict({'reference_buyers': buyers.pop()}, **c)
    doc['publishable'] = True
    common.validate(doc, NAME)
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.market.funnel')
    ap.add_argument('market')
    ap.add_argument('--out', help='default: public/<market>/fit_funnel.json')
    a = ap.parse_args(argv)
    try:
        d = fit_funnel(a.market)
    except Exception as e:
        print('fit_funnel failed: %s' % e, file=sys.stderr)
        return 1
    if not d['publishable']:
        print('NOT publishable: %s' % d['reason'], file=sys.stderr)
        return 2
    out = common.write_public(a.market, NAME, d, a.out)
    f, m = d['funnel'], d['method']
    print('market %s: %d shops, crawled %s .. %s' % (a.market, m['shop_count'], m['crawl_date_first'], m['crawl_date_last']))
    print('funnel: %s products, %s checkable, no value %s%%, with answer %s' % (f['products_total'], f['products_checkable'], f['no_value_pct'], f['products_with_answer']))
    print('written: %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
