"""Run a module offline on the invented fixture shops (tests/fixtures/shops): no data folder, no API key, no network.

`reexec(module, args, shops)` copies the fixture shops into a temp data folder, points every PORTMATCH2_* path to temp folders, drops the
ANTHROPIC_* variables and runs `python -m <module> args` there with INNER set. The module checks `inner()` and does its work in that child,
because portmatch.paths reads the environment when it is first imported. The repo and the real data folder are not touched."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

INNER = 'PORTMATCH_OFFLINE_INNER'
ROOT = Path(os.environ.get('PORTMATCH2_ROOT') or Path(__file__).resolve().parents[1])
FIXTURES = ROOT / 'tests' / 'fixtures' / 'shops'


def inner():
    return bool(os.environ.get(INNER))


def reexec(module, args=(), shops=None):
    """run `python -m module args` offline on the fixture shops (all of them when `shops` is None); returns the exit code"""
    names = list(shops) if shops else sorted(d.name for d in FIXTURES.iterdir() if d.is_dir()) if FIXTURES.is_dir() else []
    if not names or not all((FIXTURES / n).is_dir() for n in names):
        print('offline: the fixture shops are missing: %s' % FIXTURES)
        return 1
    tmp = Path(tempfile.mkdtemp(prefix='portmatch-offline-'))
    try:
        (tmp / 'data' / 'shops').mkdir(parents=True)
        for n in names:
            shutil.copytree(FIXTURES / n, tmp / 'data' / 'shops' / n)
        env = {k: v for k, v in os.environ.items() if not k.startswith('ANTHROPIC_')}
        env.update({INNER: '1', 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8', 'PORTMATCH2_DATA': str(tmp / 'data'), 'PORTMATCH2_BUILD': str(tmp / 'build'),
                    'PORTMATCH2_STORE': str(tmp / 'store'), 'PORTMATCH2_CACHE': str(tmp / 'cache'), 'PORTMATCH2_PUBLIC': str(tmp / 'public')})
        return subprocess.run([sys.executable, '-m', module, *args], env=env, cwd=str(ROOT)).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
