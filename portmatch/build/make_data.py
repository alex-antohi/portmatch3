#!/usr/bin/env python3
"""make_data.py - canonical rows + roles + mapped sp + pack -> data_site.json (the DATA object of the engine bundle).

DATA = {P: [{t,u,r,b,p,pmax,price,st,c,img,sp,i,finished,needsHost,hasSpec}], ROLE{role: label}, GROUPS, INT, REQUIRED, FORBID}
  * role 'drop' rows are left out (counted in the report); role 'uncertain' rows are KEPT under role 'uncertain' (label 'Neclasificate') so nothing silently disappears, and no role-restricted rule applies to them
  * needsHost = the role is read by an engine rule; finished = nothing in the engine rules reads the role (gift candidates, still checked by the gate)
  * INT comes from the pack intents (phrases_ro / slots -> roles through pack.type_roles); a gift intent is added when finished products exist and the pack has none
  * no host list (HOSTS / PICK) any more: beads has no device model to pick (P2c removed the car and phone logic)."""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from portmatch.build.common import AutoError, fold, jdump, jload, load_pack
from portmatch.packs import judged, load_roles, role_decided

KIND_RO = {'host': 'Produse principale', 'component': 'Piese și accesorii', 'consumable': 'Consumabile', 'tool': 'Unelte', 'finished_good': 'Produse gata de folosit', 'set': 'Seturi', 'profile': 'Profiluri', 'adapter': 'Adaptoare'}


def short(t):
    return str(t).split('.')[-1]


def mounted_roles(pack):
    """v20 (L121): the roles of the pack types that are MOUNTED on the buyer's device (kind component / adapter: a tyre valve, a bolt cover, a ring). Such a product is never
    «gata de folosit» / a safe gift just because the pack has no fit rule for it yet (11b: 12 tyre valves were the whole gift list)."""
    tr = pack.get('type_roles') or {}; out = set()
    for kind in ('component', 'adapter'):
        for t in (pack.get('roles') or {}).get(kind) or []:
            s = t.split('.', 1)[-1]; out.add(tr.get(s, s))
    return out


def engine_roles(pack):
    rs = set()
    for r in (pack.get('engine') or {}).get('rules') or []:
        for x in r.get('roles') or []:
            rs.add(x)
    return rs


def role_labels(pack, roles):
    lab = {}
    tr = pack.get('type_roles') or {}
    for t in pack.get('types') or []:
        s = short(t['id'])
        r = tr.get(s, s)
        if r and r not in lab:
            lab[r] = t['name_ro'][:1].upper() + t['name_ro'][1:]
    lab.update(pack.get('role_labels') or {})   # v20 (L121): Romanian names for the roles that have no pack type (never the English id on the buyer's menu)
    cat = load_roles() if any(r not in lab for r in roles) else {}   # K1: a role of no pack type (e.g. out of the market's scope) has its name in the one catalogue
    return {r: lab.get(r) or (cat.get(r) or {}).get('label_ro') or r.replace('_', ' ').capitalize() for r in roles}


def groups_for(pack, present):
    if pack.get('groups'):   # v20.15 (L136): the pack names its own shelves [[label, [roles]]]; roles it does not list go to «Alte produse»
        out, seen = [], set()
        for label, roles in pack['groups']:
            rs = [r for r in roles if r in present]
            if rs: out.append([label, rs]); seen |= set(rs)
        rest = [r for r in present if r not in seen and r != 'uncertain']
        if rest: out.append(['Alte produse', rest])
        if 'uncertain' in present: out.append(['Neclasificate (de verificat)', ['uncertain']])
        return out
    tr = pack.get('type_roles') or {}
    kind_of = {}
    for kind, types in (pack.get('roles') or {}).items():
        for t in types:
            kind_of.setdefault(tr.get(short(t), short(t)), kind)
    g = defaultdict(list)
    for r in present:
        if r in ('uncertain',):
            continue
        g[KIND_RO.get(kind_of.get(r), 'Alte produse')].append(r)
    out = [[k, v] for k, v in g.items()]
    if 'uncertain' in present:
        out.append(['Neclasificate (de verificat)', ['uncertain']])
    return out


def intents_from_pack(pack, present, finished_roles):
    tr = pack.get('type_roles') or {}
    out, required = [], {}
    for it in pack.get('intents') or []:
        if isinstance(it, str):
            continue
        iid = short(it.get('id', 'i%d' % len(out)))
        parts = []
        for s in it.get('slots') or []:
            cand = [tr.get(short(n), short(n)) for n in s.get('node_ids') or []] or [s.get('role')]
            alts = [c for c in dict.fromkeys(cand) if c in present]   # v20 (L121): every ALTERNATIVE of the slot the shop sells (bolts OR nuts), not only the first
            if not alts:
                continue
            m = re.fullmatch(r'\d+', str(s.get('qty_expr') or '1'))
            labs = role_labels(pack, alts)
            for role in alts:
                q = s.get('qty_ro') or (labs[role].lower() + (' (sau ' + ' / '.join(labs[x].lower() for x in alts if x != role) + ', după mașină)' if len(alts) > 1 else ''))   # the Romanian role name, never the English id («wheel bolt»)
                parts.append([role, q[:80], int(m.group()) if m else 1, 'buc'])
        if not parts or (len({p[0] for p in parts}) < 2 and sum(1 for s in it.get('slots') or [] if s.get('node_ids') or s.get('role')) > 2):   # v20.15 (L136): a goal with several products needs at least two the shop sells
            continue
        kind = it.get('kind') or ('starter' if re.search(r'start|nou|incep', iid) else 'gift' if re.search(r'gift|cadou', iid) else None)
        d = {'id': iid, 'name': it.get('goal_ro', iid), 'ph': [fold(p) for p in it.get('phrases_ro') or []], 'say': it.get('goal_ro', iid) + '.', 'buy': it.get('buy') or '', 'parts': parts}
        if kind:
            d['kind'] = kind
        out.append(d)
        required[iid] = [p[0] for p in parts if True]
    if not any(i.get('kind') == 'gift' for i in out):   # v20 (L122): always, even with no finished role: «cadou» then says what to find out first, never «nu vindem»
        out.append({'id': 'gift', 'kind': 'gift', 'name': 'Cadou: produse gata de folosit', 'ph': ['cadou', 'cadouri', 'gift', 'ce cadou', 'idee de cadou'], 'say': 'Produse gata de folosit, care nu depind de ce are cel care primește.', 'buy': '', 'parts': []})
    return out, required


def build_data(rows, roles, mapped, pack, shop, why=None):
    er = engine_roles(pack); mr = mounted_roles(pack)
    P, dropped = [], 0
    ub = shop.get('url_base') or ((shop.get('origin') or '').rstrip('/') + '/')
    for r in rows:
        role = roles.get(r['id'])
        if role == 'drop':
            dropped += 1; continue
        out = role_decided(role) and not judged(pack, role)   # K1: a role outside the market's scope: no ports, never a gift, the engine says «nu știm»
        sp = {} if out else (mapped.get(r['id']) or {}).get('sp') or {}
        u = r['url'][len(ub):] if r['url'].startswith(ub) else (r.get('slug') or r['url'])
        p = {'t': r['title'], 'u': u, 'r': role, 'b': r.get('brand'), 'p': r.get('price'), 'pmax': r.get('pmax', r.get('price')), 'price': r.get('price'), 'nv': r.get('nv', 1), 'st': r.get('stock'),
             'c': r.get('categories') or [], 'img': r.get('img'), 'sp': sp, 'i': len(P), 'finished': role not in er and role not in mr and judged(pack, role), 'needsHost': role in er or role in mr, 'hasSpec': bool(sp)}
        if p['finished']:
            p['sp'] = dict(p['sp']); p['sp']['fin'] = 'gata de folosit (rol din %s)' % ('categoria magazinului' if (why or {}).get(r['id'], '').startswith('category') else 'titlu')
            p['hasSpec'] = True
        cf = [] if out else sorted(a for a in ((mapped.get(r['id']) or {}).get('conflicts') or {}) if a not in sp)
        if cf: p['cf'] = cf   # class N38w (wheels 30w): a value the page gives twice, different: the engine says «nu știm» for its rules
        var = None if out else (mapped.get(r['id']) or {}).get('var')
        if var: p['var'] = var   # v20.17 (L140): the variants the page sells, with the values that differ; the engine gives a verdict per variant
        P.append(p)
    present = [x for x in dict.fromkeys(p['r'] for p in P)]
    labels = role_labels(pack, present)
    if 'uncertain' in labels:
        labels['uncertain'] = 'Neclasificate (de verificat)'
    fin = sorted({p['r'] for p in P if p['finished']})
    from portmatch.build import make_config   # v20.4 (L124): a goal needs a real section of the shop (one misread cable gave «Jante cu altă prindere»)
    INT, REQ = intents_from_pack(pack, make_config.present_roles({'P': P}), fin)
    data = {'P': P, 'ROLE': labels, 'GROUPS': groups_for(pack, present), 'INT': INT, 'REQUIRED': REQ, 'FORBID': {'gift': sorted(er & set(present))}}
    return data, {'dropped': dropped, 'products': len(P), 'roles': Counter(p['r'] for p in P)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('canonical'); ap.add_argument('--roles', required=True); ap.add_argument('--mapped', required=True); ap.add_argument('--pack', required=True); ap.add_argument('--shop'); ap.add_argument('--out', default='data_site.json')
    a = ap.parse_args(argv)
    can = jload(a.canonical)
    pack = jload(a.pack) if a.pack.endswith('.json') else load_pack(a.pack)
    roles = jload(a.roles)['roles']
    data, rep = build_data(can['rows'], roles, jload(a.mapped), pack, jload(a.shop, {}) if a.shop else {})
    jdump(data, a.out)
    print('data_site: %s' % {k: v for k, v in rep.items() if k != 'roles'})
    return 0


if __name__ == '__main__':
    sys.exit(main())
