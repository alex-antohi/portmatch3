"""One client enrich run as a state machine (docs/FLOW.md). Code decides the order and the gates;
a person or an agent does what code cannot (answer AI jobs, write a held-out set, fix problem classes).

States (the state is the NEXT step to run):  build -> export -> ai -> queue -> measure -> done | iterate
  ai       asks the AI jobs, STOPs while answers are open, then collects (and rebuilds if an answer came in).
           The AI CLI writes its JSON to {build}/flow_ai_<step>.json (--out); the flow reads that file, never stdout
  measure  needs shops/<shop>/golden/holdout_final.json (a fresh set from a checker); no file = STOP
  iterate  the gate failed: STOP until a person records fixes with `next <shop> --fixed "what changed"` (iteration +1, back to build)
Every step appends to history; a failed step leaves the state where it is (resume = run the step again); steps are idempotent.
State file: store/flow/<shop>.json (schema/state_enrich.schema.json), not in git. All real work goes through the module CLIs (runner below).
"""
import datetime
import json
import os
import subprocess
import sys

from portmatch import paths
from portmatch.packs import roles_pct

HOLDOUT = 'holdout_final.json'
# Gate when knowledge/<market>/rounds.json has no "thresholds" (the defaults of v1, kept).
DEFAULT_GATE = {'min_correct_pct': 90.0, 'max_false_allows': 0, 'min_roles_pct': 95.0}
NOT_ANSWERED = 'no answer yet'

# ONE table of every command the flow runs (module + args; {shop} {build} {set} {out} are filled in). A CLI change in another task = one edit here.
COMMANDS = {
    'build': ['portmatch', 'build', '{shop}'],
    'export': ['portmatch.build.export_data', '{build}'],
    'ai_ask': ['portmatch.ai.ai', 'ask', '{build}', '--out', '{out}'],   # the AI CLI writes its JSON to --out; stdout is a short summary
    'ai_pending': ['portmatch.ai.ai', 'pending', '{build}', '--out', '{out}'],
    'ai_collect': ['portmatch.ai.ai', 'collect', '{build}', '--out', '{out}'],
    'queue': ['portmatch.review.review_queue', '{build}'],
    'measure': ['portmatch.measure.golden', '{build}', '{set}', '--out', '{out}'],
}


# ---------- state file ----------
def state_path(shop):
    return paths.flow_state(shop)


def _now():
    return datetime.datetime.now().isoformat(timespec='seconds')


def new_state(shop):
    return {'shop': shop, 'state': 'build', 'iteration': 0, 'holdout': None, 'metrics': None, 'history': [], 'stops': []}


def load(shop):
    p = state_path(shop)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else new_state(shop)


def save(st):
    st['updated'] = _now()
    p = state_path(st['shop'])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')


# ---------- command runner (tests replace it) ----------
def real_runner(args):
    """run `python -m <args>` in the repo; return (exit code, stdout+stderr text)"""
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT))
    r = subprocess.run([sys.executable, '-m', *args], cwd=paths.ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def thresholds(shop):
    """gate numbers: knowledge/<pack>/rounds.json "thresholds" if present, else DEFAULT_GATE"""
    gate = dict(DEFAULT_GATE)
    try:
        pack = json.loads((paths.shop_dir(shop) / 'shop.json').read_text(encoding='utf-8')).get('pack')
        th = json.loads((paths.KNOWLEDGE / pack / 'rounds.json').read_text(encoding='utf-8')).get('thresholds') or {}
        gate.update({k: th[k] for k in DEFAULT_GATE if k in th})
    except (OSError, ValueError, TypeError):
        pass
    return gate


def holdout_file(shop):
    f = paths.shop_dir(shop) / 'golden' / HOLDOUT
    return f if f.exists() else None


def gate(metrics, th):
    why = []
    if metrics['correct_pct'] < th['min_correct_pct']:
        why.append('held-out %.1f%% < %.0f%%' % (metrics['correct_pct'], th['min_correct_pct']))
    if metrics['false_allows'] > th['max_false_allows']:
        why.append('false allows %d > %d' % (metrics['false_allows'], th['max_false_allows']))
    if metrics.get('roles_pct') is not None and metrics['roles_pct'] < th['min_roles_pct']:
        why.append('roles %.1f%% < %.0f%%' % (metrics['roles_pct'], th['min_roles_pct']))
    return not why, why


class Flow:
    def __init__(self, shop, runner=None):
        self.shop = shop
        self.run = runner or real_runner
        self.st = load(shop)
        self.ran = []   # short lines for the CLI

    run_is_fake = False   # tests that cannot write the map files set this

    def _answers_fingerprint(self, names=('category_map.json', 'key_map.json')):
        """the maps change roles and ports (build again); page reads only change exported values (export again)"""
        import hashlib
        h = hashlib.sha256()
        for name in names:
            f = paths.build_dir(self.shop) / 'data' / name
            h.update(f.read_bytes() if f.exists() else b'-')
        return h.hexdigest()

    @property
    def build(self):
        return str(paths.build_dir(self.shop))

    def _cmd(self, step, args=None, **fill):
        args = [a.format(shop=self.shop, build=self.build, **fill) for a in COMMANDS[step]]
        code, out = self.run(args)
        last = [l for l in out.strip().splitlines() if l.strip()][-1:] or ['']
        self.st['history'].append({'step': step, 'command': 'python -m ' + ' '.join(args), 'exit_code': code,
                                   'result': last[0][:200], 'at': _now(), 'iteration': self.st['iteration']})
        save(self.st)
        return code, out

    def _ai_cmd(self, step):
        """run an `ai.ai` command; its JSON is read from {build}/flow_ai_<step>.json (stdout is only a summary) -> (code, out, data or None)"""
        f = paths.build_dir(self.shop) / ('flow_ai_%s.json' % step)
        if f.exists():
            f.unlink()   # a stale result must never count
        code, out = self._cmd('ai_' + step, out=str(f))
        data = None
        if code == 0:
            try:
                data = json.loads(f.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                return 1, 'no result file %s (the command printed: %s)' % (f, out.strip()[-120:]), None
        if f.exists():
            f.unlink()   # read once: a file left behind would later show answered jobs as open
        return code, out, data

    def _stop(self, kind, waiting_for, resume):
        self.st['stops'] = [{'kind': kind, 'waiting_for': waiting_for, 'resume': resume, 'at': _now()}]
        save(self.st)
        return False

    def _go(self, state):
        self.st['state'] = state
        self.st['stops'] = []
        save(self.st)
        return True

    def _failed(self, step, code, out):
        tail = ' | '.join(out.strip().splitlines()[-2:])[:200]
        return self._stop('step_failed', '%s failed (exit %s): %s' % (step, code, tail),
                          'fix the cause, then: python -m portmatch.flow.cli next %s' % self.shop)

    # -- steps: each returns True (go on) or False (STOP; self.st["stops"] says why) --
    def step_build(self, then='export'):
        code, out = self._cmd('build')
        if code != 0:
            return self._failed('build', code, out)
        self.ran.append('build ok')
        return self._go(then)

    def step_export(self, then='ai'):
        code, out = self._cmd('export')
        if code != 0:
            return self._failed('export', code, out)
        self.ran.append('export ok')
        return self._go(then)

    def step_ai(self):
        resume = 'python -m portmatch.flow.cli next %s' % self.shop
        code, out, info = self._ai_cmd('ask')
        if code != 0:
            return self._failed('ai ask', code, out)
        if (info or {}).get('refused'):
            return self._stop('ai_paid', 'AI mode is api (PAID): show the cost to the user and wait for a yes',
                              'python -m portmatch.ai.ai plan %s ; after a yes: python -m portmatch.ai.ai ask %s --yes ; then %s' % (self.build, self.build, resume))
        # open jobs? If the pending command fails we go on and judge by `collect` below.
        pcode, pout, listed = self._ai_cmd('pending')
        rows = []
        if pcode == 0:
            rows = [r for r in listed or [] if r.get('site') in (None, os.path.basename(self.build))]
        if rows and self.st.get('ai_later'):   # the person chose to go on: open page reads stay missing values in the review queue
            self.ran.append('ai: %d questions left open (--ai-later)' % sum(r.get('open', 0) for r in rows))
            rows = []
        if rows:
            n = sum(r.get('open', 0) for r in rows)
            return self._stop('ai_answers', '%d AI questions open in: %s' % (n, ', '.join(sorted({str(r.get('folder')) for r in rows}))),
                              'answer each job folder by its README.md (a Claude Code session or a subagent), then: ' + resume)
        before, before_reads = self._answers_fingerprint(), self._answers_fingerprint(('ai_reads.json',))
        ccode, cout, res = self._ai_cmd('collect')
        if ccode != 0:
            return self._failed('ai collect', ccode, cout)
        res = res or {}
        got = [k for k, v in res.items() if v != NOT_ANSWERED]
        if res and not got:
            return self._stop('ai_answers', 'no AI answer file exists yet (jobs are written under %s/data)' % self.build,
                              'answer each job folder by its README.md, then: ' + resume)
        if got and (self._answers_fingerprint() != before or self.run_is_fake):   # an answer changed the maps: roles / ports may change, build again
            if not self.step_build(then='ai') or not self.step_export(then='ai'):
                return False
        elif got and self._answers_fingerprint(('ai_reads.json',)) != before_reads and not self.step_export(then='ai'):
            return False
        self.ran.append('ai ok (%s)' % (', '.join(got) or 'nothing to answer'))
        return self._go('queue')

    def step_queue(self):
        code, out = self._cmd('queue')
        if code != 0:
            return self._failed('queue', code, out)
        self.ran.append('queue ok')
        return self._go('measure')

    def step_measure(self):
        h = holdout_file(self.shop)
        if h is None:
            return self._stop('holdout_set', 'no held-out set: %s' % (paths.shop_dir(self.shop) / 'golden' / HOLDOUT),
                              'a checker who never saw the data writes it (docs/P2_DESIGN.md, the table row «set2»); then: python -m portmatch.flow.cli next %s' % self.shop)
        out_file = paths.build_dir(self.shop) / 'flow_result.json'
        if out_file.exists():
            out_file.unlink()   # a stale result must never count
        code, out = self._cmd('measure', set=str(h), out=str(out_file))
        if code not in (0, 1) or not out_file.exists():   # golden exits 1 on false allows or missing cases: that is a result, not a failure
            return self._failed('measure', code, out)
        r = json.loads(out_file.read_text(encoding='utf-8'))
        roles = None
        try:
            P = json.loads((paths.build_dir(self.shop) / 'data_site.json').read_text(encoding='utf-8')).get('P') or []
            roles = roles_pct(P)   # K1: only no role / `uncertain` is a miss; every catalogue role counts
        except (OSError, ValueError):
            pass
        m = {'correct_pct': r['correct_pct'], 'false_allows': r['false_allows'], 'roles_pct': roles, 'cases': r['cases'], 'unknown': r.get('unknown', 0)}
        ok, why = gate(m, thresholds(self.shop))
        self.st['metrics'] = dict(m, passed=ok, why=why)
        self.st['holdout'] = str(h)
        self.ran.append('measure: %.1f%% of %d, false allows %d, roles %s%%' % (m['correct_pct'], m['cases'], m['false_allows'], roles))
        if ok:
            return self._go('done')
        self.st['state'] = 'iterate'
        return self._stop('iterate', 'gate failed: %s' % '; '.join(why),
                          'read the misses (%s), the audit and the review queue; fix each as a class (shared code, pack or key map); then: '
                          'python -m portmatch.flow.cli next %s --fixed "what changed"' % (out_file, self.shop))

    # -- driver --
    def next(self, fixed=None, restart=False, ai_later=False):
        """run steps until a STOP or done; returns the state"""
        if restart:
            self.st = new_state(self.shop)
            save(self.st)
        if ai_later:
            self.st['ai_later'] = True
            save(self.st)
        if self.st['state'] == 'iterate' and fixed:
            self.st['iteration'] += 1
            self.st['history'].append({'step': 'iteration', 'command': 'recorded fixes', 'exit_code': None, 'result': str(fixed)[:200],
                                       'at': _now(), 'iteration': self.st['iteration']})
            self._go('build')
        steps = {'build': self.step_build, 'export': self.step_export, 'ai': self.step_ai, 'queue': self.step_queue, 'measure': self.step_measure}
        while self.st['state'] in steps:
            if not steps[self.st['state']]():
                break
        if self.st['state'] == 'iterate' and not self.st['stops']:   # plain re-run at iterate: say again what waits
            self._stop('iterate', 'waiting for fixes: %s' % '; '.join((self.st.get('metrics') or {}).get('why') or ['gate failed']),
                       'python -m portmatch.flow.cli next %s --fixed "what changed"' % self.shop)
        return self.st

    def report(self, max_lines=10):
        s = self.st
        L = ['%s: state %s, iteration %d' % (s['shop'], s['state'], s['iteration'])]
        L += ['  ran: ' + x for x in self.ran[:5]]
        for stop in s['stops']:
            L += ['  STOP (%s): %s' % (stop['kind'], stop['waiting_for']), '  resume: %s' % stop['resume']]
        if s['state'] == 'done' and s.get('metrics'):
            m = s['metrics']
            L.append('  DONE: held-out %s%%, false allows %s, roles %s%%' % (m['correct_pct'], m['false_allows'], m['roles_pct']))
        return L[:max_lines]
