#!/usr/bin/env python3
"""Claude on the back end: read the port values the code could not read, from the product's OWN page text (L131). A BE service, mimicked.

Two backends, the SAME jobs and the SAME code checks:
  api    production and FINAL tests: the Anthropic API (needs ANTHROPIC_API_KEY or `ant auth login`; PAID, only with Alex's OK)
           python -m portmatch.ai.claude_read <build dir>                 plan: products, ports, token estimate, COST; no call
           python -m portmatch.ai.claude_read <build dir> run [--limit N]  calls the API
  agent  testing, on the Claude subscription: an agent of the Claude desktop app reads the pages instead of the API
           python -m portmatch.ai.claude_read <build dir> export-jobs      -> <build dir>/data/ai_jobs/jobs_*.jsonl + README.md (the agent's rules)
           (start an agent on those files; it writes <build dir>/data/ai_jobs/answers.jsonl)
           python -m portmatch.ai.claude_read <build dir> import-answers <build dir>/data/ai_jobs/answers.jsonl [--model <name>]
Readings are stored per backend (data/ai_reads.json: reads[key].by.api / .by.agent). The export uses the API reading when there is one;
`build/export_data.py --final` and `measure/score_data.py --final` use and accept ONLY API readings (final tests run the production path).

Only for ports that are still MISSING after page reading, learned keys and validated inference, or that an earlier AI reading filled
(<build dir>/data/products.json).
Claude never decides a fit and never guesses: it returns, per port, a value AND the exact quote from the page that says it, or nothing.
Then plain code checks every answer before it counts:
  1 the quote is in the page text (whitespace, case and diacritics aside);   2 the value is one of the port's allowed values / a number /
    a range («lo-hi», or one number when the page states one);
  3 a number is what the pack's own number patterns read from the quote (with their units), or, when they read nothing, a number written
    in the quote; a range is what the pack's own range patterns read from the quote (so one number of a written range is dropped), or,
    when they read nothing, every bound is a number written in the quote; an enum value is what the pack's own patterns read from the
    folded quote, when they read anything;
  4 the answer is for a port that was asked.
An answer that fails a check is dropped (logged with the reason). One that passes is stored with source «ai_read», the quote, the model and
its check level: `checked` (the pack's patterns read the same value from the quote) or `quoted` (the quote is real, the patterns are silent)
- a `quoted` value goes to the review queue for the shop admin to confirm. Results are cached by product + page text + prompt version.
Model: claude-opus-5-5 (low effort: extraction), structured JSON output, refusal fallback on, the stable system prompt cached.
"""
import argparse, datetime, hashlib, json, re, sys
from pathlib import Path

from portmatch.packs import load_pack
from portmatch.ids import key
from portmatch.extract.facts import row_desc
from portmatch.build.common import fold
from portmatch.build.map_attrs import find_numbers
from portmatch.ai import backend as AI
MODEL = AI.model(); PROMPT_VERSION = 1   # the cache key (below) holds ONLY this number: the wording change to market-neutral prompts did not bump it, so stored reads stay valid
RANGE_PROMPT_VERSION = 2   # a job that asks a RANGE port: the question changed (a range «lo-hi», not «a number»), so only these jobs are asked again
PRICE_IN, PRICE_OUT = AI.price()[0] / 1e6, AI.price()[1] / 1e6   # USD per token (backend.PRICES)
CHARS_PER_TOKEN = 3.2   # Romanian page text
SYSTEM = """You read product pages of an online shop and copy facts from them. You never guess.
For every port asked, return the value ONLY if the page text states it, together with the exact quote (copied character for character
from the page text, 3 to 200 characters) that states it. If the page does not state it, return null for value and quote.
Use only the allowed values given for a port; for a number, return the number as written (digits, decimal point).
For a range, return the two bounds the page states as "lo-hi" (for example "190-215"); if the page states only one number, return that number.
Never compute a bound the page does not write (no "210 ± 10" -> "200-220").
Do not use your own product knowledge, only the page text."""


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def norm(s):
    """lower case, no diacritics (ș/ş, ț/ţ, ă, â, î fold to s, t, a, a, i), one space: a quote typed with or without diacritics is the same quote"""
    return re.sub(r'\s+', ' ', fold(s)).strip()


def page_text(row):
    spec = ' | '.join('%s: %s' % (k, v) for k, v in (row.get('spec') or {}).items())
    return ('Title: %s\nSpec: %s\nDescription: %s' % (row.get('title') or '', spec, row_desc(row))).strip()


def port_fields(attrs, pack):
    syn = pack.get('attr_synonyms') or {}; lab = pack.get('attr_labels') or {}; out = []
    for a in attrs:
        e = syn.get(a) or {}
        f = {'attr': a, 'label': lab.get(a) or a.replace('_', ' '), 'kind': {'enum': 'enum', 'range': 'range'}.get(e.get('type'), 'number')}
        if f['kind'] == 'enum': f['allowed'] = sorted((e.get('enum') or {}).keys())
        out.append(f)
    return out


def schema(fields):
    return {'type': 'object', 'additionalProperties': False, 'required': ['ports'],
            'properties': {'ports': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['attr', 'value', 'quote'],
                           'properties': {'attr': {'type': 'string', 'enum': [f['attr'] for f in fields]}, 'value': {'type': ['string', 'null']}, 'quote': {'type': ['string', 'null']}}}}}}


RANGE_RX = re.compile(r'^\s*(\d+(?:[.,]\d+)?)\s*(?:(?:-|–|—|\.\.|to)\s*(\d+(?:[.,]\d+)?)\s*)?$')


def parse_range(v):
    """«190-215» -> [190.0, 215.0]; «210» or «210-210» -> [210.0]; anything else (a reversed range, words) -> None"""
    m = RANGE_RX.match(str(v))
    if not m: return None
    lo = float(m.group(1).replace(',', '.')); hi = float(m.group(2).replace(',', '.')) if m.group(2) else lo
    if hi < lo: return None
    return [lo] if abs(hi - lo) < 1e-9 else [lo, hi]


def _same(a, b):
    return len(a) == len(b) and all(abs(x - y) < 1e-9 for x, y in zip(a, b))


def job_key(pid, text, fields):
    """the same page = the same job, for every backend; a job with a range port has its own prompt version"""
    ver = RANGE_PROMPT_VERSION if any(f['kind'] == 'range' for f in fields) else PROMPT_VERSION
    return hashlib.sha1(('%s|%s|%d' % (pid, text, ver)).encode('utf-8')).hexdigest()[:16]


def verify(answer, fields, text, pack):
    """-> (clean dict {attr: {value, quote, check}}, dropped [(attr, reason)])"""
    F = {f['attr']: f for f in fields}; syn = pack.get('attr_synonyms') or {}; ok, drop = {}, []
    for x in answer.get('ports') or []:
        a, v, q = x.get('attr'), x.get('value'), x.get('quote')
        if a not in F: drop.append((a, 'not asked')); continue
        if v in (None, '') or q in (None, ''): continue   # «the page does not say»: nothing to check, nothing stored
        if norm(q) not in norm(text): drop.append((a, 'the quote is not in the page text')); continue
        f = F[a]
        if f['kind'] == 'number':
            try: n = float(str(v).replace(',', '.'))
            except ValueError: drop.append((a, 'not a number: %s' % v)); continue
            e = syn.get(a) or {}
            reads = {v for vals, _ in find_numbers(e, q) for v in vals} if e.get('type') == 'number' and not e.get('re_by_role') else set()   # the pack's own pattern, with its units («1 kW» = 1000 W)
            if reads and not any(abs(r - n) < 1e-9 for r in reads): drop.append((a, 'the pack reads %s from the quote, not %s' % (sorted(reads), n))); continue
            if not reads and not any(abs(float(m.replace(',', '.')) - n) < 1e-9 for m in re.findall(r'\d+(?:[.,]\d+)?', q)): drop.append((a, 'the number is not in the quote')); continue
            ok[a] = {'value': n, 'quote': q, 'check': 'checked' if reads else 'quoted'}
        elif f['kind'] == 'range':   # stored as [lo, hi], or [n] when the page states one number (the pack decides how one number is used: export_data.ai_value)
            r = parse_range(v)
            if r is None: drop.append((a, 'not a range: %s' % v)); continue
            e = syn.get(a) or {}
            reads = [tuple(vals[:1] if len(vals) == 1 or abs(vals[0] - vals[1]) < 1e-9 else vals[:2]) for vals, _ in find_numbers(e, q)
                     if len(vals) == 1 or vals[0] <= vals[1]] if not e.get('re_by_role') else []   # «210-210» is the one number 210
            if reads and not any(_same(x, r) for x in reads): drop.append((a, 'the pack reads %s from the quote, not %s' % (sorted(set(reads)), r))); continue
            written = [float(m.replace(',', '.')) for m in re.findall(r'\d+(?:[.,]\d+)?', q)]
            if not reads and not all(any(abs(w - n) < 1e-9 for w in written) for n in r): drop.append((a, 'a number is not in the quote')); continue
            ok[a] = {'value': r, 'quote': q, 'check': 'checked' if reads else 'quoted'}
        else:
            if v not in f.get('allowed', []): drop.append((a, 'not an allowed value: %s' % v)); continue
            reads = {k for k, rxs in ((syn.get(a) or {}).get('enum') or {}).items() if any(re.search(r, fold(q), re.I) for r in rxs)}
            if reads and v not in reads: drop.append((a, 'the pack reads %s from the quote, not %s' % (sorted(reads), v))); continue
            ok[a] = {'value': v, 'quote': q, 'check': 'checked' if reads else 'quoted'}
    return ok, drop


def plan(site_dir):
    """the products and ports to read, with the page text; no API call"""
    d = Path(site_dir); pr = (jl(d / 'data' / 'products.json') or {}).get('products') or []
    pack = load_pack((jl(d / 'pack_used.json') or {}).get('domain'))
    raw = {}
    for f in sorted((d / 'raw').glob('*.jsonl')):
        for l in f.read_text(encoding='utf-8').splitlines():
            if l.strip():
                try: x = json.loads(l); raw[key(x.get('url'))] = x
                except Exception: pass
    mapped = jl(d / 'mapped.json') or {}
    jobs = []
    for p in pr:
        row = raw.get(p['id']) or next((x for k, x in raw.items() if k.endswith('/' + p['id'])), None)
        if not row or p['role'] == 'uncertain': continue
        conflicted = set(((mapped.get(str(row.get('id'))) or {}).get('conflicts') or {}))   # the page contradicts itself: the shop admin decides, not a reader
        # the ports the page reading left open: still missing, OR filled by an earlier ai_read (export_data puts the reading in products.json).
        # Leaving the ai_read ones out changed the job's fields, so importing the same answers again dropped them as «not asked» (n06).
        miss = [a for a, v in p['ports'].items() if v['source'] in ('missing', 'ai_read') and a not in conflicted]
        if not miss: continue
        text = page_text(row)
        jobs.append({'id': p['id'], 'role': p['role'], 'fields': port_fields(miss, pack), 'text': text,
                     'key': job_key(p['id'], text, port_fields(miss, pack))})   # the same page = the same job, for every backend
    return jobs, pack


def estimate(jobs, cached):
    todo = [j for j in jobs if j['key'] not in cached]
    tin = sum((len(SYSTEM) + len(j['text']) + 120 * len(j['fields'])) / CHARS_PER_TOKEN for j in todo); tout = 90 * sum(len(j['fields']) for j in todo)
    return {'products': len(jobs), 'to_call': len(todo), 'cached': len(jobs) - len(todo), 'ports': sum(len(j['fields']) for j in todo),
            'tokens_in': int(tin), 'tokens_out': int(tout), 'cost_usd': round(tin * PRICE_IN + tout * PRICE_OUT, 2)}


def ask(client, job, site_dir=None):
    user = 'Ports to read (attr, meaning, allowed values):\n%s\n\nPage text:\n%s' % (
        '\n'.join('- %s: %s%s' % (f['attr'], f['label'], (' | allowed: ' + ', '.join(f['allowed'])) if f.get('allowed') else
                                    ' | a range: "lo-hi", or one number' if f['kind'] == 'range' else ' | a number') for f in job['fields']), job['text'])
    try: ans, meta = AI.call_json(SYSTEM, user, schema(job['fields']), 2000, cli=client, site_dir=site_dir, task='page_read')
    except AI.AIError as e: return None, str(e)
    return ans, None


def _store(d):
    return jl(d / 'data' / 'ai_reads.json') or {'format': 2, 'reads': {}}


def _save(d, store):
    (d / 'data').mkdir(exist_ok=True); (d / 'data' / 'ai_reads.json').write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')


def _record(store, job, ans, err, pack, backend, model, now):
    """the SAME code checks for every backend; a reading is stored per backend (reads[key]['by'][backend])"""
    slot = store['reads'].setdefault(job['key'], {'id': job['id'], 'by': {}})
    slot['asked'] = {'fields': job['fields'], 'text': job['text']}   # the question: the ports asked and the page text they were asked on
    if err: slot['by'][backend] = {'at': now, 'model': model, 'error': err, 'values': {}, 'dropped': [], 'not_stated': []}; return 0, 0
    ok, drop = verify(ans, job['fields'], job['text'], pack)
    gone = {a for a, _ in drop}
    slot['by'][backend] = {'at': now, 'model': model, 'values': ok, 'dropped': drop,
                           'not_stated': [f['attr'] for f in job['fields'] if f['attr'] not in ok and f['attr'] not in gone]}   # AI: the page does not say it
    return len(ok), len(drop)


def run(site_dir, client=None, limit=None, now=None):
    """backend «api» (production and FINAL tests): the Anthropic API, PAID"""
    d = Path(site_dir); store = _store(d); jobs, pack = plan(d); now = now or datetime.datetime.now().isoformat(timespec='seconds'); done = kept = dropped = 0
    if client is None: client = AI.client()
    e = estimate(jobs if limit is None else [j for j in jobs if 'api' not in (store['reads'].get(j['key']) or {}).get('by', {})][:limit],
                 {k for k, v in store['reads'].items() if 'api' in v.get('by', {})})
    if e['cost_usd'] > AI.max_usd(): return {'backend': 'api', 'error': 'estimate $%.2f is over PORTMATCH_AI_MAX_USD $%.2f' % (e['cost_usd'], AI.max_usd())}
    for j in jobs:
        if 'api' in (store['reads'].get(j['key']) or {}).get('by', {}): continue
        if limit is not None and done >= limit: break
        ans, err = ask(client, j, d); done += 1
        k, x = _record(store, j, ans, err, pack, 'api', MODEL, now); kept += k; dropped += x
    _save(d, store)
    return {'backend': 'api', 'called': done, 'values': kept, 'dropped': dropped}


AGENT_RULES = """# Page reader jobs (portmatch back end, TEST mode)

You are the page reader of the portmatch back end, in TEST mode: an agent of the Claude desktop app instead of the paid API.
Read the jobs_*.jsonl files: one job per line {key, id, fields: [{attr, label, kind, allowed?}], text}.
For EVERY job write one line to answers.jsonl in this folder:
  {"key": "<the job key>", "ports": [{"attr": "<attr>", "value": <string or null>, "quote": <string or null>}]}
Rules (the same as for the API):
- Use ONLY the job's page text. Never your own product knowledge.
- Return a value only if the text states it, with the exact quote copied character for character from the text (3-200 characters).
  Otherwise value and quote are null.
- An enum value must be one of `allowed`. A number is written with digits and a decimal point.
- A field of kind `range`: write the two bounds the text states as "lo-hi" (for example "190-215"), both copied from the quote.
  If the text states only one number, write that one number. Never compute a bound («210 ± 10» is not "200-220"),
  and never give one bound of a written range alone («190-215» is never "190").
Code checks every answer and drops what the quote does not prove (portmatch/ai/claude_read.py verify).
"""


def export_jobs(site_dir, out_dir=None, chunk=200):
    """backend «agent» step 1: write the jobs for an agent (no API call). -> list of job files"""
    d = Path(site_dir); out = Path(out_dir) if out_dir else d / 'data' / 'ai_jobs'; out.mkdir(parents=True, exist_ok=True)
    jobs, _ = plan(d); store = _store(d); todo = [j for j in jobs if 'agent' not in (store['reads'].get(j['key']) or {}).get('by', {})]
    (out / 'README.md').write_text(AGENT_RULES, encoding='utf-8', newline='\n'); files = []
    for old in out.glob('jobs_*.jsonl'): old.unlink()
    for n in range(0, len(todo), chunk):
        f = out / ('jobs_%03d.jsonl' % (n // chunk)); files.append(f)
        f.write_text('\n'.join(json.dumps({k: j[k] for k in ('key', 'id', 'fields', 'text')}, ensure_ascii=False) for j in todo[n:n + chunk]) + '\n', encoding='utf-8', newline='\n')
    return files


def import_answers(site_dir, answers_path, model='claude-desktop-agent', now=None):
    """backend «agent» step 2: read the agent's answers and put them through the SAME code checks"""
    d = Path(site_dir); store = _store(d); jobs, pack = plan(d); J = {j['key']: j for j in jobs}; now = now or datetime.datetime.now().isoformat(timespec='seconds')
    got = kept = dropped = unknown = 0
    for l in Path(answers_path).read_text(encoding='utf-8').splitlines():
        if not l.strip(): continue
        try: a = json.loads(l)
        except json.JSONDecodeError: unknown += 1; continue
        j = J.get(a.get('key'))
        if not j: unknown += 1; continue
        got += 1; k, x = _record(store, j, a, None, pack, 'agent', model, now); kept += k; dropped += x
    _save(d, store)
    left = len([j for j in jobs if 'agent' not in (store['reads'].get(j['key']) or {}).get('by', {})])
    return {'backend': 'agent', 'answers': got, 'values': kept, 'dropped': dropped, 'unknown_lines': unknown, 'jobs_without_answer': left}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Claude page reader. Backends: api (production and final tests; PAID) and agent (testing with Claude desktop agents).')
    ap.add_argument('site'); ap.add_argument('command', nargs='?', default='plan', choices=['plan', 'run', 'export-jobs', 'import-answers'])
    ap.add_argument('answers', nargs='?'); ap.add_argument('--limit', type=int); ap.add_argument('--model', default='claude-desktop-agent'); a = ap.parse_args()
    jobs, _ = plan(a.site); st = _store(Path(a.site)); api_done = {k for k, v in st['reads'].items() if 'api' in v.get('by', {})}
    e = estimate(jobs if a.limit is None else [j for j in jobs if j['key'] not in api_done][:a.limit], api_done)
    print('%s: %d products with missing ports, %d to call on the API (%d already read by the API), %d ports; about %d input + %d output tokens = about $%.2f (%s)' % (
        Path(a.site).name, e['products'], e['to_call'], e['cached'], e['ports'], e['tokens_in'], e['tokens_out'], e['cost_usd'], MODEL))
    if a.command == 'run': print(json.dumps(run(a.site, limit=a.limit), ensure_ascii=False))
    elif a.command == 'export-jobs': print('jobs for an agent:', [str(f) for f in export_jobs(a.site)])
    elif a.command == 'import-answers': print(json.dumps(import_answers(a.site, a.answers, model=a.model), ensure_ascii=False))
    else: print('plan only: no API call. Commands: run (API, PAID) | export-jobs + import-answers (agent, testing).')
