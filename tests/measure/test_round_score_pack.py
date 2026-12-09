"""round_score finds the round store of a market through the packs (no beads-only table in the code)."""
import json

from portmatch import paths
from portmatch.measure import round_score


def test_known_markets():
    assert round_score.pack_of('beads') == 'craft'      # knowledge/craft/rounds.json names the market «beads»
    assert round_score.pack_of('craft') == 'craft'
    assert round_score.pack_of('network') == 'network'
    assert not hasattr(round_score, 'MARKET_PACK')


def test_market_named_in_a_round_store(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, 'KNOWLEDGE', tmp_path)
    (tmp_path / 'foo' / 'pack').mkdir(parents=True)
    (tmp_path / 'foo' / 'rounds.json').write_text(json.dumps({'market': 'bar', 'rounds': []}), encoding='utf-8')
    assert round_score.pack_of('bar') == 'foo'
    assert round_score.store_path('bar') == tmp_path / 'foo' / 'rounds.json'
    assert round_score.pack_of('new') == 'new'
