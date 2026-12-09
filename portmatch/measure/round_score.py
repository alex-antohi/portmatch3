#!/usr/bin/env python3
"""One learning ROUND of a market = a CLIENT SIMULATION on a NEW shop (Alex, 2026-11-30: a shop does not have
to be right at its first build; we measure whether, with its rebuilds, a client's data comes out right, and at what cost).

  python -m portmatch.measure.round_score <market> <build>                 the first-build numbers, the worst 5 roles + the market state
  python -m portmatch.measure.round_score <market> <build> --add [--note "..."]          record the FIRST build (set 1): information
  python -m portmatch.measure.round_score <market> <build> --final --iterations N --hours H [--result golden/final_result.json]
                                                                           record the FINAL data (set 2, a fresh checker) + the question check
  python -m portmatch.measure.round_score <market> --state                 the market state, the rebuilds trend, the plateau warning
(<build> = the build folder of a shop, store/shops/<id>. stdout is short: the numbers, at most 5 roles, the market line last.)

Store: knowledge/<pack>/rounds.json = {"thresholds": {...}, "rounds": [{shop, first: {...}, final: {...}, iterations, agent_hours}]}.
A round PASSES on its FINAL data (set 2, written at the end by an independent checker that never saw the shop): the thresholds below, AND
the question check (`portmatch/review/question_check.py`): at most max_automatable_pct of the admin's value questions were ones we could have
answered (we sell the automation). The first build (set 1) and the number of rebuilds are reported: the rebuilds should fall from one new
shop to the next (that is the learning). Rounds recorded before 2026-11-30 have a first build only: they count as not passed.
The thresholds, on the final set: held-out correct >= min_correct_pct, false allows <= max_false_allows,
OUR «nu știm» answers <= max_unknown_pct (a high score made of «nu știm» is not useful to a buyer: 14w had 96% with 64% «nu știm», L135),
every value the shop did not write has its question for the shop admin (gap_not_asked <= max_gap_not_asked), and products with a role >= min_roles_pct.

«nu știm» has two causes (G19, Alex 2026-11-29):
  shop  the page does not give the value: the checker's `expect` accepts `unknown`. Normal: it is a question for the shop admin in the
        review queue (owner / expert item on that product), and a selling point («x products of your shop need a review»).
  ours  the checker expects a verdict (the page gives the value) and we answer «nu știm»: we did not read it. The threshold is on this one.
The admin count of the shop (questions, products) is reported with every round. READY = the last `need_in_a_row` rounds all pass. A failing round resets the count.
The thresholds are Alex's to set; the defaults are written in the store with `set_by`.
"""
import argparse, json, re, sys
from pathlib import Path

from portmatch import packs, paths
from portmatch.ids import key
ROOT = paths.ROOT
DEFAULT = {'need_in_a_row': 3, 'min_correct_pct': 90.0, 'max_false_allows': 0, 'max_unknown_pct': 25.0, 'min_roles_pct': 95.0,
           'max_gap_not_asked': 0, 'max_automatable_pct': 5.0, 'plateau_rounds': 3,
           'set_by': 'default (2026-11-28); max_unknown_pct is on OUR «nu știm» only, max_gap_not_asked added (Alex, 2026-11-29); '
                     'rounds pass on the FINAL data after rebuilds, max_automatable_pct and plateau_rounds added (Alex, 2026-11-30)'}
ASKS = ('owner', 'expert')   # the review items the shop admin sees


def queue_of(d):
    """the review queue of the build, made now from the build files (run_auto does not write it); the saved file if that fails"""
    try:
        from portmatch.review import review_queue; return review_queue.build(d)
    except Exception:
        p = Path(d) / 'review_queue.json'
        return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def pack_of(market):
    """the pack folder (knowledge/<pack>/) of a market: the pack of that name, else the pack whose round store names the market
    («market» in knowledge/<pack>/rounds.json: the beads rounds live in knowledge/craft/), else the market name itself (a new store)"""
    if paths.pack_dir(market).is_dir():
        return market
    for d in sorted(x for x in paths.KNOWLEDGE.iterdir() if (x / 'rounds.json').is_file()):
        try:
            if json.loads((d / 'rounds.json').read_text(encoding='utf-8')).get('market') == market:
                return d.name
        except ValueError:
            continue
    return market


def store_path(market):
    return paths.KNOWLEDGE / pack_of(market) / 'rounds.json'


def load(market):
    p = store_path(market)
    st = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'market': market, 'thresholds': dict(DEFAULT), 'rounds': []}
    st['thresholds'] = dict(DEFAULT, **(st.get('thresholds') or {}))
    return st


def measure(site_dir, result='golden/holdout_result_first_build.json', roles_pct=None, queue=False):
    """the numbers of one round from the held-out result of the FIRST build. queue: the review queue (False = make it now)"""
    d = Path(site_dir); r = json.loads((d / result).read_text(encoding='utf-8')); rows = r.get('rows') or []
    n = len(rows) or r.get('cases') or 0
    ok = sum(1 for x in rows if x.get('result') == 'ok') if rows else r.get('correct', 0)
    fa = sum(1 for x in rows if x.get('result') == 'FALSE ALLOW') if rows else r.get('false_allows', 0)
    unk = sum(1 for x in rows if x.get('lvl') == 'unknown')
    if roles_pct is None:
        P = (json.loads((d / 'data_site.json').read_text(encoding='utf-8')) if (d / 'data_site.json').exists() else {}).get('P') or []
        roles_pct = packs.roles_pct(P)   # K1: only no role / `uncertain` is a miss; every catalogue role counts
    m = {'shop': d.name, 'cases': n, 'correct_pct': round(100.0 * ok / n, 1) if n else 0.0, 'false_allows': fa,
         'unknown_pct': round(100.0 * unk / n, 1) if n else 0.0, 'roles_pct': roles_pct, 'result_file': result}
    m.update(gaps(d, rows, queue_of(d) if queue is False else queue, n)); return m


def gaps(d, rows, Q, n):
    """G19: «nu știm» of the shop (the checker accepts unknown) vs ours; each shop gap must have its question for the admin"""
    shop = [x for x in rows if x.get('lvl') == 'unknown' and 'unknown' in (x.get('expect') or [])]
    ours = sum(1 for x in rows if x.get('lvl') == 'unknown') - len(shop)
    nocheck = [x for x in shop if 'unk_slots' in x and not x['unk_slots']]   # no rule reads a value of this product: nothing to ask
    shop = [x for x in shop if x not in nocheck]
    pct = lambda k: round(100.0 * k / n, 1) if n else 0.0
    out = {'unknown_shop_pct': pct(len(shop)), 'unknown_nocheck_pct': pct(len(nocheck)), 'unknown_ours_pct': pct(ours)}
    if Q is None:   # no review queue: no shop gap has its question
        return dict(out, gap_not_asked=len(shop), gap_not_asked_ids=[x['id'] for x in shop])
    asked = {key(p.get('u')) for i in Q.get('items') or [] if i.get('audience') in ASKS for p in i.get('products') or []}
    P = None; cases = {}; miss = []
    for x in shop:
        u = x.get('u')
        if not u:   # an older result: the product from the case, as golden.py finds it
            from portmatch.measure import golden
            if P is None:
                P = (json.loads((d / 'data_site.json').read_text(encoding='utf-8')) if (d / 'data_site.json').exists() else {}).get('P') or []
                hp = d / 'golden' / 'holdout.json'
                cases = {c['id']: c for c in json.loads(hp.read_text(encoding='utf-8')).get('cases') or []} if hp.exists() else {}
            c = cases.get(x['id']); u = golden.find_product(P, c['product'], golden.shop_ids(d))[0] if c else None
        if not u or key(u) not in asked: miss.append(x['id'])
    s = Q.get('summary') or {}; nP = Q.get('products') or 0
    out.update({'gap_not_asked': len(miss), 'gap_not_asked_ids': miss,
                'admin_questions': sum((s.get('by_audience') or {}).get(a, 0) for a in ASKS),
                'admin_products': s.get('products_needing_owner', 0),
                'admin_products_pct': round(100.0 * s.get('products_needing_owner', 0) / nP, 1) if nP else None})
    return out


def by_role(site_dir, result='golden/holdout_result_first_build.json'):
    """the round's numbers split per product role, the role with the most «nu știm» answers first (class G8): one number for the shop
    hides which role fails. The role comes from the result row (`r`, golden.py) or, for an older result, from a UNIQUE title in data_site.json."""
    d = Path(site_dir); rows = json.loads((d / result).read_text(encoding='utf-8')).get('rows') or []
    P = (json.loads((d / 'data_site.json').read_text(encoding='utf-8')) if (d / 'data_site.json').exists() else {}).get('P') or []
    seen = {}
    for p in P: seen.setdefault(p.get('t'), set()).add(p.get('r') or 'uncertain')
    g = {}
    for x in rows:
        r = x.get('r') or (next(iter(seen[x['t']])) if len(seen.get(x.get('t')) or ()) == 1 else '?')
        a = g.setdefault(r, {'role': r, 'cases': 0, 'ok': 0, 'unknown': 0, 'false_allows': 0})
        a['cases'] += 1; a['ok'] += x.get('result') == 'ok'; a['unknown'] += x.get('lvl') == 'unknown'; a['false_allows'] += x.get('result') == 'FALSE ALLOW'
    out = [dict(a, correct_pct=round(100.0 * a['ok'] / a['cases'], 1), unknown_pct=round(100.0 * a['unknown'] / a['cases'], 1)) for a in g.values()]
    return sorted(out, key=lambda a: (-a['unknown'], -(a['cases'] - a['ok']), a['role']))


def passes(m, th, need_question_check=False):
    why = []
    if need_question_check and m.get('automatable_pct') is None: why.append('no question check (python -m portmatch.review.question_check)')
    elif m.get('automatable_pct') is not None and m['automatable_pct'] > th.get('max_automatable_pct', 5.0):
        why.append('%.1f%% of the admin questions could have been automated > %.0f%%' % (m['automatable_pct'], th.get('max_automatable_pct', 5.0)))
    if m['correct_pct'] < th['min_correct_pct']: why.append('correct %.1f%% < %.0f%%' % (m['correct_pct'], th['min_correct_pct']))
    if m['false_allows'] > th['max_false_allows']: why.append('%d false allow(s)' % m['false_allows'])
    uo = m.get('unknown_ours_pct', m['unknown_pct'])   # an old round with no split: the total (never passes by a missing field)
    if uo > th['max_unknown_pct']: why.append('our «nu știm» %.1f%% > %.0f%%' % (uo, th['max_unknown_pct']))
    if 'unknown_ours_pct' in m and m.get('gap_not_asked', 10 ** 6) > th.get('max_gap_not_asked', 0):
        why.append('%s value(s) the shop did not write have no question for the admin' % m.get('gap_not_asked', '?'))
    if m.get('roles_pct') is not None and m['roles_pct'] < th['min_roles_pct']: why.append('roles %.1f%% < %.0f%%' % (m['roles_pct'], th['min_roles_pct']))
    return not why, why


def round_passes(rd, th):
    """a round passes on its FINAL data with a question check; a round with a first build only (before 2026-11-30, or not finished) does not"""
    if not rd.get('final'): return False, ['no final data yet (first build only)']
    return passes(rd['final'], th, need_question_check=True)


def plateau(st):
    """True when the last `plateau_rounds` FINISHED rounds all failed and their rebuilds did not fall: we are not learning any more"""
    th = st['thresholds']; k = th.get('plateau_rounds', 3); fin = [rd for rd in st['rounds'] if rd.get('final')][-k:]
    if len(fin) < k or any(round_passes(rd, th)[0] for rd in fin): return False
    it = [rd.get('iterations') for rd in fin]
    return None not in it and all(b >= a for a, b in zip(it, it[1:]))


def state(st):
    th = st['thresholds']; streak = 0
    for rd in reversed(st['rounds']):
        if round_passes(rd, th)[0]: streak += 1
        else: break
    return {'market': st.get('market'), 'rounds': len(st['rounds']), 'in_a_row': streak, 'need_in_a_row': th['need_in_a_row'], 'ready': streak >= th['need_in_a_row'],
            'iterations': [rd.get('iterations') for rd in st['rounds'] if rd.get('final')], 'plateau': plateau(st)}


def add(market, m, note=''):
    """record the FIRST build of a new round (set 1)"""
    st = load(market); st['rounds'] = [x for x in st['rounds'] if x['shop'] != m['shop']] + [{'shop': m['shop'], 'first': m, 'note': note}]
    store_path(market).write_text(json.dumps(st, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return st


def add_final(market, m, iterations, hours=None, qc=None, note=''):
    """record the FINAL data of a round (set 2 by a fresh checker) with the rebuilds it took and the question check"""
    st = load(market); rd = next((x for x in st['rounds'] if x['shop'] == m['shop']), None)
    if rd is None: raise SystemExit('record the first build first (--add)')
    if 'first' not in rd: rd = {'shop': rd['shop'], 'first': {k: v for k, v in rd.items() if k not in ('shop', 'note')}, 'note': rd.get('note', '')}   # an old round
    rd['final'] = dict(m, **({'automatable_pct': qc.get('automatable_pct'), 'automatable': qc.get('automatable'), 'automatable_estimate': qc.get('automatable_estimate'),
                              'questions_checked': qc.get('answered'), 'questions_checked_all': qc.get('checked_all')} if qc else {}))
    rd['iterations'] = iterations; rd['agent_hours'] = hours
    if note: rd['note'] = (rd.get('note', '') + ' | ' + note).strip(' |')
    st['rounds'] = [x for x in st['rounds'] if x['shop'] != m['shop']] + [rd]
    store_path(market).write_text(json.dumps(st, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return st


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('market'); ap.add_argument('site', nargs='?'); ap.add_argument('--add', action='store_true')
    ap.add_argument('--state', action='store_true'); ap.add_argument('--note', default=''); ap.add_argument('--roles-pct', type=float)
    ap.add_argument('--result', default=None, help='default: golden/holdout_result_first_build.json; with --final: golden/final_result.json')
    ap.add_argument('--final', action='store_true'); ap.add_argument('--iterations', type=int); ap.add_argument('--hours', type=float)
    ap.add_argument('--recompute', action='store_true', help='score the stored rounds again from their first-build result files (same files, new rules)')
    a = ap.parse_args(argv)
    st = load(a.market); a.result = a.result or ('golden/final_result.json' if a.final else 'golden/holdout_result_first_build.json')
    if a.recompute:
        for i, rd in enumerate(st['rounds']):
            f0 = rd.get('first') or rd
            m = measure(paths.SHOPS / rd['shop'], f0.get('result_file') or a.result, f0.get('roles_pct'))
            nf = dict(f0, **{k: v for k, v in m.items() if k != 'roles_pct'}, recomputed='2026-11-29 (G19 split; queue of the current build)')
            st['rounds'][i] = dict(rd, first=nf) if 'first' in rd else nf
            ok, why = passes(nf, st['thresholds'])
            if i < 5: print('%-4s correct %5.1f%%, fa %d, «nu știm» %5.1f%% = shop %5.1f%% + ours %5.1f%%, gaps not asked %s, admin: %s questions on %s products (%s%%) -> %s' % (
                rd['shop'], m['correct_pct'], m['false_allows'], m['unknown_pct'], m['unknown_shop_pct'], m['unknown_ours_pct'], m.get('gap_not_asked'),
                m.get('admin_questions'), m.get('admin_products'), m.get('admin_products_pct'), 'PASS' if ok else 'FAIL: ' + '; '.join(why)))
        if len(st['rounds']) > 5: print('... %d more rounds recomputed (the first 5 shown)' % (len(st['rounds']) - 5))
        store_path(a.market).write_text(json.dumps(st, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    if a.site and a.final:
        if a.iterations is None: ap.error('--final needs --iterations (the number of rebuilds after the first build)')
        from portmatch.review import question_check as QC
        m = measure(a.site, a.result, a.roles_pct); qc = QC.result(a.site); fm = dict(m, **({'automatable_pct': qc.get('automatable_pct')} if qc else {}))
        ok, why = passes(fm, st['thresholds'], need_question_check=True)
        print('%s FINAL (set 2): held-out %.1f%% (%d cases), false allows %d, our «nu știm» %.1f%%, roles %s%%; %d rebuilds, %s agent hours; questions we could have automated: %s -> %s' % (
            m['shop'], m['correct_pct'], m['cases'], m['false_allows'], m['unknown_ours_pct'], m['roles_pct'], a.iterations, a.hours,
            ('%s%% (%s of %s checked)' % (qc.get('automatable_pct'), qc.get('automatable'), qc.get('answered'))) if qc else 'NOT CHECKED', 'PASS' if ok else 'FAIL: ' + '; '.join(why)))
        print('   for the shop admin: %s questions on %s products (%s%% of the shop)' % (m.get('admin_questions'), m.get('admin_products'), m.get('admin_products_pct')))
        st = add_final(a.market, m, a.iterations, a.hours, qc, a.note)
    elif a.site and not a.state:
        m = measure(a.site, a.result, a.roles_pct); ok, why = passes(m, st['thresholds'])
        print('%s: held-out %.1f%% (%d cases), false allows %d, «nu știm» %.1f%% (shop did not write it %.1f%%, ours %.1f%%), roles %s%% -> %s' % (
            m['shop'], m['correct_pct'], m['cases'], m['false_allows'], m['unknown_pct'], m['unknown_shop_pct'], m['unknown_ours_pct'], m['roles_pct'], 'PASS' if ok else 'FAIL: ' + '; '.join(why)))
        if 'admin_questions' in m:
            print('   for the shop admin: %d questions on %d products (%s%% of the shop); shop gaps of the set with no question: %d %s' % (
                m['admin_questions'], m['admin_products'], m['admin_products_pct'], m['gap_not_asked'], ' '.join(m['gap_not_asked_ids'][:10])))
        if a.add: st = add(a.market, m, a.note)
        roles = by_role(a.site, a.result)
        for b in roles[:5]:   # the worst 5 roles only
            print('   %-22s %2d cases, correct %5.1f%%, «nu știm» %5.1f%%%s' % (b['role'], b['cases'], b['correct_pct'], b['unknown_pct'], ', FALSE ALLOWS %d' % b['false_allows'] if b['false_allows'] else ''))
        if len(roles) > 5: print('   ... %d more roles (the worst 5 shown)' % (len(roles) - 5))
    s = state(st)
    print('market %s: %d rounds, %d in a row of %d needed -> %s; rebuilds of the finished rounds: %s%s' % (s['market'], s['rounds'], s['in_a_row'], s['need_in_a_row'],
          'READY' if s['ready'] else 'not ready', s['iterations'] or 'none yet', '; PLATEAU: the last rounds failed and the rebuilds did not fall: stop and report to Alex' if s['plateau'] else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
