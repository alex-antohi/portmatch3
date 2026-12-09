#!/usr/bin/env python3
"""Eval report: precision and recall of the fit engine on the held-out golden sets, as a Markdown table. Offline.

  python -m portmatch.measure.eval_report [--out FILE]

Runs on the invented fixture shops (tests/fixtures/shops/*/golden/holdout.json), never on shop data: no data folder, no API key, no network
(the AI answers are the saved ones of each fixture). Every shop is built, then its held-out cases run through the shared engine in Node.
A case is a *fit case* when it accepts only fits/warn, and a *block case* when it accepts only block (mixed cases are not counted).
The engine *allows* when it says fits or warn.
  precision = fit cases allowed / all counted cases allowed   (a false allow = a block case the engine allowed; must be 0)
  recall    = fit cases allowed / all fit cases               (a lost fit = a fit case the engine blocked or called unknown)
"""
import argparse
import sys

from portmatch import offline

ALLOW = ('fits', 'warn')


def counts(rows):
    """TP / FP / FN / TN of the result rows of `golden.score` (each has `expect` and `lvl`; a row without `lvl` was not found on the shop)"""
    tp = fp = fn = tn = 0
    for r in rows:
        exp = set(r['expect']); allowed = r.get('lvl') in ALLOW
        if exp <= set(ALLOW):
            tp += allowed; fn += not allowed
        elif exp == {'block'}:
            fp += allowed; tn += not allowed
    return tp, fp, fn, tn


def _pct(a, b):
    return '%.1f%%' % (100.0 * a / b) if b else 'n/a'


def table(per_shop):
    """Markdown table from [(shop, cases, correct, tp, fp, fn, tn)] plus a total row"""
    head = ['| shop | cases | correct | precision | recall | false allows | lost fits |', '|---|---:|---:|---:|---:|---:|---:|']
    tot = [0] * 6
    L = []
    for shop, n, ok, tp, fp, fn, tn in per_shop:
        L.append('| %s | %d | %d | %s | %s | %d | %d |' % (shop, n, ok, _pct(tp, tp + fp), _pct(tp, tp + fn), fp, fn))
        tot = [a + b for a, b in zip(tot, (n, ok, tp, fp, fn, tn))]
    n, ok, tp, fp, fn, tn = tot
    L.append('| **all** | **%d** | **%d** | **%s** | **%s** | **%d** | **%d** |' % (n, ok, _pct(tp, tp + fp), _pct(tp, tp + fn), fp, fn))
    return '\n'.join(head + L) + '\n'


def run_inner(out=None):
    from portmatch import paths
    from portmatch.build.cache import cached_build
    from portmatch.measure import golden
    per = []
    for d in sorted(paths.SHOPS.iterdir()):
        g = d / 'golden' / 'holdout.json'
        if not g.is_file():
            continue
        o = golden.run_data(cached_build(d.name), g)
        per.append((d.name, o['cases'], o['correct']) + counts(o['rows']))
    md = '### Held-out eval (invented fixture shops)\n\n' + table(per)
    print(md)
    if out:
        with open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(md)
    return 1 if any(p[4] for p in per) else 0   # a false allow fails the run


def main(argv=None):
    ap = argparse.ArgumentParser(prog='portmatch.measure.eval_report', description=__doc__.split('\n')[0])
    ap.add_argument('--out', help='also write the Markdown to this file (for $GITHUB_STEP_SUMMARY)')
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if offline.inner():
        return run_inner(a.out)
    return offline.reexec('portmatch.measure.eval_report', ['--out', a.out] if a.out else [])


if __name__ == '__main__':
    sys.exit(main())
