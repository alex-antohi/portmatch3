#!/usr/bin/env python3
"""The AI backend of portmatch: ONE place that decides who answers an AI job (Alex, 2026-11-29).

Two modes, the same jobs, the same answers format, the same code checks after (key_map.py, category_map.py, claude_read.py):

  session  DEVELOPMENT (the default). No API key, no cost per call: a Claude Code session (desktop app, on the subscription) answers.
           A tool writes its job to <build root>/<shop>/data/<job dir>/ (job file + README with the rules); the session writes the answer
           there; the tool imports it. `python -m portmatch.ai.ai pending` lists the jobs that wait for an answer.
  api      PRODUCTION (and the final tests). The Anthropic API with an API key: ANTHROPIC_API_KEY in the environment or in the
           repo's `.env` file (never committed; see `.env.example`), or an `ant auth login` profile. PAID: every call is costed and
           logged in <build>/data/ai_spend.jsonl (<build> = store/shops/<id>, or PORTMATCH2_BUILD); an API run (one step of one shop) whose estimate is over PORTMATCH_AI_MAX_USD (default 5) is refused.

Settings (environment or `.env`): PORTMATCH_AI = session | api;  PORTMATCH_AI_MODEL (default claude-opus-5-5);  PORTMATCH_AI_MAX_USD.
A BE service: the web app's AI worker calls `call_json` the same way; in session mode it queues the job for a person or an agent.
"""
import datetime, json, os
from pathlib import Path

from portmatch.paths import ROOT, build_dir
DEFAULT_MODEL = 'claude-opus-5-5'
# USD per 1M tokens (Anthropic first-party prices, 2026-11): input, output, cache read; a cache write is 1.25x input
PRICES = {'claude-opus-5-5': (4.00, 20.00, 0.20), 'claude-sonnet-5-5': (2.00, 10.00, 0.10), 'claude-haiku-5-5': (0.10, 0.50, 0.01),
          'claude-fable-5-2': (8.00, 40.00, 0.20)}
FALLBACK_BETA = 'server-side-fallback-2026-07-01'


class AIError(Exception):
    """a call that gave no usable answer (refusal, cut at max_tokens, not JSON, no credentials, over the budget)"""


def load_env(path=None):
    """KEY=VALUE lines of the repo's .env into os.environ (a value already set in the environment wins). No dependency."""
    p = Path(path) if path else ROOT / '.env'
    if not p.exists(): return {}
    got = {}
    for line in p.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line: continue
        k, v = line.split('=', 1); k = k.strip(); v = v.strip().strip('"').strip("'")
        if k and k not in os.environ: os.environ[k] = v; got[k] = True
    return got


def mode():
    load_env(); m = os.environ.get('PORTMATCH_AI', 'session').strip().lower()
    if m not in ('session', 'api'): raise AIError('PORTMATCH_AI must be session or api, not %r' % m)
    return m


def model():
    load_env(); return os.environ.get('PORTMATCH_AI_MODEL', DEFAULT_MODEL).strip()


def max_usd():
    load_env(); return float(os.environ.get('PORTMATCH_AI_MAX_USD', '5'))


def has_key():
    load_env(); return bool(os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN'))


def price(m=None):
    return PRICES.get(m or model(), PRICES[DEFAULT_MODEL])


def estimate_usd(tokens_in, tokens_out, m=None):
    pi, po, _ = price(m); return round((tokens_in * pi + tokens_out * po) / 1e6, 4)


def cost_of(usage, m=None):
    """the real cost of one response from its usage (input, cache write 1.25x, cache read, output)"""
    if usage is None: return 0.0
    g = lambda k: int(getattr(usage, k, None) or (usage.get(k) if isinstance(usage, dict) else 0) or 0)
    pi, po, pc = price(m)
    return round((g('input_tokens') * pi + g('cache_creation_input_tokens') * pi * 1.25 + g('cache_read_input_tokens') * pc + g('output_tokens') * po) / 1e6, 6)


def client():
    """the Anthropic client; credentials from ANTHROPIC_API_KEY (environment or .env) or an `ant auth login` profile"""
    load_env()
    import anthropic
    return anthropic.Anthropic()


def call_json(system, user, schema, max_tokens=8000, effort='low', cli=None, estimate=None, site_dir=None, task=''):
    """ONE request with structured JSON output -> (answer dict, meta). The stable system prompt is cached; refusals fall back
    server-side to another model. `estimate` (USD) is checked against PORTMATCH_AI_MAX_USD before the call."""
    m = model()
    if estimate is not None and estimate > max_usd():
        raise AIError('estimate $%.2f is over PORTMATCH_AI_MAX_USD $%.2f: raise the limit only with Alex\'s yes' % (estimate, max_usd()))
    c = cli or client()
    r = c.beta.messages.create(model=m, max_tokens=max_tokens, betas=[FALLBACK_BETA], fallbacks='default',
                               system=[{'type': 'text', 'text': system, 'cache_control': {'type': 'ephemeral'}}],
                               output_config={'effort': effort, 'format': {'type': 'json_schema', 'schema': schema}},
                               messages=[{'role': 'user', 'content': user}])
    meta = {'model': getattr(r, 'model', None) or m, 'stop_reason': getattr(r, 'stop_reason', None), 'cost_usd': cost_of(getattr(r, 'usage', None), m),
            'request_id': getattr(r, '_request_id', None), 'task': task, 'at': datetime.datetime.now().isoformat(timespec='seconds')}
    if site_dir: log_spend(site_dir, meta)
    if meta['stop_reason'] == 'refusal': raise AIError('refusal')
    if meta['stop_reason'] == 'max_tokens': raise AIError('cut at max_tokens')
    txt = next((b.text for b in r.content if getattr(b, 'type', None) == 'text'), '')
    try: return json.loads(txt), meta
    except json.JSONDecodeError: raise AIError('not JSON')


def log_spend(site_dir, meta):
    p = Path(site_dir) / 'data' / 'ai_spend.jsonl'; p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('a', encoding='utf-8') as f: f.write(json.dumps(meta, ensure_ascii=False) + '\n')


def spent(site_dir):
    p = Path(site_dir) / 'data' / 'ai_spend.jsonl'
    if not p.exists(): return 0.0
    return round(sum(json.loads(l).get('cost_usd') or 0 for l in p.read_text(encoding='utf-8').splitlines() if l.strip()), 4)


# the job folders of the session mode: (task, folder under <build>/data, job files, answer file)
JOBS = [('key_map', 'ai_keymap', 'job.json', 'answer.json'), ('value_map', 'ai_valuemap', 'job.json', 'answer.json'), ('category_map', 'ai_catmap', 'job.json', 'answer.json'),
        ('page_read', 'ai_jobs', 'jobs_*.jsonl', 'answers.jsonl')]


def _jl(p):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return {}


def _lines(p):
    out = []
    for l in Path(p).read_text(encoding='utf-8').splitlines():
        try: out.append(json.loads(l))
        except Exception: pass
    return out


def asks(task, folder, ans):
    """(the questions of a job, the questions its answer file covers): by key, not by file time, so a job that was written again
    with the same questions is not open again, and an empty job is never open"""
    f = Path(folder); a = f / ans
    if task == 'page_read':
        q = {x.get('key') for j in sorted(f.glob('jobs_*.jsonl')) for x in _lines(j)} - {None}
        return q, ({x.get('key') for x in _lines(a)} if a.exists() else set())
    k, sub = ('keys', 'key') if task in ('key_map', 'value_map') else ('categories', 'category')
    q = {x.get(sub) for x in (_jl(f / 'job.json').get(k) or [])} - {None}
    return q, ({x.get(sub) for x in (_jl(a).get(k) or [])} if a.exists() else set())


def pending(sites_root=None):
    """session jobs with questions that no answer covers yet -> [{site, task, folder, open, of, answered}]
    (`answered` = an answer file exists, but the job was written again with new questions)"""
    out = []
    for d in sorted(p for p in Path(sites_root or build_dir('x').parent).iterdir() if p.is_dir()):
        for task, sub, jobs, ans in JOBS:
            f = d / 'data' / sub
            if not (f.is_dir() and list(f.glob(jobs))): continue
            q, got = asks(task, f, ans)
            if q - got:
                out.append({'site': d.name, 'task': task, 'folder': str(f), 'answer_file': ans,
                            'open': len(q - got), 'of': len(q), 'answered': (f / ans).exists()})
    return out
