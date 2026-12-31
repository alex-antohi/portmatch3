#!/usr/bin/env python3
"""One command for every AI step of a shop (thin CLI over portmatch/ai/backend.py). The mode comes from PORTMATCH_AI (environment or .env).
<build> is the build folder of a shop: store/shops/<id> (or PORTMATCH2_BUILD/<id>).

  python -m portmatch.ai.ai status                        mode, model, key present, spending limit
  python -m portmatch.ai.ai pending                       session mode: the jobs that wait for an answer (all shops)
  python -m portmatch.ai.ai plan    <build>               every AI step of the shop: what it would ask and what the API would cost; no call
  python -m portmatch.ai.ai ask     <build> [--yes]       session: write the jobs for a Claude Code session (free)
                                                          api: call the API for every step (PAID: refused without --yes)
  python -m portmatch.ai.ai collect <build>               session: import the answers the session wrote, through the code checks
  python -m portmatch.ai.ai uncovered [<ids>|--market <m>] [--fresh]   the questions a build would ask that no stored answer in
                                                          shops/<id>/ai/ covers (no job folder needed; portmatch/ai/uncovered.py);
                                                          --fresh builds into a temp folder first. Default --out: store/ai_uncovered.json
  every command takes --out FILE: the full JSON goes there. Default: <build>/ai_<command>.json (status and pending: none)

stdout is a SHORT summary (the last line names the file); the flow (portmatch/flow/enrich.py) reads the --out file, not stdout.
After `collect` (or an api `ask`) rebuild the shop: `python -m portmatch build <id>` (the category map changes roles), then
`python -m portmatch.build.export_data <build>` and `python -m portmatch.review.review_queue <build>` (or `python -m portmatch.flow.cli next <id>`).
The steps, in the order of the build: category_map (roles) -> key_map (keys to ports) -> value_map (value words of enum keys; asked after the
key answer is imported) -> page_read (values in the page text). One question per job: docs/AI_JOBS.md.
"""
import argparse, json, sys
from pathlib import Path

from portmatch import paths
from portmatch.ai import backend as AI

NO_ANSWER = 'no answer yet'


def steps():
    from portmatch.ai import category_map as CM, key_map as KM, claude_read as CR
    return CM, KM, CR


def plan(site):
    CM, KM, CR = steps(); d = Path(site); out = {}
    j = CM.plan(d); out['category_map'] = dict(CM.estimate(j), asks=len(j['categories']))
    j = KM.plan(d); e = KM.estimate(j); out['key_map'] = dict({k: v for k, v in e.items() if k != 'value_map_max_usd'}, asks=len(j['keys']))
    out['value_map'] = {'cost_usd': e['value_map_max_usd'], 'note': 'upper bound; asked only for keys mapped to an enum port, after the key_map answer'}
    jobs, _ = CR.plan(d); st = CR._store(d); done = {k for k, v in st['reads'].items() if 'api' in v.get('by', {})}
    out['page_read'] = dict(CR.estimate(jobs, done), asks=len(jobs))
    out['total_usd'] = round(sum(v.get('cost_usd') or 0 for v in out.values() if isinstance(v, dict)), 2)
    return out


def ask(site, yes=False):
    CM, KM, CR = steps(); d = Path(site)
    if AI.mode() == 'session':
        vj = KM.export_valuemap_job(d)   # only when a key answer is stored already and maps a key to an enum port
        return {'mode': 'session', 'jobs': [str(CM.export_job(d)), str(KM.export_job(d))] + ([str(vj)] if vj else []) + [str(f) for f in CR.export_jobs(d)],
                'next': 'a Claude Code session answers each job folder (README.md there has the rules), then: python -m portmatch.ai.ai collect %s (it writes the value_map job after the key_map answer; answer it and collect again)' % site}
    if not yes: return {'mode': 'api', 'refused': 'PAID: show `python -m portmatch.ai.ai plan` to the user, then run again with --yes', 'plan': plan(site)}
    if not AI.has_key(): print('note: no ANTHROPIC_API_KEY in the environment or .env; trying an `ant auth login` profile', file=sys.stderr)
    return {'mode': 'api', 'category_map': CM.run(d), 'key_map': KM.run(d), 'page_read': CR.run(d), 'spent_usd': AI.spent(d)}


def collect(site):
    CM, KM, CR = steps(); d = Path(site); out = {}
    for task, sub, _, ans in AI.JOBS:
        a = d / 'data' / sub / ans
        if not a.exists(): out[task] = NO_ANSWER; continue
        out[task] = {'category_map': CM.import_answer, 'key_map': KM.import_answer, 'value_map': KM.import_value_answer}[task](d, a) if task != 'page_read' else CR.import_answers(d, a)
        if task == 'key_map':
            vj = KM.export_valuemap_job(d)
            if vj: out['value_map_job'] = str(vj)
    return out


def summary(cmd, r):
    """ONE short line about the full result r of a command (the full JSON goes to --out)"""
    if cmd == 'status':
        return 'ai status: mode %s, model %s, api key %s, max $%s per run' % (r['mode'], r['model'], 'set' if r['api_key_set'] else 'not set', r['max_usd_per_run'])
    if cmd == 'pending':
        n = sum(x.get('open', 0) for x in r)
        return 'ai pending: %d open jobs in %d shops (%d questions)' % (len(r), len({x.get('site') for x in r}), n)
    if cmd == 'plan':
        return 'ai plan: total $%s (%s)' % (r.get('total_usd'), ', '.join('%s %s' % (k, '$%s' % v['cost_usd'] if v.get('cost_usd') is not None else '-') for k, v in r.items() if isinstance(v, dict)))
    if cmd == 'ask':
        if r.get('refused'):
            return 'ai ask: REFUSED, the api mode is PAID: run `plan`, show the cost to the user, then ask again with --yes'
        if r.get('mode') == 'session':
            return 'ai ask: session mode, %d jobs written' % len(r.get('jobs') or [])
        return 'ai ask: api mode, spent $%s' % r.get('spent_usd')
    tasks = {k: v for k, v in r.items() if k in ('category_map', 'key_map', 'value_map', 'page_read')}
    return 'ai collect: %d of %d tasks imported (%s)' % (sum(1 for v in tasks.values() if v != NO_ANSWER), len(tasks), ', '.join('%s %s' % (k, 'no answer' if v == NO_ANSWER else 'ok') for k, v in tasks.items()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['status', 'pending', 'plan', 'ask', 'collect', 'uncovered']); ap.add_argument('sites', nargs='*', metavar='site')
    ap.add_argument('--yes', action='store_true'); ap.add_argument('--market', help='uncovered: every shop of this market'); ap.add_argument('--fresh', action='store_true', help='uncovered: build into a temp folder first')
    ap.add_argument('--out', help='write the full JSON here (default for plan, ask, collect: <build>/ai_<command>.json; uncovered: store/ai_uncovered.json)')
    a = ap.parse_args(argv); a.site = a.sites[0] if a.sites else None
    if a.command == 'uncovered':
        from portmatch.ai import uncovered as U
        r = U.run(ids=a.sites, market=a.market, fresh=a.fresh); out = Path(a.out or paths.STORE / 'ai_uncovered.json')
        out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
        L = U.summary(r); L[-1] += '; details in %s' % out; print('\n'.join(L))
        return 0 if any('counts' in x for x in r['shops']) else 2   # no shop was checked: «0 questions» would be a false all-clear
    if a.command == 'status':
        r = {'mode': AI.mode(), 'model': AI.model(), 'api_key_set': AI.has_key(), 'max_usd_per_run': AI.max_usd()}
    elif a.command == 'pending': r = AI.pending()
    else:
        if not a.site: ap.error('this command needs <build>')
        r = {'plan': plan, 'ask': lambda s: ask(s, a.yes), 'collect': collect}[a.command](a.site)
    out = a.out or (str(Path(a.site) / ('ai_%s.json' % a.command)) if a.command in ('plan', 'ask', 'collect') else None)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding='utf-8', newline='\n')
    elif a.command == 'pending':   # no file: the first 5 jobs only
        for x in r[:5]: print('  %s %s: %d open, folder %s' % (x['site'], x['task'], x['open'], x['folder']))
    print(summary(a.command, r) + ('; details in %s' % out if out else ('; first 5 of %d shown, use --out for all' % len(r) if a.command == 'pending' and len(r) > 5 else '')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
