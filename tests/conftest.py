"""Shared setup for the tests.

Two levels (AGENTS.md):
  fast (default)  `pytest -q tests`: runs on invented shops (tests/fixtures/shops, `*.example.test`). PORTMATCH2_DATA points to a temp
                  copy of that folder, so a test may write to it and no real shop data is read.
  real            `pytest -m real tests`: runs on the real shop data of the data folder (PORTMATCH2_DATA, default ../portmatch3-data).
                  When that folder has no shops, a real test is skipped with a clear reason.

This module must not import `portmatch` at the top: portmatch.paths reads the environment when it is first imported.
shop_build(shop) is the cached full build folder of a shop (read-only, safe under xdist); copy_build(shop, dest, names=None) copies it for a
test that writes."""
import os
import shutil
import tempfile
from pathlib import Path

import pytest

ROOT = Path(os.environ.get('PORTMATCH2_ROOT') or Path(__file__).resolve().parents[1])
FIXTURE_SHOPS = ROOT / 'tests' / 'fixtures' / 'shops'
CRAFT_SHOPS = ('craft1', 'craft2', 'craft3')
NETWORK_SHOPS = ('net1', 'net2', 'net3')
ALL_SHOPS = CRAFT_SHOPS + NETWORK_SHOPS
# the real data folder, as it was before this module changed the environment (an xdist worker inherits it from the controller)
REAL_DATA = Path(os.environ.get('PORTMATCH_REAL_DATA') or os.environ.get('PORTMATCH2_DATA') or ROOT.parent / 'portmatch3-data')


def _wants_real(config):
    expr = (config.getoption('markexpr', default='') or '').replace('not real', '')
    return 'real' in expr


def pytest_addoption(parser):
    pass


def pytest_configure(config):
    config.addinivalue_line('markers', 'real: runs on the real shop data of the data folder (slow); skipped when the folder has no shops')
    config.addinivalue_line('markers', 'slow: the old name of real (still in files of other tasks)')
    os.environ.setdefault('PORTMATCH_REAL_DATA', str(REAL_DATA))
    if not _wants_real(config) and not os.environ.get('PORTMATCH_TEST_TMP'):
        tmp = Path(tempfile.mkdtemp(prefix='portmatch-test-'))
        shutil.copytree(FIXTURE_SHOPS, tmp / 'data' / 'shops')
        os.environ['PORTMATCH_TEST_TMP'] = str(tmp)
        os.environ['PORTMATCH2_DATA'] = str(tmp / 'data')
        config._portmatch_tmp = tmp
    tmp = os.environ.get('PORTMATCH_TEST_TMP')
    if tmp:
        os.environ.setdefault('PORTMATCH2_BUILD', str(Path(tmp) / 'build'))
        os.environ.setdefault('PORTMATCH2_PUBLIC', str(Path(tmp) / 'public'))


def pytest_unconfigure(config):
    tmp = getattr(config, '_portmatch_tmp', None)
    if tmp:
        os.environ.pop('PORTMATCH_TEST_TMP', None)
        shutil.rmtree(tmp, ignore_errors=True)


def real_data_has_shops():
    s = REAL_DATA / 'shops'
    return s.is_dir() and any((d / 'shop.json').is_file() for d in s.iterdir() if d.is_dir())


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    has = real_data_has_shops()
    skip = pytest.mark.skip(reason='no real shop data in %s (set PORTMATCH2_DATA to the data folder)' % REAL_DATA)
    for item in items:
        if item.get_closest_marker('slow') and not item.get_closest_marker('real'):
            item.add_marker('real')   # the old marker name, still in files of other tasks
        if item.get_closest_marker('real') and not has:
            item.add_marker(skip)


@pytest.fixture(scope='session')
def shop_build(request):
    from portmatch.build import cache
    cold = False
    session = os.environ.get('PYTEST_XDIST_TESTRUNUID') or 'p%d' % os.getpid()   # the same in every xdist worker of one run
    done = {}   # one build per shop in this process (a cold run builds once per worker)

    def get(shop):
        if shop not in done:
            done[shop] = cache.cached_build(shop, cold=cold, session=session)
        return done[shop]
    return get


@pytest.fixture(scope='session')
def copy_build(shop_build):
    from portmatch.build import cache

    def copy(shop, dest, names=None):
        return cache.copy_build(shop, dest, names, src=shop_build(shop))
    return copy


@pytest.fixture(scope='session')
def fixture_shops():
    """ids of the invented shops: craft1..3, net1..3"""
    return ALL_SHOPS
