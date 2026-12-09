import gzip
import os
import subprocess
import sys

import pytest

from portmatch.extract.snapshot import Snapshot, page_file


def res(url, body=b'<html>x</html>', status=200, **kw):
    d = {'url': url, 'final_url': url, 'status': status, 'body': body, 'content_type': 'text/html',
         'fetched_at': '2026-12-02T01:00:00Z'}
    d.update(kw)
    return d


def snap(tmp_path):
    return Snapshot('shopx', '2026-12-02', root=tmp_path)


def good_notes():
    return {'format': 2, 'shop': 'shopx', 'crawl_id': '2026-12-02', 'origin': 'https://e.test', 'user_agent': 'bot/1',
            'delay_s': 1.0, 'robots': {'status': 200, 'sha256': 'a' * 64, 'text': 'User-agent: *'},
            'started_at': '2026-12-02T01:00:00Z', 'finished_at': None, 'seconds': 3.5,
            'counts': {'requests': 2, 'pages_saved': 2, 'by_kind': {'product': 2}, 'by_status': {'200': 2}},
            'stop': None, 'notes': []}


def test_round_trip(tmp_path):
    s = snap(tmp_path)
    body = 'ță'.encode('utf-8') + b'\r\n\x00\xff'
    assert s.save(res('https://e.test/p/a-1', body), 'product', keep_body=True)
    assert s.read('https://e.test/p/a-1') == body
    line = s.line('https://e.test/p/a-1')
    assert line['key'] == 'p/a-1' and line['bytes'] == len(body) and line['file'] == page_file('https://e.test/p/a-1')
    assert (tmp_path / 'shopx' / '2026-12-02' / line['file']).exists()


def test_resume(tmp_path):
    s = snap(tmp_path)
    s.save(res('https://e.test/a'), 'product', keep_body=True)
    s.save(res('https://e.test/b'), 'listing', keep_body=True)
    s2 = snap(tmp_path)
    assert s2.seen('https://e.test/a') and s2.seen('https://e.test/b') and not s2.seen('https://e.test/c')
    assert s2.read('https://e.test/b') == b'<html>x</html>'


def test_truncated_last_line(tmp_path):
    s = snap(tmp_path)
    s.save(res('https://e.test/a'), 'product', keep_body=True)
    with open(s.dir / 'pages.jsonl', 'ab') as f:
        f.write(b'{"url": "https://e.test/b", "final_u')
    s2 = snap(tmp_path)
    assert s2.seen('https://e.test/a') and not s2.seen('https://e.test/b')
    assert len(s2.warnings) == 1
    assert s2.save(res('https://e.test/b'), 'product', keep_body=True)       # append after the cut works
    s3 = snap(tmp_path)
    assert s3.seen('https://e.test/b') and not s3.warnings
    assert len((s3.dir / 'pages.jsonl').read_bytes().splitlines()) == 2


def test_bad_middle_line_raises(tmp_path):
    s = snap(tmp_path)
    s.save(res('https://e.test/a'), 'product', keep_body=True)
    s.save(res('https://e.test/b'), 'product', keep_body=True)
    p = s.dir / 'pages.jsonl'
    p.write_bytes(b'garbage\n' + p.read_bytes())
    with pytest.raises(ValueError):
        snap(tmp_path)


def test_same_url_twice_is_noop(tmp_path):
    s = snap(tmp_path)
    assert s.save(res('https://e.test/a', b'one'), 'product', keep_body=True) is True
    assert s.save(res('https://e.test/a', b'two'), 'product', keep_body=True) is False
    assert s.read('https://e.test/a') == b'one'
    assert len((s.dir / 'pages.jsonl').read_bytes().splitlines()) == 1


def test_gzip_reproducible(tmp_path):
    a = Snapshot('s', 'c1', root=tmp_path)
    b = Snapshot('s', 'c2', root=tmp_path)
    a.save(res('https://e.test/a', b'same body' * 50), 'product', keep_body=True)
    b.save(res('https://e.test/a', b'same body' * 50), 'product', keep_body=True)
    la, lb = a.line('https://e.test/a'), b.line('https://e.test/a')
    assert la['sha256'] == lb['sha256'] and la['gz_bytes'] == lb['gz_bytes']
    assert (a.dir / la['file']).read_bytes() == (b.dir / lb['file']).read_bytes()
    assert gzip.decompress((a.dir / la['file']).read_bytes()) == b'same body' * 50


def test_line_schema_and_no_body(tmp_path):
    s = snap(tmp_path)
    s.save(res('https://e.test/gone', None, status=404), 'other', keep_body=True)
    line = s.line('https://e.test/gone')
    assert line['file'] is None and line['sha256'] is None and line['bytes'] == 0
    assert s.read('https://e.test/gone') is None
    s.save(res('https://e.test/robots.txt', b'User-agent: *'), 'robots', keep_body=True)
    assert s.line('https://e.test/robots.txt')['key'] is None
    with pytest.raises(ValueError):
        s.save(res('https://e.test/z'), 'bogus', keep_body=True)
    with pytest.raises(ValueError):
        s.save(res('https://e.test/z', status='x'), 'product', keep_body=True)
    assert not s.seen('https://e.test/z')
    assert not (s.dir / page_file('https://e.test/z')).exists()


def test_notes_schema(tmp_path):
    s = snap(tmp_path)
    s.write_notes(good_notes())
    assert s.read_notes()['format'] == 2
    assert b'\r\n' not in (s.dir / 'crawl_notes.json').read_bytes()
    bad = good_notes()
    bad['format'] = 1
    with pytest.raises(ValueError):
        s.write_notes(bad)
    bad = good_notes()
    del bad['counts']
    with pytest.raises(ValueError):
        s.write_notes(bad)
    bad = good_notes()
    bad['stop'] = {'reason': 'HTTP 429'}
    with pytest.raises(ValueError):
        s.write_notes(bad)
    ok = good_notes()
    ok['stop'] = {'reason': 'HTTP 429', 'url': 'https://e.test/a', 'at': '2026-12-02T02:00:00Z'}
    s.write_notes(ok)


def test_iter_pages_kind_filter(tmp_path):
    s = snap(tmp_path)
    s.save(res('https://e.test/a', b'A'), 'product', keep_body=True)
    s.save(res('https://e.test/l', b'L'), 'listing', keep_body=True)
    s.save(res('https://e.test/b', b'B'), 'product', keep_body=True)
    assert [b for _, b in s.iter_pages('product')] == [b'A', b'B']
    assert [ln['kind'] for ln, _ in s.iter_pages('listing')] == ['listing']
    assert len(list(s.iter_pages())) == 3


def test_crawl_dir_env(tmp_path):
    code = 'from portmatch.paths import crawl_dir; print(crawl_dir("s", "d"))'
    env = dict(os.environ, PORTMATCH2_CRAWL=str(tmp_path), PYTHONUTF8='1')
    out = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True, check=True).stdout.strip()
    assert out == str(tmp_path / 's' / 'd')


def test_default_save_keeps_no_body(tmp_path):
    """task K2: by default only the index line is written (size and sha256), never the page body"""
    s = Snapshot('s1', 'c1', root=tmp_path)
    assert s.save(res('https://e.test/p/a-1', b'<html>secret prose</html>'), 'product')
    line = s.line('https://e.test/p/a-1')
    assert line['file'] is None and line['gz_bytes'] == 0 and line['bytes'] == 25 and len(line['sha256']) == 64
    assert not (s.dir / 'pages').exists() and s.read('https://e.test/p/a-1') is None
    assert b'secret' not in (s.dir / 'pages.jsonl').read_bytes()
