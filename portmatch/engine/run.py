"""Run the data engine of one shop (data/engine.js) in Node: the ONE place that does it.
Python makes the product id (`portmatch.ids.key`); node_runner.js gets the exact product url and has no id function of its own.
"""
import json
import subprocess
from pathlib import Path

from portmatch import paths
from portmatch.ids import key

NODE_RUNNER = paths.ROOT / 'portmatch' / 'engine' / 'node_runner.js'


def resolver(P):
    """a function url -> the exact `u` of the product it names, or None. The FIRST product in P order wins whose key equals the url key
    or is a '/'-suffix of it. The key index is built once, so a lookup costs the number of '/' in the url, not the number of products."""
    first = {}
    for i, p in enumerate(P):
        kp = key(p.get('u'))
        if kp:
            first.setdefault(kp, i)

    def find(u):
        k = key(u)
        hits = [first[s] for s in [k] + [k[j + 1:] for j, ch in enumerate(k) if ch == '/'] if s in first]
        return P[min(hits)].get('u') if hits else None
    return find


def resolve(P, u):
    """the exact `u` of the product that url `u` names (same key, or the key ends with the product key), or None"""
    return resolver(P)(u)


def _node(engine_js, evals):
    r = subprocess.run(['node', str(NODE_RUNNER), str(engine_js)], input=json.dumps({'evals': evals}), capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        raise RuntimeError('engine failed: ' + r.stderr[-400:])
    return json.loads(r.stdout)['results']


def evaluate(engine_js, evals):
    """evals: [{u, host, set?}] -> one result per eval, in order: {u, t, r, lvl, msg, parts} or {u, err}. `u` may be any url of the product;
    a result keeps the url the caller gave. Raises RuntimeError when Node fails."""
    if not evals:
        return []
    engine_js = Path(engine_js)
    ds = engine_js.parent.parent / 'data_site.json'
    P = json.loads(ds.read_text(encoding='utf-8')).get('P') or [] if ds.exists() else []
    find = resolver(P)
    exact = [dict(e, u=find(e.get('u')) or e.get('u')) for e in evals]
    res = _node(engine_js, exact)
    return [dict(r, u=e.get('u')) for e, r in zip(evals, res)]
