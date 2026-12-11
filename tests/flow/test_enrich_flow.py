"""Enrich state machine with a fake command runner (no real builds) + one real run on the invented shop craft1."""
import json
import os
import subprocess
import sys

import jsonschema
import pytest

from portmatch import paths
from portmatch.flow import cli, enrich

SCHEMA = json.loads((paths.SCHEMA / 'state_enrich.schema.json').read_text(encoding='utf-8'))


class Fake:
    """records commands; answers by module name. Set .pending / .collect / .refuse / .fail / .golden to steer it."""
    def __init__(self):
        self.calls = []
        self.pending = []
        self.collect = {'category_map': enrich.NOT_ANSWERED, 'key_map': enrich.NOT_ANSWERED, 'page_read': enrich.NOT_ANSWERED}
        self.refuse = False
        self.fail = set()
        self.golden = {'cases': 50, 'correct_pct': 95.0, 'false_allows': 0, 'unknown': 3}

    def __call__(self, args):
        self.calls.append(' '.join(args))
        name = 'ai.' + args[1] if args[0] == 'portmatch.ai.ai' else (args[1] if args[0] == 'portmatch' else args[0])
        if name in self.fail:
            return 1, 'boom in %s' % name
        if name in ('ai.ask', 'ai.pending', 'ai.collect'):   # the real CLI writes its JSON to --out and prints a short summary
            body = {'ai.ask': {'refused': 'PAID'} if self.refuse else {'mode': 'session'}, 'ai.pending': self.pending, 'ai.collect': self.collect}[name]
            with open(args[args.index('--out') + 1], 'w', encoding='utf-8') as f:
                json.dump(body, f)
            return 0, '%s: summary line' % name
        if name == 'portmatch.measure.golden':
            with open(args[args.index('--out') + 1], 'w', encoding='utf-8') as f:
                json.dump(self.golden, f)
            return (1 if self.golden['false_allows'] else 0), 'golden done'
        return 0, 'ok %s' % name

    def count(self, part):
        return sum(1 for c in self.calls if part in c)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, 'STORE', tmp_path / 'store')
    monkeypatch.setattr(paths, 'SHOPS', tmp_path / 'shops')
    monkeypatch.setenv('PORTMATCH2_BUILD', str(tmp_path / 'build'))
    (tmp_path / 'shops' / 's1' / 'golden').mkdir(parents=True)
    (tmp_path / 'shops' / 's1' / 'shop.json').write_text(json.dumps({'pack': 'nopack'}), encoding='utf-8')
    (tmp_path / 'build' / 's1').mkdir(parents=True)
    return tmp_path


def holdout(env):
    (env / 'shops' / 's1' / 'golden' / enrich.HOLDOUT).write_text('{}', encoding='utf-8')


def valid(shop='s1'):
    jsonschema.validate(json.loads(enrich.state_path(shop).read_text(encoding='utf-8')), SCHEMA)


def answered(fake):
    fake.collect['key_map'] = {'ok': 1}


def test_no_holdout_stops_then_done_after_the_set_appears(env):
    fake = Fake()
    answered(fake)
    st = enrich.Flow('s1', fake).next()
    assert st['state'] == 'measure' and st['stops'][0]['kind'] == 'holdout_set'
    assert 'next s1' in st['stops'][0]['resume']
    valid()
    holdout(env)
    fake.calls.clear()
    st = enrich.Flow('s1', fake).next()   # resume from the saved state: no rebuild
    assert st['state'] == 'done' and not st['stops'] and st['metrics']['passed']
    assert fake.count('portmatch build') == 0 and fake.count('golden') == 1
    valid()


def test_ai_answers_open_stops_and_resume_collects_and_rebuilds(env):
    fake = Fake()
    holdout(env)
    fake.pending = [{'site': 's1', 'task': 'category_map', 'folder': 'sites/s1/data/ai_catmap', 'open': 4, 'of': 4}]
    st = enrich.Flow('s1', fake).next()
    assert st['state'] == 'ai' and st['stops'][0]['kind'] == 'ai_answers' and '4 AI questions' in st['stops'][0]['waiting_for']
    assert fake.count('ai.ai collect') == 0
    fake.pending = [{'site': 'other', 'folder': 'x', 'open': 9}]   # another site's open jobs do not block this shop
    fake.collect['category_map'] = {'imported': 4}
    fake.calls.clear()
    fl = enrich.Flow('s1', fake)
    fl.run_is_fake = True   # the fake collect writes no map file; the real fingerprint is tested below
    st = fl.next()
    assert st['state'] == 'done'
    assert fake.count('portmatch build') == 1 and fake.count('export_data') == 1   # rebuilt because an answer came in
    valid()


def test_ai_later_goes_on_with_open_questions(env):
    fake = Fake()
    holdout(env)
    answered(fake)
    fake.pending = [{'site': 's1', 'folder': 'f', 'open': 2}]
    assert enrich.Flow('s1', fake).next()['stops'][0]['kind'] == 'ai_answers'
    st = enrich.Flow('s1', fake).next(ai_later=True)
    assert st['state'] == 'done' and st['ai_later'] is True
    valid()


def test_no_answer_file_at_all_stops(env):
    st = enrich.Flow('s1', Fake()).next()
    assert st['state'] == 'ai' and st['stops'][0]['kind'] == 'ai_answers'


def test_paid_api_mode_stops(env):
    fake = Fake()
    fake.refuse = True
    st = enrich.Flow('s1', fake).next()
    assert st['stops'][0]['kind'] == 'ai_paid' and 'plan' in st['stops'][0]['resume'] and '--yes' in st['stops'][0]['resume']


def test_failed_step_keeps_state_and_resume_retries(env):
    fake = Fake()
    fake.fail = {'build'}
    st = enrich.Flow('s1', fake).next()
    assert st['state'] == 'build' and st['stops'][0]['kind'] == 'step_failed'
    assert st['history'][-1]['exit_code'] == 1
    fake.fail = set()
    fake.calls.clear()
    st = enrich.Flow('s1', fake).next()
    assert st['state'] != 'build' and fake.count('portmatch build') == 1
    valid()


def test_gate_fail_iterate_then_fixed_starts_iteration(env):
    fake = Fake()
    holdout(env)
    answered(fake)
    fake.golden = {'cases': 50, 'correct_pct': 80.0, 'false_allows': 1, 'unknown': 3}
    st = enrich.Flow('s1', fake).next()
    assert st['state'] == 'iterate' and st['stops'][0]['kind'] == 'iterate'
    assert st['metrics']['passed'] is False and len(st['metrics']['why']) == 2   # correct and false allows
    fake.calls.clear()
    st = enrich.Flow('s1', fake).next()   # plain re-run: still stopped, nothing rebuilt
    assert st['state'] == 'iterate' and st['stops'][0]['kind'] == 'iterate' and not fake.calls
    fake.golden = {'cases': 50, 'correct_pct': 96.0, 'false_allows': 0, 'unknown': 1}
    st = enrich.Flow('s1', fake).next(fixed='class N32m')   # fixes recorded: iteration 1, build again
    assert st['state'] == 'done' and st['iteration'] == 1
    assert any(h['step'] == 'iteration' and h['result'] == 'class N32m' for h in st['history'])
    assert fake.count('portmatch build') >= 1
    valid()


def test_done_is_idempotent(env):
    fake = Fake()
    holdout(env)
    answered(fake)
    enrich.Flow('s1', fake).next()
    n = len(enrich.load('s1')['history'])
    fake.calls.clear()
    st = enrich.Flow('s1', fake).next()
    assert st['state'] == 'done' and not fake.calls and len(st['history']) == n


def test_roles_gate_and_thresholds(env, monkeypatch):
    fake = Fake()
    holdout(env)
    answered(fake)
    (env / 'build' / 's1' / 'data_site.json').write_text(json.dumps({'P': [{'r': 'bead'}, {'r': None}]}), encoding='utf-8')
    st = enrich.Flow('s1', fake).next()
    assert st['state'] == 'iterate' and st['metrics']['roles_pct'] == 50.0
    monkeypatch.setattr(paths, 'KNOWLEDGE', env / 'knowledge')
    (env / 'knowledge' / 'nopack').mkdir(parents=True)
    (env / 'knowledge' / 'nopack' / 'rounds.json').write_text(json.dumps({'thresholds': {'min_roles_pct': 40.0, 'min_correct_pct': 99.0}}), encoding='utf-8')
    assert enrich.thresholds('s1') == {'min_correct_pct': 99.0, 'max_false_allows': 0, 'min_roles_pct': 40.0}


def test_restart_and_status_cli(env, capsys):
    fake = Fake()
    answered(fake)
    enrich.Flow('s1', fake).next()
    assert cli.main(['status', 's1']) == 0
    out = capsys.readouterr().out
    assert 's1: state measure' in out and len(out.splitlines()) <= 10
    assert enrich.Flow('s1', fake).next(restart=True)['history'][0]['step'] == 'build'


def test_state_schema_rejects_bad_state():
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({'shop': 'x', 'state': 'nope', 'iteration': 0, 'history': [], 'stops': []}, SCHEMA)
    jsonschema.validate(enrich.new_state('x'), SCHEMA)


@pytest.mark.xdist_group('craft1')
def test_real_next_on_craft1_reaches_measure(tmp_path):
    # the child runs with its own STORE in the temp folder: it never touches the real store/flow/craft1.json
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT), PORTMATCH2_BUILD=str(tmp_path / 'build'), PORTMATCH2_STORE=str(tmp_path / 'store'))
    state = tmp_path / 'store' / 'flow' / 'craft1.json'
    try:
        r = subprocess.run([sys.executable, '-m', 'portmatch.flow.cli', 'next', 'craft1', '--ai-later'], cwd=paths.ROOT, env=env, capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=420)
        assert len(r.stdout.strip().splitlines()) <= 10, r.stdout
        st = json.loads(state.read_text(encoding='utf-8'))
        assert any(h['step'] == 'measure' for h in st['history']), (r.stdout, r.stderr[-800:])
        jsonschema.validate(st, SCHEMA)
    finally:
        if state.exists():
            state.unlink()


def test_rebuild_only_when_the_maps_change(env):
    d = env / 'build' / 's1' / 'data'
    d.mkdir()
    base = Fake()
    holdout(env)
    base.collect['category_map'] = {'imported': 4}

    class Writes(Fake):
        def __call__(self, args):
            if args[:2] == ['portmatch.ai.ai', 'collect']:
                (d / 'category_map.json').write_text('{"x": 1}', encoding='utf-8')
            return super().__call__(args)

    quiet = base
    assert enrich.Flow('s1', quiet).next()['state'] == 'done'
    assert quiet.count('portmatch build') == 1   # the first build only
    enrich.Flow('s1', quiet).next(restart=True)
    w = Writes()
    w.collect['category_map'] = {'imported': 4}
    enrich.Flow('s1', w).next(restart=True)
    assert w.count('portmatch build') == 2   # a changed map: build once more


def test_ai_steps_pass_out_files_in_the_build_folder(env):
    fake = Fake()
    holdout(env)
    answered(fake)
    assert enrich.Flow('s1', fake).next()['state'] == 'done'
    for step in ('ask', 'pending', 'collect'):
        assert any(c.startswith('portmatch.ai.ai %s ' % step) and c.endswith(str(env / 'build' / 's1' / ('flow_ai_%s.json' % step))) for c in fake.calls), step


def test_ai_step_without_its_result_file_fails_loudly(env):
    class NoFile(Fake):
        def __call__(self, args):
            if args[:2] == ['portmatch.ai.ai', 'ask']:
                self.calls.append(' '.join(args))
                return 0, 'summary only'
            return super().__call__(args)
    st = enrich.Flow('s1', NoFile()).next()
    assert st['state'] == 'ai' and st['stops'][0]['kind'] == 'step_failed' and 'no result file' in st['stops'][0]['waiting_for']


def test_stale_ai_result_file_never_counts(env):
    stale = env / 'build' / 's1' / 'flow_ai_ask.json'
    stale.write_text('{"mode": "session"}', encoding='utf-8')

    class NoFile(Fake):
        def __call__(self, args):
            if args[:2] == ['portmatch.ai.ai', 'ask']:
                return 0, 'summary only'
            return super().__call__(args)
    st = enrich.Flow('s1', NoFile()).next()
    assert st['stops'][0]['kind'] == 'step_failed'


def test_stop_texts_name_no_old_docs(env):
    fake = Fake()
    answered(fake)
    st = enrich.Flow('s1', fake).next()   # no held-out set
    assert st['stops'][0]['kind'] == 'holdout_set'
    text = json.dumps(st['stops'])
    fake.golden = {'cases': 50, 'correct_pct': 80.0, 'false_allows': 1, 'unknown': 3}
    holdout(env)
    text += json.dumps(enrich.Flow('s1', fake).next()['stops'])
    assert 'skills/' not in text and 'PROBLEM_CLASSES' not in text and 'v1' not in text


def test_roles_gate_counts_every_catalogue_role(env):
    """K1: only no role and `uncertain` are a miss; a role outside the market's scope (sequins in a beads shop) is decided"""
    fake = Fake()
    holdout(env)
    answered(fake)
    P = [{'r': 'bead'}, {'r': 'sequins'}, {'r': 'greeting_card'}, {'r': 'uncertain'}]
    (env / 'build' / 's1' / 'data_site.json').write_text(json.dumps({'P': P}), encoding='utf-8')
    st = enrich.Flow('s1', fake).next()
    assert st['metrics']['roles_pct'] == 75.0


def test_ai_result_files_do_not_stay_behind(env):
    """the flow reads each flow_ai_<step>.json once; a file left behind would later list answered jobs as open (stale)"""
    fake = Fake()
    fake.pending = [{'site': 's1', 'task': 'category_map', 'folder': 'x', 'open': 3, 'of': 3, 'answered': False}]
    st = enrich.Flow('s1', fake).next()
    assert st['stops'][0]['kind'] == 'ai_answers'
    assert not list((env / 'build' / 's1').glob('flow_ai_*.json'))
