"""K1 (docs/DATA_KEEP_DESIGN.md, Part A): the roles gate counts a miss only for no role or `uncertain`; every catalogue role counts as
decided, also one the market does not judge. round_score and the enrich flow use the one helper `packs.roles_pct`."""
import json

from portmatch import packs
from portmatch.measure import round_score


def test_roles_pct_counts_catalogue_roles():
    P = [{'r': 'bead'}, {'r': 'sequins'}, {'r': 'christmas_decor'}, {'r': 'uncertain'}, {'r': None}, {}]
    assert packs.roles_pct(P) == 50.0
    assert packs.roles_pct([]) is None
    assert not packs.role_decided('uncertain') and not packs.role_decided(None) and packs.role_decided('feather')


def test_round_score_measure_uses_the_catalogue_gate(tmp_path):
    site = tmp_path / 's1'
    (site / 'golden').mkdir(parents=True)
    (site / 'data_site.json').write_text(json.dumps({'P': [{'r': 'bead'}, {'r': 'sticker'}, {'r': 'uncertain'}, {'r': 'modelling_clay'}]}), encoding='utf-8')
    (site / 'golden' / 'r.json').write_text(json.dumps({'cases': 1, 'correct': 1, 'correct_pct': 100.0, 'false_allows': 0, 'unknown': 0, 'results': []}), encoding='utf-8')
    assert round_score.measure(site, 'golden/r.json', queue=None)['roles_pct'] == 75.0
