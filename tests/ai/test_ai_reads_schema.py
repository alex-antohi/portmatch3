"""ai_reads.json has a schema (AGENTS.md: every file we write has a schema). The store claude_read writes, and every stored file of the
data folder (shops/<id>/ai/ai_reads.json) and the local builds, validate (that one is a `real` test: pytest -m real). No network, no paid call."""
import json
from pathlib import Path

import jsonschema
import pytest

from portmatch import paths
from portmatch.ai import claude_read as CR

V = jsonschema.Draft202012Validator(json.loads((paths.SCHEMA / 'ai_reads.schema.json').read_text(encoding='utf-8')))


def _w(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')


def test_the_store_claude_read_writes_validates(tmp_path, monkeypatch):
    monkeypatch.setenv('PORTMATCH2_BUILD', str(tmp_path))
    d = tmp_path / 's1'
    _w(d / 'pack_used.json', {'domain': 'craft'})
    rows = [{'url': 'https://shop.example.test/p%d' % i, 'title': 'Fir %d' % i, 'spec': {}, 'desc': 'Compozitie: 100% bumbac.'} for i in range(2)]
    (d / 'raw').mkdir(parents=True)
    (d / 'raw' / 'products.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    _w(d / 'data' / 'products.json', {'products': [{'id': 'p%d' % i, 'role': 'yarn', 'ports': {'fibre': {'value': None, 'source': 'missing'}}} for i in range(2)]})
    CR.export_jobs(d)
    jobs = [json.loads(l) for f in sorted((d / 'data' / 'ai_jobs').glob('jobs_*.jsonl')) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
    ans = tmp_path / 'answers.jsonl'
    ans.write_text('\n'.join(json.dumps({'key': j['key'], 'ports': [{'attr': 'fibre', 'value': v, 'quote': q}]})
                             for j, (v, q) in zip(jobs, [('bumbac', '100% bumbac'), ('lana', 'nu e aici')])) + '\n', encoding='utf-8')
    CR.import_answers(d, ans)
    st = json.loads((d / 'data' / 'ai_reads.json').read_text(encoding='utf-8'))
    V.validate(st)
    assert any(r['by']['agent']['values'] for r in st['reads'].values()) and any(r['by']['agent']['dropped'] for r in st['reads'].values())


def stored_files():
    return sorted(paths.SHOPS.glob('*/ai/ai_reads.json')) + sorted((paths.STORE / 'shops').glob('*/data/ai_reads.json'))


@pytest.mark.real
@pytest.mark.skipif(not stored_files(), reason='no stored ai_reads.json on this machine')
def test_every_stored_file_validates():
    bad = []
    for f in stored_files():
        err = next(V.iter_errors(json.loads(f.read_text(encoding='utf-8'))), None)
        if err: bad.append('%s: %s at %s' % (f.parent.parent.name, err.message[:120], list(err.absolute_path)[:4]))
    assert not bad, bad[:5]
