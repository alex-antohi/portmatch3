#!/usr/bin/env python3
"""Answer-check service (back end, mimicked; L128). Contract: docs/ARCHITECTURE.md «The review API».

  python -m portmatch.review.check_answers <build> --answers payload.json [--by owner] [--out response.json]     (mimics POST /api/shops/{shop}/review/answers)
  stdout: ONE summary line (status, counts, the file); the full response JSON is in --out (default <build>/answers_response.json).

payload = {"queue_version": 7, "answers": [{"item_id": "...", "answer": {<attr>: <value>}}]}   (some answers, not all)
response = {"status": 200 | 409, "accepted": [ids], "unchanged": [ids], "rejected": [{item_id, reason}], "needs_portmatch": [{item_id, reason}],
            "pending": [{item_id, reason}], "new_items": [items], "resolved": [ids], "changed_verdicts": [{u, host, before, after}], "queue_version": n}
Steps: (1) queue_version check (409 = someone saved first, nothing changes); (2) the shape of each answer against its item (type, options, number, link);
(3) the effect: the answer is put on a COPY of the products it touches and the shared engine (portmatch/engine/, run in Node) re-evaluates them for the test cars;
    an answer that would turn a golden / held-out «block» case into fits or warn is NOT applied (needs_portmatch); an expert fit answer is only pending;
(4) store: <build>/answers.json (source, time, old values) + one line per write in answer_log.jsonl; (5) recompute the queue for the touched products only.
Stores today are files (they mimic tables): review_queue.json, answers.json, answer_log.jsonl.
"""
import argparse, datetime, json, re, sys
from pathlib import Path
from portmatch import paths
from portmatch.engine import run
from portmatch.engine.bundle import engine_path
from portmatch.ids import key

from portmatch.review import review_queue as R
LV = {'fits': 0, 'unknown': 1, 'warn': 2, 'block': 3}


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def jw(p, o):
    Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')


def parse_value(field, v):
    """-> (value, None) or (None, Romanian reason)"""
    k, lab = field.get('kind'), field.get('label') or field.get('attr')
    if v is None or (isinstance(v, str) and not v.strip()): return None, 'lipsește valoarea pentru «%s»' % lab
    if field.get('attr') == 'img':
        return (v.strip(), None) if isinstance(v, str) and re.fullmatch(r'https?://\S+', v.strip()) else (None, '«%s» trebuie să fie un link (https://...)' % lab)
    if k == 'number' or field.get('attr') == 'price':
        try: x = float(str(v).strip().replace(',', '.')) if re.fullmatch(r'\s*\d+(?:[.,]\d+)?\s*', str(v)) else None
        except ValueError: x = None
        if x is None: return None, '«%s» nu e un număr: %s' % (lab, v)
        if x <= 0 or x >= 100000: return None, '«%s» trebuie să fie mai mare ca 0: %s' % (lab, v)
        return x, None
    opts = field.get('options')
    if opts:
        m = next((o for o in opts if R._same(o, v)), None)
        ol = field.get('option_labels') or {}
        if m is None: return None, '«%s» nu e una dintre variante (%s): %s' % (lab, ', '.join(str(ol.get(o, o)) for o in opts[:12]), v)
        try: return (float(m) if field.get('kind') == 'number' else m), None
        except ValueError: return m, None
    return str(v).strip(), None


def validate(item, answer):
    """-> (clean answer dict, None) or (None, reason)"""
    if item.get('audience') == 'portmatch' and item.get('type') != 'principle': return None, 'această problemă nu e pentru magazin (o rezolvăm noi)'
    if not isinstance(answer, dict) or not answer: return None, 'nu ai trimis nicio valoare'
    F = {f['attr']: f for f in item.get('fields') or []}; out = {}
    for a, v in answer.items():
        if a not in F: return None, 'câmpul «%s» nu face parte din această problemă' % a
        f = dict(F[a])
        if item.get('type') == 'conflict' and f.get('kind') == 'number': f.pop('options', None)   # the owner may know a value that is not on the page; it must be a number
        x, why = parse_value(f, v)
        if why: return None, why
        out[a] = x
    return out, None


def golden_cases(d):
    out = []
    for f in ('golden.json', 'holdout.json'):
        G = jl(d / 'golden' / f) or {}
        for c in G.get('cases') or []: out.append(dict(c, host_slots=(G.get('hosts') or {}).get(c.get('host'), {})))
    return out


def check_answers(site_dir, payload, by='owner', now=None):
    d = Path(site_dir); site = engine_path(d); now = now or datetime.datetime.now().isoformat(timespec='seconds')
    q = jl(d / 'review_queue.json') or R.build(d); ver = q.get('queue_version') or 1
    resp = {'status': 200, 'accepted': [], 'unchanged': [], 'rejected': [], 'needs_portmatch': [], 'pending': [], 'new_items': [], 'resolved': [], 'changed_verdicts': [], 'queue_version': ver}
    if payload.get('queue_version') != ver:
        return dict(resp, status=409, reason='lista s-a schimbat între timp (versiunea %s, ai trimis %s): reîncarcă și salvează din nou' % (ver, payload.get('queue_version')))
    items = {i['id']: i for i in q['items']}; store = jl(d / 'answers.json') or {'format': 1, 'answers': {}}; A = store['answers']
    G = golden_cases(d); hosts = {}
    for c in G: hosts.setdefault(c['host'], c['host_slots'])
    log = []; changed = False; touched = set()
    for a in payload.get('answers') or []:
        iid_, item = a.get('item_id'), items.get(a.get('item_id'))
        if not item: resp['rejected'].append({'item_id': iid_, 'reason': 'problemă necunoscută (poate a fost deja rezolvată): reîncarcă lista'}); continue
        clean, why = validate(item, a.get('answer'))
        if why: resp['rejected'].append({'item_id': iid_, 'reason': why}); continue
        prev = A.get(iid_)
        if prev and prev.get('answer') == clean and prev.get('applied') is not False:
            resp['unchanged'].append(iid_); continue
        rec = {'item_id': iid_, 'type': item['type'], 'answer': clean, 'by': by, 'at': now, 'products': [x['u'] for x in item.get('products') or [] if x.get('u')], 'old': (prev or {}).get('answer'), 'applied': True}
        if item['type'] in ('fit_question', 'principle'):   # a question of principle: stored, our verdict stays until we confirm it
            rec['applied'] = False; A[iid_] = rec; item.update(status='pending', answer=clean, answered_by=by, answered_at=now)
            resp['pending'].append({'item_id': iid_, 'reason': 'răspunsul tău e salvat; verdictul se schimbă după ce îl confirmăm (schimbă multe produse)'}); log.append(rec); changed = True; continue
        sets = {k: v for k, v in clean.items() if k not in ('price', 'img', 'duplicate', 'page_fixed')}
        if sets and rec['products']:   # the effect on the verdicts, with the same engine as the site
            evals, meta = [], []
            setx = {'r': sets['role']} if 'role' in sets else {}
            setx['sp'] = {k: v for k, v in sets.items() if k != 'role'}
            for u in rec['products']:
                cs = [c for c in G if key(c['product']) == key(u) or key(c['product']).endswith('/' + key(u))]
                for hn, hs in hosts.items():
                    evals += [{'u': u, 'host': hs}, {'u': u, 'host': hs, 'set': setx}]; meta.append((u, hn, [c for c in cs if c['host'] == hn]))
            res = run.evaluate(site, evals); bad = []
            for k, (u, hn, cs) in enumerate(meta):
                b, af = res[2 * k], res[2 * k + 1]
                if b.get('lvl') != af.get('lvl'): resp['changed_verdicts'].append({'u': u, 'host': hn, 'before': b.get('lvl'), 'after': af.get('lvl')})
                for c in cs:
                    exp = c['expect'] if isinstance(c['expect'], list) else [c['expect']]
                    if set(exp) <= {'block'} and af.get('lvl') in ('fits', 'warn'): bad.append('%s pe %s: cazul verificat «%s» ar deveni «%s»' % (c.get('title') or u, hn, 'Nu se potrivește', R.VERDICT_RO.get(af['lvl'])))
            if bad:
                rec['applied'] = False; A[iid_] = rec; log.append(dict(rec, note='needs_portmatch'))
                item.update(status='needs_portmatch', answer=clean, answered_by=by, answered_at=now)
                resp['needs_portmatch'].append({'item_id': iid_, 'reason': 'răspunsul contrazice un caz verificat independent; îl verificăm noi înainte să-l aplicăm: ' + '; '.join(bad[:2])}); changed = True; continue
        A[iid_] = rec; log.append(rec); changed = True; touched |= {key(u) for u in rec['products']}
        item.update(status='answered', answer=clean, answered_by=by, answered_at=now); resp['accepted'].append(iid_)
    if not changed: return resp
    jw(d / 'answers.json', store)
    with open(d / 'answer_log.jsonl', 'a', encoding='utf-8', newline='\n') as f:
        for x in log: f.write(json.dumps(x, ensure_ascii=False) + '\n')
    q['items'] = list(items.values()); jw(d / 'review_queue.json', q)
    if touched:   # recompute the queue, but change only the items of the touched products (incremental)
        new = R.build(d); old_ids = {i['id'] for i in q['items']}
        tk = lambda i: {key(x['u']) for x in i.get('products') or [] if x.get('u')}
        keep = [i for i in q['items'] if not (tk(i) & touched)]
        fresh = [i for i in new['items'] if tk(i) & touched]
        fresh_ids = {i['id'] for i in fresh}
        for i in q['items']:
            if (tk(i) & touched) and i['id'] not in fresh_ids and i['status'] == 'open':
                keep.append(dict(i, status='resolved')); resp['resolved'].append(i['id'])
        resp['new_items'] = [i for i in fresh if i['id'] not in old_ids]
        q['items'] = keep + fresh
    q['queue_version'] = ver + 1; resp['queue_version'] = ver + 1
    q['summary'] = dict(q.get('summary') or {}, open=sum(1 for i in q['items'] if i['status'] == 'open'))
    jw(d / 'review_queue.json', q)
    return resp


COUNTS = ('accepted', 'unchanged', 'rejected', 'needs_portmatch', 'pending', 'new_items', 'resolved', 'changed_verdicts')


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('--answers', required=True); ap.add_argument('--by', default='owner')
    ap.add_argument('--out', help='write the full response JSON here (default: <build>/answers_response.json)'); x = ap.parse_args(argv)
    r = check_answers(x.site, json.loads(Path(x.answers).read_text(encoding='utf-8')), by=x.by)
    out = Path(x.out) if x.out else Path(x.site) / 'answers_response.json'
    jw(out, r)
    print('check_answers: status %s; %s; queue_version %s; details in %s' % (r['status'], ', '.join('%s %d' % (k.replace('_', ' '), len(r.get(k) or [])) for k in COUNTS), r.get('queue_version'), out))
    return 0 if r['status'] == 200 else 1


if __name__ == '__main__':
    sys.exit(main())
