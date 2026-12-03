"""audit_site on a copy of the cached build of an invented shop (fixture shop_build): exit 0, it writes audit.json and AUDIT.md,
and two runs give the same output (no timestamps)."""
import os
import subprocess
import sys

import pytest

from portmatch import paths


def _env():
    return dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT))


@pytest.mark.parametrize('shop', [pytest.param(s, marks=pytest.mark.xdist_group(s)) for s in ('craft1', 'net1')])
def test_audit_runs_and_is_stable(shop, tmp_path, shop_build, copy_build):
    src = shop_build(shop)
    names = [p.name for p in src.iterdir() if not p.name.startswith('ai_') and p.name != 'golden']
    d = copy_build(shop, tmp_path, names)
    outs = []
    for _ in range(2):
        r = subprocess.run([sys.executable, '-m', 'portmatch.review.audit_site', str(d)], capture_output=True, text=True, encoding='utf-8', env=_env(), cwd=str(paths.ROOT))
        assert r.returncode == 0, r.stderr[-1500:]
        outs.append((r.stdout, (d / 'audit.json').read_bytes(), (d / 'AUDIT.md').read_bytes()))
    assert outs[0] == outs[1]
