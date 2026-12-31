"""market.publish: builds come from the build cache (not store/shops), and only crawls with fact rows feed the readiness file."""
from pathlib import Path

from portmatch.build import cache
from portmatch.market import publish


def test_gather_builds_copies_each_cached_build(tmp_path, monkeypatch):
    built = {}
    for s in ('s1', 's2'):
        b = tmp_path / 'cache' / s / 'key' / s / 'data'
        b.mkdir(parents=True)
        (b / 'products.json').write_text('{"shop": "%s"}' % s, encoding='utf-8')
        built[s] = b.parent
    monkeypatch.setattr(cache, 'cached_build', lambda s, *a, **k: built[s])
    root = publish.gather_builds(['s1', 's2'], tmp_path / 'root')
    assert (root / 's1' / 'data' / 'products.json').read_text(encoding='utf-8') == '{"shop": "s1"}'
    assert (root / 's2' / 'data' / 'products.json').is_file()


def test_readiness_uses_only_crawls_with_fact_rows(tmp_path):
    (tmp_path / 'old' / '2026-12-02').mkdir(parents=True)                 # an old crawl: no facts.jsonl
    (tmp_path / 'new' / '2026-12-11').mkdir(parents=True)
    (tmp_path / 'new' / '2026-12-11' / 'facts.jsonl').write_text('{}\n', encoding='utf-8')
    (tmp_path / 'dry' / 'dry-2026-12-11').mkdir(parents=True)             # a dry run only: not a dated crawl
    (tmp_path / 'dry' / 'dry-2026-12-11' / 'facts.jsonl').write_text('{}\n', encoding='utf-8')
    assert publish.readiness_shops(['old', 'new', 'dry', 'none'], Path(tmp_path)) == ['new']


def test_a_file_that_is_no_longer_publishable_is_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(publish.paths, 'public_dir', lambda market: tmp_path / market)
    (tmp_path / 'm').mkdir()
    old = tmp_path / 'm' / 'feed_readiness.json'
    old.write_text('{"publishable": true, "pages_with_markup": 0}', encoding='utf-8')
    assert publish._put('m', 'feed_readiness', {'publishable': False, 'reason': 'a crawl is too small'}) == 'not publishable: a crawl is too small'
    assert not old.exists()
    assert publish._put('m', 'feed_readiness', None, 'no rows') == 'not publishable: no rows'      # nothing there: no error
