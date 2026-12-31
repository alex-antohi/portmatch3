#!/usr/bin/env python3
"""The two views of a build that are computed, never stored: `ports` and `matches`. This is the ONLY place that computes them.

  python -m portmatch.build.views matches|ports <build dir> [--out FILE]

ports(build_dir)   : the ports of the shop's market (pack from pack_used.json, roles from data_site.json before owner role answers).
matches(build_dir) : product x reference buyer (knowledge/<market>/hosts.json) -> verdict + reason. The engine (data/engine.js) judges
                     the FINAL values of data/products.json. No hosts or no engine.js: `matches` is [].
"""
import argparse, json, sys
from pathlib import Path
from portmatch.engine import run
from portmatch.engine.bundle import engine_path
from portmatch.build import ports as PORTS
from portmatch.review import review_queue as R


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


SOURCES = ('page', 'ai_read', 'inferred', 'owner')   # the sources whose value the engine may use


def final_value(port):
    """the usable value of a port, or None: a trusted source, not None, not a list of variants (`varies`). A list of names (a multi enum port: two mounts) is a value, a list of numbers is not"""
    if not isinstance(port, dict) or port.get('source') not in SOURCES or port.get('varies'):
        return None
    v = port.get('value')
    if isinstance(v, list): return v if v and all(isinstance(x, str) for x in v) else None
    return None if v is None or isinstance(v, bool) else v


def engine_set(pr):
    """what the engine takes over its own page values for this product: the role and every final value (the ONE engine_set:
    the matches view, the held-out sets (golden.py) and build/pair_fit.py use it). Sending every final value, not only the ones
    the export added, gave byte-equal matches on the 3 beads shops (2026-12-02) and also works on a build whose engine has no page values."""
    return {'r': pr['role'], 'sp': {a: final_value(p) for a, p in pr['ports'].items() if final_value(p) is not None}}


def _market(d):
    """(pack name, market ports, {role: port attrs}); the roles are the shop's roles BEFORE the owner's role answers"""
    pack_name = (jl(d / 'pack_used.json') or {}).get('domain'); pack = PORTS.load_pack(pack_name)
    roles = {p.get('r') for p in (jl(d / 'data_site.json') or {}).get('P') or [] if p.get('r') and p.get('r') != 'uncertain'}
    MP = PORTS.market_ports(pack, roles)
    return pack_name, MP, {r: PORTS.port_attrs(MP, r) for r in roles}


def ports(build_dir):
    """the ports of the shop's market: {format, domain, ports, pairs, site}"""
    d = Path(build_dir)
    return dict(_market(d)[1], site=d.name)


def matches(build_dir, ai_backends=None):
    """{format: 2, site, buyers: {name: host}, matches: [{product, buyer, verdict, reason}]}. `ai_backends` is kept for callers that pass the
    export's setting: the view reads the final values in data/products.json, so it has no use for it."""
    d = Path(build_dir); by_role = _market(d)[2]
    buyers = R.reference_hosts(d); site = engine_path(d)
    prods = (jl(d / 'data' / 'products.json') or {}).get('products') or []
    evals, meta = [], []
    for pr in prods:
        if pr['role'] == 'uncertain' or not by_role.get(pr['role']): continue
        es = engine_set(pr)
        for bn, bv in buyers.items():
            evals.append({'u': pr['url'], 'host': bv, 'set': es}); meta.append((pr['id'], bn))
    res = run.evaluate(site, evals) if buyers and site.exists() else []
    return {'format': 2, 'site': d.name, 'buyers': buyers,
            'matches': [{'product': pid, 'buyer': bn, 'verdict': r.get('lvl') or 'unknown', 'reason': (r.get('msg') or '')[:300]} for (pid, bn), r in zip(meta, res)]}


def main(argv=None):
    ap = argparse.ArgumentParser(description='print a computed view of a build'); ap.add_argument('view', choices=['matches', 'ports']); ap.add_argument('build')
    ap.add_argument('--out', help='write the view to this file (JSON, LF)'); a = ap.parse_args(argv)
    v = (matches if a.view == 'matches' else ports)(a.build); text = json.dumps(v, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_bytes(text.encode('utf-8'))
    n = len(v['matches']) if a.view == 'matches' else len(v['ports'])
    print('%s view of %s: %d %s%s' % (a.view, Path(a.build).name, n, 'matches' if a.view == 'matches' else 'ports', ' -> ' + a.out if a.out else ' (use --out FILE for the JSON)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
