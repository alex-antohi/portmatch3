"""`python -m portmatch demo`: the whole pipeline on the invented shop craft1, offline (saved AI answers, no key, no data folder)."""
import os
import subprocess
import sys

from portmatch import paths


def run_demo(tmp_path, *args):
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT),
               ANTHROPIC_API_KEY='sk-invalid-offline-test',          # the demo must drop it and never call the API
               PORTMATCH2_DATA=str(tmp_path / 'no-data-folder'))     # no data folder at all
    return subprocess.run([sys.executable, '-m', 'portmatch', 'demo', *args], cwd=str(paths.ROOT), env=env, capture_output=True, text=True, encoding='utf-8')


def test_demo_prints_fits_and_gaps_without_key_or_data(tmp_path):
    r = run_demo(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    lines = r.stdout.strip().splitlines()
    assert len(lines) <= 10, r.stdout
    assert 'craft1' in lines[0] and 'no network' in lines[0]
    assert '1 fits, 2 warn, 3 block' in r.stdout                  # the verdicts of the held-out host on the invented shop
    assert any(l.strip().startswith('fits') for l in lines) and any(l.strip().startswith('block') for l in lines)
    assert 'gaps: 9 rows' in r.stdout
    assert not (tmp_path / 'no-data-folder').exists()


def test_demo_full_lists_every_gap_row(tmp_path):
    r = run_demo(tmp_path, '--full')
    assert r.returncode == 0, r.stdout + r.stderr
    gap_rows = [l for l in r.stdout.splitlines() if ' missing on ' in l]
    assert len(gap_rows) == 9
