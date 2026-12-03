"""market.index: lists only known, schema-valid public files of one market."""
import json

import pytest

from portmatch.market import common, gap, index


def _gap_file(tmp_path, d):
    s = tmp_path / 'shops' / 'a'
    s.mkdir(parents=True)
    (s / 'shop.json').write_text(json.dumps({'domain': 'secret.example', 'pack': 'craft', 'crawled': '2026-11-29', 'note': 'x'}), encoding='utf-8')
    b = tmp_path / 'build' / 'a' / 'data'
    b.mkdir(parents=True)
    (b / 'products.json').write_text(json.dumps({'format': 1, 'site': 'x', 'pack': 'craft', 'products': []}), encoding='utf-8')
    doc = gap.market_gap('craft', build_root=tmp_path / 'build', shops_root=tmp_path / 'shops')   # valid, not publishable
    common.write_public('craft', 'market_gap', doc, out=d / 'market_gap.json')
    return doc


def test_index_lists_known_files_only(tmp_path):
    d = tmp_path / 'pub'
    doc = _gap_file(tmp_path, d)
    (d / 'secret_dump.json').write_text('{"x": 1}', encoding='utf-8')     # an unknown name is never listed
    idx = index.market_index('craft', d)
    assert [f['name'] for f in idx['files']] == ['market_gap']
    f = idx['files'][0]
    assert f['file'] == 'market_gap.json' and f['publishable'] is False and f['generated_at'] == doc['method']['generated_at']


def test_index_rejects_invalid_or_foreign_file(tmp_path):
    d = tmp_path / 'pub'
    d.mkdir()
    (d / 'market_gap.json').write_text('{"schema_version": 1}', encoding='utf-8')
    with pytest.raises(Exception):
        index.market_index('craft', d)
    doc = _gap_file(tmp_path, d)
    with pytest.raises(common.MarketDataError):
        index.market_index('other', d)


def test_cli_writes_index(tmp_path, capsys):
    d = tmp_path / 'pub'
    _gap_file(tmp_path, d)
    assert index.main(['craft', '--dir', str(d)]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) <= 3
    raw = (d / 'index.json').read_bytes()
    assert b'\r\n' not in raw and json.loads(raw)['files'][0]['name'] == 'market_gap'


def test_empty_market_dir(tmp_path):
    assert index.market_index('craft', tmp_path / 'none')['files'] == []
