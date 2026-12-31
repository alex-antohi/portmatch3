"""a page value with its quote ({'v': 22.0, 'q': '...'}) compares as its value: the learned spec keys and the AI key map read both shapes"""
import json

from portmatch.ai import key_map as K
from portmatch.build import learn_keys as LK


def test_same_reads_a_value_with_its_quote():
    assert LK.same(22.0, {'v': 22.0, 'q': 'Rack 22U'}) and LK.same('19', {'k': '19', 'q': '19 inch'}) and LK.same(0.8, {'mm': 0.8, 'q': '0.8 mm'}) and LK.same({'v': 'x', 'q': 'x'}, 'x')
    assert not LK.same(22.0, {'v': 24.0, 'q': 'Rack 24U'})


def test_a_key_is_learned_from_values_with_quotes():
    P = [{'id': 'p%d' % i, 'ports': {'u': {'value': {'v': float(i + 5), 'q': 'Rack %dU' % (i + 5)}, 'source': 'page'} if i < 10 else {'value': None, 'source': 'missing'}}}
         for i in range(12)]
    raw = {'p%d' % i: {'spec': {'Unitati': '%dU' % (i + 5)}} for i in range(12)}
    fills, _ = LK.learn(P, raw, {'attr_synonyms': {'u': {'type': 'number', 'keys': ['zz']}}})
    assert {k: v['u']['value'] for k, v in fills.items()} == {'p10': 15.0, 'p11': 16.0}


def test_ranges_read_values_with_quotes(tmp_path, monkeypatch):
    monkeypatch.setenv('PORTMATCH2_BUILD', str(tmp_path))
    f = tmp_path / 'o1' / 'data' / 'products.json'
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({'products': [{'id': str(i), 'ports': {'u': {'value': {'v': i, 'q': str(i)}, 'source': 'page'}}} for i in range(1, 13)]}), encoding='utf-8')
    assert K._ranges(tmp_path / 's1', 'u') == (1.0, 12.0)
