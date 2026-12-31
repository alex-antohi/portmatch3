#!/usr/bin/env python3
"""Learn which spec keys of THIS shop carry a port value, validated on the shop's own data (L131). Plain code, no AI, no cost.

For every port attribute and every spec key the pack does not read (shop bookkeeping keys excluded), the key's values are parsed with the
attribute's own parser (the enum patterns or a number). The key is ACCEPTED only when, on the products where the attribute is already known
from another source, the parsed value agrees in at least MIN_AGREE of at least MIN_SUPPORT products. Then it fills the products where the
attribute is missing, with source page (where: «spec: <key> (learned)»). A rejected key fills nothing and says why.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

from portmatch.build.map_attrs import keymatch
from portmatch.review.audit_site import SHOP_KEYS
MIN_AGREE, MIN_SUPPORT = 0.98, 10
NUM = re.compile(r'(?<![\d.,])(\d{1,4}(?:[.,]\d{1,3})?)(?![\d])')
known = lambda v: v not in (None, '', [])


def parse(entry, text):
    """one value of the attribute from a spec value, or None (two different values = None)"""
    t = str(text or '').lower()
    if entry.get('type') == 'enum':
        hits = {k for k, rxs in (entry.get('enum') or {}).items() if any(re.search(r, t, re.I) for r in rxs)}
        if entry.get('refine'): hits = {h for h in hits if not any(entry['refine'].get(o) == h for o in hits)}   # «sferic R14» = sphere_r14, not also sphere
        return next(iter(hits)) if len(hits) == 1 else None
    if entry.get('type') == 'number':
        ns = {float(n.replace(',', '.')) for n in NUM.findall(t)}
        return next(iter(ns)) if len(ns) == 1 else None
    return None


def plain(v):
    """the value without its quote: an export writes {'v'|'k'|'mm': value, 'q': quote}. A range ({'lo', 'hi'}) has no single value and stays as it is."""
    if isinstance(v, dict):
        for k in ('v', 'k', 'mm'):
            if k in v: return v[k]
    return v


def same(a, b):
    a, b = plain(a), plain(b)
    if isinstance(a, list): a = a[0] if len(a) == 1 else tuple(sorted(map(str, a)))
    if isinstance(b, list): b = b[0] if len(b) == 1 else tuple(sorted(map(str, b)))
    try: return abs(float(a) - float(b)) < 1e-6
    except (TypeError, ValueError): return str(a) == str(b)


def learn(products, raw_by_id, pack):
    """products: export products (id, role, ports{attr: {value, source}}). -> (fills {id: {attr: {value, key, agree}}}, report [...])"""
    syn = pack.get('attr_synonyms') or {}; fills = defaultdict(dict); report = []
    attrs = sorted({a for p in products for a in p['ports']})
    for a in attrs:
        e = syn.get(a) or {}
        if e.get('type') not in ('enum', 'number'): continue
        cand = defaultdict(lambda: {'agree': 0, 'support': 0, 'fill': []})
        for p in products:
            if a not in p['ports'] or p['ports'][a]['source'] == 'not_applicable': continue
            row = raw_by_id.get(p['id']) or {}
            for k, v in (row.get('spec') or {}).items():
                if str(k).strip().lower() in SHOP_KEYS or keymatch(k, e.get('keys') or []): continue
                x = parse(e, v)
                if x is None: continue
                c = cand[k]; cur = p['ports'][a]
                if known(cur.get('value')) and cur['source'] in ('page', 'owner'):
                    c['support'] += 1; c['agree'] += same(x, cur['value'])
                elif cur['source'] == 'missing': c['fill'].append((p['id'], x))
        for k, c in sorted(cand.items()):
            rate = c['agree'] / c['support'] if c['support'] else None
            ok = rate is not None and rate >= MIN_AGREE and c['support'] >= MIN_SUPPORT
            if ok:
                for pid, x in c['fill']:
                    if a not in fills[pid]: fills[pid][a] = {'value': x, 'key': k, 'agree': round(rate, 3)}
            if c['support'] or c['fill']:
                report.append({'attr': a, 'key': k, 'agree': round(rate, 3) if rate is not None else None, 'support': c['support'], 'status': 'applied' if ok else 'rejected',
                               'filled': len(c['fill']) if ok else 0, 'why': '' if ok else ('agreement %.0f%% < %d%%' % (100 * rate, 100 * MIN_AGREE) if rate is not None and rate < MIN_AGREE else 'too little support (%d < %d)' % (c['support'], MIN_SUPPORT))})
    return dict(fills), report
