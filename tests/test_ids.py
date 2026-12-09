"""One product id function: portmatch.ids.key (v1 had four variants). Every module that makes a product id calls it."""
import ast
from pathlib import Path

import pytest

from portmatch import ids, paths
from portmatch.measure import golden


def test_key_basic():
    assert ids.key('https://Shop.ro/Cat/Slug/') == 'cat/slug'
    assert ids.key('http://shop.ro') == ''
    assert ids.key('/cat/slug') == 'cat/slug'
    assert ids.key('slug') == 'slug'
    assert ids.key(None) == '' and ids.key('') == ''


def test_key_ignores_spaces_around_the_url():
    """v1 golden.find_product trimmed a crawled URL with a space (class G25w); the one function does it for everybody."""
    assert ids.key('  https://shop.ro/cat/slug/ ') == 'cat/slug'
    assert ids.key('cat/slug ') == 'cat/slug'


def test_find_product_uses_the_same_key():
    P = [{'u': 'cat/slug', 't': 'Margele'}, {'u': 'other', 't': 'Ata'}]
    assert golden.find_product(P, 'https://shop.ro/cat/slug/ ')[0] == 'cat/slug'
    assert golden.find_product(P, 'slug')[0] == 'cat/slug'   # a bare slug
    assert golden.find_product(P, 'nothing')[1] == 'product not found'


def test_no_other_product_id_variant():
    """no module under portmatch/ defines its own key / _key / nk that strips a URL host (a product id)"""
    bad = []
    for f in sorted((paths.ROOT / 'portmatch').rglob('*.py')):
        if f.name == 'ids.py':
            continue
        src = f.read_text(encoding='utf-8')
        if 'https?://' in src and ('def key(' in src or 'def _key(' in src or 'nk = lambda' in src or 'key = lambda' in src):
            bad.append(str(f.relative_to(paths.ROOT)))
    assert not bad, bad
