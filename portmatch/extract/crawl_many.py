"""Crawl many shops at once, one process per host.

    python -m portmatch.extract.crawl_many <shop>... | --all  [--sample N | --full] [--allow-day] [--no-refresh] [--workers N]

Each shop runs `python -m portmatch.extract.crawl <shop> --oneline` in its own process. Shops of different hosts run at the
same time. Shops that share a host run one after the other, so a host never sees two requests at once (the 1 s delay,
robots.txt, Crawl-delay and every STOP rule stay inside crawl.py and fetch.py). Output: one summary line per shop (rows, requests
sent, seconds, stop reason or done: made by crawl.one_line), then one total line (shops, stopped, wall time in seconds).
Exit code: 0 when every shop ended with 0, else the highest child code (3 = a STOP, 4 = outside the night window).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from portmatch import paths
from portmatch.extract import crawl as C


def all_shops():
    """ids of the shops that have a crawl.json"""
    root = paths.SHOPS
    return sorted(p.name for p in root.iterdir() if (p / 'crawl.json').is_file()) if root.is_dir() else []


def host_groups(shops, shops_root=None):
    """{host: [shop, ...]} in the given order; a shop with an unreadable config gets the group `?<shop>`"""
    groups = {}
    for shop in shops:
        try:
            host = urllib.parse.urlsplit(C.load_config(shop, shops_root)[0]).netloc.lower()
        except ValueError:
            host = '?' + shop
        groups.setdefault(host, []).append(shop)
    return groups


def run_child(shop, extra):
    """one crawl in its own process -> (exit code, summary line)"""
    p = subprocess.run([sys.executable, '-m', 'portmatch.extract.crawl', shop, '--oneline', *extra], capture_output=True, text=True, encoding='utf-8')
    lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
    return p.returncode, (lines[-1] if lines else '%s: no output (exit %d) %s' % (shop, p.returncode, p.stderr.strip()[-120:]))


def crawl_many(shops, extra=(), runner=run_child, shops_root=None, workers=None):
    """-> [(shop, code, line)] in the order of `shops`. `runner(shop, extra) -> (code, line)` is for tests."""
    groups = host_groups(shops, shops_root)
    done = {}

    def work(group):
        for shop in group:
            done[shop] = runner(shop, list(extra))

    with ThreadPoolExecutor(max_workers=max(1, workers or len(groups))) as ex:
        list(ex.map(work, groups.values()))
    return [(s, *done[s]) for s in shops]


def total_line(results, seconds):
    """the last line: shops, how many stopped (exit other than 0), wall time"""
    bad = [s for s, code, _ in results if code]
    return 'total: %d shops, %s, %.1fs wall time' % (len(results), 'all done' if not bad else '%d with a stop or error (%s)' % (len(bad), ', '.join(bad)), seconds)


def main(argv=None, **kw):
    ap = argparse.ArgumentParser(prog='python -m portmatch.extract.crawl_many', description='Crawl many shops at once, one process per host.')
    ap.add_argument('shops', nargs='*')
    ap.add_argument('--all', action='store_true', help='every shop that has a crawl.json')
    ap.add_argument('--sample', type=int, default=None)
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--no-refresh', action='store_true')
    ap.add_argument('--allow-day', action='store_true', help='owner\'s yes only')
    ap.add_argument('--workers', type=int, default=None, help='most hosts at once (default: all)')
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    shops = all_shops() if a.all else list(dict.fromkeys(a.shops))
    if not shops or (a.all and a.shops):
        print('usage: crawl_many <shop>... | --all')
        return C.EXIT_CONFIG
    extra = []
    if a.sample is not None:
        extra += ['--sample', str(a.sample)]
    extra += [f for f, on in (('--full', a.full), ('--no-refresh', a.no_refresh), ('--allow-day', a.allow_day)) if on]
    t0 = time.monotonic()
    results = crawl_many(shops, extra, workers=a.workers, **kw)
    for _, _, line in results:
        print(line)
    worst = max(code for _, code, _ in results)
    print(total_line(results, time.monotonic() - t0))
    return worst


if __name__ == '__main__':
    sys.exit(main())
