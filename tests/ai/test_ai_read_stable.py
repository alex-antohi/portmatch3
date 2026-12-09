"""Bug (n06, 2026-12-02): plan() asked only the ports with source «missing». A port that an earlier ai_read filled was not asked again,
so a second import of the SAME answers dropped it as «not asked» and the value flipped between runs. The ports asked for a page are the
ports the page reading left open: «missing» AND «ai_read». No network, no paid call."""
import json
from pathlib import Path

import pytest

from portmatch.ai import claude_read as CR

N = 3


def _w(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')


def make_shop(root):
    """a fake craft shop: N yarns; the enum port `fibre` is missing on every one; the description says «100% bumbac»"""
    d = Path(root) / 's1'
    _w(d / 'pack_used.json', {'domain': 'craft'})
    rows = [{'url': 'https://x.ro/p%d' % i, 'title': 'Fir %d' % i, 'spec': {}, 'desc': 'Compozitie: 100% bumbac.'} for i in range(N)]
    (d / 'raw').mkdir(parents=True, exist_ok=True)
    (d / 'raw' / 'products.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    set_ports(d, {})
    return d


def set_ports(d, filled):
    """data/products.json as the export writes it: `filled` {product id: value} carry source ai_read, the rest are missing"""
    P = [{'id': 'p%d' % i, 'role': 'yarn', 'ports': {'fibre': ({'value': filled['p%d' % i], 'source': 'ai_read', 'quote': '100% bumbac', 'check': 'checked', 'backend': 'agent'}
                                                       if 'p%d' % i in filled else {'value': None, 'source': 'missing'})}} for i in range(N)]
    _w(d / 'data' / 'products.json', {'products': P})


def values(d):
    st = json.loads((d / 'data' / 'ai_reads.json').read_text(encoding='utf-8'))
    return {r['id']: r['by']['agent'] for r in st['reads'].values()}


@pytest.fixture
def build_root(tmp_path, monkeypatch):
    r = tmp_path / 'build'
    r.mkdir()
    monkeypatch.setenv('PORTMATCH2_BUILD', str(r))
    return r


def test_import_answers_twice_keeps_the_values(build_root, tmp_path):
    d = make_shop(build_root)
    CR.export_jobs(d)
    jobs = [json.loads(l) for f in sorted((d / 'data' / 'ai_jobs').glob('jobs_*.jsonl')) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
    assert len(jobs) == N
    ans = tmp_path / 'answers.jsonl'
    ans.write_text('\n'.join(json.dumps({'key': j['key'], 'ports': [{'attr': 'fibre', 'value': 'bumbac', 'quote': '100% bumbac'}]}) for j in jobs) + '\n', encoding='utf-8')
    CR.import_answers(d, ans)
    first = values(d)
    assert all(v['values']['fibre']['value'] == 'bumbac' and not v['dropped'] for v in first.values())
    set_ports(d, {'p%d' % i: 'bumbac' for i in range(N)})   # the export puts the readings in data/products.json
    r = CR.import_answers(d, ans)                          # the next run imports the same answers again
    assert r['dropped'] == 0 and r['unknown_lines'] == 0 and r['jobs_without_answer'] == 0
    second = values(d)
    assert {k: v['values'] for k, v in second.items()} == {k: v['values'] for k, v in first.items()}
    assert all(not v['dropped'] for v in second.values())


def test_a_port_read_by_ai_is_not_asked_again(build_root):
    d = make_shop(build_root)
    jobs, _ = CR.plan(d)
    set_ports(d, {'p0': 'bumbac'})
    again, _ = CR.plan(d)
    assert [j['key'] for j in again] == [j['key'] for j in jobs]               # the same page = the same job key
    assert [f['attr'] for j in again for f in j['fields']] == ['fibre'] * N    # the port the AI filled stays in its job (its answer is checked again)
    st = {'format': 2, 'reads': {jobs[0]['key']: {'id': 'p0', 'by': {'agent': {'values': {}}}}}}
    (d / 'data' / 'ai_reads.json').write_text(json.dumps(st), encoding='utf-8')
    CR.export_jobs(d)
    left = [json.loads(l)['id'] for f in sorted((d / 'data' / 'ai_jobs').glob('jobs_*.jsonl')) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
    assert left == ['p1', 'p2']                                                # an answered job is not exported again
