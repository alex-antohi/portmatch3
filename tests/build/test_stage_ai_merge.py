"""Staging the stored AI answers never drops newer answers in the build folder (night 2026-12-02: a `portmatch next` after a
session agent wrote answers lost them, because the build copied shops/<id>/ai over <build>/data). Lines of answers.jsonl and
reads of ai_reads.json are merged by key; the build folder wins on the same key."""
import json

from portmatch.build import run_auto


def w(p, s):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(s.encode('utf-8'))


def test_stage_merges_answers_and_reads(tmp_path, monkeypatch):
    shop = tmp_path / 'shops' / 'x'; out = tmp_path / 'build'
    monkeypatch.setattr(run_auto.paths, 'shop_dir', lambda sid: shop)
    line = lambda k, v: json.dumps({'key': k, 'ports': [{'attr': 'a', 'value': v, 'quote': None}]}) + '\n'
    w(shop / 'ai' / 'ai_jobs' / 'answers.jsonl', line('k1', 'stored') + line('k2', 'stored'))
    w(out / 'data' / 'ai_jobs' / 'answers.jsonl', line('k2', 'new') + line('k3', 'new'))
    w(shop / 'ai' / 'ai_reads.json', json.dumps({'format': 2, 'reads': {'r1': {'by': {'agent': 1}}, 'r2': {'by': {'agent': 1}}}}))
    w(out / 'data' / 'ai_reads.json', json.dumps({'format': 2, 'reads': {'r2': {'by': {'agent': 2}}, 'r3': {'by': {'agent': 2}}}}))
    w(shop / 'ai' / 'key_map.json', '{"stored": 1}')
    run_auto.stage_ai_answers('x', out)
    got = {json.loads(l)['key']: json.loads(l)['ports'][0]['value'] for l in (out / 'data' / 'ai_jobs' / 'answers.jsonl').read_text(encoding='utf-8').splitlines()}
    assert got == {'k1': 'stored', 'k2': 'new', 'k3': 'new'}
    reads = json.loads((out / 'data' / 'ai_reads.json').read_text(encoding='utf-8'))['reads']
    assert reads == {'r1': {'by': {'agent': 1}}, 'r2': {'by': {'agent': 2}}, 'r3': {'by': {'agent': 2}}}
    assert json.loads((out / 'data' / 'key_map.json').read_text(encoding='utf-8')) == {'stored': 1}


def test_stage_into_an_empty_build_is_a_plain_copy(tmp_path, monkeypatch):
    shop = tmp_path / 'shops' / 'x'; out = tmp_path / 'build'
    monkeypatch.setattr(run_auto.paths, 'shop_dir', lambda sid: shop)
    body = json.dumps({'key': 'k1', 'ports': []}) + '\n'
    w(shop / 'ai' / 'ai_jobs' / 'answers.jsonl', body)
    w(shop / 'ai' / 'ai_reads.json', '{"format": 2, "reads": {}}')
    run_auto.stage_ai_answers('x', out)
    assert (out / 'data' / 'ai_jobs' / 'answers.jsonl').read_bytes() == body.encode('utf-8')
    assert (out / 'data' / 'ai_reads.json').read_bytes() == b'{"format": 2, "reads": {}}'
