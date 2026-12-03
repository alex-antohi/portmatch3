#!/usr/bin/env python3
"""Question check (Alex, 2026-11-30): how many questions for the shop admin could WE have answered automatically?

We sell the automation. A question that reaches the admin while the answer is in the shop's own data (title, spec, description, another
product of the shop) or in a standard / maker catalog is OUR miss, not a shop gap. An independent checker (another model, that never saw
our code) reads each question with the product's page text and says which it is. Code checks every claim.

  python -m portmatch.review.question_check <build dir>                      plan: how many questions, how many go to the checker
  python -m portmatch.review.question_check <build dir> export-job           -> <build dir>/golden/question_check/job.json + README.md
  python -m portmatch.review.question_check <build dir> import-answer [<answer.json>]   -> <build dir>/golden/question_check.json

Which questions: the review items the admin sees (audience owner / expert) that ask for a VALUE (types missing, missing_fact, conflict).
Up to MAX_ASK questions all go to the checker. Above it, a fixed share of EVERY group (question type x the ports asked), chosen by a
stable hash of the item id (never at random, the same set on every run), and each group's share is scaled to its size. The summary says
which: `checked_all` true or false.

Each answer: {id, verdict: automatable | real_gap, value, source: title | spec | description | other_product | standard | catalog,
quote, ref, why}. Code checks: a page source needs its quote in the product's page text (or, for other_product, in the page text of a
product of the same shop); a standard / catalog needs a `ref` (a URL or a document name). A claim that fails its check counts as
`unproven` (not automatable, listed). Output: one decision per question, WITH the question (for the future interface), and
`automatable_pct` = the share of the admin's value questions that we could have answered.
"""
import argparse, hashlib, json, math, re, sys
from collections import defaultdict
from pathlib import Path

from portmatch.ids import key

ASKS = ('owner', 'expert'); VALUE_TYPES = ('missing', 'missing_fact', 'conflict'); MAX_ASK = 300
PAGE_SOURCES = ('title', 'spec', 'description', 'other_product'); OUT_SOURCES = ('standard', 'catalog')


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def norm(s): return re.sub(r'\s+', ' ', str(s or '')).strip().lower()


def page_text(row):
    spec = ' | '.join('%s: %s' % (k, v) for k, v in (row.get('spec') or {}).items())
    return ('Title: %s\nSpec: %s\nDescription: %s' % (row.get('title') or '', spec, row.get('desc') or '')).strip()


def _raw(d):
    out = {}
    for f in sorted((Path(d) / 'raw').glob('*.jsonl')):
        for l in f.read_text(encoding='utf-8').splitlines():
            try: x = json.loads(l); out[key(x.get('url'))] = x
            except Exception: pass
    return out


def _row(raw, u):
    k = key(u); return raw.get(k) or next((x for kk, x in raw.items() if kk.endswith('/' + k) or k.endswith('/' + kk)), None)


def questions(d):
    """the admin's value questions of the review queue -> [{id, type, question, fields, product, group}]"""
    q = jl(Path(d) / 'review_queue.json') or {}; out = []
    for i in q.get('items') or []:
        if i.get('audience') not in ASKS or i.get('type') not in VALUE_TYPES or i.get('status', 'open') != 'open': continue
        attrs = sorted(f.get('attr') for f in i.get('fields') or [] if f.get('attr'))
        for p in i.get('products') or []:
            out.append({'id': i['id'] if len(i.get('products') or []) == 1 else '%s:%s' % (i['id'], key(p.get('u'))), 'type': i['type'],
                        'question': i.get('question'), 'fields': i.get('fields') or [], 'product': {'u': p.get('u'), 't': p.get('t')},
                        'group': '%s|%s' % (i['type'], ','.join(attrs))})
    return out


def _h(s): return int(hashlib.sha1(s.encode('utf-8')).hexdigest()[:8], 16)


def select(qs, max_ask=MAX_ASK):
    """all questions, or a fixed share of every group (stable hash order) -> (chosen, weight per group, checked_all)"""
    if len(qs) <= max_ask: return qs, {}, True
    g = defaultdict(list)
    for x in qs: g[x['group']].append(x)
    share = max_ask / len(qs); chosen = []; w = {}
    for k, xs in g.items():
        n = max(1, math.ceil(len(xs) * share)); pick = sorted(xs, key=lambda x: _h(x['id']))[:n]
        chosen += pick; w[k] = len(xs) / len(pick)
    return chosen, w, False


def plan(site_dir, max_ask=MAX_ASK):
    d = Path(site_dir); qs = questions(d); raw = _raw(d); chosen, w, all_ = select(qs, max_ask)
    for x in chosen:
        row = _row(raw, x['product']['u']); x['page_text'] = page_text(row) if row else ''
    return {'site': d.name, 'questions_total': len(qs), 'asked': len(chosen), 'checked_all': all_, 'group_weight': w, 'questions': chosen}


RULES = """# Question check (independent checker)

You check the questions our tool would send to the shop admin. For each question in job.json you get the question, the ports it asks
(`fields`), the product and its page text (title, spec table, description) as the shop wrote it.

Decide for each question:
- `automatable`: the answer IS available without the admin: in this product's title, spec or description; in another product of the
  same shop (give its URL in `ref` and the quote from its page); or in a public standard or maker catalog (give `ref`: the URL or the
  document). Give `value`, `source` (title | spec | description | other_product | standard | catalog) and `quote` (copied exactly, for a page source).
- `real_gap`: none of those gives the answer. The admin must answer it. This is a correct question.
Never guess, never use a value you cannot point to. When in doubt, `real_gap`.
Write answer.json in this folder: {"answers": [{"id", "verdict", "value", "source", "quote", "ref", "why"}]}, one line per question.
Do not read anything under <build dir>/ except job.json, and do not look at our code or our verdicts.
"""


def export_job(site_dir, max_ask=MAX_ASK):
    d = Path(site_dir); out = d / 'golden' / 'question_check'; out.mkdir(parents=True, exist_ok=True)
    (out / 'job.json').write_text(json.dumps(plan(d, max_ask), ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); (out / 'README.md').write_text(RULES, encoding='utf-8', newline='\n')
    return out / 'job.json'


def check(job, answer, raw=None):
    """-> one decision per asked question: {id, question, fields, product, page_text, verdict, status, value, source, quote, ref, why, reason}"""
    A = {a.get('id'): a for a in answer.get('answers') or []}; shop_text = None; out = []
    for x in job['questions']:
        a = A.get(x['id']) or {}; v = a.get('verdict'); rec = dict(x, **{k: a.get(k) for k in ('verdict', 'value', 'source', 'quote', 'ref', 'why')})
        if v == 'real_gap': rec.update(status='real_gap', reason='the checker found no source')
        elif v != 'automatable': rec.update(status='not_answered', reason='no answer for this question')
        elif a.get('source') in OUT_SOURCES:
            rec.update(status='automatable', reason='a standard / catalog') if a.get('ref') else rec.update(status='unproven', reason='a standard / catalog with no ref')
        elif a.get('source') in PAGE_SOURCES:
            q = norm(a.get('quote'))
            if not q: rec.update(status='unproven', reason='a page source with no quote')
            elif a['source'] == 'other_product':
                if shop_text is None: shop_text = norm(' '.join(page_text(r) for r in (raw or {}).values()))
                rec.update(status='automatable', reason='quote found on another product of the shop') if q in shop_text else rec.update(status='unproven', reason='the quote is on no page of the shop')
            else:
                rec.update(status='automatable', reason='quote found in the page text') if q in norm(x.get('page_text')) else rec.update(status='unproven', reason='the quote is not in the page text')
        else: rec.update(status='unproven', reason='unknown source %r' % a.get('source'))
        out.append(rec)
    return out


def summary(job, decisions):
    w = job.get('group_weight') or {}; wt = lambda x: w.get(x['group'], 1.0)
    tot = sum(wt(x) for x in decisions if x['status'] != 'not_answered')
    auto = sum(wt(x) for x in decisions if x['status'] == 'automatable')
    by = defaultdict(lambda: {'automatable': 0, 'real_gap': 0, 'unproven': 0, 'not_answered': 0})
    for x in decisions: by[x['group']][x['status']] += 1
    return {'questions_total': job['questions_total'], 'asked': job['asked'], 'checked_all': job['checked_all'],
            'answered': sum(1 for x in decisions if x['status'] != 'not_answered'),
            'automatable': sum(1 for x in decisions if x['status'] == 'automatable'), 'unproven': sum(1 for x in decisions if x['status'] == 'unproven'),
            'automatable_pct': round(100.0 * auto / tot, 1) if tot else None,
            'automatable_estimate': round(job['questions_total'] * auto / tot) if tot else 0,   # of ALL the admin's value questions
            'by_group': dict(by)}


def import_answer(site_dir, path=None):
    d = Path(site_dir); f = d / 'golden' / 'question_check'; job = jl(f / 'job.json')
    if not job: raise SystemExit('no job: run export-job first')
    dec = check(job, jl(Path(path) if path else f / 'answer.json') or {}, _raw(d)); s = summary(job, dec)
    (d / 'golden' / 'question_check.json').write_text(json.dumps({'format': 1, 'summary': s, 'decisions': dec}, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    return s


def result(site_dir):
    """the stored summary, or None (round_score reads it)"""
    return (jl(Path(site_dir) / 'golden' / 'question_check.json') or {}).get('summary')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('site'); ap.add_argument('command', nargs='?', default='plan', choices=['plan', 'export-job', 'import-answer']); ap.add_argument('answer', nargs='?')
    a = ap.parse_args()
    if a.command == 'export-job': print('job for the checker:', export_job(a.site))
    elif a.command == 'import-answer':
        s = import_answer(a.site, a.answer)
        print('%s: %s of %s answered questions could be automated (%s%%); %s unproven claims; checked %s' % (
            Path(a.site).name, s['automatable'], s['answered'], s['automatable_pct'], s['unproven'], 'all' if s['checked_all'] else 'a share of every group (%d of %d)' % (s['asked'], s['questions_total'])))
    else:
        p = plan(a.site); print('%s: %d value questions for the admin; %d go to the checker (%s)' % (p['site'], p['questions_total'], p['asked'], 'all' if p['checked_all'] else 'a share of every group'))
