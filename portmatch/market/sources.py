"""Value sources: where the fit values we found were first read (spec field, variants, title, description, AI read, inference, owner).
Aggregate and anonymous. Data only.

  python -m portmatch.market.sources <market> [--out PATH]

Source: each shop's `<build dir>/data/products.json` (`ports[attr].source` and `.where`) and `<build dir>/review_queue.json` (conflict items).
Privacy (as the other public files): a count is pooled (common.pooled); when one place of a sum is hidden, a second one is
hidden too (common.hide_derivable), so it cannot be computed by subtraction; a per-port row needs MIN_SHOPS_PER_ROW shops with a
value, MIN_PRODUCTS_PER_ROW values and a real label.
Unit: the same (product, port) pair with a value as in `gap.shop_counts`. The build records ONE place per value: the first place it
read the value, in the order spec, title, description (portmatch/build/map_attrs.py, extract_attr). So a place here is "first place read".
"""
import argparse
import re
import sys

from portmatch.market import common, gap

SCHEMA_VERSION = 1
NAME = 'value_sources'
PLACE_IDS = ('spec', 'title', 'desc', 'variants', 'ai_read', 'inferred', 'owner', 'other')
FREE_TEXT = ('title', 'desc')
STRUCTURED = ('spec', 'variants')
PAGE_PLACES = ('spec', 'title', 'desc', 'variants')
DOC_KEYS = ('schema_version', 'market', 'market_name_ro', 'publishable', 'reason', 'headline', 'places', 'conflicts', 'ports', 'method')

PLACE_DEFINITION = ('A place is where the build first read a value. A value read from the page has the place spec (a spec table or a mapped spec key), '
                    'variants (a variant option), title or desc (description). Other values keep their source: ai_read (AI reading, checked by code), '
                    'inferred (a rule), owner (the shop owner answered). A place the build did not name is counted as other. '
                    'The unit is a (product, port) pair with a value, as in the market gap file.')
PLACE_ORDER = ('The build reads the spec first, then the title, then the description. When a value is in more than one place, the first place read is '
               'recorded. A spec value and a title value that differ are a conflict: the value stays unknown and is counted under conflicts. '
               'So free text is the first place read, not a proof that no structured field exists.')
CRAWLER_NOTE = 'The numbers depend on what each crawler recorded: a crawler may keep few or no spec fields, or a description that is cut short.'
STRUCTURED_NOTE = ('A filter or a feed can read only structured fields. A value that sits only in a title or a description is not available '
                   'to a filter or a feed.')
SPEC_TABLE_NOTE = 'This file never says that a shop has no spec table. It counts only where a fit value was first read.'
DATA_SOURCE = 'product records and review queue of each shop after the build and the export (data/products.json, review_queue.json)'


def place_of(source, where):
    """place id of a value: a page value -> the first word of `where` before ':', '(' or a space (unknown word -> other); other sources keep their name"""
    if source == 'page':
        w = re.split(r'[:( ]', str(where or '').strip(), maxsplit=1)[0]
        return w if w in PAGE_PLACES else 'other'
    return source if source in PLACE_IDS else 'other'


def shop_places(products, ports):
    """({place: n}, {port id: {place: n}}) for one shop; counts the (product, port) pairs with a value, same rule as gap.shop_counts"""
    total = {i: 0 for i in PLACE_IDS}
    by_port = {p['id']: {i: 0 for i in PLACE_IDS} for p in ports}
    for pr in products:
        role, pv = pr.get('role'), pr.get('ports') or {}
        for p in ports:
            srcs = [pv[a] for a, roles in p['attrs'].items() if role in roles and a in pv and pv[a].get('source') != 'not_applicable']
            hit = next((x for x in srcs if x.get('source') in gap.HAS_VALUE and x.get('value') is not None), None)
            if hit is None:
                continue
            pl = place_of(hit.get('source'), hit.get('where'))
            total[pl] += 1
            by_port[p['id']][pl] += 1
    return total, by_port


def shop_conflicts(queue, fit_attrs):
    """the number of distinct products with an owner conflict item that names a fit port attribute"""
    seen = set()
    for it in queue.get('items') or []:
        if it.get('type') != 'conflict' or it.get('audience') != 'owner':
            continue
        if not any(f.get('attr') in fit_attrs for f in it.get('fields') or []):
            continue
        us = [p.get('u') for p in it.get('products') or [] if p.get('u')]
        seen.update(us or ['item:%s' % it.get('id')])
    return len(seen)


SUMS = [('_total', PLACE_IDS)]


def _pooled_places(counts, ids, extra=None, sums=SUMS):
    """counts {shop: {place: n}} -> {place: pooled n or None, '_total': ..., **extra}; then a lone hidden member of a sum hides another"""
    v = {i: common.pooled({s: counts[s][i] for s in ids}) for i in PLACE_IDS}
    v['_total'] = common.pooled({s: sum(counts[s].values()) for s in ids})
    v.update(extra or {})
    return common.hide_derivable(v, sums)


def _place_rows(v):
    return [{'id': i, 'values': v[i], 'pct': common.pct(v[i], v['_total'])} for i in PLACE_IDS]


def value_sources(market, shops=None, build_root=None, shops_root=None):
    """The value-sources data of a market (pure: reads files, returns a dict)."""
    ctx = common.load_market(market, shops=shops, build_root=build_root, shops_root=shops_root)
    ids = ctx['ids']
    method = dict(common.method_base(ctx, DATA_SOURCE), place_definition=PLACE_DEFINITION, place_order=PLACE_ORDER,
                  crawler_note=CRAWLER_NOTE, structured_note=STRUCTURED_NOTE, spec_table_note=SPEC_TABLE_NOTE)
    doc = dict(common.base_doc(ctx, SCHEMA_VERSION, method), headline=None, places=[], conflicts=None, ports=[])
    doc = {k: doc[k] for k in DOC_KEYS}
    why = common.too_few_shops(ctx)
    if why:
        doc['reason'] = why
        common.validate(doc, NAME)
        return doc
    fit_attrs = {a for p in ctx['ports'] for a in p['attrs']}
    tot, per_port, confl = {}, {}, {}
    for s in ids:
        tot[s], per_port[s] = shop_places(common.jload(ctx['bdir'](s) / 'data' / 'products.json')['products'], ctx['ports'])
        confl[s] = shop_conflicts(common.jload(ctx['bdir'](s) / 'review_queue.json'), fit_attrs)
    if not any(sum(tot[s].values()) for s in ids):
        doc['reason'] = 'no fit value found in any shop'
        common.validate(doc, NAME)
        return doc
    extra = {'_free': common.pooled({s: sum(tot[s][i] for i in FREE_TEXT) for s in ids}),
             '_struct': common.pooled({s: sum(tot[s][i] for i in STRUCTURED) for s in ids})}
    v = _pooled_places(tot, ids, extra, SUMS + [('_free', FREE_TEXT), ('_struct', STRUCTURED)])
    doc['headline'] = {'values_total': v['_total'], 'free_text_values': v['_free'], 'structured_values': v['_struct'],
                       'free_text_pct': common.pct(v['_free'], v['_total'])}
    doc['places'] = _place_rows(v)
    doc['conflicts'] = {'products_conflicting': common.pooled(confl)}
    if len(ids) >= common.SPREAD_MIN_SHOPS:
        for p in ctx['ports']:
            pc = {s: per_port[s][p['id']] for s in ids}
            n = sum(sum(pc[s].values()) for s in ids)
            if (sum(1 for s in ids if sum(pc[s].values())) < common.MIN_SHOPS_PER_ROW or n < common.MIN_PRODUCTS_PER_ROW
                    or common.is_placeholder_label(p['label_ro'], p['id'])):
                continue
            pv = _pooled_places(pc, ids)
            doc['ports'].append({'id': p['id'], 'label_ro': p['label_ro'], 'values': pv['_total'], 'places': _place_rows(pv)})
    doc['publishable'] = True
    common.validate(doc, NAME)
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.market.sources')
    ap.add_argument('market')
    ap.add_argument('--out', help='default: public/<market>/value_sources.json')
    a = ap.parse_args(argv)
    try:
        d = value_sources(a.market)
        if not d['publishable']:
            print('NOT publishable: %s' % d['reason'], file=sys.stderr)
            return 2
        out = common.write_public(a.market, NAME, d, a.out)
    except Exception as e:
        print('value_sources failed: %s' % e, file=sys.stderr)
        return 1
    h, m = d['headline'], d['method']
    print('market %s: %d shops, crawled %s .. %s' % (a.market, m['shop_count'], m['crawl_date_first'], m['crawl_date_last']))
    print('headline: %s values, %s%% first read in a title or a description' % (h['values_total'], h['free_text_pct']))
    print('written: %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
