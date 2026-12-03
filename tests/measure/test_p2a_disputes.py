"""P2a: the disputes with the independent checker are a measuring step, run after golden; they write their own file."""
import json

from portmatch.measure import disputes


def _shop(tmp_path):
    d = tmp_path / '96m'
    d.mkdir()
    P = [{'u': 'a', 't': 'Margele rosii', 'r': 'bead', 'p': 10, 'img': 'i', 'sp': {}}]
    (d / 'data_site.json').write_text(json.dumps({'P': P, 'ROLE': {'bead': 'Margea'}}), encoding='utf-8')
    (d / 'pack_used.json').write_text(json.dumps({'domain': 'craft'}), encoding='utf-8')
    ho = tmp_path / 'holdout.json'
    res = tmp_path / 'holdout_result.json'
    ho.write_text(json.dumps({'hosts': {'h': {}}, 'cases': [{'id': 'c1', 'host': 'h', 'product': 'a', 'expect': ['fits']}, {'id': 'c2', 'host': 'h', 'product': 'a', 'expect': ['fits']}]}), encoding='utf-8')
    res.write_text(json.dumps({'rows': [{'id': 'c1', 'result': 'false block', 'lvl': 'block', 'expect': ['fits'], 't': 'Margele rosii', 'host': 'h', 'msg': 'x'},
                                        {'id': 'c2', 'result': 'ok', 'lvl': 'fits', 'expect': ['fits'], 't': 'Margele rosii', 'host': 'h'}]}), encoding='utf-8')
    return d, ho, res


def test_disputes_are_principles_for_portmatch(tmp_path):
    d, ho, res = _shop(tmp_path)
    items = disputes.build(d, [ho], [res])
    assert [(i['type'], i['audience']) for i in items] == [('principle', 'portmatch')]
    assert 'Nu se potrivește' in items[0]['question']


def test_write_makes_its_own_file_and_leaves_the_queue_alone(tmp_path):
    d, ho, res = _shop(tmp_path)
    doc = disputes.write(d, [ho], [res])
    assert (d / 'disputes.json').exists() and not (d / 'review_queue.json').exists()
    assert json.loads((d / 'disputes.json').read_text(encoding='utf-8'))['summary']['by_type'] == {'principle': 1}
    assert doc['items']


def test_no_results_no_disputes(tmp_path):
    d, ho, res = _shop(tmp_path)
    assert disputes.build(d, [ho], [tmp_path / 'missing.json']) == []


def test_cli(tmp_path):
    d, ho, res = _shop(tmp_path)
    assert disputes.main([str(d), str(ho), '--results', str(res), '--out', str(tmp_path / 'o.json')]) == 0
    assert (tmp_path / 'o.json').exists()
