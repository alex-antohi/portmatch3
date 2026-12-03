"""No shop data in git (AGENTS.md): no shops/ or public/ folder in the repo, and no file of the repo names a shop domain of the data folder.
The data folder is PORTMATCH_REAL_DATA / PORTMATCH2_DATA (default ../portmatch3-data); the domain check is skipped when it has no shop.json."""
import json
import os
from pathlib import Path

import pytest

from portmatch import paths

SKIP_DIRS = {'.venv', 'store', '.git', 'node_modules', '__pycache__', '.pytest_cache'}
TEXT_SUFFIXES = {'.py', '.md', '.json', '.jsonl', '.js', '.toml', '.txt', '.html', '.css', '.yml', '.yaml', '.cfg', '.ini', '.xml', '.csv', ''}


def repo_files():
    for dp, dns, fns in os.walk(paths.ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            p = Path(dp, fn)
            if p.suffix.lower() in TEXT_SUFFIXES:
                yield p


def real_domains():
    root = Path(os.environ['PORTMATCH_REAL_DATA']) / 'shops'
    out = set()
    for f in sorted(root.glob('*/shop.json')) if root.is_dir() else []:
        try:
            d = json.loads(f.read_text(encoding='utf-8')).get('domain')
        except ValueError:
            continue
        if d and not d.endswith('.example.test'):
            out.add(d.lower())
    return out


def test_no_shops_or_public_folder_in_the_repo():
    found = []
    for dp, dns, _ in os.walk(paths.ROOT):
        rel = Path(dp).relative_to(paths.ROOT).parts
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for d in dns:
            if d in ('shops', 'public'):
                found.append('/'.join(rel + (d,)))
    # allowed: tests/fixtures/shops (the invented shops) and the website's own folders under site/ (not shop data)
    found = [f for f in found if f != 'tests/fixtures/shops' and not f.startswith('site/')]
    assert not found, found


def test_no_shop_domain_in_any_file():
    domains = real_domains()
    if not domains:
        pytest.skip('no shop.json in the data folder %s: nothing to compare with' % os.environ['PORTMATCH_REAL_DATA'])
    hits = []
    for p in repo_files():
        try:
            text = p.read_text(encoding='utf-8', errors='ignore').lower()
        except OSError:
            continue
        for d in domains:
            if d in text:
                hits.append('%s: %s' % (p.relative_to(paths.ROOT).as_posix(), d))
    assert not hits, hits[:20]


def test_the_invented_shops_use_test_domains():
    for f in sorted((paths.ROOT / 'tests' / 'fixtures' / 'shops').glob('*/shop.json')):
        assert json.loads(f.read_text(encoding='utf-8'))['domain'].endswith('.example.test'), f
