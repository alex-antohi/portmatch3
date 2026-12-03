"""Unit scripts of the JS levers beads uses (site_ux: verdict labels and aggregation; search_norm). Each script runs as a Node child;
exit code 0 = all cases pass. PM_LEVERS points at portmatch/engine/levers."""
import subprocess
from pathlib import Path

import pytest

from conftest import needs_node, utf8_env

JS = Path(__file__).resolve().parent / 'js'


@needs_node
@pytest.mark.parametrize('name', sorted(p.name for p in JS.glob('*.js')))
def test_script(name):
    r = subprocess.run(['node', str(JS / name)], cwd=str(JS), capture_output=True, text=True, encoding='utf-8', errors='replace', env=utf8_env())
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
