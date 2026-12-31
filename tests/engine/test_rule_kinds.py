"""The engine rule kinds that beads uses (table, range_fit, requires, enum_fit) and the verdict aggregation, run through
portmatch/engine/rule_kinds_harness.js (Node, no DOM, the same levers and engine.js that the bundle embeds).
Good cases and near-miss cases per kind; every verdict is also linted with SiteUX (label = LABELS[lvl], lintExplanation, labelProblems):
a rule kind that writes a text contradicting its label fails here. The kinds of other markets (thread_pair, quantity, contain, model_list, ...)
were removed in P2c with their levers (v1 keeps them). The cases below are the v1 cases of the kinds that stay."""
import json, subprocess, tempfile, re, shutil
from pathlib import Path

import pytest

from portmatch import paths

HERE = paths.ROOT / 'portmatch' / 'engine'

bad = []
def rec(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ((' ' + str(info)[:300]) if info and not ok else ''))
    if not ok: bad.append(name)

GROUPS, CHECKS = [], []   # a check = (group name, case id, name, want lvl|None, msg regex|None, forbid regex|None, extra fn)
def group(name, engine, products, cases, hosts=None, site=None, pack=None):
    data = {'P': products}
    if hosts is not None: data['HOSTS'] = hosts
    g = {'name': name, 'engine': engine, 'data': data, 'cases': [{'id': c[0], 'pi': c[1], 'host': c[2]} for c in cases]}
    if site: g['site'] = site
    if pack: g['pack'] = pack
    GROUPS.append(g)
    return g
def want(gname, cid, lvl=None, msg=None, forbid=None, **kw):
    CHECKS.append((gname, cid, lvl, msg, forbid, kw))
P = lambda r, sp=None, t='x', price=10.0: {'r': r, 't': t, 'sp': sp or {}, 'p': price, 'u': 'u', 's': True}

# ============ range_fit
RG = {'main_slots': [], 'rules': [
    {'id': 'heat', 'slot': 'heat', 'kind': 'range_fit', 'roles': ['heater'], 'basis': 'practice', 'x': {'expr': 'w / vol', 'vars': {'w': 'sp.w', 'vol': 'h.vol'}}, 'range': {'min': 0.5, 'max': 2}, 'edge': {'lo': 0.7, 'hi': 1.8}, 'unit': 'W/l',
     'msgs': {'ok': '{x} W/l: potrivit (0,5-2 W/l).', 'edge_lo': '{x} W/l: se potrivește, dar la limită (puțin; la cameră rece poate fi prea puțin).', 'edge_hi': '{x} W/l: se potrivește, dar la limită (mult).', 'below': 'Atenție: {x} W/l, sub {min} W/l.', 'above': 'Atenție: {x} W/l, peste {max} W/l.', 'missing_host': 'Nu știm: spune volumul acvariului.'}},
    {'id': 'vol', 'slot': 'vol', 'kind': 'range_fit', 'roles': ['tf'], 'basis': 'practice', 'x': 'h.vol', 'range_from': {'min': 'sp.vmin', 'max': 'sp.vmax'}, 'tol': 10, 'unit': 'l', 'quote': 'sp.q',
     'msgs': {'ok': 'Acvariul tău are {x} l, în intervalul {min}-{max} l.', 'tol_lo': 'Atenție: {x} l, puțin sub intervalul {min}-{max} l.', 'tol_hi': 'Atenție: {x} l, puțin peste intervalul {min}-{max} l.', 'below': 'Atenție: {x} l, sub {min} l.', 'above': 'Atenție: {x} l, peste {max} l.', 'missing_host': 'Nu știm: spune volumul acvariului.'}},
    {'id': 'volp', 'slot': 'volp', 'kind': 'range_fit', 'roles': ['tp'], 'basis': 'physical', 'x': 'h.vol', 'range_from': {'min': 'sp.vmin', 'max': 'sp.vmax'}, 'unit': 'l',
     'msgs': {'ok': '{x} l, în intervalul {min}-{max} l.', 'below': 'Nu se potrivește: {x} l, sub {min} l.', 'above': 'Nu se potrivește: {x} l, peste {max} l.'}},
    {'id': 'flow', 'slot': 'flow', 'kind': 'range_fit', 'roles': ['pump'], 'basis': 'practice', 'x': {'expr': 'n * q / flow', 'vars': {'n': 'h.n', 'q': {'path': 'sp.lph', 'agg': 'min'}, 'flow': 'h.flow'}}, 'range': {'max': 1}, 'edge': {'hi': 0.8}, 'edge_lvl': 'warn', 'unit': '',
     'msgs': {'ok': '{x} din debit: cu rezervă.', 'edge_hi': 'Atenție: {x} din debitul sursei, fără rezervă.', 'above': 'Atenție: {x} din debit, peste ce dă sursa.', 'missing_host': 'Nu știm: completează debitul și numărul.'}}]}
rp = [P('heater', {'w': 100}), P('tf', {'vmin': 60, 'vmax': 130, 'q': 'filtru 60-130 l'}), P('tp', {'vmin': 60, 'vmax': 130}), P('pump', {'lph': [300, 450]}), P('heater', {})]
rc = [('h_ok', 0, {'vol': 100}), ('h_edge_lo', 0, {'vol': 200}), ('h_edge_hi', 0, {'vol': 50}), ('h_near_ok', 0, {'vol': 142}), ('h_near_edge', 0, {'vol': 143}), ('h_low', 0, {'vol': 400}), ('h_high', 0, {'vol': 20}), ('h_nohost', 0, {}), ('h_noprod', 4, {'vol': 100}),
      ('v_ok', 1, {'vol': 100}), ('v_max', 1, {'vol': 130}), ('v_tol', 1, {'vol': 135}), ('v_out', 1, {'vol': 200}), ('v_below', 1, {'vol': 20}), ('vp_in', 2, {'vol': 100}), ('vp_out', 2, {'vol': 135}),
      ('f_ok', 3, {'n': 2, 'flow': 1000}), ('f_edge', 3, {'n': 3, 'flow': 1000}), ('f_over', 3, {'n': 5, 'flow': 1000}), ('f_partial', 3, {'n': 100})]
group('range', RG, rp, rc)
want('range', 'h_ok', 'fits', r'potrivit', 'la limită'); want('range', 'h_edge_lo', 'fits', 'la limită'); want('range', 'h_edge_hi', 'fits', 'la limită')
want('range', 'h_near_ok', 'fits', r'potrivit', 'la limită'); want('range', 'h_near_edge', 'fits', 'la limită')
want('range', 'h_low', 'warn'); want('range', 'h_high', 'warn'); want('range', 'h_nohost', 'unknown', 'volumul'); want('range', 'h_noprod', 'unknown')   # practice -> warn, never block; unknown input = unknown
want('range', 'v_ok', 'fits'); want('range', 'v_max', 'fits'); want('range', 'v_tol', 'warn', 'puțin peste'); want('range', 'v_out', 'warn'); want('range', 'v_below', 'warn')
want('range', 'vp_in', 'fits'); want('range', 'vp_out', 'block')   # the same range with a physical basis blocks
want('range', 'f_ok', 'fits'); want('range', 'f_edge', 'warn', 'fără rezervă'); want('range', 'f_over', 'warn'); want('range', 'f_partial', 'unknown')

# ============ requires
RQ = {'main_slots': [], 'sets': {'abrasive': ['CF', 'GF'], 'enc': ['ABS', 'ASA']}, 'rules': [
    {'id': 'abr', 'slot': 'nozmat', 'kind': 'requires', 'roles': ['fil'], 'basis': 'physical', 'applies': {'p': 'sp.mat', 'in_set': 'abrasive'}, 'known': {'p': 'h.nozmat', 'empty': False}, 'need': {'p': 'h.nozmat', 'eq': 'hardened'},
     'msgs': {'met': 'Duza din oțel călit rezistă la {sp.mat}.', 'unmet': 'Nu se potrivește: {sp.mat} uzează duza de alamă; ai nevoie de duză din oțel călit.', 'unknown': 'Nu știm din ce material e duza ta; {sp.mat} cere oțel călit.'}},
    {'id': 'enc', 'slot': 'encl', 'kind': 'requires', 'roles': ['fil'], 'basis': 'practice', 'applies': {'p': 'sp.mat', 'in_set': 'enc'}, 'need': {'p': 'h.encl', 'eq': 'yes'}, 'quote': 'sp.mq',
     'msgs': {'met': 'Ai incintă: {sp.mat} se printează bine.', 'unmet': 'Atenție: {sp.mat} se deformează fără incintă închisă.', 'unknown': 'Nu știm dacă ai incintă; {sp.mat} merge mai bine într-o incintă.'}},
    {'id': 'lst', 'slot': 'lst', 'kind': 'requires', 'roles': ['fil2'], 'basis': 'list', 'applies': {'p': 'sp.mat', 'truthy': True}, 'need': {'p': 'h.encl', 'eq': 'yes'}, 'quote': 'sp.mq', 'msgs': {'unmet': 'Nu se potrivește: pagina cere incintă.', 'unknown': 'Nu știm.'}}]}
rq = [P('fil', {'mat': 'CF'}), P('fil', {'mat': 'PLA'}), P('fil', {'mat': 'ABS', 'mq': 'ABS necesită incintă'}), P('fil2', {'mat': 'ABS', 'mq': 'Necesită incintă'}), P('fil2', {'mat': 'ABS'})]
rc2 = [('abr_brass', 0, {'nozmat': 'brass'}), ('abr_hard', 0, {'nozmat': 'hardened'}), ('abr_unk', 0, {}), ('plain', 1, {'nozmat': 'brass', 'encl': 'no'}), ('abs_no', 2, {'encl': 'no'}), ('abs_yes', 2, {'encl': 'yes'}), ('abs_unk', 2, {}),
       ('list_q', 3, {'encl': 'no'}), ('list_noq', 4, {'encl': 'no'}), ('indep', 2, {'encl': 'no', 'nozmat': 'brass'})]
group('requires', RQ, rq, rc2)
want('requires', 'abr_brass', 'block', 'oțel călit'); want('requires', 'abr_hard', 'fits'); want('requires', 'abr_unk', 'unknown', 'oțel călit'); want('requires', 'plain', 'unknown', 'nimic|nu se leagă|x')
want('requires', 'abs_no', 'warn', 'incintă'); want('requires', 'abs_yes', 'fits'); want('requires', 'abs_unk', 'unknown'); want('requires', 'list_q', 'block'); want('requires', 'list_noq', 'unknown')   # practice -> warn; list basis blocks only with a quote
want('requires', 'indep', 'warn')

# enum_fit match_lvl: the same value is not enough for a fit (a socket family, a maker's name for several mounts)
ML = {'main_slots': ['sock'], 'rules': [{'id': 'sock', 'slot': 'sock', 'kind': 'enum_fit', 'roles': ['chip'], 'basis': 'standard', 'host': 'h.sock', 'prod': 'sp.sock', 'match_lvl': {'a1': 'warn', 'b2': 'unknown'},
     'msgs': {'fits': 'Soclu {prod_lab}, ca al tău.', 'match_warn': 'Atenție: soclul {prod_lab} e același; verifică lista plăcii.', 'match_unknown': 'Nu știm: {prod_lab} are mai multe prinderi.', 'block': 'Nu se potrivește: alt soclu.', 'missing_prod': 'Nu știm: pagina nu scrie soclul.'}},
    {'id': 'all', 'slot': 'sock', 'kind': 'enum_fit', 'roles': ['board'], 'basis': 'standard', 'host': 'h.sock', 'prod': 'sp.sock', 'match_lvl': {'*': 'warn'},
     'msgs': {'fits': 'Soclu {prod_lab}, ca al tău.', 'match_warn': 'Atenție: soclul {prod_lab} e același; verifică lista plăcii.', 'block': 'Nu se potrivește: alt soclu.', 'missing_prod': 'Nu știm: pagina nu scrie soclul.'}}]}
group('mlvl', ML, [P('chip', {'sock': 'a1'}), P('chip', {'sock': 'b2'}), P('chip', {'sock': 'c3'}), P('board', {'sock': 'c3'}), P('chip', {})],
      [('w', 0, {'sock': 'a1'}), ('u', 1, {'sock': 'b2'}), ('f', 2, {'sock': 'c3'}), ('star', 3, {'sock': 'c3'}), ('b', 0, {'sock': 'c3'}), ('bs', 3, {'sock': 'a1'}), ('m', 4, {'sock': 'a1'})])
want('mlvl', 'w', 'warn', 'verifică lista'); want('mlvl', 'u', 'unknown', 'mai multe'); want('mlvl', 'f', 'fits'); want('mlvl', 'star', 'warn', 'verifică lista')
want('mlvl', 'b', 'block'); want('mlvl', 'bs', 'block'); want('mlvl', 'm', 'unknown')

# ============ enum_fit
EN = {'main_slots': ['conn', 'nm', 'hose', 'std'], 'labels': {'conn': {'usbc': 'USB-C', 'lightning': 'Lightning', 'micro': 'micro-USB'}}, 'rules': [
    {'id': 'conn', 'slot': 'conn', 'kind': 'enum_fit', 'roles': ['cable'], 'basis': 'standard', 'host': 'h.conn', 'prod': 'sp.conn', 'enum': ['usbc', 'lightning', 'micro'], 'aliases': {'type-c': 'usbc', 'type c': 'usbc', 'usb-c': 'usbc'}, 'wildcard': ['both'], 'labels': 'conn', 'quote': 'sp.cq',
     'msgs': {'fits': 'Conector {prod_lab}, ca al telefonului tău.', 'block': 'Nu se potrivește: cablul are {prod_lab}, iar tu ai {host_lab}.', 'missing_prod': 'Nu știm: pagina nu scrie conectorul.'}},
    {'id': 'nm', 'slot': 'nm', 'kind': 'enum_fit', 'roles': ['resin'], 'basis': 'standard', 'mode': 'num', 'tol': 5, 'host': 'h.nm', 'prod': 'sp.nm', 'msgs': {'fits': 'Rășina de {prod} nm se potrivește cu imprimanta de {host} nm.', 'block': 'Nu se potrivește: rășina e de {prod} nm, iar imprimanta de {host} nm (385 și 405 nu se amestecă).', 'missing_prod': 'Nu știm: pagina nu scrie lungimea de undă.'}},
    {'id': 'hose', 'slot': 'hose', 'kind': 'enum_fit', 'roles': ['hose'], 'basis': 'standard', 'mode': 'pair', 'tol': 0.5, 'host': 'h.hose', 'prod': 'sp.hose', 'msgs': {'fits': 'Furtun {prod} mm, ca al tău ({host}).', 'block': 'Nu se potrivește: furtunul e {prod} mm, iar tu ai {host} mm.', 'missing_prod': 'Nu știm: pagina nu scrie diametrul.'}},
    {'id': 'std', 'slot': 'std', 'kind': 'enum_fit', 'roles': ['std'], 'basis': 'standard', 'host': 'h.std', 'prod': 'sp.std', 'enum': ['bsp', 'npt'], 'quote': 'sp.sq', 'msgs': {'fits': 'Pagina spune {prod|up}, ca al tău.', 'block': 'Nu se potrivește: pagina spune {prod|up}, iar al tău e {host|up}.', 'missing_prod': 'Nu știm: pagina nu scrie dacă e BSP sau NPT.'}}]}
enp = [P('cable', {'conn': 'usbc'}), P('cable', {'conn': 'lightning'}), P('cable', {'conn': ['usbc', 'lightning']}), P('cable', {'conn': 'both'}), P('cable', {'conn': 'Type-C'}), P('cable', {}), P('cable', {'conn': 'firewire'}), P('resin', {'nm': 405}), P('resin', {'nm': 385}), P('resin', {}), P('resin', {'nm': 408}),
       P('hose', {'hose': '12/16'}), P('hose', {'hose': '16/22'}), P('hose', {'hose': '12/16.4'}), P('hose', {'hose': '12/17'}), P('std', {'std': 'bsp', 'sq': 'filet BSP'}), P('std', {'std': 'npt', 'sq': 'filet NPT'})]
enc = [('usb_ok', 0, {'conn': 'usbc'}), ('usb_block', 1, {'conn': 'usbc'}), ('usb_list', 2, {'conn': 'lightning'}), ('usb_wild', 3, {'conn': 'micro'}), ('usb_alias', 4, {'conn': 'usbc'}), ('usb_none', 5, {'conn': 'usbc'}), ('usb_enum', 6, {'conn': 'usbc'}), ('usb_hostenum', 0, {'conn': 'firewire'}), ('usb_nohost', 0, {}),
       ('nm_ok', 7, {'nm': 405}), ('nm_bad', 8, {'nm': 405}), ('nm_none', 9, {'nm': 405}), ('nm_tol', 10, {'nm': 405}), ('h_ok', 11, {'hose': '12/16'}), ('h_bad', 12, {'hose': '12/16'}), ('h_tol', 13, {'hose': '12/16'}), ('h_out', 14, {'hose': '12/16'}),
       ('s_ok', 15, {'std': 'bsp'}), ('s_bad', 16, {'std': 'bsp'}), ('s_swap', 15, {'std': 'npt'})]
group('enum', EN, enp, enc)
want('enum', 'usb_ok', 'fits', 'USB-C'); want('enum', 'usb_block', 'block', 'Lightning'); want('enum', 'usb_list', 'fits'); want('enum', 'usb_wild', 'fits'); want('enum', 'usb_alias', 'fits'); want('enum', 'usb_none', 'unknown'); want('enum', 'usb_enum', 'unknown'); want('enum', 'usb_hostenum', 'unknown'); want('enum', 'usb_nohost', 'unknown')
want('enum', 'nm_ok', 'fits'); want('enum', 'nm_bad', 'block', '385'); want('enum', 'nm_none', 'unknown'); want('enum', 'nm_tol', 'fits'); want('enum', 'h_ok', 'fits'); want('enum', 'h_bad', 'block'); want('enum', 'h_tol', 'fits'); want('enum', 'h_out', 'block')
want('enum', 's_ok', 'fits'); want('enum', 's_bad', 'block'); want('enum', 's_swap', 'block')

# ============ a predicate value with an offset: {"path": ..., "add": n} (a range end, «in the last 2 cm»)
AD = {'main_slots': ['n'], 'rules': [{'id': 'end', 'slot': 'n', 'kind': 'table', 'basis': 'practice', 'roles': ['c'], 'cases': [
    {'when': {'p': 'h.neck', 'gte': {'path': 'sp.hi', 'add': -2}}, 'lvl': 'warn', 'msg': 'Atenție: aproape de capăt.'},
    {'when': {'p': 'h.neck', 'empty': False}, 'lvl': 'fits', 'msg': 'Se potrivește.'}]}]}
group('offset', AD, [P('c', {'hi': 40}), P('c', {})], [('o_end', 0, {'neck': 38}), ('o_in', 0, {'neck': 37}), ('o_noprod', 1, {'neck': 90})])
want('offset', 'o_end', 'warn'); want('offset', 'o_in', 'fits'); want('offset', 'o_noprod', 'fits')   # no value = the offset is no value either, never 0 - 2

# ============ aggregation through SiteUX (block > unknown main > warn > fits; independent warning survives; label = LABELS)
AG = {'main_slots': ['conn'], 'labels': {'conn': {'usbc': 'USB-C'}}, 'rules': [
    {'id': 'conn', 'slot': 'conn', 'kind': 'enum_fit', 'roles': ['cable'], 'basis': 'standard', 'host': 'h.conn', 'prod': 'sp.conn', 'labels': 'conn', 'msgs': {'fits': 'Conector {prod_lab}, ca al tău.', 'block': 'Nu se potrivește: alt conector.', 'missing_prod': 'Nu știm: pagina nu scrie conectorul.'}},
    {'id': 'len', 'slot': 'len', 'kind': 'range_fit', 'roles': ['cable'], 'basis': 'practice', 'x': 'h.len', 'range': {'min': 0.5, 'max': 2}, 'unit': 'm', 'msgs': {'ok': 'Lungime {x} m: în regulă.', 'below': 'Atenție: {x} m e prea scurt.', 'above': 'Atenție: {x} m e lung pentru acest cablu.'}}]}
agp = [P('cable', {'conn': 'usbc'}), P('cable', {})]
agc = [('ag_warn', 0, {'conn': 'usbc', 'len': 5}), ('ag_fits', 0, {'conn': 'usbc', 'len': 1}), ('ag_unknown_main', 1, {'conn': 'usbc', 'len': 1}), ('ag_warn_kept', 1, {'conn': 'usbc', 'len': 5}), ('ag_block', 0, {'conn': 'micro', 'len': 1})]
group('agg', AG, agp, agc)
want('agg', 'ag_warn', 'warn', 'lung'); want('agg', 'ag_fits', 'fits'); want('agg', 'ag_unknown_main', 'unknown'); want('agg', 'ag_warn_kept', 'unknown', None, None, notes=r'lung'); want('agg', 'ag_block', 'block')

# lead decision 2026-12-11 (0 false allows): an explicit «nu știm» part of ANY rule, main slot or not, keeps the verdict from fits (and from
# warn): at best unknown. A rule that must not hold back a fit writes no part. Invented pack: a main size enum, an optional check table
# (writes unknown when the product value is missing and the buyer's setup checks it), an optional practice warning, an optional silent rule.
UK = {'main_slots': ['size'], 'rules': [
    {'id': 'size', 'slot': 'size', 'kind': 'enum_fit', 'roles': ['gizmo'], 'basis': 'standard', 'host': 'h.size', 'prod': 'sp.size', 'msgs': {'fits': 'Mărimea {prod_lab}, ca a ta.', 'block': 'Nu se potrivește: altă mărime.', 'missing_prod': 'Nu știm: pagina nu scrie mărimea.'}},
    {'id': 'check', 'slot': 'check', 'kind': 'table', 'roles': ['gizmo'], 'basis': 'practice', 'cases': [
        {'when': {'all': [{'p': 'h.check', 'eq': 'yes'}, {'p': 'sp.check', 'empty': True}]}, 'lvl': 'unknown', 'msg': 'Nu știm: pagina nu scrie dacă piesa trece verificarea.'},
        {'when': {'all': [{'p': 'h.check', 'eq': 'yes'}, {'p': 'sp.check', 'eq': 'no'}]}, 'lvl': 'warn', 'msg': 'Atenție: piesa nu trece verificarea.'}]},
    {'id': 'tint', 'slot': 'tint', 'kind': 'table', 'roles': ['gizmo'], 'basis': 'practice', 'cases': [{'when': {'p': 'sp.tint', 'eq': 'red'}, 'lvl': 'warn', 'msg': 'Atenție: piesa e roșie.'}]},
    {'id': 'quiet', 'slot': 'quiet', 'kind': 'table', 'roles': ['gizmo'], 'basis': 'practice', 'cases': [{'when': {'p': 'h.check', 'eq': 'yes'}}]}]}
ukp = [P('gizmo', {'size': 'a'}), P('gizmo', {'size': 'a', 'check': 'yes'}), P('gizmo', {'size': 'a', 'tint': 'red'}), P('gizmo', {'size': 'b'})]
ukc = [('uk_optional_unknown', 0, {'size': 'a', 'check': 'yes'}), ('uk_no_part_fits', 0, {'size': 'a', 'check': 'no'}), ('uk_value_given_fits', 1, {'size': 'a', 'check': 'yes'}),
       ('uk_warn_and_unknown', 2, {'size': 'a', 'check': 'yes'}), ('uk_warn_only', 2, {'size': 'a'}), ('uk_block_wins', 3, {'size': 'a', 'check': 'yes'})]
group('unknown_part', UK, ukp, ukc)
want('unknown_part', 'uk_optional_unknown', 'unknown', r'trece verificarea', None, notes=r'ca a ta')
want('unknown_part', 'uk_no_part_fits', 'fits'); want('unknown_part', 'uk_value_given_fits', 'fits')
want('unknown_part', 'uk_warn_and_unknown', 'unknown', r'trece verificarea', None, notes=r'roșie')   # the independent warning is never lost (L103)
want('unknown_part', 'uk_warn_only', 'warn', r'roșie'); want('unknown_part', 'uk_block_wins', 'block')

# ============ v15 engine requests (ENGINE_REQUESTS.md 1-7); these tests were written BEFORE the engine change
EXPR_WANT = []   # (group, id, wanted JSON value): JS expressions evaluated in the engine context (T = window.__test)
def ex(gname, eid, js, want_value):
    EXPR_WANT.append((gname, eid, want_value))
    for g in GROUPS:
        if g['name'] == gname: g.setdefault('exprs', []).append({'id': eid, 'js': js})

# ---- 5. range_fit reads {v, q} values (value + quote)
VQ = {'main_slots': [], 'rules': [
    {'id': 'et', 'slot': 'et', 'kind': 'range_fit', 'roles': ['rim'], 'basis': 'practice', 'x': 'sp.et', 'range_from': {'min': 'h.et_min', 'max': 'h.et_max'}, 'unit': 'mm',
     'msgs': {'ok': 'ET {x}: în intervalul mașinii.', 'below': 'Atenție: ET {x} e sub {min}. Pagina: «{q}».', 'above': 'Atenție: ET {x} e peste {max}. Pagina: «{q}».'}},
    {'id': 'w', 'slot': 'w', 'kind': 'range_fit', 'roles': ['rim2'], 'basis': 'practice', 'x': 'h.w', 'range_from': {'min': 'sp.wr.lo', 'max': 'sp.wr.hi'}, 'unit': 'J',
     'msgs': {'ok': '{x} J: în interval ({range}).', 'below': 'Atenție: {x} J sub {min}.', 'above': 'Atenție: {x} J peste {max}.'}},
    {'id': 'expr', 'slot': 'ex', 'kind': 'range_fit', 'roles': ['rim3'], 'basis': 'practice', 'x': {'expr': 'a * 2', 'vars': {'a': 'sp.a'}}, 'range': {'max': 10}, 'unit': '', 'msgs': {'ok': '{x}: în limită.', 'above': 'Atenție: {x} peste {max}.'}}]}
vqp = [P('rim', {'et': {'v': 20, 'q': 'ET20'}}), P('rim', {'et': 20}), P('rim', {'et': {'v': None, 'q': 'ET?'}}), P('rim2', {'wr': {'lo': {'v': 5, 'q': 'de la 5'}, 'hi': {'v': 10, 'q': 'până la 10'}}}), P('rim3', {'a': {'v': 6, 'q': '6 buc'}})]
vqc = [('et_out', 0, {'et_min': 30, 'et_max': 45}), ('et_in', 0, {'et_min': 15, 'et_max': 25}), ('et_plain_still_works', 1, {'et_min': 30, 'et_max': 45}), ('et_v_null_is_missing', 2, {'et_min': 30, 'et_max': 45}), ('bounds_vq_in', 3, {'w': 7}), ('bounds_vq_out', 3, {'w': 12}), ('expr_vq', 4, {})]
group('range_vq', VQ, vqp, vqc)
want('range_vq', 'et_out', 'warn', r'ET20'); want('range_vq', 'et_in', 'fits'); want('range_vq', 'et_plain_still_works', 'warn'); want('range_vq', 'et_v_null_is_missing', 'unknown')
want('range_vq', 'bounds_vq_in', 'fits'); want('range_vq', 'bounds_vq_out', 'warn'); want('range_vq', 'expr_vq', 'warn', '12')
ex('range_vq', 'quote_is_kept_in_the_part', 'T.evalFit(T.P[0], {et_min: 30, et_max: 45}).parts[0].quote', 'ET20')


# v20 (L121, 11b): a numeric enum shows Romanian numbers («139,7 mm», never «139.7 mm»)
NF = {'main_slots': ['pcd'], 'rules': [{'id': 'pcd', 'slot': 'pcd', 'kind': 'enum_fit', 'roles': ['wheel_spacer'], 'basis': 'standard', 'host': 'h.pcd', 'prod': 'sp.pcd', 'mode': 'num', 'tol': 0.1,
      'msgs': {'fits': 'Se potrivește: pagina scrie {prod_lab} mm, iar tu ai {host_lab} mm.', 'block': 'Nu se potrivește: pagina scrie {prod_lab} mm, iar tu ai {host_lab} mm.'}}]}
group('numfmt', NF, [P('wheel_spacer', {'pcd': 139.7})], [('ro_decimal', 0, {'pcd': 114.3})])
want('numfmt', 'ro_decimal', 'block', r'139,7 mm, iar tu ai 114,3 mm', r'139\.7|114\.3')

# ============ run
tmp = Path(tempfile.mkdtemp()) / 'in.json'
tmp.write_text(json.dumps({'groups': GROUPS}, ensure_ascii=False), encoding='utf-8')
if shutil.which('node') is None:
    pytest.skip('node is not installed', allow_module_level=True)
r = subprocess.run(['node', str(HERE / 'rule_kinds_harness.js'), str(tmp)], capture_output=True, text=True, encoding='utf-8')
assert r.returncode == 0 and r.stdout, 'HARNESS FAILED ' + r.stderr[-800:]
OUT = {g['name']: g for g in json.loads(r.stdout)['groups']}
for g in OUT.values():
    if g.get('error'): rec('GROUP_loads_' + g['name'], False, g['error'][:500])
byid = {n: {c['id']: c for c in g.get('cases', [])} for n, g in OUT.items()}

KINDS = ['table', 'range_fit', 'requires', 'enum_fit']
have = (OUT.get('range') or {}).get('kinds') or []
rec('KINDS_are_the_beads_kinds', sorted(have) == sorted(KINDS), have)
doc = (HERE / 'RULE_KINDS.md').read_text(encoding='utf-8')
rec('KINDS_all_documented', all(re.search(r'###\s+3\.\d+\s+`%s`' % k, doc) for k in KINDS), [k for k in KINDS if not re.search(r'###\s+3\.\d+\s+`%s`' % k, doc)])

for gname, cid, lvl, msg, forbid, kw in CHECKS:
    c = byid.get(gname, {}).get(cid)
    name = '%s/%s' % (gname, cid)
    if c is None: rec(name, False, 'case missing (group error?)'); continue
    probs = []
    if lvl is not None and c['lvl'] != lvl: probs.append('lvl %s, expected %s | %s' % (c['lvl'], lvl, c['msg'][:120]))
    alltxt = (c['msg'] or '') + ' ' + ' '.join(c.get('notes') or [])
    if msg and not re.search(msg, c['msg'] or '', re.I): probs.append('msg lacks /%s/ | %s' % (msg, (c['msg'] or '')[:140]))
    if forbid and re.search(forbid, c['msg'] or '', re.I): probs.append('msg has forbidden /%s/ | %s' % (forbid, (c['msg'] or '')[:140]))
    if 'notes' in kw and not re.search(kw['notes'], alltxt, re.I): probs.append('notes lack /%s/ | %s' % (kw['notes'], alltxt[:140]))
    if 'msg_re_extra' in kw and not re.search(kw['msg_re_extra'], alltxt, re.I): probs.append('text lacks /%s/ | %s' % (kw['msg_re_extra'], alltxt[:140]))
    if 'bridge' in kw and bool(c.get('bridge')) != kw['bridge']: probs.append('bridge flag %s' % c.get('bridge'))
    if 'shown' in kw and bool(c.get('shownWhenBlocked')) != kw['shown']: probs.append('shown-when-blocked %s' % c.get('shownWhenBlocked'))
    if 'conflict' in kw and bool(c.get('conflicts')) != kw['conflict']: probs.append('conflict %s' % bool(c.get('conflicts')))
    if kw.get('no_fits_slot') and any(x['slot'] == kw['no_fits_slot'] and x['lvl'] == 'fits' for x in c.get('parts') or []): probs.append('a premise wrote a fits part on slot %s' % kw['no_fits_slot'])   # v20: a premise is never the reason of a fit
    rec(name, not probs, '; '.join(probs))

# every verdict goes through site_ux: label = LABELS[lvl]; no explanation lint; no label problems; a fits text never says unknown/no
LAB = {'fits': 'Se potrivește', 'warn': 'Atenție', 'block': 'Nu se potrivește', 'unknown': 'Nu știm încă'}
lint, n = [], 0
for gname, cs in byid.items():
    for cid, c in cs.items():
        n += 1
        if c['label'] != LAB[c['lvl']]: lint.append('%s/%s label %s for %s' % (gname, cid, c['label'], c['lvl']))
        for x in (c['lint'] or []) + (c['labelProblems'] or []): lint.append('%s/%s %s | %s' % (gname, cid, x, (c['msg'] or '')[:80]))
rec('SITE_UX_label_and_lint_on_%d_verdicts' % n, not lint, lint[:6])


for gname, eid, wantv in EXPR_WANT:
    got = ((OUT.get(gname) or {}).get('exprs') or {}).get(eid, '<<missing>>')
    rec('EXPR_%s/%s' % (gname, eid), got == wantv, 'got %r, wanted %r' % (got, wantv))

def test_rule_kinds():
    assert not bad, bad
