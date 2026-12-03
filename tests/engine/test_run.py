"""portmatch.engine.run: the ONE place that runs the data engine in Node. Python makes the product id (portmatch.ids.key);
node_runner.js only matches the exact product url it is given."""
import json

from portmatch.engine import run


def test_resolve_matches_by_key():
    P = [{'u': 'cat/slug-a', 't': 'A'}, {'u': 'slug-b', 't': 'B'}, {'u': '', 't': 'empty'}]
    assert run.resolve(P, 'cat/slug-a') == 'cat/slug-a'
    assert run.resolve(P, 'https://shop.ro/Cat/Slug-A/') == 'cat/slug-a'
    assert run.resolve(P, 'x/slug-b') == 'slug-b'          # the evaluated url ends with a product key: the same product
    assert run.resolve(P, '  slug-b ') == 'slug-b'
    assert run.resolve(P, 'nothing') is None
    assert run.resolve(P, '') is None


def test_evaluate_without_evals_does_not_start_node(tmp_path):
    assert run.evaluate(tmp_path / 'data' / 'engine.js', []) == []


def test_unknown_product_gets_an_error_row_with_the_given_url(tmp_path, monkeypatch):
    site = tmp_path / 'x' / 'data'
    site.mkdir(parents=True)
    (site.parent / 'data_site.json').write_text(json.dumps({'P': [{'u': 'a/b', 't': 'T'}]}), encoding='utf-8')
    seen = {}

    def fake_node(engine_js, evals):
        seen['evals'] = evals
        return [{'u': e['u'], 'lvl': 'fits'} if e['u'] == 'a/b' else {'u': e['u'], 'err': 'product not found'} for e in evals]
    monkeypatch.setattr(run, '_node', fake_node)
    res = run.evaluate(site / 'engine.js', [{'u': 'https://s.ro/A/B/', 'host': {}}, {'u': 'zzz', 'host': {}}])
    assert [e['u'] for e in seen['evals']] == ['a/b', 'zzz']   # resolved to the exact product url
    assert [r['u'] for r in res] == ['https://s.ro/A/B/', 'zzz']   # the caller sees the url it gave
    assert res[0]['lvl'] == 'fits' and res[1]['err'] == 'product not found'


def test_resolve_keeps_the_first_product_in_order():
    """the first product (in P order) whose key equals the url key, or is a '/'-suffix of it, wins (the v1 runner's order)"""
    P = [{'u': 'b/c'}, {'u': 'a/b/c'}, {'u': 'c'}]
    assert run.resolve(P, 'a/b/c') == 'b/c'   # b/c comes first and is a suffix of a/b/c
    assert run.resolve(P, 'x/c') == 'c'
    assert run.resolve(P, 'bc') is None        # a suffix counts only at a '/' boundary


def test_evaluate_is_fast_on_a_big_shop(tmp_path, monkeypatch):
    """bug (P2c review): evaluate scanned every product for every eval (products x evals); a 21m export took minutes"""
    import time
    site = tmp_path / 'x' / 'data'
    site.mkdir(parents=True)
    P = [{'u': 'cat/p%d' % i} for i in range(5000)]
    (site.parent / 'data_site.json').write_text(json.dumps({'P': P}), encoding='utf-8')
    monkeypatch.setattr(run, '_node', lambda engine_js, evals: [{'u': e['u'], 'lvl': 'fits'} for e in evals])
    evals = [{'u': 'https://s.ro/cat/p%d' % (i % 5000), 'host': {}} for i in range(20000)]
    t = time.perf_counter()
    res = run.evaluate(site / 'engine.js', evals)
    assert time.perf_counter() - t < 2.0
    assert len(res) == 20000 and res[7]['u'] == evals[7]['u']
