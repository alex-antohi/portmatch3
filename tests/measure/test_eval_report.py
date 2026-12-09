"""Eval report: precision / recall of the engine on the held-out sets, offline on the invented fixture shops."""
import os
import subprocess
import sys

from portmatch import paths
from portmatch.measure import eval_report


def row(expect, lvl):
    return {'expect': expect, 'lvl': lvl}


def test_counts_precision_recall_inputs():
    rows = [row(['fits'], 'fits'), row(['fits', 'warn'], 'warn'),      # fit cases allowed: 2 TP
            row(['fits'], 'block'), row(['fits'], 'unknown'),          # lost fits: 2 FN
            row(['block'], 'block'), row(['block'], 'fits'),           # 1 TN, 1 false allow
            row(['block', 'unknown'], 'fits'),                         # mixed: not counted
            {'expect': ['block'], 'err': 'product not found'}]        # not on the shop: counts as not allowed
    assert eval_report.counts(rows) == (2, 1, 2, 2)


def test_table_has_a_total_row_and_handles_zero():
    md = eval_report.table([('a', 3, 3, 2, 0, 1, 0), ('b', 1, 1, 0, 0, 1, 0)])
    assert '| a | 3 | 3 | 100.0% | 66.7% | 0 | 1 |' in md
    assert '| b | 1 | 1 | n/a | 0.0% | 0 | 1 |' in md
    assert md.splitlines()[-1].startswith('| **all** | **4** | **4** | **100.0%** | **50.0%**')


def test_eval_report_runs_offline_and_writes_the_summary(tmp_path):
    out = tmp_path / 'summary.md'
    env = dict(os.environ, PYTHONUTF8='1', PYTHONPATH=str(paths.ROOT), ANTHROPIC_API_KEY='sk-invalid-offline-test', PORTMATCH2_DATA=str(tmp_path / 'none'))
    r = subprocess.run([sys.executable, '-m', 'portmatch.measure.eval_report', '--out', str(out)], cwd=str(paths.ROOT), env=env, capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stdout + r.stderr
    md = out.read_text(encoding='utf-8')
    assert md == r.stdout.strip() + '\n' or md.strip() == r.stdout.strip()
    assert '| craft1 |' in md and '| net3 |' in md and '| **all** | **21** | **21** |' in md
    assert not (tmp_path / 'none').exists()
