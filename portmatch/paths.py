"""Every path comes from here. The root is this repo, or PORTMATCH2_ROOT.
Shop data is never in the repo: it lives in the data folder (PORTMATCH2_DATA, default ../portmatch3-data)."""
import os
from pathlib import Path

ROOT = Path(os.environ.get('PORTMATCH2_ROOT') or Path(__file__).resolve().parents[1])
DATA = Path(os.environ.get('PORTMATCH2_DATA') or ROOT.parent / 'portmatch3-data')   # shop data: shops/, public/, crawl/ (not in git)

KNOWLEDGE = ROOT / 'knowledge'
SHOPS = DATA / 'shops'
SCHEMA = ROOT / 'schema'
STORE = Path(os.environ.get('PORTMATCH2_STORE') or ROOT / 'store')   # local only (not in git): builds, cache, flow state, rows
PUBLIC = Path(os.environ.get('PORTMATCH2_PUBLIC') or DATA / 'public')   # public aggregates, in the data folder
CACHE = Path(os.environ.get('PORTMATCH2_CACHE') or STORE / 'cache')     # build cache, keyed by input hashes (local only)
SCAN = Path(os.environ.get('PORTMATCH2_SCAN') or DATA / 'scan')          # feed scans of many shops: shop lists and results (data folder)


def pack_dir(market):
    return KNOWLEDGE / market / 'pack'


def evidence_dir(market):
    return KNOWLEDGE / market / 'evidence'


def shop_dir(shop):
    return SHOPS / shop


def public_dir(market):
    """public/<market>/: the market's public aggregate files (data folder). PORTMATCH2_PUBLIC moves the base."""
    return PUBLIC / market


def flow_state(shop):
    """store/flow/<shop>.json: the enrich flow state of a shop (local only). PORTMATCH2_STORE moves the base."""
    return STORE / 'flow' / ('%s.json' % shop)


def build_cache_dir(shop):
    """store/cache/build/<shop>/: cached build folders, one per input key. PORTMATCH2_CACHE moves the base."""
    return CACHE / 'build' / shop


def build_dir(shop):
    """build outputs of a shop (not in git). PORTMATCH2_BUILD moves them (tests and parallel agents use a temp folder)."""
    return Path(os.environ.get('PORTMATCH2_BUILD') or STORE / 'shops') / shop


CRAWL = Path(os.environ.get('PORTMATCH2_CRAWL') or DATA / 'crawl')   # page snapshots: not rebuildable, so kept apart


def crawl_dir(shop, crawl_id):
    """folder of one crawl of a shop: store/crawl/<shop>/<crawl_id>. PORTMATCH2_CRAWL moves the base (tests use a temp folder)."""
    return CRAWL / shop / crawl_id


ROWS = Path(os.environ.get('PORTMATCH2_ROWS') or STORE / 'rows')   # raw rows parsed from crawl snapshots (rebuildable)


def rows_path(shop):
    """default output of portmatch.extract.rows: store/rows/<shop>/products.jsonl. PORTMATCH2_ROWS moves the base."""
    return ROWS / shop / 'products.jsonl'


def facts_path(shop):
    """default output of portmatch.extract.rows --facts: store/rows/<shop>/facts.jsonl (fact rows, schema/fact_row.schema.json)"""
    return ROWS / shop / 'facts.jsonl'


def last_read_path(shop, shops_root=None):
    """shops/<shop>/last_read.json (schema/last_read.schema.json); `shops_root` replaces shops/ (tests use a temp folder)"""
    return (Path(shops_root) if shops_root else SHOPS) / shop / 'last_read.json'
