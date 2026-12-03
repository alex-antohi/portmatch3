"""python -m portmatch.flow.cli next <shop> [--fixed "note"] [--restart]   |   status <shop>
Thin CLI over portmatch/flow/enrich.py. Prints at most ~10 lines. Exit code: 0 done or status, 2 = stopped and waiting for someone."""
import argparse
import sys

from portmatch.flow import enrich


def main(argv=None):
    ap = argparse.ArgumentParser(prog='portmatch next')
    sub = ap.add_subparsers(dest='cmd', required=True)
    n = sub.add_parser('next', help='run the enrich steps of a shop until a STOP or done')
    n.add_argument('shop')
    n.add_argument('--fixed', help='at the iterate STOP: what the person changed; starts the next iteration')
    n.add_argument('--restart', action='store_true', help='forget the state and start again')
    n.add_argument('--ai-later', action='store_true', help='go on although AI questions are open; they stay missing values in the review queue')
    s = sub.add_parser('status', help='print the state of a shop')
    s.add_argument('shop')
    a = ap.parse_args(argv)
    f = enrich.Flow(a.shop)
    if a.cmd == 'status':
        print('\n'.join(f.report(9) + ['  history: %d steps; file %s' % (len(f.st['history']), enrich.state_path(a.shop))]))
        return 0
    st = f.next(fixed=a.fixed, restart=a.restart, ai_later=a.ai_later)
    print('\n'.join(f.report()))
    return 2 if st['stops'] else 0


if __name__ == '__main__':
    sys.exit(main())
