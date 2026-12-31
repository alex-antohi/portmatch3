"""Generic check over every pack: a rule that can block on a PRODUCT value must give an explicit «Nu știm» when that
product value is missing and the buyer gave the value the rule compares it with (0 false allows).

The recurring false fit of every market: a check that can block acts only when the product has the value (`applies:
sp.x truthy`, or a `range_fit` that writes nothing when its product input is missing), so a product with the value
missing gets «Se potrivește» on its other parts alone. The engine holds back a fit when any rule writes an explicit
unknown part (31b9815); this test checks that such a part exists.

How (dynamic, with the real engine through portmatch/engine/rule_kinds_harness.js):
- a rule «can block» when its basis is physical / standard / safety / identity / list and, for a `table`, one case
  has `lvl: block` (for a `range_fit`, its `out_lvl` is not `warn`);
- it is checked when it reads at least one product path (`sp.*`) and one buyer path (`h.*`) outside its texts;
- for every role of the rule and every reference buyer of the market (knowledge/<market>/hosts.json) that gives all
  the buyer slots of the rule (or, when no buyer gives them all, one buyer merged from all of them), a product of that
  role with NO values (`sp = {}`) is evaluated with the whole pack;
- it passes when a part on the rule's slot is `unknown` (or `warn` / `block`: never «Se potrivește» either): the rule
  itself writes it (enum_fit `missing_prod`, a table case on the missing value) or an «unknown twin» on the same slot
  does; a part of another
  rule that reads only product values this rule reads also counts (when these are missing, so are those);
- a reference buyer for whom the rule's own gate is false on the buyer side alone (plugs that take both conductor
  kinds) is not used for that rule.
A rule whose missing value means «not needed» goes in EXEMPT with the reason. A pack whose failures belong to another
agent is marked xfail in XFAIL_PACKS with the failing rules named, so the lead can hand them out.
"""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from portmatch import paths
from portmatch.packs import load_pack

HARNESS = paths.ROOT / 'portmatch' / 'engine' / 'rule_kinds_harness.js'
KNOW = paths.ROOT / 'knowledge'
BLOCKING = {'physical', 'standard', 'safety', 'identity', 'list'}
TEXT_KEYS = {'msgs', 'msg', 'quote', 'note', 'src', 'evidence', 'evidence_id', 'evidence_url', 'evidence_quote',
             'evidence_ids', 'verified', 'tolerance', 'id', 'slot', 'labels', 'unit'}

# (market, rule id): why a missing product value means «not needed» (the rule then may stay silent)
EXEMPT = {
    ('pets', 'leash_fixed_kg'): 'a fixed lead\'s maximum dog weight is the page\'s own limit: most leads write none, and a page that says nothing demands nothing',
    ('3dprint', 'min_nozzle_stated'): 'the page\'s own demand for a minimum nozzle (list, with its quote): a page that says nothing demands nothing',
    ('3dprint', 'enclosure_required'): 'the page\'s own demand for an enclosure (list, with its quote): a page that says nothing demands nothing; '
                                       'the material rule enclosure_material warns for the others',
    ('aquarium', 'hose_size_device'): 'a UV unit, heater or diffuser with no hose pair on its page needs no hose check: most are put in the tank',
    ('coffee', 'pf_range'): 'the page range (basis list) reads only pf_range_mm; a product with no range AND no diameter gets «nu știm» '
                            'from pf_size_unread on slot pf (tested in test_coffee_pack.py); a product with a diameter and no range is '
                            'decided by pf_tool_size / pf_class, so a twin on pf_range would hold back every right size fit',
    ('3dprint', 'hardened_required'): 'the page\'s own demand for a hardened nozzle (list, with its quote): a page that says '
                                      'nothing demands nothing; abrasive fibres are covered by abrasive_nozzle, which writes '
                                      '«nu știm» when the buyer gives no nozzle material',
    ('irrigation', 'thread_gender'): 'a PE or drip fitting joins by the pipe and a zone controller has no thread: with no thread on the page the rule writes nothing (decision N4); the roles that always join by a thread (and a tap timer) give «nu știm», tested in test_irrigation_pack.py',
    ('irrigation', 'thread_size'): 'a PE or drip fitting joins by the pipe and a zone controller has no thread: with no thread on the page the rule writes nothing (decision N4); the roles that always join by a thread (and a tap timer) give «nu știm», tested in test_irrigation_pack.py',
    ('irrigation', 'thread_standard'): 'a PE or drip fitting joins by the pipe and a zone controller has no thread: with no thread on the page the rule writes nothing (decision N4); the roles that always join by a thread (and a tap timer) give «nu știm», tested in test_irrigation_pack.py',
    ('wheels', 'fastener_type'): 'it decides bolts against nuts by the ROLE and the buyer\'s fastener (no product value); its one product '
                                 'value, the stud kind, is checked in test_wheels_pack.py: a stud of unread kind on a bolt car is «nu știm»',
    ('wheels', 'ring_outer'): 'no reference car gives a rim bore (h.center_bore_mm is the rim\'s value, not the car\'s); the unread path '
                              '(ring_outer_unread, warn) is tested in test_wheels_pack.py with a rim bore added to a reference car',
    ('wheels', 'spacer_rim'): 'no reference car gives a rim bore (h.center_bore_mm is the rim\'s value, not the car\'s); the unread path '
                              '(spacer_hub_unread, unknown) is tested in test_wheels_pack.py with a rim bore added to a reference car',
}

# market: reason (failing rules listed) — packs another agent owns; the lead hands them out
XFAIL_PACKS = {   # state 2026-12-11 (twins round); the lead hands these out
}

MARKETS = sorted(d.name for d in KNOW.iterdir() if (d / 'pack' / '_index.json').exists())


def _paths(o, acc):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in TEXT_KEYS:
                _paths(v, acc)
    elif isinstance(o, list):
        for v in o:
            _paths(v, acc)
    elif isinstance(o, str):
        parts = o.split('.')
        if len(parts) >= 2 and parts[0] in ('sp', 'h'):
            acc.add((parts[0], parts[1]))


def can_block(r):
    if r.get('basis') not in BLOCKING:
        return False
    if r.get('kind') == 'table':
        return any(c.get('lvl') == 'block' for c in r.get('cases') or [])
    if r.get('kind') == 'range_fit':
        return r.get('out_lvl', 'block') == 'block'
    return True


def checked_rules(pack):
    out = []
    for r in (pack.get('engine') or {}).get('rules') or []:
        if not can_block(r):
            continue
        acc = set()
        _paths(r, acc)
        sp = sorted(a for k, a in acc if k == 'sp')
        h = sorted(a for k, a in acc if k == 'h')
        if sp and h:
            out.append((r, sp, h, sorted(_slots(r) | _covering_slots(pack, r, set(sp)))))
    return out


def _slots(r):
    return {s for s in [r.get('slot')] + [c.get('slot') for c in r.get('cases') or []] if s}


def _covering_slots(pack, rule, sp):
    """slots of the OTHER rules that read only product values this rule reads (bolt_seat for seat_radius): when this
    rule's values are missing, theirs are missing too, so their unknown part covers this rule"""
    out = set()
    for r in (pack.get('engine') or {}).get('rules') or []:
        if r is rule:
            continue
        acc = set()
        _paths(r, acc)
        rsp = {a for k, a in acc if k == 'sp'}
        if rsp and rsp <= sp:
            out |= _slots(r)
    return out


def _get(ctx, path):
    cur = ctx
    for k in str(path).split('.'):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def host_gate(c, h):
    """The gate (`applies`, `requires`) of a rule with only the buyer side known: True, False or None (depends on the
    product). A buyer for whom the gate is False is a buyer the rule deliberately does not concern (plugs that take
    both conductor kinds): the rule may stay silent for him."""
    if c is None or c is True:
        return True
    if 'all' in c:
        vs = [host_gate(x, h) for x in c['all']]
        return False if False in vs else (None if None in vs else True)
    if 'any' in c:
        vs = [host_gate(x, h) for x in c['any']]
        return True if True in vs else (None if None in vs else False)
    if 'not' in c:
        v = host_gate(c['not'], h)
        return None if v is None else not v
    p = str(c.get('p', ''))
    if not p.startswith('h.'):
        return None
    v = _get({'h': h}, p)
    empty = v is None or v == '' or v == []
    for op, a in c.items():
        if op == 'p':
            continue
        if isinstance(a, dict) or (isinstance(a, str) and a.split('.')[0] in ('sp', 'p', 'h', 'H', 'cls', 'vars')):
            return None
        if op == 'eq':
            ok = not empty and str(v) == str(a)
        elif op == 'ne':
            ok = empty or str(v) != str(a)
        elif op == 'in':
            ok = str(v) in [str(x) for x in a or []]
        elif op == 'nin':
            ok = str(v) not in [str(x) for x in a or []]
        elif op == 'truthy':
            ok = bool(v) == bool(a)
        elif op == 'falsy':
            ok = bool(v) != bool(a)
        elif op == 'empty':
            ok = empty == bool(a)
        else:
            return None
        if not ok:
            return False
    return True


def buyers(market):
    f = KNOW / market / 'hosts.json'
    if not f.exists():
        return {}
    return json.loads(f.read_text(encoding='utf-8')).get('hosts') or {}


def plan(market):
    """(pack, cases, meta): one case per (rule, role, buyer)."""
    pack = load_pack(market)
    hs = buyers(market)
    merged = {}
    for v in hs.values():
        for k, x in v.items():
            merged.setdefault(k, x)
    products, cases, meta, untestable = [], [], [], []
    for r, sp, h, slots in checked_rules(pack):
        if (market, r['id']) in EXEMPT:
            continue
        given = [(n, v) for n, v in hs.items() if all(v.get(s) not in (None, '', []) for s in h)]
        if not given:
            if all(merged.get(s) not in (None, '', []) for s in h):
                given = [('(merged buyer)', merged)]
            else:
                untestable.append('%s (no reference buyer gives %s)' % (r['id'], ', '.join('h.' + s for s in h if merged.get(s) in (None, '', []))))
                continue
        given = [(n, v) for n, v in given
                 if host_gate(r.get('applies'), v) is not False and host_gate(r.get('requires'), v) is not False]
        for role in r.get('roles') or ['(any)']:
            pi = len(products)
            products.append({'r': role, 't': 'x', 'sp': {}, 'p': 10.0, 'u': 'u', 's': True})
            for bn, bv in given:
                cases.append({'id': str(len(cases)), 'pi': pi, 'host': bv})
                meta.append((r['id'], role, bn, slots))
    return pack, products, cases, meta, untestable


def run_market(market):
    pack, products, cases, meta, untestable = plan(market)
    if not cases:
        return [], untestable
    g = {'name': market, 'engine': pack.get('engine') or {}, 'pack': pack, 'data': {'P': products}, 'cases': cases}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / 'in.json'
        f.write_text(json.dumps({'groups': [g]}, ensure_ascii=False), encoding='utf-8')
        res = subprocess.run(['node', str(HARNESS), str(f)], capture_output=True, text=True, encoding='utf-8')
    assert res.returncode == 0, res.stderr[:800]
    out = json.loads(res.stdout)['groups'][0]
    assert not out.get('error'), out.get('error')
    fails = {}
    for c, (rid, role, bn, slots) in zip(out['cases'], meta):
        ok = any(p['slot'] in slots and p['lvl'] in ('unknown', 'warn', 'block') for p in c['parts'])
        if not ok:
            fails.setdefault(rid, set()).add(role)
    return sorted('%s [%s]' % (rid, ', '.join(sorted(roles))) for rid, roles in fails.items()), untestable


def _params():
    out = []
    for m in MARKETS:
        marks = [pytest.mark.xfail(reason=XFAIL_PACKS[m], strict=False)] if m in XFAIL_PACKS else []
        out.append(pytest.param(m, marks=marks, id=m))
    return out


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not installed')
@pytest.mark.parametrize('market', _params())
def test_blocking_rule_has_unknown_twin(market):
    fails, untestable = run_market(market)
    msg = []
    if fails:
        msg.append('rules that stay silent on a missing product value (add an unknown twin on the same slot, or EXEMPT with a reason): ' + '; '.join(fails))
    if untestable:
        msg.append('rules no reference buyer can test (add the buyer slot to a buyer in hosts.json, or EXEMPT): ' + '; '.join(untestable))
    assert not msg, market + ': ' + ' | '.join(msg)


def test_exemptions_name_real_rules():
    for (m, rid), why in EXEMPT.items():
        assert why and len(why) > 20, (m, rid)
        ids = {r['id'] for r in (load_pack(m).get('engine') or {}).get('rules') or []}
        assert rid in ids, (m, rid)
