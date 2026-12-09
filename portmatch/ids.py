"""The ONE product id function of v2: `key(url)`; `iid(*parts)` makes the id of a review item.
v1 had four variants of the product id (review_queue.key, golden._key, engine_node.key, make_run.nk); phase 2 (P2c) removed them.
Every module that needs a product id imports `key` from here. The Node runner never makes one: the Python callers pass the exact product url.
"""
import hashlib
import re


def key(url):
    """product id from a URL: no spaces around it, no scheme and host, lower case, no slashes at the ends"""
    return re.sub(r'^https?://[^/]+', '', str(url or '').strip().lower()).strip('/')


def iid(*parts):
    """a short stable id for an item made of several parts"""
    return hashlib.sha1('|'.join(str(p) for p in parts).encode('utf-8')).hexdigest()[:12]
