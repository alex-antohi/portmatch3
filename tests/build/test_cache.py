"""portmatch.build.cache: key, hit/miss, race, prune, cold = force, copy, build_many. Fast: a fake runner builds a tiny temp shop."""
import json
import os
import threading
import time
from pathlib import Path

import pytest

from portmatch import paths
from portmatch.build import cache

REAL_SCHEMA = paths.SCHEMA / 'build_cache_manifest.schema.json'


def _w(p, text='x'):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')
    return p


@pytest.fixture
def tree(tmp_path, monkeypatch):
    """a tiny repo: ROOT, shops/s1 (market 'm1'), knowledge, engine code, schema, an empty cache"""
    root = tmp_path / 'repo'
    for n, v in (('ROOT', root), ('SHOPS', root / 'shops'), ('KNOWLEDGE', root / 'knowledge'), ('SCHEMA', root / 'schema'), ('CACHE', tmp_path / 'cache')):
        monkeypatch.setattr(paths, n, v)
    sd = root / 'shops' / 's1'
    _w(sd / 'shop.json', json.dumps({'pack': 'm1'}))
    _w(sd / 'raw' / 'products.jsonl', '{"id": 1}\n')
    _w(sd / 'ai' / 'key_map.json', '{}')
    _w(sd / 'golden' / 'holdout.json', '{"cases": []}')
    _w(sd / 'golden' / 'holdout_result.json', '{"old": 1}')
    _w(sd / 'expected_v2.json', '{}'); _w(sd / 'baseline_v1.json', '{}')
    _w(root / 'knowledge' / 'm1' / 'pack' / 'a.json', '{}')
    _w(root / 'knowledge' / 'm2' / 'pack' / 'a.json', '{}')
    _w(root / 'knowledge' / 'roles.json', '{}')
    for d in cache.CODE_DIRS:
        _w(root / 'portmatch' / d / 'mod.py', '# ' + d)
    for f in cache.CODE_FILES:
        _w(root / 'portmatch' / f, '# ' + f)
    _w(root / 'portmatch' / 'other' / 'mod.py', '# not in the key')
    _w(root / 'schema' / 'a.schema.json', '{}')
    (root / 'schema' / 'build_cache_manifest.schema.json').write_bytes(REAL_SCHEMA.read_bytes())
    return root


@pytest.fixture
def runner(monkeypatch):
    """replace the build steps: write two files derived from the raw rows; count the calls"""
    calls = []

    def fake(shop, tmp, b):
        calls.append(shop)
        (b / 'data').mkdir(exist_ok=True)
        (b / 'data' / 'products.json').write_text('built:' + (paths.shop_dir(shop) / 'raw' / 'products.jsonl').read_text(encoding='utf-8'), encoding='utf-8')
        (b / 'auto_report.md').write_text('report', encoding='utf-8')
    monkeypatch.setattr(cache, '_run_steps', fake)
    return calls


def _key(): return cache.key('s1')[0]


@pytest.mark.parametrize('rel, text', [
    ('shops/s1/raw/products.jsonl', '{"id": 2}\n'), ('shops/s1/raw/new.jsonl', 'a'), ('shops/s1/shop.json', '{"pack": "m1", "n": 1}'),
    ('shops/s1/ai/key_map.json', '{"a": 1}'), ('shops/s1/golden/holdout.json', '{"cases": [1]}'),
    ('knowledge/m1/pack/a.json', '{"a": 1}'), ('knowledge/m1/new.md', 'a'), ('knowledge/roles.json', '{"a": 1}'),
    ('portmatch/engine/mod.py', '# changed'), ('portmatch/build/new.js', 'a'), ('portmatch/ids.py', '# changed'), ('portmatch/extract/facts.py', '# changed'),
    ('schema/a.schema.json', '{"a": 1}'),
])
def test_key_changes_with_an_input(tree, rel, text):
    k0 = _key()
    _w(tree / rel, text)
    assert _key() != k0


@pytest.mark.parametrize('rel', [
    'shops/s1/expected_v2.json', 'shops/s1/baseline_v1.json', 'shops/s1/golden/holdout_result.json', 'knowledge/m2/pack/a.json',
    'portmatch/other/mod.py', 'portmatch/build/__pycache__/mod.cpython-312.pyc', 'shops/s2/raw/products.jsonl',
])
def test_key_ignores_what_is_not_an_input(tree, rel):
    k0 = _key()
    _w(tree / rel, 'changed')
    assert _key() == k0


def test_key_ignores_mtime_and_is_stable(tree):
    k0, inputs = cache.key('s1')
    p = tree / 'shops' / 's1' / 'raw' / 'products.jsonl'
    os.utime(p, (1, 1))
    assert cache.key('s1') == (k0, inputs)
    assert set(inputs) >= {'shops/s1/raw/products.jsonl', 'knowledge/roles.json', 'portmatch/engine/mod.py', '@env/python', '@env/node', '@env/jsonschema'}
    assert not any('expected_v2' in n or 'baseline_v1' in n for n in inputs)


def test_key_changes_with_the_tool_versions(tree, monkeypatch):
    k0 = _key()
    monkeypatch.setattr(cache, '_node_version', lambda: 'v0.0.0')
    assert _key() != k0
    k1 = _key()
    monkeypatch.setattr(cache, '_jsonschema_version', lambda: '0.0.0')
    assert _key() != k1


def test_miss_then_hit(tree, runner):
    b, st = cache.cached_build_info('s1')
    assert st == 'miss' and runner == ['s1'] and b.name == 's1'
    m = json.loads((b.parent / cache.MANIFEST).read_text(encoding='utf-8'))
    assert m['key'] == _key() and b.parent.name == m['key'][:16]
    assert set(m['outputs']) == {'data/products.json', 'auto_report.md'}
    b2, st2 = cache.cached_build_info('s1')
    assert (b2, st2) == (b, 'hit') and runner == ['s1']
    assert not [d for d in b.parent.parent.iterdir() if d.name.startswith('tmp-')]
    _w(tree / 'shops' / 's1' / 'raw' / 'products.jsonl', '{"id": 3}\n')
    _, st3 = cache.cached_build_info('s1')
    assert st3 == 'miss' and len(runner) == 2


def test_broken_manifest_rebuilds(tree, runner):
    b = cache.cached_build('s1')
    (b.parent / cache.MANIFEST).write_text('not json', encoding='utf-8')
    assert cache.cached_build_info('s1')[1] == 'miss' and len(runner) == 2
    assert cache.cached_build_info('s1')[1] == 'hit' and len(runner) == 2


def test_a_failed_build_leaves_nothing(tree, monkeypatch):
    def boom(shop, tmp, b):
        raise cache.CacheBuildError('no')
    monkeypatch.setattr(cache, '_run_steps', boom)
    with pytest.raises(cache.CacheBuildError):
        cache.cached_build('s1')
    assert list(paths.build_cache_dir('s1').iterdir()) == []


def test_two_builders_at_once_lose_cleanly(tree, monkeypatch):
    gate = threading.Barrier(2, timeout=20); calls = []

    def fake(shop, tmp, b):
        calls.append(tmp.name)
        gate.wait()   # both are building before either publishes
        (b / 'o.txt').write_text('same', encoding='utf-8')
    monkeypatch.setattr(cache, '_run_steps', fake)
    res = []
    ts = [threading.Thread(target=lambda: res.append(cache.cached_build_info('s1'))) for _ in range(2)]
    [t.start() for t in ts]; [t.join(30) for t in ts]
    assert len(res) == 2 and len(set(calls)) == 2
    assert res[0][0] == res[1][0] and (res[0][0] / 'o.txt').read_text(encoding='utf-8') == 'same'
    assert sorted(d.name for d in paths.build_cache_dir('s1').iterdir()) == [_key()[:16]]   # no tmp- left


def test_publish_retries_then_uses_the_winner(tree, monkeypatch, tmp_path):
    src, dst = tmp_path / 'tmp-a', tmp_path / 'entry'
    _w(src / 'f', 'mine')
    real = os.replace; n = []

    def flaky(a, b):
        n.append(1)
        if len(n) < 3:
            raise PermissionError('held open')
        return real(a, b)
    monkeypatch.setattr(os, 'replace', flaky); monkeypatch.setattr(time, 'sleep', lambda s: None)
    assert cache._publish(src, dst) is True and (dst / 'f').read_text(encoding='utf-8') == 'mine'
    src2 = tmp_path / 'tmp-b'; _w(src2 / 'f', 'late')
    assert cache._publish(src2, dst) is False and not src2.exists() and (dst / 'f').read_text(encoding='utf-8') == 'mine'


def test_prune_keeps_the_newest_three(tree, runner):
    names = []
    for i in range(5):
        _w(tree / 'shops' / 's1' / 'raw' / 'products.jsonl', '{"id": %d}\n' % (10 + i))
        b = cache.cached_build('s1'); names.append(b.parent.name)
        os.utime(b.parent / cache.MANIFEST, (1000 + i, 1000 + i))   # a clear order, whatever the clock
    left = sorted(d.name for d in paths.build_cache_dir('s1').iterdir())
    assert len(left) == cache.KEEP and names[-1] in left   # the one just built is never pruned


def test_old_tmp_folders_are_cleaned(tree, runner):
    old = paths.build_cache_dir('s1') / 'tmp-1-dead'; _w(old / 'f')
    os.utime(old, (1, 1))
    fresh = paths.build_cache_dir('s1') / 'tmp-2-live'; _w(fresh / 'f')
    cache.cached_build('s1')
    assert not old.exists() and fresh.exists()


def test_cold_forces_a_rebuild_without_compare(tree, runner):
    cache.cached_build('s1')
    n = []

    def drift(shop, tmp, bb):
        n.append(1); (bb / 'o.txt').write_text('run %d' % len(n), encoding='utf-8')
    cache.cached_build_info('s1')   # a hit
    assert len(runner) == 1
    b, st = cache.cached_build_info('s1', cold=True)
    assert st == 'miss' and len(runner) == 2
    assert cache.cached_build_info('s1')[1] == 'hit' and len(runner) == 2


def test_copy_build_keeps_mtimes_and_picks_names(tree, runner, tmp_path):
    b = cache.cached_build('s1')
    os.utime(b / 'data' / 'products.json', (1_000_000_000, 1_000_000_000))
    d = cache.copy_build('s1', tmp_path / 'out', names=['data'], src=b)
    assert d == tmp_path / 'out' / 's1' and sorted(p.name for p in d.iterdir()) == ['data']
    assert int((d / 'data' / 'products.json').stat().st_mtime) == 1_000_000_000
    (d / 'data' / 'products.json').write_text('mine', encoding='utf-8')   # a copy: the cache stays clean
    assert (b / 'data' / 'products.json').read_text(encoding='utf-8').startswith('built:')
    assert sorted(p.name for p in cache.copy_build('s1', tmp_path / 'all', src=b).iterdir()) == ['auto_report.md', 'data']


def test_manifest_schema_rejects_a_bad_manifest():
    import jsonschema
    schema = json.loads(REAL_SCHEMA.read_text(encoding='utf-8'))
    good = {'format': 1, 'shop': 's', 'key': 'a' * 64, 'inputs': {'x': 'y'}, 'outputs': {'f': 'b' * 64}}
    jsonschema.validate(good, schema)
    for bad in (dict(good, key='zz'), dict(good, outputs={'f': 'nope'}), dict(good, extra=1), {k: v for k, v in good.items() if k != 'inputs'}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, schema)


def test_fresh_entries_are_not_pruned(tree, runner):
    for i in range(5):
        _w(tree / 'shops' / 's1' / 'raw' / 'products.jsonl', '{"id": %d}\n' % (20 + i))
        cache.cached_build('s1')
    assert len([d for d in paths.build_cache_dir('s1').iterdir() if d.is_dir()]) == 5   # all used in the last hour: maybe in use by another worker


def test_all_shops_lists_shops_with_a_shop_json(tree):
    _w(tree / 'shops' / 's0' / 'raw' / 'x.jsonl'); _w(tree / 'shops' / 's2' / 'shop.json', '{}')
    assert cache.all_shops() == ['s1', 's2']


def test_build_many_reports_one_line_per_shop(tree, monkeypatch):
    monkeypatch.setattr(cache, 'ProcessPoolExecutor', __import__('concurrent.futures').futures.ThreadPoolExecutor)
    monkeypatch.setattr(cache, 'cached_build_info', lambda shop, cold=False: (Path('/x/abc/' + shop), 'miss' if cold else 'hit'))
    lines = cache.build_many(['s1', 's2'], cold=True)
    assert [l.split()[0] for l in lines] == ['s1', 's2'] and all(' miss ' in l for l in lines)
    assert cache.build_many([]) == []


def test_main_all_prints_a_total(tree, monkeypatch, capsys):
    monkeypatch.setattr(cache, 'build_many', lambda shops, cold=False: ['%-6s miss' % s for s in shops])
    assert cache.main(['--all']) == 0
    out = capsys.readouterr().out
    assert 's1' in out and 'total 1 shops' in out
