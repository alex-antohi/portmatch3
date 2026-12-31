"""A build copies the stored AI maps of the shop into the build folder. An answer that was imported into the build after the last save to
shops/<id>/ai must win over the older stored one: the flow builds again right after the import."""
import json

import pytest

from portmatch.build import run_auto


def _w(p, at, answer):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({'format': 1, 'by': {'agent': {'at': at, 'answer': answer}}, 'promote': []}), encoding='utf-8')


@pytest.mark.parametrize('name', ['category_map.json', 'key_map.json'])
@pytest.mark.parametrize('stored_at, build_at, want', [
    ('2026-01-01T10:00:00', '2026-01-02T10:00:00', 'build'),    # imported after the last save
    ('2026-01-03T10:00:00', '2026-01-02T10:00:00', 'stored'),   # an old build folder
    ('2026-01-02T10:00:00', '2026-01-02T10:00:00', 'stored'),
    ('2026-01-02T10:00:00', None, 'stored'),                    # no date in the build: the stored one, as before
])
def test_the_newer_map_wins(tmp_path, monkeypatch, name, stored_at, build_at, want):
    monkeypatch.setattr(run_auto.paths, 'shop_dir', lambda i: tmp_path / 'shops' / i)
    _w(tmp_path / 'shops' / 's1' / 'ai' / name, stored_at, 'stored')
    _w(tmp_path / 'out' / 'data' / name, build_at, 'build')
    run_auto.stage_ai_answers('s1', tmp_path / 'out')
    got = json.loads((tmp_path / 'out' / 'data' / name).read_text(encoding='utf-8'))
    assert got['by']['agent']['answer'] == want
