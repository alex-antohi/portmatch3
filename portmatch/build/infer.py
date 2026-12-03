#!/usr/bin/env python3
"""Infer missing port values, only with a rule that is VALIDATED on the shop's own data (L129). Never a guess.

Rules (generic, no domain words):
  family  products of the same role whose titles are the same once the product code and colour / finish words are removed are variants
          of one product; a missing value is copied from its variants, but only for an attribute where the variants of THIS shop agree
          in at least MIN_AGREE of the families with 2+ known values, over at least MIN_FAMILIES such families.
  pattern pack `infer[]` {id, attr, roles, re (on the folded title), group, to: number|text, map?}: applied only if it agrees with the known
          values in at least MIN_AGREE of at least MIN_SUPPORT products.
Every rule reports its agreement; a rejected rule fills nothing and says why. Output per product: {attr: {value, rule, agree, from}}.
"""
import json, re
from collections import defaultdict

MIN_AGREE, MIN_FAMILIES, MIN_SUPPORT = 0.98, 10, 20
NOISE = r'\b(?:negr\w*|neagr\w*|argint\w*|ros\w*|rosi[ei]|albastr\w*|aurii|auriu|gri|verz\w*|galben\w*|alb[ae]?|candy|red|blue|black|silver|gold|edition|editie|mat|lucios)\b'   # colour / finish words of Romanian and English shops
known = lambda v: v not in (None, '', [])
vkey = lambda v: json.dumps({k: x for k, x in v.items() if k != 'q'} if isinstance(v, dict) else v, sort_keys=True)   # class N19m: two pages that write the same value in other words agree


def fold(s):
    s = (s or '').lower()
    for a, b in (('ă', 'a'), ('â', 'a'), ('î', 'i'), ('ș', 's'), ('ş', 's'), ('ț', 't'), ('ţ', 't')): s = s.replace(a, b)
    return s


def family_key(p, suffix=False):
    t = fold(p.get('t'))
    if suffix:   # class N19m (beads 19m): «<model> <size> - <colour name>»: the part after the last « - » with no figure is the colour (pack `infer_family_suffix`)
        t = re.sub(r'\s+[-–]\s+[^\d\-–]+$', '', t)
    t = re.sub(r'\s*[-–]?\s*(?:cod|code|sku)\s*[:.]?\s*\S+\s*$', '', t)
    t = re.sub(NOISE, ' ', t)
    return (p.get('r'), re.sub(r'[\s,;]+', ' ', t).strip())


def infer(P, attrs_by_role, pack_rules=(), family_suffix=False):
    """P: products (with r, t, sp). -> (filled {product index: {attr: {...}}}, report [{rule, attr, agree, support, status, filled}])"""
    filled = defaultdict(dict); report = []
    F = defaultdict(list)
    for i, p in enumerate(P): F[family_key(p, family_suffix)].append(i)
    attrs = sorted({a for v in attrs_by_role.values() for a in v})
    for a in attrs:
        ok = bad = 0
        for k, ix in F.items():
            vals = {vkey(P[i]['sp'].get(a)) for i in ix if known((P[i].get('sp') or {}).get(a))}
            n = sum(1 for i in ix if known((P[i].get('sp') or {}).get(a)))
            if n >= 2: ok += len(vals) == 1; bad += len(vals) > 1
        rate = ok / (ok + bad) if ok + bad else None; st = 'applied' if rate is not None and rate >= MIN_AGREE and ok + bad >= MIN_FAMILIES else 'rejected'
        nf = 0
        if st == 'applied':
            for k, ix in F.items():
                if a not in attrs_by_role.get(k[0], ()): continue
                vals = {vkey(P[i]['sp'].get(a)) for i in ix if known((P[i].get('sp') or {}).get(a))}
                if len(vals) == 1:
                    j0 = next(i for i in ix if known((P[i].get('sp') or {}).get(a))); v = P[j0]['sp'][a]; src = P[j0].get('t')
                    for i in ix:
                        if not known((P[i].get('sp') or {}).get(a)): filled[i][a] = {'value': v, 'rule': 'family', 'agree': round(rate, 3), 'from': src}; nf += 1
        if ok + bad: report.append({'rule': 'family', 'attr': a, 'agree': round(rate, 3) if rate is not None else None, 'support': ok + bad, 'status': st, 'filled': nf,
                                    'why': '' if st == 'applied' else ('agreement %.0f%% < %d%%' % (100 * rate, 100 * MIN_AGREE) if rate is not None and rate < MIN_AGREE else 'too few families (%d < %d)' % (ok + bad, MIN_FAMILIES))})
    for r in pack_rules or []:
        rx = re.compile(r['re']); hits = []
        for i, p in enumerate(P):
            if p.get('r') not in r.get('roles', [p.get('r')]): continue
            m = rx.search(fold(p.get('t')))
            if not m: continue
            g = m.group(r.get('group', 1)); v = (r.get('map') or {}).get(g, g)
            if r.get('to') == 'number':
                try: v = float(str(v).replace(',', '.'))
                except ValueError: continue
            hits.append((i, v))
        sup = [(i, v) for i, v in hits if known((P[i].get('sp') or {}).get(r['attr']))]
        agree = sum(1 for i, v in sup if json.dumps(P[i]['sp'][r['attr']], sort_keys=True) == json.dumps(v, sort_keys=True))
        rate = agree / len(sup) if sup else None
        st = 'applied' if rate is not None and rate >= MIN_AGREE and len(sup) >= MIN_SUPPORT else 'rejected'; nf = 0
        if st == 'applied':
            for i, v in hits:
                if not known((P[i].get('sp') or {}).get(r['attr'])) and r['attr'] not in filled[i]: filled[i][r['attr']] = {'value': v, 'rule': r['id'], 'agree': round(rate, 3), 'from': P[i].get('t')}; nf += 1
        report.append({'rule': r['id'], 'attr': r['attr'], 'agree': round(rate, 3) if rate is not None else None, 'support': len(sup), 'status': st, 'filled': nf,
                       'why': '' if st == 'applied' else ('agreement %.0f%% < %d%%' % (100 * rate, 100 * MIN_AGREE) if rate is not None and rate < MIN_AGREE else 'too little support (%d < %d)' % (len(sup), MIN_SUPPORT))})
    return dict(filled), report
