"""python -m portmatch demo [--full]: the whole pipeline on the invented shop craft1, offline.

Runs the build (fact rows -> products), the export and the review queue, then the JS fit engine for the test host of the held-out set,
and the gap report. The AI answers are the saved ones of the fixture (tests/fixtures/shops/craft1/ai): no API key, no network.
Everything is written to a temp folder; the repo and the data folder are not touched. Needs Node.js for the fit engine.
Prints at most 10 lines; `--full` prints every fit and every gap row.
"""
import argparse
import json
import sys

from portmatch import offline

SHOP = 'craft1'
ORDER = ('fits', 'warn', 'block', 'unknown')


def fixture_dir():
    return offline.FIXTURES / SHOP


def host_of(fixture):
    """the first reference host of the held-out set: (name, {slot: value})"""
    g = json.loads((fixture / 'golden' / 'holdout.json').read_text(encoding='utf-8'))
    name, slots = next(iter(g['hosts'].items()))
    return name, slots


def short(s, n):
    s = ' '.join(str(s or '').split())
    return s if len(s) <= n else s[:n - 1] + '…'


def run_inner(full):
    """runs inside the child process, where the environment already points to the temp folders"""
    from portmatch.build.cache import cached_build
    from portmatch.engine import run
    from portmatch.report import owner
    build = cached_build(SHOP)
    P = json.loads((build / 'data_site.json').read_text(encoding='utf-8')).get('P') or []
    name, slots = host_of(fixture_dir())
    results = run.evaluate(build / 'data' / 'engine.js', [{'u': p['u'], 'host': slots} for p in P])
    by = {k: [r for r in results if r.get('lvl') == k] for k in ORDER}
    report = owner.build_report(SHOP, build)
    gaps = report['gaps']
    host = ', '.join('%s %s' % (k, v) for k, v in slots.items())
    L = ['portmatch demo: invented shop %s, %d products (saved AI answers, no network, no API key)' % (SHOP, len(P)),
         'host "%s" (%s): %s' % (name, host, ', '.join('%d %s' % (len(by[k]), k) for k in ORDER))]
    for k in ORDER[:3]:
        for r in (by[k] if full else by[k][:1]):
            L.append('  %-5s %s | %s' % (k, short(r.get('t'), 52), short(r.get('msg'), 100)))
    miss = sum(g['missing'] for g in gaps)
    L.append('gaps: %d rows, %d missing values that the shop must fill (unknown stays unknown, nothing is guessed)' % (len(gaps), miss))
    for g in (gaps if full else gaps[:2]):
        L.append('  %-14s %-18s missing on %d of %d products' % (g['role'], g['port'], g['missing'], g['of']))
    if not full:
        L.append('more: python -m portmatch demo --full')
    print('\n'.join(L))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='portmatch demo', description=__doc__.split('\n')[0])
    ap.add_argument('--full', action='store_true', help='print every fit and every gap row')
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if offline.inner():
        return run_inner(a.full)
    return offline.reexec('portmatch.demo', ['--full'] if a.full else [], [SHOP])


if __name__ == '__main__':
    sys.exit(main())
