#!/usr/bin/env python3
"""AI key map: after the crawl, Claude maps the shop's OWN spec keys and value words to the market's ports, ONCE per shop (L137).
Two AI jobs, ONE question each (phase 2, docs/AI_JOBS.md): `key_map` (key -> port, folder ai_keymap) and `value_map` (value words ->
allowed values, folder ai_valuemap, asked only for keys the first job mapped to an enum port). The code checks (validate) work on the
merged answer. An OLD stored answer (one answer with `value_map` inside each key) is still read: `split_answer` converts it.
Plain code then checks every mapping on the shop's data and applies the good ones to every product. A BE service, mimicked.

Why: most missing values of a new shop are not missing at all: they sit under a key the pack does not know («Diametru centrare butuc»
vs «diametru de centrare») or are written with words the pack does not know («CU DUBLA PRINDERE» = double mount). One small request per
shop (its distinct keys with a few sample values, not its products) fixes that for all products.

Two backends, the same job and the same code checks (as portmatch/ai/claude_read.py):
  python -m portmatch.ai.key_map <build dir>                          plan: the unread keys, the token estimate, the COST; no call
  python -m portmatch.ai.key_map <build dir> run                      backend api (production, FINAL tests; PAID, only with Alex's OK)
  python -m portmatch.ai.key_map <build dir> export-job               backend agent (testing): -> <build dir>/data/ai_keymap/job.json + README.md
  python -m portmatch.ai.key_map <build dir> import-answer <answer.json> [--model <name>]

Code checks of a proposed mapping key -> attr (+ value words -> enum values):
  validated  where the attribute is already known from another source on the same products, the key's parsed value agrees on >= 98% of >= 5
  plausible  no overlap to compare, but >= 95% of the key's values parse and every number lies inside the range this attribute has on the
             other shops of the market (<build root>/<shop>/data/products.json); an enum value must be an allowed value
  rejected   anything else (the reason is stored)
  confirm    (v20.17, L141) a plausible TEXT map (no overlap, no range to check) is NOT applied: it is a review item for portmatch
             (`key_map_confirm`); `confirm(site, key, attr, by)` stores the person's yes, then it is applied like the others
Validated and plausible mappings are applied by portmatch/build/export_data.py (source page, where «spec: <key> (key map ...)»). Every applied mapping is
listed as a candidate to promote into the pack (`promote`), so the next shop needs no AI for it.
"""
import argparse, datetime, json, re, sys
from collections import defaultdict
from pathlib import Path

from portmatch import paths
from portmatch.packs import load_pack
from portmatch.build.map_attrs import keymatch, is_bucket_value
from portmatch.review.audit_site import SHOP_KEYS
from portmatch.ids import key
from portmatch.build import learn_keys as LK
from portmatch.ai import backend as AI
SITES = None   # optional EXTRA folder of shop exports (<shop>/data/products.json), for old v1 layouts; _ranges always reads the build root
MODEL = AI.model(); PROMPT_VERSION = 2   # 2 = split jobs (key_map + value_map); stored answers of version 1 are still read
PRICE_IN, PRICE_OUT = AI.price()[0] / 1e6, AI.price()[1] / 1e6
MIN_AGREE, MIN_SUPPORT, MIN_PARSE = 0.98, 5, 0.95
SYSTEM = """You map the specification keys of one online shop to the ports of a product market. A port is a product value that must fit
another product or the buyer's item. For each shop key you are given sample values. Return the port the key carries, or null when it carries
none (bookkeeping, colour, material, a value that is not a port). Never guess: map a key only when its name and its values clearly carry that port."""
VALUE_SYSTEM = """You map the value words of one specification key of an online shop to the allowed values of a product port. For each key you
get the port, its allowed values and sample values of the key. Map each sample value to ONE allowed value, or to null when the value does
not say it. Never guess: use only the words of the sample value."""


def jl(p, d=None):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def _pack(d):
    return load_pack((jl(d / 'pack_used.json') or {}).get('domain'))


def _raw(d):
    out = {}
    for f in sorted((d / 'raw').glob('*.jsonl')):
        for l in f.read_text(encoding='utf-8').splitlines():
            if l.strip():
                try: x = json.loads(l); out[key(x.get('url'))] = x
                except Exception: pass
    return out


def plan(site_dir):
    """the job: unread keys of this shop with sample values, and the port catalog of the roles the shop sells"""
    d = Path(site_dir); pack = _pack(d); syn = pack.get('attr_synonyms') or {}; lab = pack.get('attr_labels') or {}
    P = (jl(d / 'data' / 'products.json') or {}).get('products') or []
    attrs = sorted({a for p in P for a in p['ports']})
    raw = _raw(d); byid = {p['id']: raw.get(p['id']) or next((x for k, x in raw.items() if k.endswith('/' + p['id'])), None) for p in P}
    keys = defaultdict(lambda: {'n': 0, 'samples': []})
    for p in P:
        if p['role'] == 'uncertain': continue
        for k, v in ((byid.get(p['id']) or {}).get('spec') or {}).items():
            kk = str(k).strip()
            if kk.lower() in SHOP_KEYS or any(keymatch(kk, (syn.get(a) or {}).get('keys') or []) for a in attrs): continue
            e = keys[kk]; e['n'] += 1
            if v not in e['samples'] and len(e['samples']) < 6: e['samples'].append(str(v)[:80])
    ports = []
    for a in attrs:
        e = syn.get(a) or {}
        if e.get('no_ai'): continue   # see claude_read.plan
        f = {'attr': a, 'label': lab.get(a) or a.replace('_', ' '), 'kind': 'enum' if e.get('type') == 'enum' else 'number'}
        if f['kind'] == 'enum': f['allowed'] = sorted((e.get('enum') or {}).keys())
        ports.append(f)
    # class A10m: a key whose values are ranges («Mărime: 1~3 mm») is a filter bucket of the shop: never asked, so it can never be mapped
    keys = {k: v for k, v in keys.items() if not (v['samples'] and all(is_bucket_value(s) for s in v['samples']))}
    return {'site': d.name, 'prompt_version': PROMPT_VERSION, 'ports': ports, 'keys': [{'key': k, 'products': v['n'], 'samples': v['samples']} for k, v in sorted(keys.items(), key=lambda x: -x[1]['n'])]}


def schema(job=None):
    """job 1 (key_map): key -> port. One question: which port does this key carry?"""
    return {'type': 'object', 'additionalProperties': False, 'required': ['keys'],
            'properties': {'keys': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['key', 'attr'],
                           'properties': {'key': {'type': 'string'}, 'attr': {'type': ['string', 'null']}}}}}}


def value_schema(job=None):
    """job 2 (value_map): value words -> allowed value. One question: which allowed value does this word say?"""
    return {'type': 'object', 'additionalProperties': False, 'required': ['keys'],
            'properties': {'keys': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['key', 'value_map'],
                           'properties': {'key': {'type': 'string'},
                                          'value_map': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['raw', 'value'],
                                                        'properties': {'raw': {'type': 'string'}, 'value': {'type': ['string', 'null']}}}}}}}}}


def split_answer(answer):
    """an answer in the OLD combined format {keys: [{key, attr, value_map}]} (or the new key-only format) -> (key answer, value answer);
    the value answer holds only the keys that have a non-empty value_map"""
    ks = answer.get('keys') or []
    return ({'keys': [{'key': x.get('key'), 'attr': x.get('attr')} for x in ks]},
            {'keys': [{'key': x.get('key'), 'value_map': x['value_map']} for x in ks if x.get('value_map')]})


def merge_answer(key_answer, value_answer):
    """(key answer, value answer) -> the combined answer that `validate` reads (old format: every key has a value_map list)"""
    vm = {x.get('key'): x.get('value_map') or [] for x in (value_answer or {}).get('keys') or []}
    return {'keys': [{'key': x.get('key'), 'attr': x.get('attr'), 'value_map': vm.get(x.get('key'), x.get('value_map') or [])} for x in key_answer.get('keys') or []]}


def enum_keys(d, key_answer):
    """the asked keys that the key answer maps to an enum port of this market -> [{key, attr, label, allowed, products, samples}]"""
    job = plan(d); F = {f['attr']: f for f in job['ports']}; K = {k['key']: k for k in job['keys']}; out = []
    for x in key_answer.get('keys') or []:
        f = F.get(x.get('attr')); k = K.get(x.get('key'))
        if f and k and f['kind'] == 'enum' and x['key'] not in {o['key'] for o in out}:
            out.append({'key': x['key'], 'attr': f['attr'], 'label': f['label'], 'allowed': f['allowed'], 'products': k['products'], 'samples': k['samples']})
    return out


def _export_files(d):
    """the exported products of the OTHER shops of the market: <build root>/<shop>/data/products.json (the build root holds one folder
    per shop; PORTMATCH2_BUILD moves it), the current shop excluded; plus the optional extra folder SITES"""
    roots = [paths.build_dir('x').parent] + ([Path(SITES)] if SITES else [])
    seen = {}
    for r in roots:
        for f in sorted(r.glob('*/data/products.json')):
            if f.parent.parent.name != d.name: seen.setdefault(f.parent.parent.name, f)
    return [seen[k] for k in sorted(seen)]


def _ranges(d, attr):
    """the range of a numeric port on the OTHER shops of the market (their exported data)"""
    vs = []
    for f in _export_files(Path(d)):
        for p in (jl(f) or {}).get('products') or []:
            v = (p.get('ports') or {}).get(attr) or {}
            x = LK.plain(v.get('value'))
            if v.get('source') in ('page', 'owner') and isinstance(x, (int, float)): vs.append(float(x))
    return (min(vs), max(vs)) if len(vs) >= 10 else None


def validate(site_dir, answer):
    """-> list of {key, attr, status, reason, value_map, fills: {product id: value}, asked}: ONE entry per asked key (the final decision,
    with the question: `asked` = the key, its product count and sample values). status: validated | plausible | rejected (the code's check)
    | no_port (AI said the key carries no port) | not_answered (the answer skipped the key)"""
    d = Path(site_dir); job = plan(d); pack = _pack(d); syn = pack.get('attr_synonyms') or {}
    F = {f['attr']: f for f in job['ports']}; K = {k['key']: k for k in job['keys']}
    P = (jl(d / 'data' / 'products.json') or {}).get('products') or []; raw = _raw(d)
    out = []; seen_keys = set()
    for m in answer.get('keys') or []:
        k, a = m.get('key'), m.get('attr'); seen_keys.add(k)
        if a is None:
            if k in K: out.append({'key': k, 'attr': None, 'value_map': {}, 'fills': {}, 'asked': K[k], 'status': 'no_port', 'reason': 'AI: the key carries no port'})
            continue
        res = {'key': k, 'attr': a, 'value_map': {}, 'fills': {}, 'asked': K.get(k)}
        if k not in K: out.append(dict(res, status='rejected', reason='not a key of this shop that was asked')); continue
        if a not in F: out.append(dict(res, status='rejected', reason='not a port of this market: %s' % a)); continue
        f = F[a]; vm = {}
        if f['kind'] == 'enum':
            for x in m.get('value_map') or []:
                if x.get('value') is None: continue
                if x['value'] not in f['allowed']: vm = None; break
                vm[x['raw'].strip().lower()] = x['value']
            if vm is None: out.append(dict(res, status='rejected', reason='a mapped value is not allowed')); continue
        res['value_map'] = vm
        def parse(v):
            if f['kind'] == 'enum':
                t = str(v).strip().lower()
                return vm.get(t) or LK.parse(syn.get(a) or {}, v)
            return LK.parse({'type': 'number'}, v)
        agree = sup = parsed = seen = 0
        for p in P:
            if a not in p['ports'] or p['ports'][a]['source'] == 'not_applicable': continue
            row = raw.get(p['id']) or next((x for kk, x in raw.items() if kk.endswith('/' + p['id'])), None) or {}
            v = (row.get('spec') or {}).get(k)
            if v is None: continue
            seen += 1; x = parse(v)
            if x is None: continue
            parsed += 1; cur = p['ports'][a]
            if cur['source'] in ('page', 'owner') and cur.get('value') not in (None, '', []):
                sup += 1; agree += LK.same(x, cur['value'])
            elif cur['source'] == 'missing': res['fills'][p['id']] = x
        if sup >= MIN_SUPPORT:
            ok = agree / sup >= MIN_AGREE
            out.append(dict(res, status='validated' if ok else 'rejected', reason='%d of %d known values agree' % (agree, sup), fills=res['fills'] if ok else {})); continue
        if not seen or parsed / seen < MIN_PARSE:
            out.append(dict(res, status='rejected', reason='only %d of %d values could be read' % (parsed, seen), fills={})); continue
        if f['kind'] == 'number':
            rg = _ranges(d, a)
            if not rg: out.append(dict(res, status='rejected', reason='no other shop of the market to compare the range with', fills={})); continue
            lo, hi = rg; bad = [x for x in res['fills'].values() if not (lo * 0.8 <= x <= hi * 1.2)]
            if bad: out.append(dict(res, status='rejected', reason='values outside the market range %.1f-%.1f: %s' % (lo, hi, bad[:3]), fills={})); continue
            out.append(dict(res, status='plausible', reason='no overlap; %d values read, all inside the market range %.1f-%.1f' % (parsed, lo, hi)))
        else:
            out.append(dict(res, status='plausible', confirm=True, reason='no overlap; %d values read as allowed values (text: no range to check, a person confirms it)' % parsed))
    out += [{'key': k, 'attr': None, 'value_map': {}, 'fills': {}, 'asked': K[k], 'status': 'not_answered', 'reason': 'the answer has no line for this key'}
            for k in K if k not in seen_keys]
    return out


def _store(d):
    return jl(d / 'data' / 'key_map.json') or {'format': 1, 'by': {}}


def _record(d, answer, backend, model, now, value_answer=None):
    """`answer`: the OLD combined answer, or the key answer (job key_map); `value_answer`: the answer of job value_map (None = keep what the
    answer or an earlier record of this backend holds). The stored `answer` is the MERGED one (old format), so every reader keeps working."""
    st = _store(d)
    if value_answer is None and any('value_map' in x for x in answer.get('keys') or []): merged = answer   # an old answer: used as it is
    else:
        ka, va = split_answer(answer)
        old = (st['by'].get(backend) or {}).get('answer') or {}
        if value_answer is None: value_answer = split_answer(old)[1]   # keep the value words answered before
        merged = merge_answer(ka, value_answer)
    answer = merged; v = validate(d, answer)
    for x in v:   # a confirmation given before survives a new check of the same map
        if x.get('confirm') and (x['key'], x['attr']) in {tuple(c) for c in st.get('confirmed') or []}: x['confirmed'] = True
    st['by'][backend] = {'at': now, 'model': model, 'prompt_version': PROMPT_VERSION, 'answer': answer, 'checked': v}
    st['promote'] = promote_list(st)
    (d / 'data').mkdir(exist_ok=True); (d / 'data' / 'key_map.json').write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    return {'backend': backend, 'validated': sum(1 for x in v if x['status'] == 'validated'), 'plausible': sum(1 for x in v if x['status'] == 'plausible'),
            'rejected': sum(1 for x in v if x['status'] == 'rejected'), 'fills': sum(len(x['fills']) for x in v if x['status'] != 'rejected')}


def usable(x):
    return x['status'] == 'validated' or (x['status'] == 'plausible' and (not x.get('confirm') or x.get('confirmed')))


def promote_list(st):
    return sorted({'%s -> %s' % (x['key'], x['attr']) for b in st['by'].values() for x in b['checked'] if usable(x)})


def to_confirm(site_dir):
    """the plausible text maps that wait for a person: [{key, attr, value_map, fills, backend}]"""
    st = _store(Path(site_dir)); out = []
    for be in [b for b in ('api', 'agent') if b in st['by']][:1]:
        out += [dict(x, backend=be) for x in st['by'][be]['checked'] if x['status'] == 'plausible' and x.get('confirm') and not x.get('confirmed')]
    return out


def confirm(site_dir, key, attr, by, now=None):
    """a person says yes to a plausible text map: stored with who and when, then it is applied (and promoted)"""
    d = Path(site_dir); st = _store(d); n = 0
    for b in st['by'].values():
        for x in b['checked']:
            if x['key'] == key and x['attr'] == attr and x.get('confirm'): x['confirmed'] = True; x['confirmed_by'] = by; x['confirmed_at'] = now or datetime.datetime.now().isoformat(timespec='seconds'); n += 1
    st['confirmed'] = sorted({tuple(c) for c in st.get('confirmed') or []} | ({(key, attr)} if n else set()))
    st['promote'] = promote_list(st)
    (d / 'data' / 'key_map.json').write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    return n


def estimate(job):
    """job 1 plus an UPPER BOUND of job 2 (every key asked; in fact only the keys mapped to an enum port are)"""
    chars = len(SYSTEM) + len(json.dumps(job, ensure_ascii=False)); tin = chars / 3.2; tout = 25 * len(job['keys']) + 100
    vin = (len(VALUE_SYSTEM) + len(json.dumps(job['keys'], ensure_ascii=False))) / 3.2; vout = 60 * len(job['keys'])
    return {'keys': len(job['keys']), 'tokens_in': int(tin), 'tokens_out': int(tout), 'cost_usd': round(tin * PRICE_IN + tout * PRICE_OUT, 3),
            'value_map_max_usd': round(vin * PRICE_IN + vout * PRICE_OUT, 3)}


def keymap_job(d):
    """job 1: the ports (no allowed values: not needed to say which port a key carries) and the unread keys"""
    j = plan(d); return dict(j, ports=[{k: v for k, v in f.items() if k != 'allowed'} for f in j['ports']])


def valuemap_job(d, key_answer):
    """job 2: the keys the key answer mapped to an enum port, with the allowed values and the sample values"""
    d = Path(d); return {'site': d.name, 'prompt_version': PROMPT_VERSION, 'keys': enum_keys(d, key_answer)}


def run(site_dir, client=None, now=None):
    """backend api: request 1 = key -> port; request 2 = value words (only when a key was mapped to an enum port). PAID"""
    d = Path(site_dir); job = plan(d); now = now or datetime.datetime.now().isoformat(timespec='seconds')
    if not job['keys']: return {'backend': 'api', 'called': 0}
    kj = keymap_job(d); user = 'Ports of the market:\n%s\n\nShop keys with sample values:\n%s' % (json.dumps(kj['ports'], ensure_ascii=False), json.dumps(job['keys'], ensure_ascii=False))
    try: ans, meta = AI.call_json(SYSTEM, user, schema(job), 8000, cli=client, estimate=estimate(job)['cost_usd'], site_dir=d, task='key_map')
    except AI.AIError as e: return {'backend': 'api', 'error': str(e)}
    cost = meta['cost_usd']; vj = valuemap_job(d, ans); vans = {'keys': []}
    if vj['keys']:
        try: vans, m2 = AI.call_json(VALUE_SYSTEM, 'Keys with port, allowed values and sample values:\n%s' % json.dumps(vj['keys'], ensure_ascii=False), value_schema(vj), 8000,
                                     cli=client, site_dir=d, task='value_map'); cost += m2['cost_usd']
        except AI.AIError: vans = {'keys': []}
    return dict(_record(d, ans, 'api', meta['model'], now, value_answer=vans), cost_usd=round(cost, 6))


AGENT_RULES = """# Key map job (portmatch back end, TEST mode)

You map the specification keys of one shop to the ports of its market, instead of the paid API. ONE question: which port does the key carry?
Read job.json: `ports` (attr, label, kind) and `keys` (key, how many products, sample values).
Write answer.json in this folder:
  {"keys": [{"key": "<shop key>", "attr": "<port attr or null>"}]}
Rules: map a key only when its name AND its sample values clearly carry that port; else attr is null.
Never guess, never use outside knowledge. Code checks every mapping on the shop's data.
Value words of an enum port are a SECOND job (folder ai_valuemap), written after this answer is imported.
"""

VALUE_AGENT_RULES = """# Value map job (portmatch back end, TEST mode)

You map the value words of a shop key to the allowed values of a port, instead of the paid API. ONE question: which allowed value does the word say?
Read job.json: `keys` (key, attr, label, allowed values, sample values).
Write answer.json in this folder:
  {"keys": [{"key": "<shop key>", "value_map": [{"raw": "<a sample value>", "value": "<allowed value or null>"}]}]}
Rules: map each sample value to ONE allowed value, or to null when the value does not say it. Use only the words of the value.
Never guess, never use outside knowledge. Code checks every mapping on the shop's data.
"""


def export_job(site_dir):
    """job 1 (key_map): -> <shop>/data/ai_keymap/job.json + README.md"""
    d = Path(site_dir); out = d / 'data' / 'ai_keymap'; out.mkdir(parents=True, exist_ok=True)
    (out / 'job.json').write_text(json.dumps(keymap_job(d), ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); (out / 'README.md').write_text(AGENT_RULES, encoding='utf-8', newline='\n')
    return out / 'job.json'


def _stored_key_answer(d, st=None):
    st = st if st is not None else _store(d)
    for be in ('api', 'agent'):
        if be in st['by']: return split_answer(st['by'][be]['answer'])[0], be
    return None, None


def value_job_open(site_dir, st=None):
    """job 2 (value_map) as it would be asked: the keys the stored key answer (of `st`, default the build's key_map.json) maps to an enum
    port that have no value words yet -> job dict, or None when there is no key answer yet or no such key"""
    d = Path(site_dir); st = st if st is not None else _store(d); ka, be = _stored_key_answer(d, st)
    if not ka: return None
    j = valuemap_job(d, ka); done = {x.get('key') for x in split_answer(st['by'][be]['answer'])[1]['keys']}
    j['keys'] = [x for x in j['keys'] if x['key'] not in done]   # keys that already have value words (an old combined answer, or an earlier job 2)
    return j if j['keys'] else None


def export_valuemap_job(site_dir):
    """job 2 (value_map): -> <shop>/data/ai_valuemap/job.json + README.md, for the keys the stored key answer maps to an enum port
    (None when there is no key answer yet or no such key)"""
    d = Path(site_dir); j = value_job_open(d)
    if not j: return None
    out = d / 'data' / 'ai_valuemap'; out.mkdir(parents=True, exist_ok=True)
    (out / 'job.json').write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); (out / 'README.md').write_text(VALUE_AGENT_RULES, encoding='utf-8', newline='\n')
    return out / 'job.json'


def import_answer(site_dir, path, model='claude-desktop-agent', now=None):
    """job 1 answer (the OLD combined format is accepted too)"""
    return _record(Path(site_dir), json.loads(Path(path).read_text(encoding='utf-8')), 'agent', model, now or datetime.datetime.now().isoformat(timespec='seconds'))


def import_value_answer(site_dir, path, model='claude-desktop-agent', now=None, backend='agent'):
    """job 2 answer: put over the stored key answer of the backend and check again"""
    d = Path(site_dir); st = _store(d); b = st['by'].get(backend)
    if not b: return {'backend': backend, 'error': 'no key answer yet: import the key_map answer first'}
    return _record(d, split_answer(b['answer'])[0], backend, model or b.get('model'), now or datetime.datetime.now().isoformat(timespec='seconds'),
                   value_answer=json.loads(Path(path).read_text(encoding='utf-8')))


def applied(site_dir, backends=('api', 'agent')):
    """{product id: {attr: (value, key, status, backend)}} from the first backend that has a check (api first)"""
    st = _store(Path(site_dir)); out = defaultdict(dict)
    for be in [b for b in ('api', 'agent') if b in st['by'] and b in backends][:1]:
        for x in st['by'][be]['checked']:
            if usable(x):
                for pid, v in x['fills'].items(): out[pid].setdefault(x['attr'], (v, x['key'], x['status'], be))
    return dict(out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='AI key map after the crawl. Backends: api (production, final; PAID) and agent (testing).')
    ap.add_argument('site'); ap.add_argument('command', nargs='?', default='plan', choices=['plan', 'run', 'export-job', 'import-answer'])
    ap.add_argument('answer', nargs='?'); ap.add_argument('--model', default='claude-desktop-agent'); a = ap.parse_args()
    job = plan(a.site); e = estimate(job)
    print('%s: %d unread spec keys; one request of about %d input + %d output tokens = about $%.3f (%s)' % (job['site'], e['keys'], e['tokens_in'], e['tokens_out'], e['cost_usd'], MODEL))
    if a.command == 'run': print(json.dumps(run(a.site), ensure_ascii=False))
    elif a.command == 'export-job': print('job for an agent:', export_job(a.site))
    elif a.command == 'import-answer': print(json.dumps(import_answer(a.site, a.answer, model=a.model), ensure_ascii=False))
    else: print('plan only: no API call. Commands: run (API, PAID) | export-job + import-answer (agent, testing).')
