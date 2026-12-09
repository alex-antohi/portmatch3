"""Held-out gate: a build of a shop is measured on the held-out set of that shop (shops/<id>/golden/holdout.json).

Hard: 0 false allows (a block the engine turns into «fits»). Lost cases (a case that is not right) are reported; on the invented shops the
cases are written by hand to be right, so none may be lost. On a real shop a few lost cases are fine (AGENTS.md): only false allows fail.

fast  : the 6 invented shops (tests/fixtures/shops), from the build cache (fixture shop_build).
real  : every shop of the real data folder; `pytest -m real tests/e2e`.
"""
import json
import os
from pathlib import Path

import pytest

from portmatch.build.cache import SETS

ALL_SHOPS = ('craft1', 'craft2', 'craft3', 'net1', 'net2', 'net3')


def gate(b, set_names=None):
    """{set: {cases, correct, false_allows, lost: {case id: result}}} for every held-out result file of the build folder `b`"""
    out = {}
    for name, fname in SETS:
        f = Path(b) / 'golden' / fname
        if not f.is_file():
            continue
        res = json.loads(f.read_text(encoding='utf-8'))
        out[name] = {'cases': res['cases'], 'correct': res['correct'], 'false_allows': res['false_allows'],
                     'lost': {r['id']: r['result'] for r in res['rows'] if r['result'] != 'ok'}}
    return out


def test_gate_reads_a_result_file(tmp_path):
    (tmp_path / 'golden').mkdir()
    rows = [{'id': 'h01', 'result': 'ok'}, {'id': 'h02', 'result': 'false allow'}, {'id': 'h03', 'result': 'missing'}]
    (tmp_path / 'golden' / 'holdout_result.json').write_text(json.dumps({'cases': 3, 'correct': 1, 'false_allows': 1, 'rows': rows}), encoding='utf-8')
    assert gate(tmp_path) == {'holdout': {'cases': 3, 'correct': 1, 'false_allows': 1, 'lost': {'h02': 'false allow', 'h03': 'missing'}}}


@pytest.mark.parametrize('shop', [pytest.param(s, marks=pytest.mark.xdist_group(s)) for s in ALL_SHOPS])
def test_invented_shop_meets_the_gate(shop, shop_build):
    g = gate(shop_build(shop))
    assert 'holdout' in g and g['holdout']['cases'] >= 3, (shop, g)
    for name, r in g.items():
        assert r['false_allows'] == 0, (shop, name, 'false allows')
        assert not r['lost'], (shop, name, 'lost cases', r['lost'])


def _real_shops():
    root = Path(os.environ['PORTMATCH_REAL_DATA']) / 'shops'
    return sorted(d.name for d in root.iterdir() if (d / 'golden').is_dir()) if root.is_dir() else []


@pytest.mark.real
@pytest.mark.parametrize('shop', [pytest.param(s, marks=pytest.mark.xdist_group(s)) for s in _real_shops() or ['none']])
def test_real_shop_has_no_false_allow(shop, shop_build):
    for name, r in gate(shop_build(shop)).items():
        assert r['false_allows'] == 0, (shop, name, 'false allows')
        if r['lost']:
            print('%s %s: %d of %d cases lost: %s' % (shop, name, len(r['lost']), r['cases'], r['lost']))
