#!/usr/bin/env python3
"""classify_role.py - product ROLE from the shop's own category first, then the pack's title rules (`role_rules`), else "uncertain" (never a guess).

  python -m portmatch.build.classify_role canonical.json --pack knowledge/<market>/pack --out roles.json --review review_roles.json

role_rules (in the pack): {categories:[{re, role}], title:[{re, role, unless?, page_re?}], veto:[{role, re, to, page_re?}], suspect:[{role, re, unless?, what}], drop: regex}
Order: (1) drop regex on the title -> role 'drop' (out of scope, counted, not built); (2) first category rule (rule order = priority) that matches any category of the row; (3) the veto rules of that role may
move it (a title that says it is something else: 'Filament dryer' in a filament category -> dryer) or mark it uncertain; (4) with no category role, the first title rule that matches (and whose `unless` does not);
(5) otherwise 'uncertain' -> review_roles.json grouped by title signature, ranked by products. Roles named in rules must exist in the pack's `type_roles` values / role_rules (checked by test_auto).
`page_re`: the title or veto rule needs this regex in the PAGE too (spec «key: value» lines + description, folded): a two-sided part is told
from a one-sided one by what its sheet writes (two hub values «57,1/71,6»), not by the title alone. `suspect`: a product that keeps role `role` although its title
matches `re` (and not `unless`) is reported (review kind `role_suspect`) so a doubtful class is seen at the FIRST build, before its values are read.
`catmap` (G22): {category key: role} of the shop's AI category map, checked by code (portmatch/ai/category_map.py). Used only when no category rule
and no title rule gave a role (the TITLE wins), and the vetoes of the mapped role still apply."""
import argparse, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from portmatch.build.common import AutoError, fold, jdump, jload, load_pack
from portmatch.extract.facts import row_desc


def page_text(row):
    """the page a role rule may also need (`page_re`): spec «key: value» lines + the description, folded"""
    spec = row.get('spec') or {}
    return fold(' | '.join('%s: %s' % (k, v) for k, v in spec.items()) + ' | ' + str(row_desc(row)))


def _hit(rule, t, row, page):
    if not re.search(rule['re'], t) or (rule.get('unless') and re.search(rule['unless'], t)):
        return False
    if rule.get('page_re'):
        if page[0] is None: page[0] = page_text(row)
        return bool(re.search(rule['page_re'], page[0]))
    return True


def cat_key(c):
    """a category as the rules see it: folded, leading symbols cut (class N9w, 18w: «🔧 Accesorii Valve» is «accesorii valve»)"""
    return re.sub(r'^[^a-z0-9]+', '', fold(c)).strip()


def title_role(row, rr):
    """the role the TITLE rules alone give (with their vetoes), or None: the evidence of the AI category map (G22)"""
    t = fold(row['title']); page = [None]
    for rule in rr.get('title') or []:
        if _hit(rule, t, row, page):
            r2 = rule['role']
            for v in rr.get('veto') or []:
                if v['role'] == r2 and _hit(v, t, row, page): return v['to']
            return r2
    return None


def classify_row(row, rr, catmap=None):
    t = fold(row['title'])
    if rr.get('drop') and re.search(rr['drop'], t):
        return 'drop', 'drop rule'
    cats = [cat_key(c) for c in row.get('categories') or []]
    role, why, page = None, None, [None]
    for rule in rr.get('categories') or []:
        if any(re.search(rule['re'], c) for c in cats):
            role, why = rule['role'], 'category'; break
    if role:
        for v in rr.get('veto') or []:
            if v['role'] == role and _hit(v, t, row, page):
                return v['to'], 'category %s vetoed by title' % role
        return role, why
    for rule in rr.get('title') or []:
        if _hit(rule, t, row, page):
            r2 = rule['role']
            for v in rr.get('veto') or []:
                if v['role'] == r2 and _hit(v, t, row, page):
                    return v['to'], 'title rule %s vetoed' % r2
            return r2, 'title'
    mr = sorted({catmap[c] for c in cats if c in (catmap or {})})   # G22: the AI category map of this shop, only when no rule gave a role
    if len(mr) > 1:   # the product sits in mapped categories of different roles (24w: valve cores in «Accesorii pentru valve» AND «Valve pentru camion»)
        return 'uncertain', 'category map: its categories disagree (%s)' % ' / '.join(mr)
    if mr:
        r3 = mr[0]
        for v in rr.get('veto') or []:
            if v['role'] == r3 and _hit(v, t, row, page):
                return v['to'], 'category map %s vetoed by title' % r3
        return r3, 'category map (AI, checked): %s' % next(c for c in cats if catmap.get(c) == r3)
    return 'uncertain', 'no category or title rule matched'


def suspects(rows, roles, rr):
    """v20.17 (L138): products that KEEP a role although their title looks like another class (a spacer with two bolt patterns may be an adapter)"""
    out = []
    for s in rr.get('suspect') or []:
        hit = [r['title'] for r in rows if roles.get(r['id']) == s['role'] and re.search(s['re'], fold(r['title'])) and not (s.get('unless') and re.search(s['unless'], fold(r['title'])))]
        if hit:
            out.append({'kind': 'role_suspect', 'role': s['role'], 'what': s.get('what') or 'check the role', 'products': len(hit), 'rules_affected': 1, 'examples': hit[:3], 'score': len(hit) * 10})
    return out


def classify_all(rows, pack, catmap=None):
    rr = pack.get('role_rules')
    if not rr:
        raise AutoError('pack %s has no role_rules (seed_synonyms.py / new_domain_pack.py)' % pack.get('domain'))
    roles, why, cnt = {}, {}, Counter()
    unc = defaultdict(list)
    for r in rows:
        role, w = classify_row(r, rr, catmap)
        roles[r['id']] = role; why[r['id']] = w; cnt[role] += 1
        if role == 'uncertain':
            sig = ' '.join(fold(r['title']).split()[:2])
            unc[sig].append(r['title'])
    nrules = len((pack.get('engine') or {}).get('rules') or [])
    review = [{'kind': 'role_uncertain', 'signature': s, 'products': len(v), 'rules_affected': nrules, 'examples': v[:3], 'score': len(v) * (1 + nrules)} for s, v in unc.items()]
    review += suspects(rows, roles, rr)
    review.sort(key=lambda x: -x['score'])
    return roles, why, dict(cnt), review


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('canonical'); ap.add_argument('--pack', required=True); ap.add_argument('--out', default='roles.json'); ap.add_argument('--review', default='review_roles.json')
    a = ap.parse_args(argv)
    can = jload(a.canonical)
    pack = jload(a.pack) if a.pack.endswith('.json') else load_pack(a.pack)
    roles, why, cnt, review = classify_all(can['rows'], pack)
    jdump({'roles': roles, 'why': why, 'counts': cnt}, a.out); jdump(review, a.review)
    print('roles %s; uncertain groups %d' % (cnt, len(review)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
