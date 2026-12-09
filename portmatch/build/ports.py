#!/usr/bin/env python3
"""Ports of a market, explicit (L129). A port = a product value that must fit a value of the buyer's device (the car) or of another product.

  python -m portmatch.build.ports <market> [--roles-from <build dir>]   -> prints the ports as JSON (the build view is `python -m portmatch.build.views ports <build>`)

Generated from the pack, never written by hand twice: every engine rule that reads a product value `sp.X` and a buyer value `h.Y`
is a product ↔ car port; `pack.port_pairs` are the product ↔ product ports. Each port: its two sides, the fit (equal / fits_inside /
contains / in_list / in_range / table), the tolerance, the basis (physical / standard / safety / identity / list / practice / premise).
"""
import json, re, sys
from pathlib import Path

from portmatch.packs import load_pack
FIT = {'enum_fit': 'equal', 'model_list': 'in_list', 'range_fit': 'in_range', 'table': 'table', 'excludes': 'not_excluded', 'host_requirement': 'requirement'}


def market_ports(pack, roles_present=None):
    """-> {"format": 1, "domain", "ports": [...], "pairs": [...]}; only the roles the shop has when roles_present is given"""
    lab = lambda a: (pack.get('attr_labels') or {}).get(a) or (pack.get('slot_labels') or {}).get(a) or a.replace('_', ' ')
    syn = pack.get('attr_synonyms') or {}
    out = []
    for r in (pack.get('engine') or {}).get('rules') or []:
        roles = r.get('roles') or []
        if roles_present is not None and not set(roles) & set(roles_present): continue
        b = json.dumps(r, ensure_ascii=False)
        sp = sorted(a for a in set(re.findall(r'\bsp\.([a-z_][a-z0-9_]*)', b)) - {'fin', 'price_shop'} if not a.endswith('_q'))   # v20.17: sp.X_q is the page quote of X, not a port
        h = sorted(set(re.findall(r'\bh\.([a-z_][a-z0-9_]*)', b)))
        if not sp: continue
        if r.get('kind') == 'contain':
            prod_inside = str(r.get('content', '')).startswith('sp.')
            fit = 'fits_inside' if prod_inside else 'contains'   # fits_inside: the product goes into the car side; contains: the car side goes into the product
        else: fit = FIT.get(r.get('kind'), r.get('kind'))
        for a in sp:
            rr = [x for x in roles if x in ((syn.get(a) or {}).get('roles') or roles)]
            if roles_present is not None: rr = [x for x in rr if x in roles_present]
            if not rr: continue
            out.append({'id': '%s:%s' % (r['id'], a), 'rule': r['id'], 'attr': a, 'label': lab(a), 'roles': rr,
                        'other': {'side': 'buyer', 'attrs': h} if h else {'side': 'product', 'attrs': []}, 'fit': fit,
                        'tolerance_mm': r.get('play_warn'), 'basis': r.get('basis') or 'unknown', 'kind': r.get('kind')})
    pairs = []
    for pp in pack.get('port_pairs') or []:
        if roles_present is not None and not (set(pp['a']['roles']) & set(roles_present) and set(pp['b']['roles']) & set(roles_present)): continue
        pairs.append(dict(pp, label_a=lab(pp['a']['attr']), label_b=lab(pp['b']['attr'])))
    return {'format': 1, 'domain': pack.get('domain'), 'ports': out, 'pairs': pairs}


def port_attrs(ports, role):
    """the product attributes that are ports for a role"""
    return sorted({p['attr'] for p in ports['ports'] if role in p['roles']} | {pp[s]['attr'] for pp in ports['pairs'] for s in ('a', 'b') if role in pp[s]['roles']})


if __name__ == '__main__':
    name = sys.argv[1]; pack = load_pack(name); rp = None
    if '--roles-from' in sys.argv:
        d = Path(sys.argv[sys.argv.index('--roles-from') + 1]); rp = {p.get('r') for p in json.loads((d / 'data_site.json').read_text(encoding='utf-8'))['P']}
    print(json.dumps(market_ports(pack, rp), ensure_ascii=False, indent=1))
