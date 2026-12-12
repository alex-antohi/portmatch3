"""Uncovered AI questions: what a build of a shop WOULD ask that no stored answer of the shop covers.

`ai.ai pending` looks only at job folders that `ask` wrote, so it says 0 when no job folder exists (a build writes none) or when the
answers sit in a build folder that was never saved back. This check needs no job folder: it computes the questions with the flow's own
export code (category_map.plan, key_map.plan / value_job_open, claude_read.plan + carry_all + to_ask) on the shop's build folder, and
compares their keys with the stored answers in the shop's AI files (`shops/<id>/ai/`: category_map.json, key_map.json, ai_reads.json),
the files a `next <id> --restart` copies into a new build. Read-only: it writes nothing but the details file.

  covered   category_map: the category is in a stored answer (any backend);  key_map: the key is in a stored key answer;
            value_map: the stored key answer's enum keys all have value words;  page_read: the job is answered (api or agent) or every
            port of it carries from an earlier text by the same checks as the export (claude_read.carry).
CLI: python -m portmatch.ai.ai uncovered [<ids> | --market <m>] [--fresh] [--out FILE]   (--fresh: build + export into a temp folder first)
"""
import copy, json, os, subprocess, sys, tempfile
from pathlib import Path

from portmatch import paths

TASKS = ('category_map', 'key_map', 'value_map', 'page_read')
FILES = {'category_map': 'category_map.json', 'key_map': 'key_map.json', 'page_read': 'ai_reads.json'}


def _jl(p):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except (OSError, ValueError): return None


def stored(ai_dir):
    """the stored answers of a shop's AI folder -> {category_map, key_map, page_read} (empty stores when a file is missing)"""
    a = Path(ai_dir)
    return {'category_map': _jl(a / FILES['category_map']) or {'format': 1, 'by': {}},
            'key_map': _jl(a / FILES['key_map']) or {'format': 1, 'by': {}},
            'page_read': _jl(a / FILES['page_read']) or {'format': 2, 'reads': {}}}


def check(build, ai_dir):
    """the questions the build `build` would ask that the answers in `ai_dir` do not cover -> {task: [question]}"""
    from portmatch.ai import category_map as CM, key_map as KM, claude_read as CR
    from portmatch.build import classify_role
    d = Path(build); st = stored(ai_dir); out = {}
    # category_map: one question per category
    got = {classify_role.cat_key(c.get('category') or '') for b in st['category_map'].get('by', {}).values() for c in (b.get('answer') or {}).get('categories') or []}
    out['category_map'] = [{'category': c['category'], 'products': c['products'], 'no_role': c['no_role'], 'titles': c['titles'][:3]}
                           for c in CM.plan(d)['categories'] if c['category'] not in got]
    # key_map: one question per key
    got = {x.get('key') for b in st['key_map'].get('by', {}).values() for x in KM.split_answer(b.get('answer') or {})[0]['keys']}
    out['key_map'] = [{'key': k['key'], 'products': k['products'], 'samples': k['samples'][:3]} for k in KM.plan(d)['keys'] if k['key'] not in got]
    # value_map: the enum keys of the stored key answer that have no value words
    vj = KM.value_job_open(d, copy.deepcopy(st['key_map']))
    out['value_map'] = [{'key': k['key'], 'attr': k['attr'], 'samples': k['samples'][:3]} for k in (vj or {}).get('keys') or []]
    # page_read: one question per product page (its ports); carried answers count as covered, as in the export
    jobs, pack = CR.plan(d); store = copy.deepcopy(st['page_read']); store.setdefault('reads', {})
    CR.carry_all(store, jobs, pack, 'agent', 'uncovered-check')
    out['page_read'] = [{'key': j['key'], 'id': j['id'], 'attrs': [f['attr'] for f in j['fields']]}
                        for j in CR.to_ask(store, jobs, 'agent') if not CR.answered(store['reads'].get(j['key']), 'api')]
    return out


def counts(res):
    """{task: number of questions} (page_read: ports, as `pending` counts lines; here the ports are the questions)"""
    return {t: (sum(len(x['attrs']) for x in res[t]) if t == 'page_read' else len(res[t])) for t in TASKS}


def shops_of(market=None, ids=None):
    """the shop ids to check: `ids`, else the shops of the data folder whose shop.json names `market`, else every shop there"""
    if ids: return list(ids)
    out = []
    for p in sorted(x for x in paths.SHOPS.iterdir() if x.is_dir()) if paths.SHOPS.is_dir() else []:
        if market and ((_jl(p / 'shop.json') or {}).get('pack') != market): continue
        out.append(p.name)
    return out


def fresh_build(shop, root):
    """build + export the shop into `root` (a temp build root) with the flow's own commands -> (build dir, error or None)"""
    from portmatch.flow.enrich import COMMANDS
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT), PORTMATCH2_BUILD=str(root))
    b = Path(root) / shop
    for step in ('build', 'export'):
        args = [a.format(shop=shop, build=str(b)) for a in COMMANDS[step]]
        r = subprocess.run([sys.executable, '-m', *args], cwd=paths.ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode != 0: return b, '%s failed (exit %d): %s' % (step, r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()[-160:])
    return b, None


def run(ids=None, market=None, fresh=False):
    """-> {'shops': [{shop, build, counts, uncovered} | {shop, error}], 'total': {task: n}}"""
    res = []; tmp = tempfile.mkdtemp(prefix='pm-uncovered-') if fresh else None
    for s in shops_of(market, ids):
        if fresh: b, err = fresh_build(s, tmp)
        else: b = paths.build_dir(s); err = None if (b / 'data' / 'products.json').exists() else 'no build (run `python -m portmatch.flow.cli next %s` or use --fresh)' % s
        if err: res.append({'shop': s, 'error': err}); continue
        u = check(b, paths.shop_dir(s) / 'ai')
        res.append({'shop': s, 'build': 'fresh' if fresh else str(b), 'counts': counts(u), 'uncovered': u})
    total = {t: sum(x['counts'][t] for x in res if 'counts' in x) for t in TASKS}
    return {'format': 1, 'market': market, 'fresh': bool(fresh), 'shops': res, 'total': total}


def summary(r, max_shops=6):
    """at most ~9 lines: the totals, the shops with uncovered questions (first `max_shops`), the errors"""
    ok = [x for x in r['shops'] if 'counts' in x]; bad = [x for x in r['shops'] if 'error' in x]
    open_ = [x for x in ok if sum(x['counts'].values())]
    L = ['  %s: %s' % (x['shop'], ', '.join('%s %d' % (t, n) for t, n in x['counts'].items() if n)) for x in open_[:max_shops]]
    if len(open_) > max_shops: L.append('  ... %d more shops with uncovered questions' % (len(open_) - max_shops))
    if bad: L.append('  %d shops not checked (%s: %s)' % (len(bad), bad[0]['shop'], bad[0]['error'][:80]))
    n = sum(r['total'].values())
    L.append('ai uncovered: %d questions in %d of %d shops (%s)' % (n, len(open_), len(ok), ', '.join('%s %d' % kv for kv in r['total'].items())))
    return L
