"""A page read job asked again only because the page text changed (Alex, 2026-12-11: 8,302 craft questions asked again after the
description was cut differently). The job key holds the page text, so a new text is a new job. A stored answer of the SAME product
on an earlier text is carried over only when code proves it still holds:
  a value: its quote is still in the new text (the same folding as verify) and verify still accepts the value;
  a null («the page does not say»): the new text adds no folded word the old text did not have;
everything else is asked again. Invented pack and shop (shop.example.test), no network, no paid call."""
import json
from pathlib import Path

import pytest

from portmatch.ai import claude_read as CR

PACK = {'domain': 'inventedpack', 'attr_synonyms': {
    'fibre': {'type': 'enum', 'enum': {'cotton': [r'\bbumbac\b'], 'wool': [r'\blana\b']}},
    'length_m': {'type': 'number', 'to': 'm', 're': [r'(?<![\d.,])(\d{1,4})\s?m\b']}}}
OLD = 'Compoziție: 100% bumbac. Lungime: 160 m. Ideal pentru vară.'


def _w(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')


def set_desc(d, desc):
    (d / 'raw').mkdir(parents=True, exist_ok=True)
    (d / 'raw' / 'products.jsonl').write_text(json.dumps({'url': 'https://shop.example.test/p0', 'title': 'Fir p0', 'spec': {}, 'desc': desc}) + '\n', encoding='utf-8')


@pytest.fixture
def shop(tmp_path, monkeypatch):
    r = tmp_path / 'build'
    monkeypatch.setenv('PORTMATCH2_BUILD', str(r))
    monkeypatch.setattr(CR, 'load_pack', lambda dom: PACK)
    d = r / 's1'
    _w(d / 'pack_used.json', {'domain': 'inventedpack'})
    _w(d / 'data' / 'products.json', {'products': [{'id': 'p0', 'role': 'yarn', 'ports': {
        'fibre': {'value': None, 'source': 'missing'}, 'length_m': {'value': None, 'source': 'missing'}}}]})
    set_desc(d, OLD)
    return d


def job_lines(d):
    return [json.loads(l) for f in sorted((d / 'data' / 'ai_jobs').glob('jobs_*.jsonl')) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]


def answer(d, tmp_path, ports, model='reader-one'):
    jobs = job_lines(d)
    assert len(jobs) == 1
    a = tmp_path / 'answers.jsonl'
    a.write_text(json.dumps({'key': jobs[0]['key'], 'ports': ports}) + '\n', encoding='utf-8')
    return CR.import_answers(d, a, model=model), jobs[0]['key']


def first_read(d, tmp_path):
    """the old text is read: fibre = cotton with a quote, length_m not stated (the reader says the page does not say it)"""
    CR.export_jobs(d)
    r, k = answer(d, tmp_path, [{'attr': 'fibre', 'value': 'cotton', 'quote': '100% bumbac'}, {'attr': 'length_m', 'value': None, 'quote': None}])
    assert r['values'] == 1 and r['jobs_without_answer'] == 0
    return k


def reading(d, key):
    return json.loads((d / 'data' / 'ai_reads.json').read_text(encoding='utf-8'))['reads'][key]['by']['agent']


def test_value_kept_when_the_quote_stays_and_null_kept_when_the_text_only_shrank(shop, tmp_path):
    first_read(shop, tmp_path)
    set_desc(shop, 'Compozitie: 100% bumbac.')   # the description was cut: fewer words, the quote (folded) is still there
    CR.export_jobs(shop)
    assert job_lines(shop) == []                  # nothing to ask again
    jobs, _ = CR.plan(shop)
    b = reading(shop, jobs[0]['key'])
    assert b['values']['fibre']['value'] == 'cotton' and b['values']['fibre']['note'] == CR.CARRY_NOTE
    assert b['values']['fibre']['reader'] == 'reader-one' and b['model'] == 'reader-one'   # the original reader is kept
    assert b['not_stated'] == ['length_m']


def test_value_dropped_when_the_quote_is_gone(shop, tmp_path):
    first_read(shop, tmp_path)
    set_desc(shop, 'Compoziție: bumbac. Lungime: 160 m.')   # only fewer words, but the quote «100% bumbac» is gone: a value needs its quote
    CR.export_jobs(shop)
    jobs = job_lines(shop)
    assert [f['attr'] for f in jobs[0]['fields']] == ['fibre']   # only the port that could not be carried is asked
    r, k = answer(shop, tmp_path, [{'attr': 'fibre', 'value': 'cotton', 'quote': 'Compoziție: bumbac'}], model='reader-two')
    assert r['values'] == 1 and r['dropped'] == 0 and r['jobs_without_answer'] == 0
    b = reading(shop, k)
    assert b['values']['fibre']['quote'] == 'Compoziție: bumbac' and 'note' not in b['values']['fibre']
    assert b['not_stated'] == ['length_m']        # the carried null stays after the answer is imported
    r, _ = answer(shop, tmp_path, [{'attr': 'fibre', 'value': 'cotton', 'quote': 'Compoziție: bumbac'}], model='reader-two')   # imported again (each collect)
    assert reading(shop, k)['not_stated'] == ['length_m'] and r['dropped'] == 0


def test_value_dropped_when_the_code_check_no_longer_accepts_it(shop, tmp_path, monkeypatch):
    first_read(shop, tmp_path)
    monkeypatch.setattr(CR, 'load_pack', lambda dom: dict(PACK, attr_synonyms=dict(PACK['attr_synonyms'], fibre={'type': 'enum', 'enum': {'wool': [r'\bbumbac\b'], 'cotton': [r'\bxyz\b']}})))
    set_desc(shop, 'Compozitie: 100% bumbac.')
    CR.export_jobs(shop)
    assert [f['attr'] for f in job_lines(shop)[0]['fields']] == ['fibre']   # the pack now reads «wool» from the quote: asked again


def test_null_asked_again_when_the_text_grew(shop, tmp_path):
    first_read(shop, tmp_path)
    set_desc(shop, OLD + ' Lungime fir: 160 m pe ghem.')   # a new word («ghem», «fir»): the page may now say it
    CR.export_jobs(shop)
    jobs = job_lines(shop)
    assert [f['attr'] for f in jobs[0]['fields']] == ['length_m']   # the value is carried (its quote stays), the null is asked again
    r, k = answer(shop, tmp_path, [{'attr': 'length_m', 'value': '160', 'quote': '160 m pe ghem'}])
    b = reading(shop, k)
    assert b['values']['length_m']['value'] == 160.0 and b['values']['fibre']['note'] == CR.CARRY_NOTE and b['not_stated'] == []


def test_a_dropped_or_unknown_answer_is_never_carried(shop, tmp_path):
    CR.export_jobs(shop)
    answer(shop, tmp_path, [{'attr': 'fibre', 'value': 'wool', 'quote': '100% bumbac'}])   # dropped by the code check
    set_desc(shop, 'Compozitie: 100% bumbac.')
    CR.export_jobs(shop)
    assert [f['attr'] for f in job_lines(shop)[0]['fields']] == ['fibre']   # length_m was not stated (null, text shrank): carried


def test_an_old_reading_without_its_question_carries_values_only(shop, tmp_path):
    """readings from before 2026-11-30 stored no question (`asked`): a value is still checked on the new text; with no old text a
    «not stated» cannot be checked, so the port is asked again"""
    k = first_read(shop, tmp_path)
    st = json.loads((shop / 'data' / 'ai_reads.json').read_text(encoding='utf-8'))
    del st['reads'][k]['asked']; del st['reads'][k]['by']['agent']['not_stated']
    (shop / 'data' / 'ai_reads.json').write_text(json.dumps(st), encoding='utf-8')
    set_desc(shop, 'Compozitie: 100% bumbac.')
    CR.export_jobs(shop)
    assert [f['attr'] for f in job_lines(shop)[0]['fields']] == ['length_m']
