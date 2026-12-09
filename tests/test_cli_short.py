"""P2d-C: every CLI prints a SHORT summary (at most 10 lines, the summary is the LAST line); the details go to a file."""
import json
import subprocess
import sys

import pytest

from portmatch import paths
from portmatch.ai import ai
from portmatch.build import run_auto
from portmatch.measure import golden, round_score
from portmatch.review import check_answers


def lines(capsys):
    out = capsys.readouterr().out
    assert len(out.strip().splitlines()) <= 10, out
    return out.strip().splitlines()


# ---------- ai.ai ----------
def test_ai_status_short_and_out_file(tmp_path, capsys):
    f = tmp_path / 'status.json'
    assert ai.main(['status', '--out', str(f)]) == 0
    L = lines(capsys)
    assert 1 <= len(L) <= 3 and L[-1].startswith('ai status:') and str(f) in L[-1]
    assert {'mode', 'model', 'api_key_set', 'max_usd_per_run'} <= set(json.loads(f.read_text(encoding='utf-8')))


def _jobs(root, n):
    for i in range(n):
        d = root / ('s%02d' % i) / 'data' / 'ai_catmap'
        d.mkdir(parents=True)
        (d / 'job.json').write_text(json.dumps({'categories': [{'category': 'c%d' % k} for k in range(40)]}), encoding='utf-8')


def test_ai_pending_short_with_and_without_out(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('PORTMATCH2_BUILD', str(tmp_path / 'build'))
    _jobs(tmp_path / 'build', 12)
    f = tmp_path / 'pending.json'
    assert ai.main(['pending', 'x', '--out', str(f)]) == 0
    L = lines(capsys)
    assert len(L) <= 3 and '12 open jobs' in L[-1] and str(f) in L[-1]
    rows = json.loads(f.read_text(encoding='utf-8'))
    assert len(rows) == 12 and {'site', 'open', 'folder'} <= set(rows[0])
    assert ai.main(['pending']) == 0   # no --out: at most 5 job lines, then the summary
    L = lines(capsys)
    assert len(L) <= 7 and '12 open jobs' in L[-1]


def test_ai_plan_ask_collect_write_out_and_print_summary(tmp_path, monkeypatch, capsys):
    big = {'category_map': {'cost_usd': 1.5, 'asks': 9}, 'key_map': {'cost_usd': 2.0, 'asks': 7}, 'value_map': {'cost_usd': 0.5}, 'page_read': {'cost_usd': 3.0, 'asks': 99}, 'total_usd': 7.0}
    monkeypatch.setattr(ai, 'plan', lambda s: big)
    monkeypatch.setattr(ai, 'ask', lambda s, yes=False: {'mode': 'session', 'jobs': ['j%d' % i for i in range(40)], 'next': 'x' * 500})
    monkeypatch.setattr(ai, 'collect', lambda s: {'category_map': {'imported': 3}, 'key_map': 'no answer yet', 'value_map': 'no answer yet', 'page_read': {'n': 2}})
    for cmd, word in (('plan', '$7.0'), ('ask', '40 jobs'), ('collect', '2 of 4')):
        f = tmp_path / ('%s.json' % cmd)
        assert ai.main([cmd, str(tmp_path), '--out', str(f)]) == 0
        L = lines(capsys)
        assert len(L) <= 3 and word in L[-1] and str(f) in L[-1], L
        assert json.loads(f.read_text(encoding='utf-8'))
    assert json.loads((tmp_path / 'collect.json').read_text(encoding='utf-8'))['key_map'] == 'no answer yet'


def test_ai_ask_refused_summary_keeps_the_refusal_in_the_file(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ai, 'ask', lambda s, yes=False: {'mode': 'api', 'refused': 'PAID: ...', 'plan': {}})
    f = tmp_path / 'ask.json'
    ai.main(['ask', str(tmp_path), '--out', str(f)])
    assert 'REFUSED' in lines(capsys)[-1]
    assert json.loads(f.read_text(encoding='utf-8'))['refused'].startswith('PAID')


def test_ai_default_out_for_a_site_command(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ai, 'collect', lambda s: {'key_map': 'no answer yet'})
    ai.main(['collect', str(tmp_path)])
    assert (tmp_path / 'ai_collect.json').exists() and len(lines(capsys)) <= 3


def test_backend_pending_folder_is_a_v2_path(tmp_path, monkeypatch):
    from portmatch.ai import backend
    monkeypatch.setenv('PORTMATCH2_BUILD', str(tmp_path / 'build'))
    _jobs(tmp_path / 'build', 1)
    row = backend.pending()[0]
    assert row['folder'] == str(paths.build_dir('s00') / 'data' / 'ai_catmap') and 'sites/' not in row['folder']


# ---------- run_auto ----------
def test_run_auto_prints_two_or_three_lines(tmp_path, capsys):
    sd = paths.shop_dir('craft1')
    code = run_auto.main([str(sd / 'raw'), '--out', str(tmp_path / 'o'), '--pack', json.loads((sd / 'shop.json').read_text(encoding='utf-8'))['pack']])
    L = lines(capsys)
    assert code == 0 and 2 <= len(L) <= 3
    assert 'exit 0' in L[-1] and str(tmp_path / 'o' / 'auto_report.md') in L[-1]
    assert not any(l.startswith('#') or l.startswith('|') for l in L)


# ---------- golden ----------
def _result(n_miss):
    rows = [{'id': 'g%03d' % i, 'result': 'ok', 'lvl': 'block', 'expect': ['block']} for i in range(3)]
    rows += [{'id': 'm%03d' % i, 'result': 'wrong', 'lvl': 'fits', 'expect': ['block'], 't': 'title %d' % i, 'msg': 'm'} for i in range(n_miss)]
    return {'site': 'x', 'cases': len(rows), 'correct': 3, 'correct_pct': 10.0, 'false_allows': 0, 'false_blocks': 0, 'missing': 0, 'unknown': 0, 'unknown_shop': 0,
            'rows': rows, 'js_errors': [], 'slots_no_host': ['a', 'b']}


def test_golden_without_out_shows_at_most_5_misses(monkeypatch, capsys):
    monkeypatch.setattr(golden, 'run_data', lambda s, g: _result(30))
    assert golden.main(['s', 'g.json']) == 0
    L = lines(capsys)
    assert sum(1 for l in L if l.startswith('wrong')) == 5
    assert 'misses: 30' in ''.join(L) and L[-1].startswith('golden ')


def test_golden_with_out_prints_no_miss_rows(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(golden, 'run_data', lambda s, g: _result(30))
    f = tmp_path / 'r.json'
    assert golden.main(['s', 'g.json', '--out', str(f)]) == 0
    L = lines(capsys)
    assert not any(l.startswith('wrong') for l in L) and any('misses: 30 (rows in --out)' in l for l in L) and L[-1].startswith('golden ')
    assert len(json.loads(f.read_text(encoding='utf-8'))['rows']) == 33


def test_golden_exit_codes_stay(monkeypatch, capsys):
    r = _result(2)
    r['false_allows'] = 1
    monkeypatch.setattr(golden, 'run_data', lambda s, g: r)
    assert golden.main(['s', 'g']) == 1
    r = _result(0)
    r['missing'] = 1
    monkeypatch.setattr(golden, 'run_data', lambda s, g: r)
    assert golden.main(['s', 'g']) == 1
    monkeypatch.setattr(golden, 'run_data', lambda s, g: _result(0))
    assert golden.main(['s', 'g']) == 0


# ---------- round_score ----------
def test_round_score_prints_the_worst_5_roles_only(tmp_path, monkeypatch, capsys):
    site = tmp_path / 's1'
    (site / 'golden').mkdir(parents=True)
    rows = [{'id': 'c%d' % i, 'r': 'role%02d' % i, 'lvl': 'unknown' if i % 2 else 'fits', 'result': 'ok', 'expect': ['unknown', 'fits'], 'u': 'u%d' % i} for i in range(12)]
    (site / 'golden' / 'holdout_result_first_build.json').write_text(json.dumps({'cases': 12, 'rows': rows}), encoding='utf-8')
    monkeypatch.setattr(round_score, 'queue_of', lambda d: None)
    monkeypatch.setattr(round_score, 'store_path', lambda m: tmp_path / 'rounds.json')
    round_score.main(['zz', str(site)])
    L = lines(capsys)
    assert sum(1 for l in L if l.strip().startswith('role')) == 5 and L[-1].startswith('market zz')
    assert 'v1' not in ''.join(L) and 'levers/' not in ''.join(L)


def test_round_score_question_check_message_names_no_v1_path():
    ok, why = round_score.passes({'correct_pct': 99, 'false_allows': 0, 'unknown_pct': 0, 'roles_pct': 99}, dict(round_score.DEFAULT), need_question_check=True)
    assert not ok and 'levers/' not in ' '.join(why) and 'question_check' in ' '.join(why)


# ---------- check_answers ----------
def test_check_answers_prints_status_and_counts_and_writes_json(tmp_path, monkeypatch, capsys):
    resp = {'status': 200, 'accepted': ['a', 'b'], 'unchanged': [], 'rejected': [{'item_id': 'x', 'reason': 'r' * 300}] * 30, 'needs_portmatch': [], 'pending': [],
            'new_items': [{}] * 40, 'resolved': [], 'changed_verdicts': [{}] * 3, 'queue_version': 4}
    monkeypatch.setattr(check_answers, 'check_answers', lambda *a, **k: resp)
    p = tmp_path / 'payload.json'
    p.write_text('{}', encoding='utf-8')
    assert check_answers.main([str(tmp_path), '--answers', str(p)]) == 0
    L = lines(capsys)
    assert len(L) <= 3 and 'status 200' in L[-1] and 'rejected 30' in L[-1] and str(tmp_path / 'answers_response.json') in L[-1]
    assert json.loads((tmp_path / 'answers_response.json').read_text(encoding='utf-8')) == resp
    f = tmp_path / 'my.json'
    check_answers.main([str(tmp_path), '--answers', str(p), '--out', str(f)])
    assert f.exists()
    resp['status'] = 409
    assert check_answers.main([str(tmp_path), '--answers', str(p)]) == 1


# ---------- chunk_transfer, flow, __main__ ----------
def _run(*mod_args):
    return subprocess.run([sys.executable, '-m', *mod_args], cwd=paths.ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')


def test_chunk_transfer_without_arguments_prints_a_short_usage():
    r = _run('portmatch.text.chunk_transfer')
    assert len(r.stdout.strip().splitlines()) <= 10 and 'unpack' in r.stdout


def test_main_status_stays_short(tmp_path, monkeypatch, capsys):
    from portmatch import __main__ as m
    from portmatch.flow import enrich
    monkeypatch.setattr(paths, 'STORE', tmp_path / 'store')
    assert m.main(['status', 'zzz']) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) <= 10
    assert not enrich.state_path('zzz').exists()
