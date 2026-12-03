#!/usr/bin/env python3
"""AI category map (G22, Alex 2026-11-29): after the crawl, Claude maps the shop's OWN category names to the market's roles, ONCE per shop.
Plain code then checks every map against the pack's TITLE rules on the same products, and the build applies the good ones. A BE service, mimicked.

Why: each shop names its categories its own way (class A4: «Prezoane, piulite antifurt», «🔧 Accesorii Valve», «Piluite»); a category the
pack does not know leaves its products with no role, and a pack rule was written only after a round had failed (16w 92.9%, 18w 74.7%,
20w 76.4% of products with a role). One small request per shop (its unknown category names with a few titles, not its products) fixes that.

  python -m portmatch.ai.category_map <build dir>                          plan: the categories asked, the token estimate, the COST; no call
  python -m portmatch.ai.category_map <build dir> run                      backend api (production; PAID, only with Alex's OK)
  python -m portmatch.ai.category_map <build dir> export-job               backend agent (testing, the builder): -> <build dir>/data/ai_catmap/job.json + README.md
  python -m portmatch.ai.category_map <build dir> import-answer <answer.json> [--model <name>]
Then build again (`python -m portmatch build <shop>`): it reads `<build dir>/data/category_map.json` and gives the mapped role to the products with no role.

Asked: a category of the shop that no category rule of the pack matches and that holds at least one product with no role.
Code checks of a proposed map category -> role (the title rules of the pack are the evidence, never the AI's word alone):
  validated  >= 3 products of the category have a role from their TITLE, and >= 90% of them have the mapped role
  plausible  1-2 products with a title role, all with the mapped role: applied
  confirm    no product of the category has a title role: plausible but NOT applied; it waits for a person (review item for portmatch)
  rejected   a role the pack does not have, a category that was not asked, or titles that disagree
In the build the TITLE wins: a product whose title rules give a role keeps it, and the vetoes of the mapped role still apply (class A5:
lock nuts in a bolt category were a false allow). Every applied map is a candidate category rule for the pack (`promote`).
"""
import argparse, datetime, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
from portmatch.paths import ROOT
from portmatch.build import classify_role as CR
from portmatch.build.common import fold
from portmatch.ai import backend as AI
MODEL = AI.model(); PROMPT_VERSION = 1
PRICE_IN, PRICE_OUT = AI.price()[0] / 1e6, AI.price()[1] / 1e6
MIN_AGREE, MIN_SUPPORT, SAMPLES = 0.90, 3, 6
SYSTEM = """You map the product categories of one online shop to the product roles of a market. For each shop category you get its name and
a few product titles. Return the ONE role that every product of the category has, or null when the category mixes roles, holds products
outside the market, or its name and titles do not clearly say the role. Never guess."""


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def _pack(d):
    from portmatch.packs import load_pack
    return load_pack((jl(Path(d) / 'pack_used.json') or {}).get('domain'))


def market_roles(pack):
    """the roles a map may name: the labelled roles and every role a role rule names (not drop / uncertain)"""
    rr = pack.get('role_rules') or {}; lab = pack.get('role_labels') or {}
    rs = set(lab) | {x.get('role') for k in ('categories', 'title') for x in rr.get(k) or []} | {x.get('to') for x in rr.get('veto') or []}
    return [{'role': r, 'label': lab.get(r) or r.replace('_', ' ')} for r in sorted(r for r in rs if r and r not in ('drop', 'uncertain'))]


def _by_cat(rows, rr):
    """{category key: [row]} for the categories no category rule matches"""
    out = defaultdict(list)
    for r in rows:
        for c in {CR.cat_key(c) for c in r.get('categories') or []}:
            if c and not any(re.search(x['re'], c) for x in rr.get('categories') or []): out[c].append(r)
    return out


def plan_rows(rows, pack, roles):
    rr = pack.get('role_rules') or {}; cats = []
    for c, rs in sorted(_by_cat(rows, rr).items()):
        unc = [r for r in rs if roles.get(r['id']) in (None, 'uncertain')]
        if not unc: continue
        tr = Counter(CR.title_role(r, rr) or 'none' for r in rs)
        cats.append({'category': c, 'products': len(rs), 'no_role': len(unc), 'title_roles': dict(tr),
                     'titles': [r['title'][:90] for r in (unc + [r for r in rs if r not in unc])[:SAMPLES]]})
    return {'site': None, 'roles': market_roles(pack), 'categories': cats}


def check(rows, pack, roles, job, answer):
    rr = pack.get('role_rules') or {}; allowed = {r['role'] for r in job['roles']}; asked = {c['category'] for c in job['categories']}
    by = _by_cat(rows, rr); out = []; Q = {c['category']: c for c in job['categories']}; seen = set()   # ONE entry per asked category, with the question
    for a in answer.get('categories') or []:
        c, role = CR.cat_key(a.get('category') or ''), a.get('role'); seen.add(c)
        if role is None:
            if c in Q: out.append({'category': c, 'role': None, 'fills': [], 'asked': Q[c], 'status': 'no_role', 'why': 'AI: the category has no single role'})
            continue
        x = {'category': c, 'role': role, 'fills': [], 'asked': Q.get(c)}
        if c not in asked: out.append(dict(x, status='rejected', why='category not asked')); continue
        if role not in allowed: out.append(dict(x, status='rejected', why='role %r not in the pack' % role)); continue
        rs = by.get(c) or []; tr = [CR.title_role(r, rr) for r in rs]; tr = [t for t in tr if t]
        agree = sum(1 for t in tr if t == role) / len(tr) if tr else None
        x['title_support'], x['agree'] = len(tr), round(agree, 3) if agree is not None else None
        x['fills'] = sorted((r['id'] for r in rs if roles.get(r['id']) in (None, 'uncertain')), key=lambda s: (len(s), s))
        if len(tr) >= MIN_SUPPORT: x['status'] = 'validated' if agree >= MIN_AGREE else 'rejected'
        elif tr: x['status'] = 'plausible' if agree == 1.0 else 'rejected'
        else: x['status'] = 'plausible'; x['confirm'] = True
        if x['status'] == 'rejected': x['why'] = 'titles disagree: %d of %d have role %s' % (sum(1 for t in tr if t == role), len(tr), role)
        out.append(x)
    out += [{'category': c, 'role': None, 'fills': [], 'asked': q, 'status': 'not_answered', 'why': 'the answer has no line for this category'} for c, q in Q.items() if c not in seen]
    return out


def usable(x):
    return x['status'] == 'validated' or (x['status'] == 'plausible' and (not x.get('confirm') or x.get('confirmed')))


def usable_map(checked):
    return {x['category']: x['role'] for x in checked if usable(x)}


def _store(d):
    return jl(Path(d) / 'data' / 'category_map.json') or {'format': 1, 'by': {}}


def _inputs(d, pack=None):
    d = Path(d); rows = (jl(d / 'canonical.json') or {}).get('rows') or []; roles = (jl(d / 'roles.json') or {}).get('roles') or {}
    pack = pack or _pack(d)
    if roles:   # the roles BEFORE any map: a product that has its role only from a map is asked again (the map may change)
        why = (jl(d / 'roles.json') or {}).get('why') or {}
        roles = {k: ('uncertain' if 'category map' in str(why.get(k, '')) else v) for k, v in roles.items()}
    return rows, roles, pack


def plan(d, pack=None):
    rows, roles, pack = _inputs(d, pack); j = plan_rows(rows, pack, roles); j['site'] = Path(d).name; return j


def _record(d, answer, backend, model, now, pack=None):
    d = Path(d); rows, roles, pack = _inputs(d, pack); job = plan_rows(rows, pack, roles); st = _store(d); v = check(rows, pack, roles, job, answer)
    for x in v:
        if x.get('confirm') and [x['category'], x['role']] in (st.get('confirmed') or []): x['confirmed'] = True
    st['by'][backend] = {'at': now, 'model': model, 'prompt_version': PROMPT_VERSION, 'answer': answer, 'checked': v}
    st['promote'] = sorted({'%s -> %s' % (x['category'], x['role']) for b in st['by'].values() for x in b['checked'] if usable(x)})
    (d / 'data').mkdir(exist_ok=True); (d / 'data' / 'category_map.json').write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    c = Counter(x['status'] + ('_confirm' if x.get('confirm') else '') for x in v)
    return {'backend': backend, 'validated': c['validated'], 'plausible': c['plausible'], 'to_confirm': c['plausible_confirm'], 'rejected': c['rejected'],
            'fills': sum(len(x['fills']) for x in v if usable(x))}


def applied(d, backends=('api', 'agent')):
    """{category key: role} from the first backend that has a check (api first): what the build applies"""
    st = _store(d)
    for be in [b for b in ('api', 'agent') if b in st['by'] and b in backends][:1]:
        return usable_map(st['by'][be]['checked'])
    return {}


def to_confirm(d):
    st = _store(d)
    for be in [b for b in ('api', 'agent') if b in st['by']][:1]:
        return [dict(x, backend=be) for x in st['by'][be]['checked'] if x.get('confirm') and not x.get('confirmed')]
    return []


def schema():
    return {'type': 'object', 'additionalProperties': False, 'required': ['categories'],
            'properties': {'categories': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['category', 'role'],
                           'properties': {'category': {'type': 'string'}, 'role': {'type': ['string', 'null']}}}}}}


def estimate(job):
    chars = len(SYSTEM) + len(json.dumps(job, ensure_ascii=False)); tin = chars / 3.2; tout = 25 * len(job['categories']) + 100
    return {'categories': len(job['categories']), 'tokens_in': int(tin), 'tokens_out': int(tout), 'cost_usd': round(tin * PRICE_IN + tout * PRICE_OUT, 3)}


def run(d, client=None, now=None, pack=None):
    """backend api: ONE request per shop (PAID)"""
    d = Path(d); job = plan(d, pack); now = now or datetime.datetime.now().isoformat(timespec='seconds')
    if not job['categories']: return {'backend': 'api', 'called': 0}
    user = 'Roles of the market:\n%s\n\nShop categories (name, product count, titles):\n%s' % (
        json.dumps(job['roles'], ensure_ascii=False), json.dumps([{k: c[k] for k in ('category', 'products', 'titles')} for c in job['categories']], ensure_ascii=False))
    try: ans, meta = AI.call_json(SYSTEM, user, schema(), 4000, cli=client, estimate=estimate(job)['cost_usd'], site_dir=d, task='category_map')
    except AI.AIError as e: return {'backend': 'api', 'error': str(e)}
    return dict(_record(d, ans, 'api', meta['model'], now, pack), cost_usd=meta['cost_usd'])


AGENT_RULES = """# Category map job (portmatch back end, TEST mode)

You map the product categories of one shop to the roles of its market, instead of the paid API.
Read job.json: `roles` (role, label) and `categories` (category, products, no_role, title_roles = what the pack's title rules already say,
titles = sample product titles). Write answer.json in this folder:
  {"categories": [{"category": "<category exactly as in job.json>", "role": "<a role of job.json, or null>"}]}
Rules: give a role only when the category name AND its titles clearly say that EVERY product of it has that role; a category that mixes
roles or holds products outside the market gets null. Never guess, never use outside knowledge. Code checks every map against the
title rules on the same products, and in the build a product's own title always wins over the map.
"""


def export_job(d):
    out = Path(d) / 'data' / 'ai_catmap'; out.mkdir(parents=True, exist_ok=True)
    (out / 'job.json').write_text(json.dumps(plan(d), ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); (out / 'README.md').write_text(AGENT_RULES, encoding='utf-8', newline='\n')
    return out / 'job.json'


def import_answer(d, path, model='claude-desktop-agent', now=None):
    return _record(Path(d), json.loads(Path(path).read_text(encoding='utf-8')), 'agent', model, now or datetime.datetime.now().isoformat(timespec='seconds'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='AI category map after the crawl. Backends: api (production; PAID) and agent (testing).')
    ap.add_argument('site'); ap.add_argument('command', nargs='?', default='plan', choices=['plan', 'run', 'export-job', 'import-answer'])
    ap.add_argument('answer', nargs='?'); ap.add_argument('--model', default='claude-desktop-agent'); a = ap.parse_args()
    job = plan(a.site); e = estimate(job)
    print('%s: %d categories asked (%d products with no role); one request of about %d input + %d output tokens = about $%.3f (%s)' % (
        job['site'], e['categories'], sum(c['no_role'] for c in job['categories']), e['tokens_in'], e['tokens_out'], e['cost_usd'], MODEL))
    if a.command == 'run': print(json.dumps(run(a.site), ensure_ascii=False))
    elif a.command == 'export-job': print('job for an agent:', export_job(a.site))
    elif a.command == 'import-answer': print(json.dumps(import_answer(a.site, a.answer, model=a.model), ensure_ascii=False))
    else: print('plan only: no API call. Commands: run (API, PAID) | export-job + import-answer (agent, testing). Then build again.')
