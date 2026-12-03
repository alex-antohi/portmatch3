"""run_auto: a shop without a pack (or with an unknown pack) stops loudly; v2 never guesses a pack.
Runs on 3 rows (the first 3 raw rows of the invented shop craft1), not the whole shop: the meaning is the same and the test is fast."""
import json

import pytest

from portmatch import paths
from portmatch.build import run_auto


@pytest.fixture
def raw3(tmp_path):
    sd = paths.shop_dir('craft1')
    if not (sd / 'raw' / 'products.jsonl').is_file():
        pytest.skip('no raw')
    raw = tmp_path / 'raw'
    raw.mkdir()
    lines = (sd / 'raw' / 'products.jsonl').read_text(encoding='utf-8').splitlines()[:3]
    assert len(lines) == 3
    (raw / 'products.jsonl').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return raw, json.loads((sd / 'shop.json').read_text(encoding='utf-8'))


def test_missing_pack_is_loud(tmp_path, raw3):
    raw, shop = raw3
    with pytest.raises(SystemExit) as e:
        run_auto.run(raw, tmp_path / 'o', None, False, shop={k: v for k, v in shop.items() if k != 'pack'})
    assert e.value.code == 2
    with pytest.raises(SystemExit) as e:
        run_auto.run(raw, tmp_path / 'o2', 'nope', False, shop=shop)
    assert e.value.code == 2
