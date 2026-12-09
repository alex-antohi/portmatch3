"""Judge a pair of products (A is suggested next to B) with the shared engine; no engine or pack change.

Product B acts as a buyer host for A: the rows of knowledge/<market>/pair_slots.json say which final port value of B fills which buyer
slot. A is evaluated against host(B) and B against host(A) (`engine/run.py` `evaluate`, the path the matches view in build/views.py uses).

Verdict of one direction (the engine decides; this module adds no rule):
  no row joins the roles             -> the direction does not exist
  every joined slot value is missing -> no_proof (a rule could apply, a needed value is missing; the engine is not asked)
  engine fits / warn / block         -> fits / warn / block (block only as the engine blocks, with its rule basis)
  engine unknown, or no rule fired   -> no_proof
Verdict of the pair, conservative: no direction -> no_check; else block > warn > no_proof > fits. `fits` needs every existing direction to fit.
Only values with source page / ai_read / inferred / owner and a value that is not None are used; a missing value never becomes a slot.
A slot takes a number > 0, or, when the slot is an enum port of the pack with listed values (engine.labels.<slot>), one of those strings.
The market and the pack are the build's (pack_used.json), unless the caller names the market.
Generic code: slots, roles and attrs come from pair_slots.json.
"""
import json
from pathlib import Path

from portmatch import paths
from portmatch.engine import run
from portmatch.build.views import SOURCES, engine_set, final_value   # one implementation of each (P2d)
from portmatch.engine.bundle import engine_path

RANK = {'block': 3, 'warn': 2, 'no_proof': 1, 'fits': 0}
DIRS = (('a_on_b', 0, 1), ('b_on_a', 1, 0))   # (name, evaluated product, host product)


def load_rows(market):
    return json.loads((paths.KNOWLEDGE / market / 'pair_slots.json').read_text(encoding='utf-8'))['rows']


def slot_value(port, row, enum=None):
    """the value a port gives to a buyer slot, or None (never a guess): a number > 0, or, when the slot is an enum port of the pack
    (`enum` = its values, see enum_slots), a string that is one of those values"""
    v = final_value(port)
    if isinstance(v, dict):
        v = v.get(row.get('value_key') or '')
    if isinstance(v, str) and enum is not None:
        return v if v in enum else None
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None


def enum_slots(pack):
    """{slot: set of values} for the pack ports of kind enum whose values the engine labels list (pack engine.labels.<slot>);
    a slot with no listed values is not here, so no string fills it"""
    labels = (pack.get('engine') or {}).get('labels') or {}
    return {p['key']: set(labels[p['key']]) for p in pack.get('ports') or []
            if isinstance(p, dict) and p.get('kind') == 'enum' and isinstance(labels.get(p.get('key')), dict) and labels[p['key']]}


def build_pack(build_dir):
    """the pack the build used (pack_used.json), {} if the build has none"""
    f = Path(build_dir) / 'pack_used.json'
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}


def joined_rows(rows, host, ev):
    return [r for r in rows if host['role'] in r['roles'] and ev['role'] in r['with_roles']]


def judge_pairs(build_dir, pairs, market=None, rows=None):
    """pairs = [(key_a, key_b)] (product ids of data/products.json) -> [{a, b, verdict, direction, reason}] in the same order.
    verdict: fits | warn | block | no_proof | no_check. direction: the direction that decided (a_on_b, b_on_a) or `both`.
    market: None = the pack the build used (pack_used.json `domain`)."""
    build_dir = Path(build_dir)
    pack = build_pack(build_dir)
    market = market or pack.get('domain')
    if rows is None:
        if not market:
            raise ValueError('no market: the build has no pack_used.json domain and none was given')
        rows = load_rows(market)
    enums = enum_slots(pack)
    prods = {p['id']: p for p in json.loads((build_dir / 'data' / 'products.json').read_text(encoding='utf-8'))['products']}
    plan, evals = [], []   # per pair: (a, b, absent text or None, {direction: ('no_proof', reason) | ('eval', index)})
    for ka, kb in pairs:
        absent = next(('product not in the build: ' + k for k in (ka, kb) if k not in prods), None)
        dirs = {}
        if not absent:
            pp = (prods[ka], prods[kb])
            for name, i, j in DIRS:
                ev, host = pp[i], pp[j]
                jr = joined_rows(rows, host, ev)
                if not jr:
                    continue
                h = {}
                for r in jr:
                    v = slot_value(host['ports'].get(r['attr']), r, enums.get(r['slot']))
                    if v is not None:
                        h[r['slot']] = v
                if not h:
                    dirs[name] = ('no_proof', 'a needed value is missing: ' + ', '.join(sorted({r['attr'] for r in jr})) + ' of ' + host['id'])
                else:
                    dirs[name] = ('eval', len(evals))
                    evals.append({'u': ev['url'], 'host': h, 'set': engine_set(ev)})
        plan.append((ka, kb, absent, dirs))
    res = run.evaluate(engine_path(build_dir), evals) if evals else []
    out = []
    for ka, kb, absent, dirs in plan:
        got = {}
        for name, (t, x) in dirs.items():
            if t == 'no_proof':
                got[name] = (t, x)
                continue
            r = res[x]
            if 'err' in r:
                got[name] = ('no_proof', 'engine: ' + r['err'])
            elif r.get('lvl') in ('fits', 'warn', 'block') and r.get('parts'):
                got[name] = (r['lvl'], r.get('msg') or '')
            else:
                got[name] = ('no_proof', r.get('msg') or 'the engine has no proof')
        if not got:
            out.append({'a': ka, 'b': kb, 'verdict': 'no_check', 'direction': None, 'reason': absent or 'no pair_slots row joins the two roles'})
            continue
        top = max(got, key=lambda n: RANK[got[n][0]])
        same = [n for n in got if got[n][0] == got[top][0]]
        out.append({'a': ka, 'b': kb, 'verdict': got[top][0], 'direction': 'both' if len(got) > 1 and len(same) == len(got) else top, 'reason': got[top][1]})
    return out


if __name__ == '__main__':
    import argparse
    from collections import Counter
    ap = argparse.ArgumentParser(description='judge pairs from a build dir; prints a short summary')
    ap.add_argument('build_dir')
    ap.add_argument('pair', nargs='+', help='keyA,keyB')
    ap.add_argument('--market', default=None, help="default: the build's pack_used.json domain")
    a = ap.parse_args()
    r = judge_pairs(a.build_dir, [tuple(x.split(',', 1)) for x in a.pair], a.market)
    print('pairs %d: %s' % (len(r), dict(Counter(x['verdict'] for x in r))))
    for x in r[:8]:
        print('%s | %s -> %s (%s)' % (x['a'][-30:], x['b'][-30:], x['verdict'], x['direction']))
