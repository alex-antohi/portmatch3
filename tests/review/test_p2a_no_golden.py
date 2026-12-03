"""P2a: review_queue builds with no golden folder and holds no golden disputes."""
import json
import shutil

from portmatch.review import review_queue


def test_queue_builds_without_golden_and_ignores_one(tmp_path):
    d = tmp_path / '97m'
    (d / 'golden').mkdir(parents=True)
    P = [{'u': 'a', 't': 'Margele', 'r': 'uncertain', 'p': 10, 'img': 'i', 'sp': {}}]
    (d / 'data_site.json').write_text(json.dumps({'P': P, 'ROLE': {'bead': 'Margea'}}), encoding='utf-8')
    (d / 'pack_used.json').write_text(json.dumps({'domain': 'craft'}), encoding='utf-8')
    (d / 'golden' / 'holdout.json').write_text(json.dumps({'hosts': {}, 'cases': [{'id': 'h1', 'host': 'x', 'product': 'a', 'expect': ['fits']}]}), encoding='utf-8')
    (d / 'golden' / 'holdout_result.json').write_text(json.dumps({'rows': [{'id': 'h1', 'result': 'wrong', 'lvl': 'block', 'expect': ['fits'], 't': 'Margele', 'host': 'x'}]}), encoding='utf-8')
    with_golden = review_queue.build(d)
    shutil.rmtree(d / 'golden')
    without = review_queue.build(d)
    assert with_golden == without
    assert not any(i['type'] in ('principle', 'missing_fact') for i in without['items'])
    assert any(i['type'] == 'role' for i in without['items'])
