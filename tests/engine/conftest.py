"""Shared helpers of the engine tests. Child processes run with UTF-8 (v1 class G7)."""
import os
import shutil
from pathlib import Path

import pytest

from portmatch import paths

ENGINE = Path(__file__).resolve().parents[2] / 'portmatch' / 'engine'
HAVE_NODE = shutil.which('node') is not None


def utf8_env():
    env = dict(os.environ)
    env['PYTHONUTF8'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PM_LEVERS'] = str(ENGINE / 'levers')
    return env


needs_node = pytest.mark.skipif(not HAVE_NODE, reason='node is not installed')
