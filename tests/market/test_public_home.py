"""Public aggregates live in public/<market>/ (git); write_public keeps a file byte-equal when only the stamp fields changed."""
import json

from portmatch import paths
from portmatch.market import common, gap, index

from test_index import _gap_file


def _doc(tmp_path):
    d = tmp_path / 'pub'
    return d, _gap_file(tmp_path, d)


def test_default_out_is_public_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, 'PUBLIC', tmp_path / 'P')
    _, doc = _doc(tmp_path)
    p = common.write_public('craft', 'market_gap', doc)
    assert p == tmp_path / 'P' / 'craft' / 'market_gap.json' and p.is_file()


def test_unchanged_content_leaves_file_byte_equal(tmp_path):
    d, doc = _doc(tmp_path)
    p = d / 'market_gap.json'
    before = p.read_bytes()
    doc2 = json.loads(json.dumps(doc))
    doc2['method']['generated_at'] = '2099-01-01T00:00:00Z'
    doc2['method']['build_commit'] = 'zzzzzzz'
    common.write_public('craft', 'market_gap', doc2, out=p)
    assert p.read_bytes() == before


def test_changed_content_rewrites_file(tmp_path):
    d, doc = _doc(tmp_path)
    p = d / 'market_gap.json'
    doc2 = json.loads(json.dumps(doc))
    doc2['method']['generated_at'] = '2099-01-01T00:00:00Z'
    doc2['reason'] = 'changed reason'
    common.write_public('craft', 'market_gap', doc2, out=p)
    assert json.loads(p.read_text(encoding='utf-8'))['reason'] == 'changed reason'
    assert json.loads(p.read_text(encoding='utf-8'))['method']['generated_at'] == '2099-01-01T00:00:00Z'


def test_index_default_dir_is_public_dir(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(paths, 'PUBLIC', tmp_path / 'P')
    _gap_file(tmp_path, tmp_path / 'P' / 'craft')
    assert index.main(['craft']) == 0
    assert (tmp_path / 'P' / 'craft' / 'index.json').is_file()


def test_gap_cli_default_out_is_public_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, 'PUBLIC', tmp_path / 'P')
    _, doc = _doc(tmp_path)
    doc = json.loads(json.dumps(doc))
    doc['publishable'] = True
    doc['reason'] = None
    doc['headline'] = {'missing_pct': 1.0, 'pairs_total': 1, 'ports_listed': 1}
    monkeypatch.setattr(gap, 'market_gap', lambda market: doc)
    monkeypatch.setattr(common, 'validate', lambda d, n: None)
    assert gap.main(['craft']) == 0
    assert (tmp_path / 'P' / 'craft' / 'market_gap.json').is_file()
