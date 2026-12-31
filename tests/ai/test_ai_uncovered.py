"""`ai.ai uncovered`: the questions a build would ask that no stored answer of the shop (shops/<id>/ai/) covers. No job folder is
needed (a build writes none). A covered question is not listed; an uncovered one is. Invented shop on shop.example.test."""
import json
from pathlib import Path

import jsonschema

from portmatch import paths
from portmatch.ai import ai, claude_read as CR, key_map as K, uncovered as U

N = 4


def _w(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')


def make_build(root, name='shopx'):
    """a craft build: N products with `fibre` missing; spec keys «Compoz fir» and «Qmz tip»; two shop categories no pack rule knows"""
    d = Path(root) / name
    _w(d / 'pack_used.json', {'domain': 'craft'})
    P, rows, canon = [], [], []
    for i in range(N):
        pid = 'p%d' % i
        P.append({'id': pid, 'role': 'yarn', 'ports': {'fibre': {'value': None, 'source': 'missing'}}})
        rows.append({'url': 'https://shop.example.test/' + pid, 'title': 'Produs zzq %d' % i,
                     'description': 'Ghem moale numarul %d pentru proiecte.' % i, 'spec': {'Compoz fir': 'zzz bbc', 'Qmz tip': 'qq ww'}})
        canon.append({'id': pid, 'title': 'Produs zzq %d' % i, 'categories': ['Categorie Qwx' if i < 2 else 'Categorie Vbn']})
    _w(d / 'data' / 'products.json', {'products': P})
    (d / 'raw').mkdir(parents=True, exist_ok=True)
    (d / 'raw' / 'products.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    _w(d / 'canonical.json', {'rows': canon})
    _w(d / 'roles.json', {'roles': {r['id']: 'uncertain' for r in canon}, 'why': {}})
    return d


def stored_answers(ai_dir, build):
    """the shop's AI files: one category, one key and the page of p0 answered; the rest not"""
    cats = [c['category'] for c in U.check(build, ai_dir)['category_map']]
    assert len(cats) == 2
    _w(ai_dir / 'category_map.json', {'format': 1, 'by': {'agent': {'answer': {'categories': [{'category': cats[0], 'role': None}]}, 'checked': []}}})
    _w(ai_dir / 'key_map.json', {'format': 1, 'by': {'agent': {'answer': {'keys': [{'key': 'Compoz fir', 'attr': None}]}, 'checked': []}}})
    jobs, _ = CR.plan(build); j0 = next(j for j in jobs if j['id'] == 'p0')
    _w(ai_dir / 'ai_reads.json', {'format': 2, 'reads': {j0['key']: {'id': 'p0', 'asked': {'fields': j0['fields'], 'text': j0['text']},
                                                                      'by': {'agent': {'at': 'x', 'model': 'm', 'values': {}, 'dropped': [], 'not_stated': ['fibre']}}}}})
    return cats


def test_covered_questions_are_not_listed_uncovered_are(tmp_path):
    b = make_build(tmp_path / 'build'); a = tmp_path / 'ai'
    before = U.check(b, a)   # no stored answer: everything is open
    assert U.counts(before) == {'category_map': 2, 'key_map': 2, 'value_map': 0, 'page_read': N}
    cats = stored_answers(a, b)
    r = U.check(b, a)
    assert [x['category'] for x in r['category_map']] == [cats[1]]
    assert [x['key'] for x in r['key_map']] == ['Qmz tip']
    assert sorted(x['id'] for x in r['page_read']) == ['p1', 'p2', 'p3'] and r['page_read'][0]['attrs'] == ['fibre']


def test_value_words_missing_for_an_enum_key_are_listed(tmp_path):
    b = make_build(tmp_path / 'build'); a = tmp_path / 'ai'
    _w(a / 'key_map.json', {'format': 1, 'by': {'agent': {'answer': {'keys': [{'key': 'Compoz fir', 'attr': 'fibre'}, {'key': 'Qmz tip', 'attr': None}]}}}})
    assert [x['key'] for x in U.check(b, a)['value_map']] == ['Compoz fir']
    _w(a / 'key_map.json', {'format': 1, 'by': {'agent': {'answer': K.merge_answer(
        {'keys': [{'key': 'Compoz fir', 'attr': 'fibre'}, {'key': 'Qmz tip', 'attr': None}]},
        {'keys': [{'key': 'Compoz fir', 'value_map': [{'raw': 'zzz bbc', 'value': None}]}]})}}})
    assert U.check(b, a)['value_map'] == []


def test_cli_short_summary_and_details_file(tmp_path, monkeypatch, capsys):
    root = tmp_path / 'build'; b = make_build(root, 'shopx'); shops = tmp_path / 'shops'
    stored_answers(shops / 'shopx' / 'ai', b)
    monkeypatch.setenv('PORTMATCH2_BUILD', str(root)); monkeypatch.setattr(paths, 'SHOPS', shops)
    f = tmp_path / 'u.json'
    assert ai.main(['uncovered', 'shopx', 'nobuild', '--out', str(f)]) == 0
    L = capsys.readouterr().out.strip().splitlines()
    assert 1 <= len(L) <= 10 and L[-1].startswith('ai uncovered: 5 questions in 1 of 1 shops') and str(f) in L[-1]
    r = json.loads(f.read_text(encoding='utf-8'))
    jsonschema.Draft202012Validator(json.loads((paths.SCHEMA / 'ai_uncovered.schema.json').read_text(encoding='utf-8'))).validate(r)
    x = {s['shop']: s for s in r['shops']}
    assert x['shopx']['counts'] == {'category_map': 1, 'key_map': 1, 'value_map': 0, 'page_read': 3} and 'error' in x['nobuild']


def test_a_run_that_checks_no_shop_is_not_an_all_clear(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(paths, 'SHOPS', tmp_path)
    assert ai.main(['uncovered', 'nobuild', '--out', str(tmp_path / 'u.json')]) == 2
    assert 'not checked' in capsys.readouterr().out


def test_a_port_marked_no_ai_is_never_asked(tmp_path, monkeypatch):
    b = make_build(tmp_path / 'build'); pack = CR.load_pack('craft')
    marked = dict(pack, attr_synonyms=dict(pack['attr_synonyms'], fibre=dict(pack['attr_synonyms']['fibre'], no_ai=True)))
    monkeypatch.setattr(CR, 'load_pack', lambda m: marked); monkeypatch.setattr(K, '_pack', lambda d: marked)
    assert CR.plan(b)[0] == [] and [p for p in K.plan(b)['ports'] if p['attr'] == 'fibre'] == []
