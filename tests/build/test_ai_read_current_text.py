"""Bug (hard rule «never invent a value», 2026-12-11): export_data merged the values of EVERY stored reading of a product, also the readings
of an OLD page text (another job key). A value whose quote is gone from the new text (the carry in ai/claude_read.py drops it) still reached
the export from the old reading. The export now uses only the readings made on the product's CURRENT page text (its job key, which holds
the carried values), and a carried value keeps its own reader. Invented shop on shop.example.test; no network, no paid call."""
import json
from pathlib import Path

import pytest

from portmatch.build import export_data as E
from portmatch.ai import claude_read as CR

NEW = 'rack standard 19 inch'
OLD = 'rack standard 19 inch, 2U'


def _w(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')


@pytest.fixture
def build_root(tmp_path, monkeypatch):
    r = tmp_path / 'build'
    r.mkdir()
    monkeypatch.setenv('PORTMATCH2_BUILD', str(r))
    return r


def make_shop(root, reads):
    d = Path(root) / 's1'
    _w(d / 'pack_used.json', {'domain': 'network'})
    _w(d / 'data_site.json', {'shop': {'currency': 'RON'}, 'P': [{'u': 'https://shop.example.test/b', 't': 'Panou b', 'r': 'patch_panel', 'p': 10, 'sp': {}}]})
    row = {'id': 1, 'url': 'https://shop.example.test/b', 'title': 'Panou b', 'spec': {}, 'desc': NEW}
    (d / 'raw').mkdir(parents=True, exist_ok=True)
    (d / 'raw' / 'products.jsonl').write_text(json.dumps(row) + '\n', encoding='utf-8')
    _w(d / 'data' / 'ai_reads.json', {'format': 2, 'reads': reads})
    return d, row


def ports(d):
    return E.build(d, write=False)['products']['products'][0]['ports']


def test_a_reading_of_an_old_text_never_reaches_the_export(build_root):
    d, row = make_shop(build_root, {})
    pid = E.key('https://shop.example.test/b')
    old_row = dict(row, desc=OLD)
    old_key = CR.job_key(pid, CR.page_text(old_row), [])
    new_key = CR.job_key(pid, CR.page_text(row), [])
    assert old_key != new_key
    reads = {
        old_key: {'id': pid, 'by': {'agent': {'at': '2026-12-01T10:00:00', 'model': 'reader-old', 'dropped': [], 'values': {
            'height_u': {'value': 2.0, 'quote': '2U', 'check': 'quoted'},                       # «2U» is gone from the new text
            'mount_width_in': {'value': '19', 'quote': 'rack standard 19', 'check': 'quoted'}}}}},
        new_key: {'id': pid, 'by': {'agent': {'at': '2026-12-01T10:00:00', 'model': 'reader-old', 'dropped': [], 'note': CR.CARRY_NOTE,
                                              'carried': {'mount_width_in': old_key}, 'values': {
            'mount_width_in': {'value': '19', 'quote': 'rack standard 19', 'check': 'quoted', 'note': CR.CARRY_NOTE,
                               'reader': 'reader-first', 'read_at': '2026-11-20T10:00:00'}}}}},
        'k1': {'id': pid, 'by': {'agent': {'model': 'm', 'values': {'cat': {'value': '6', 'quote': 'cat 6', 'check': 'quoted'}}}}},   # not a key of this text
    }
    _w(d / 'data' / 'ai_reads.json', {'format': 2, 'reads': reads})
    p = ports(d)
    assert p['height_u']['source'] != 'ai_read' and p['height_u']['value'] is None          # the old reading's value is gone
    assert p['mount_width_in']['source'] == 'ai_read' and p['mount_width_in']['value'] == {'k': '19', 'q': 'rack standard 19'}
    assert p['mount_width_in']['model'] == 'reader-first'                                   # a carried value shows its original reader
    assert (p.get('cat') or {}).get('source') != 'ai_read'


def test_a_reading_of_the_current_text_is_used(build_root):
    d, row = make_shop(build_root, {})
    pid = E.key('https://shop.example.test/b')
    k = CR.job_key(pid, CR.page_text(row), [])
    _w(d / 'data' / 'ai_reads.json', {'format': 2, 'reads': {k: {'id': pid, 'by': {'agent': {'model': 'reader-now', 'values': {
        'mount_width_in': {'value': '19', 'quote': 'rack standard 19', 'check': 'quoted'}}}}}}})
    p = ports(d)
    assert p['mount_width_in']['source'] == 'ai_read' and p['mount_width_in']['model'] == 'reader-now'
