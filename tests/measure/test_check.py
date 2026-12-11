"""portmatch.measure.check: the check loop of one shop (cached build, held-out gate, aggregate numbers, moves over 1 pp)."""
import json

import jsonschema
import pytest

from portmatch import paths
from portmatch.measure import check


def stub_build(tmp_path, roles, ports, queue, golden=None):
    b = tmp_path / 'b'
    (b / 'data').mkdir(parents=True, exist_ok=True)
    (b / 'golden').mkdir(exist_ok=True)
    prods = [{'id': str(i), 'role': r, 'ports': ps} for i, (r, ps) in enumerate(zip(roles, ports))]
    (b / 'data' / 'products.json').write_text(json.dumps({'products': prods}), encoding='utf-8')
    (b / 'review_queue.json').write_text(json.dumps({'summary': {'open': queue}}), encoding='utf-8')
    if golden:
        (b / 'golden' / 'holdout_result.json').write_text(json.dumps(golden), encoding='utf-8')
    return b


def test_aggregates_count_roles_and_ports(tmp_path):
    ports = [{'a': {'value': 1, 'source': 'page'}, 'b': {'value': None, 'source': 'missing'}, 'c': {'value': 1, 'source': 'not_applicable'}},
             {'a': {'value': 2, 'source': 'page'}}, {}, {}]
    b = stub_build(tmp_path, ['bead', 'uncertain', 'cord', None], ports, 7)
    assert check.aggregates(b) == {'products': 4, 'roles_known_pct': 50.0, 'port_fill_pct': 66.7, 'review_queue_open': 7}


def test_gate_lists_lost_cases_and_false_allows(tmp_path):
    rows = [{'id': 'h1', 'result': 'ok'}, {'id': 'h2', 'result': 'false allow'}, {'id': 'h3', 'result': 'missing'}]
    b = stub_build(tmp_path, [], [], 0, {'cases': 3, 'correct': 1, 'false_allows': 1, 'rows': rows})
    assert check.gate(b) == {'holdout': {'cases': 3, 'correct': 1, 'false_allows': 1, 'lost': {'h2': 'false allow', 'h3': 'missing'}}}


def test_moves_print_only_over_one_point():
    old = {'products': 1000, 'roles_known_pct': 90.0, 'port_fill_pct': 50.0, 'review_queue_open': 200}
    new = {'products': 1005, 'roles_known_pct': 90.9, 'port_fill_pct': 48.5, 'review_queue_open': 230}
    got = {m[0]: (m[3], m[4]) for m in check.moves(old, new)}
    assert set(got) == {'port fill', 'review queue'} and got['port fill'] == (pytest.approx(-1.5), 'pp') and got['review queue'][1] == '%'
    assert check.moves({}, new) == []   # a first run has nothing to compare with


@pytest.mark.xdist_group('craft1')
def test_check_runs_on_an_invented_shop_and_saves_numbers(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(check, 'check_path', lambda shop: tmp_path / 'check' / ('%s.json' % shop))
    assert check.main(['craft1']) == 0
    out = capsys.readouterr().out.strip().splitlines()
    assert 1 <= len(out) <= 10 and out[-1].startswith('PASS')
    saved = json.loads((tmp_path / 'check' / 'craft1.json').read_text(encoding='utf-8'))
    jsonschema.validate(saved, json.loads((paths.SCHEMA / 'check_result.schema.json').read_text(encoding='utf-8')))
    assert saved['first_run'] and saved['gate']['holdout']['false_allows'] == 0
    # a second run compares with the first: nothing changed, so nothing moved
    assert check.main(['craft1']) == 0
    saved = json.loads((tmp_path / 'check' / 'craft1.json').read_text(encoding='utf-8'))
    assert not saved['first_run'] and saved['moves'] == []


def test_no_held_out_set_is_open_not_pass(tmp_path, monkeypatch, capsys):
    """with no held-out set the gate did not run: the check says OPEN (exit 3), never PASS"""
    b = stub_build(tmp_path, ['bead'], [{'a': {'value': 1, 'source': 'page'}}], 0)
    monkeypatch.setattr(check.cache, 'cached_build_info', lambda shop, cold=False: (b, 'hit'))
    monkeypatch.setattr(check, 'check_path', lambda shop: tmp_path / 'check' / ('%s.json' % shop))
    assert check.main(['nogold']) == check.EXIT_OPEN == 3
    out = capsys.readouterr().out.strip().splitlines()
    assert out[-1].startswith('OPEN') and not any(ln.startswith('PASS') for ln in out)
    saved = json.loads((tmp_path / 'check' / 'nogold.json').read_text(encoding='utf-8'))
    assert saved['status'] == 'open'
    jsonschema.validate(saved, json.loads((paths.SCHEMA / 'check_result.schema.json').read_text(encoding='utf-8')))


def test_false_allow_fails_with_exit_one(tmp_path, monkeypatch, capsys):
    rows = [{'id': 'h1', 'result': 'false allow'}]
    b = stub_build(tmp_path, [], [], 0, {'cases': 1, 'correct': 0, 'false_allows': 1, 'rows': rows})
    monkeypatch.setattr(check.cache, 'cached_build_info', lambda shop, cold=False: (b, 'hit'))
    assert check.main(['bad', '--no-save']) == 1
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith('FAIL')
