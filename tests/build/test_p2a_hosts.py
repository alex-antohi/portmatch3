"""P2a (decision 4): reference hosts come from knowledge/<market>/hosts.json, never from shops/<id>/golden."""
import json
import os
from pathlib import Path

import pytest

from portmatch import paths
from portmatch.review import review_queue

def _real_craft_shops():
    root = Path(os.environ.get('PORTMATCH_REAL_DATA') or paths.DATA) / 'shops'
    out = []
    for d in sorted(root.glob('*')) if root.is_dir() else []:
        if (d / 'golden').is_dir() and (d / 'shop.json').is_file() and json.loads((d / 'shop.json').read_text(encoding='utf-8')).get('pack') == 'craft':
            out.append(d.name)
    return out or ['none']


@pytest.mark.real
@pytest.mark.parametrize('shop', _real_craft_shops())
def test_knowledge_hosts_equal_the_held_out_hosts(shop):
    """knowledge/craft/hosts.json holds the same reference hosts as the held-out sets of the real craft shops"""
    g = Path(os.environ.get('PORTMATCH_REAL_DATA') or paths.DATA) / 'shops' / shop / 'golden'
    held = {}
    for f in ('golden.json', 'holdout.json'):
        if (g / f).exists():
            for k, v in (json.loads((g / f).read_text(encoding='utf-8')).get('hosts') or {}).items():
                held.setdefault(k, v)
    know = json.loads((paths.KNOWLEDGE / 'craft' / 'hosts.json').read_text(encoding='utf-8'))['hosts']
    assert held and held == know


def test_reference_hosts_from_knowledge_without_any_golden_folder(tmp_path):
    (tmp_path / 'pack_used.json').write_text(json.dumps({'domain': 'craft'}), encoding='utf-8')
    know = json.loads((paths.KNOWLEDGE / 'craft' / 'hosts.json').read_text(encoding='utf-8'))['hosts']
    assert not (tmp_path / 'golden').exists()
    assert review_queue.reference_hosts(tmp_path) == know
    assert review_queue.market_hosts(tmp_path) and len(review_queue.market_hosts(tmp_path)) <= len(know)


def test_a_golden_folder_in_the_build_dir_is_ignored(tmp_path):
    (tmp_path / 'pack_used.json').write_text(json.dumps({'domain': 'craft'}), encoding='utf-8')
    (tmp_path / 'golden').mkdir()
    (tmp_path / 'golden' / 'holdout.json').write_text(json.dumps({'hosts': {'EXTRA': {'x': 1}}}), encoding='utf-8')
    assert 'EXTRA' not in review_queue.reference_hosts(tmp_path)
    assert {'x': 1} not in review_queue.market_hosts(tmp_path)


def test_no_pack_no_hosts(tmp_path):
    assert review_queue.reference_hosts(tmp_path) == {}


def test_build_sources_never_read_golden():
    for rel in ('portmatch/build/export_data.py', 'portmatch/__main__.py'):
        src = (paths.ROOT / rel).read_text(encoding='utf-8')
        assert "'golden'" not in src and '"golden"' not in src, rel
    src = (paths.ROOT / 'portmatch/review/review_queue.py').read_text(encoding='utf-8')
    assert "'golden'" not in src and '"golden"' not in src
