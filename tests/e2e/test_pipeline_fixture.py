"""One fast end-to-end run on an invented shop (craft1): build -> export -> review queue -> held-out run -> score.
Each step is a child process, as the CLIs run. No real shop data."""
import json
import os
import subprocess
import sys

import jsonschema

from portmatch import paths


def run(env, *args):
    r = subprocess.run([sys.executable, '-m', *args], cwd=str(paths.ROOT), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, '%s: exit %s\n%s%s' % (' '.join(args[:2]), r.returncode, r.stdout[-600:], r.stderr[-1200:])
    assert len(r.stdout.strip().splitlines()) <= 10, args   # a CLI prints a short summary
    return r.stdout


def test_build_export_queue_score_on_an_invented_shop(tmp_path):
    shop = 'craft1'
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT), PORTMATCH2_BUILD=str(tmp_path))
    b = tmp_path / shop
    run(env, 'portmatch', 'build', shop)
    assert (b / 'data_site.json').is_file() and (b / 'pack_used.json').is_file()
    run(env, 'portmatch.build.export_data', str(b))
    products = json.loads((b / 'data' / 'products.json').read_text(encoding='utf-8'))['products']
    assert len(products) == 27 and sum(1 for p in products if p['role'] not in (None, 'uncertain')) >= 20
    run(env, 'portmatch.review.review_queue', str(b))
    q = json.loads((b / 'review_queue.json').read_text(encoding='utf-8'))
    jsonschema.validate(q, json.loads((paths.SCHEMA / 'review_queue.schema.json').read_text(encoding='utf-8')))
    assert q['summary']['open'] > 0   # the invented shop has values nobody wrote: the owner is asked
    (b / 'golden').mkdir(exist_ok=True)
    out = run(env, 'portmatch.measure.golden', str(b), str(paths.shop_dir(shop) / 'golden' / 'holdout.json'), '--out', str(b / 'golden' / 'holdout_result.json'))
    res = json.loads((b / 'golden' / 'holdout_result.json').read_text(encoding='utf-8'))
    assert res['cases'] >= 3 and res['correct'] == res['cases'] and res['false_allows'] == 0, out
    run(env, 'portmatch.measure.score_data', str(b))
    score = json.loads((b / 'data' / 'score.json').read_text(encoding='utf-8'))
    assert score['ours']['false_allows'] == 0 and score['ours']['score'] > 0
