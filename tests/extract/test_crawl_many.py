"""Tests for portmatch.extract.crawl_many. No network and no child process: a fake runner stands in for one crawl."""
import json
import threading
import time

import pytest

from portmatch import paths
from portmatch.extract import crawl_many as M

CFG = {'format': 1, 'strategy': 'sitemap_all', 'sitemap': '/sm.xml', 'product_test': 'jsonld_product', 'delay_s': 1, 'user_agent': None, 'cap': None,
       'follow_pages': False, 'related_selectors': None, 'facet_selectors': None, 'notes': [], 'todo_dry_run': []}


@pytest.fixture
def shops(tmp_path, monkeypatch):
    root = tmp_path / 'shops'
    monkeypatch.setattr(paths, 'SHOPS', root)

    def make(**hosts):
        for shop, host in hosts.items():
            (root / shop).mkdir(parents=True, exist_ok=True)
            (root / shop / 'shop.json').write_text(json.dumps({'origin': 'https://%s.example.test' % host}), encoding='utf-8')
            (root / shop / 'crawl.json').write_text(json.dumps(CFG), encoding='utf-8')
    return make


def test_hosts_run_at_once_but_a_host_runs_one_at_a_time(shops):
    shops(a='h1', b='h1', c='h2', d='h3')
    active, peak, per_host, order = set(), [0], {}, []
    lock = threading.Lock()
    host = {'a': 'h1', 'b': 'h1', 'c': 'h2', 'd': 'h3'}

    def runner(shop, extra):
        with lock:
            active.add(shop)
            peak[0] = max(peak[0], len(active))
            on_host = [s for s in active if host[s] == host[shop]]
            per_host[host[shop]] = max(per_host.get(host[shop], 0), len(on_host))
            order.append(shop)
        time.sleep(0.05)
        with lock:
            active.discard(shop)
        return 0, '%s: done' % shop
    res = M.crawl_many(['a', 'b', 'c', 'd'], ['--sample', '9'], runner=runner)
    assert [r[0] for r in res] == ['a', 'b', 'c', 'd'] and all(r[1] == 0 for r in res)
    assert peak[0] >= 2 and max(per_host.values()) == 1 and order.index('a') < order.index('b')


def test_cli_one_line_per_shop_and_worst_exit_code(shops, capsys):
    shops(a='h1', b='h2')
    seen = []

    def runner(shop, extra):
        seen.append((shop, extra))
        return (3, '%s: STOP x' % shop) if shop == 'b' else (0, '%s: done' % shop)
    code = M.main(['a', 'b', '--sample', '20', '--full', '--allow-day', '--no-refresh'], runner=runner)
    out = capsys.readouterr().out.splitlines()
    assert code == 3 and out[:2] == ['a: done', 'b: STOP x'] and len(out) == 3
    assert out[2].startswith('total: 2 shops, 1 with a stop or error (b)') and out[2].endswith('s wall time')
    assert dict(seen)['a'] == ['--sample', '20', '--full', '--no-refresh']   # --allow-day: accepted, no effect


def test_all_takes_every_shop_with_a_crawl_json(shops, capsys):
    shops(a='h1', b='h2')
    (paths.SHOPS / 'empty').mkdir()
    ran = []
    code = M.main(['--all'], runner=lambda s, e: ran.append(s) or (0, s))
    assert code == 0 and sorted(ran) == ['a', 'b']


def test_usage_error(shops):
    assert M.main([]) == 2
