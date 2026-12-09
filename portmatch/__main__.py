"""python -m portmatch build <shop> | next <shop> | status <shop>   (thin CLI)"""
import argparse
import shutil
import sys
from pathlib import Path

from portmatch import paths
from portmatch.build import run_auto
from portmatch.build.common import AutoError, jload


def build(shop_id, pack=None, allow_missing_img=False):
    """raw from shops/<id>/raw, shop.json from shops/<id>/shop.json (its "pack" names the pack), output in store/shops/<id>"""
    sd = paths.shop_dir(shop_id)
    if not (sd / 'raw').is_dir():
        raise AutoError('no raw rows: %s' % (sd / 'raw'))
    shop = jload(sd / 'shop.json', {})
    out = paths.build_dir(shop_id)
    done = run_auto.stage_ai_answers(shop_id, out)
    # decision 4: only raw/ and the AI answers are staged; the build never sees golden/.
    shutil.copytree(sd / 'raw', Path(out) / 'raw', dirs_exist_ok=True); done.append('raw/')
    code = run_auto.run(sd / 'raw', out, pack or shop.get('pack'), allow_missing_img or bool(shop.get('allow_missing_img')), shop=shop)
    return code, out, done


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ('next', 'status'):   # the enrich flow (docs/FLOW.md) has its own CLI
        from portmatch.flow import cli
        return cli.main(argv)
    if argv and argv[0] == 'demo':   # the offline demo on the invented shop craft1
        from portmatch import demo
        return demo.main(argv[1:])
    ap = argparse.ArgumentParser(prog='portmatch')
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build', help='raw rows of a shop -> store/shops/<id>')
    b.add_argument('shop'); b.add_argument('--pack'); b.add_argument('--allow-missing-img', action='store_true')
    a = ap.parse_args(argv)
    code, out, done = build(a.shop, a.pack, a.allow_missing_img)
    print('build %s: exit %s; AI answers staged: %s; report %s' % (a.shop, code, ', '.join(done) or 'none', Path(out) / 'auto_report.md'))
    return code


if __name__ == '__main__':
    sys.exit(main())
