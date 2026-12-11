#!/usr/bin/env python3
"""The check loop for one shop (AGENTS.md, "How a change is checked"). One small tool.

  python -m portmatch.measure.check <shop> [--cold] [--no-save]

1  the build of the shop from the build cache (a hit when nothing changed; a miss builds it),
2  the held-out gate on the golden results of that build: a false allow FAILS (exit 1); lost cases (a case that is not right) are printed;
   a shop with no held-out set is OPEN (exit 3), never PASS: the gate did not run,
3  the aggregate check: products, role-known %, port fill % and review queue size against the numbers saved by the last run
   (store/check/<shop>.json, schema/check_result.schema.json). A move over 1 percentage point (percent values), or over 1 % (counts), is
   printed. A move never fails the check. The numbers of this run replace the saved ones (unless --no-save).
At most 10 lines are printed; everything else is in the saved file."""
import argparse
import json
import sys
import time
from pathlib import Path

from portmatch import paths
from portmatch.build import cache

MOVE_PP = 1.0          # percentage points (role-known %, port fill %); for counts: percent of the old value
MAX_LOST_SHOWN = 4
EXIT_OPEN = 3          # exit code when the shop has no held-out set (0 = pass, 1 = false allow)
PCT_KEYS = (('roles_known_pct', 'role known'), ('port_fill_pct', 'port fill'))
COUNT_KEYS = (('products', 'products'), ('review_queue_open', 'review queue'))


def check_path(shop):
    """store/check/<shop>.json: the numbers of the last check run (local only). PORTMATCH2_STORE moves the base."""
    return paths.STORE / 'check' / ('%s.json' % shop)


def _load(p):
    try:
        return json.loads(Path(p).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def aggregates(b):
    """{products, roles_known_pct, port_fill_pct, review_queue_open} of a build folder (data/products.json, review_queue.json).
    role known = a role that is not `uncertain`; port fill = ports with a value / ports that apply (not `not_applicable`)."""
    b = Path(b)
    prods = (_load(b / 'data' / 'products.json') or {}).get('products') or []
    n = len(prods)
    known = sum(1 for p in prods if p.get('role') not in (None, '', 'uncertain'))
    applicable = filled = 0
    for p in prods:
        for v in (p.get('ports') or {}).values():
            if v.get('source') == 'not_applicable':
                continue
            applicable += 1
            filled += 0 if v.get('source') == 'missing' or v.get('value') is None else 1
    q = ((_load(b / 'review_queue.json') or {}).get('summary') or {}).get('open')
    return {'products': n,
            'roles_known_pct': round(100.0 * known / n, 1) if n else 0.0,
            'port_fill_pct': round(100.0 * filled / applicable, 1) if applicable else 0.0,
            'review_queue_open': q if q is not None else 0}


def gate(b):
    """{set: {cases, correct, false_allows, lost: {case id: result}}} from the held-out result files of the build folder"""
    out = {}
    for name, fname in cache.SETS:
        res = _load(Path(b) / 'golden' / fname)
        if res is None:
            continue
        out[name] = {'cases': res.get('cases', 0), 'correct': res.get('correct', 0), 'false_allows': res.get('false_allows', 0),
                     'lost': {r['id']: r['result'] for r in res.get('rows') or [] if r.get('result') != 'ok'}}
    return out


def moves(old, new):
    """[(label, old, new, change, unit)] of the numbers that moved over the limit"""
    out = []
    for k, label in PCT_KEYS:
        if k in old and abs(new[k] - old[k]) > MOVE_PP:
            out.append((label, old[k], new[k], new[k] - old[k], 'pp'))
    for k, label in COUNT_KEYS:
        if k in old and old[k] and abs(100.0 * (new[k] - old[k]) / old[k]) > MOVE_PP:
            out.append((label, old[k], new[k], 100.0 * (new[k] - old[k]) / old[k], '%'))
    return out


def check(shop, cold=False, save=True):
    """run the check; returns {'shop', 'status', 'build', 'seconds', 'numbers', 'gate', 'moves', 'false_allows'}"""
    t = time.time()
    b, how = cache.cached_build_info(shop, cold=cold)
    numbers, g = aggregates(b), gate(b)
    old = (_load(check_path(shop)) or {}).get('numbers') or {}
    mv = moves(old, numbers)
    fa = sum(r['false_allows'] for r in g.values())
    res = {'shop': shop, 'status': 'fail' if fa else ('pass' if g else 'open'), 'build': how, 'seconds': round(time.time() - t, 1), 'numbers': numbers, 'gate': g,
           'moves': [{'what': a, 'old': o, 'new': n, 'change': round(c, 1), 'unit': u} for a, o, n, c, u in mv], 'false_allows': fa}
    if save:
        p = check_path(shop)
        p.parent.mkdir(parents=True, exist_ok=True)
        saved = dict(res, format=1, at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), first_run=not old)
        p.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return res


def lines(res):
    """the summary: at most 10 lines"""
    g, n = res['gate'], res['numbers']
    L = ['check %s: build %s, %.1f s' % (res['shop'], res['build'], res['seconds'])]
    for name, r in sorted(g.items())[:2]:
        lost = r['lost']
        shown = ', '.join('%s %s' % (k, v) for k, v in list(lost.items())[:MAX_LOST_SHOWN]) + (' ...' if len(lost) > MAX_LOST_SHOWN else '')
        L.append('%s: %d/%d correct, false allows %d, lost %d%s' % (name, r['correct'], r['cases'], r['false_allows'], len(lost), (' (%s)' % shown) if lost else ''))
    if not g:
        L.append('no held-out set for this shop')
    L.append('products %d, role known %.1f%%, port fill %.1f%%, review queue %d' % (n['products'], n['roles_known_pct'], n['port_fill_pct'], n['review_queue_open']))
    for m in res['moves'][:4]:
        L.append('moved: %s %s -> %s (%+.1f %s)' % (m['what'], m['old'], m['new'], m['change'], m['unit']))
    if not res['moves']:
        L.append('no number moved over %g pp' % MOVE_PP)
    if res['false_allows']:
        L.append('FAIL: %d false allows' % res['false_allows'])
    elif not g:
        L.append('OPEN: no held-out set, the gate did not run')
    else:
        L.append('PASS: 0 false allows')
    return L[:10]


def main(argv=None):
    ap = argparse.ArgumentParser(prog='portmatch.measure.check', description='cached build, held-out gate and aggregate check of one shop')
    ap.add_argument('shop')
    ap.add_argument('--cold', action='store_true', help='rebuild, and check the result equals the cached build of the same inputs')
    ap.add_argument('--no-save', action='store_true', help='do not replace the saved numbers')
    a = ap.parse_args(argv)
    res = check(a.shop, cold=a.cold, save=not a.no_save)
    print('\n'.join(lines(res)))
    return 1 if res['false_allows'] else (EXIT_OPEN if res['status'] == 'open' else 0)


if __name__ == '__main__':
    sys.exit(main())
