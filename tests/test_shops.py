"""shops/<id>/shop.json: every shop record is valid (schema/shop.schema.json), has a structured crawl date and a one-line note.
Fast level: the invented shops. `-m real`: the shops of the data folder."""
import json

import jsonschema
import pytest

from portmatch import paths
from portmatch.market import gap

SCHEMA = json.loads((paths.SCHEMA / 'shop.schema.json').read_text(encoding='utf-8'))
SHOPS = sorted(d.name for d in paths.SHOPS.iterdir() if (d / 'shop.json').is_file()) if paths.SHOPS.is_dir() else []


def test_there_are_shops_to_check():
    assert SHOPS, 'no shop.json in %s' % paths.SHOPS


@pytest.mark.parametrize('shop', SHOPS)
def test_shop_json_valid(shop):
    d = json.loads((paths.SHOPS / shop / 'shop.json').read_text(encoding='utf-8'))
    jsonschema.validate(d, SCHEMA)
    assert gap.crawl_date(d) == d['crawled']   # the market data reads the structured field


@pytest.mark.parametrize('shop', SHOPS)
def test_invented_shops_use_a_test_domain(shop):
    d = json.loads((paths.SHOPS / shop / 'shop.json').read_text(encoding='utf-8'))
    if str(paths.DATA).startswith(str(paths.ROOT)) or 'portmatch-test-' in str(paths.DATA):
        assert d['domain'].endswith('.example.test'), d['domain']
