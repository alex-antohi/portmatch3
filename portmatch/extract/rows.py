"""rows: offline, saved crawl pages -> raw product rows (the shape of shops/<id>/raw/products.jsonl).

No network. ONE generic parser for every shop and market. Order of sources, field by field (first value wins):
  1. the shop's own `rows` object in crawl.json (CSS selectors and one embedded-JSON reader: DATA, never code);
  2. JSON-LD Product (also inside @graph, in lists, ProductGroup / AggregateOffer / offer lists);
  3. schema.org microdata Product;
  4. Open Graph / product meta tags (only when og:type says product, or a product price tag is there);
  5. generic page defaults (h1, common spec tables, common breadcrumb markup, a few price selectors).
A missing value stays None / [] / {}. A price is read only from a price source, never from a random number.
A page becomes a row only when it has a title AND a price or a sku (so a category page behind a redirect is skipped).
Only pages of kind 'product' with status 200 are read; the newest crawl is the default; rows are deduped by portmatch.ids.key.
The snapshot folder is read-only here (the crawler may still be writing a pages.jsonl: a cut last line is ignored, never repaired).

CLI: python -m portmatch.extract.rows <shop> [--crawl-id ID] [--out PATH]
     python -m portmatch.extract.rows <shop> --facts [--crawl-id ID] [--out PATH] [--last-read PATH]   (fact rows, no description text; task K2)
"""
import argparse
import copy
import gzip
import hashlib
import html as htmllib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import jsonschema
from bs4 import NavigableString

from portmatch import paths
from portmatch.extract import crawl as _crawl
from portmatch.extract.fetch import clean_url
from portmatch.extract.page_facts import _type_names, ld_blocks, page_facts as _page_facts, parse_html, select, select_one, iselect
from portmatch.ids import key as product_key

FIELDS = ('id', 'title', 'url', 'price', 'pmax', 'price_old', 'currency', 'stock', 'stock_text', 'img', 'categories',
          'brand', 'brand_raw', 'sku', 'desc', 'spec', 'options', 'variants')
FILL_FIELDS = ('id', 'title', 'url', 'price', 'pmax', 'price_old', 'currency', 'stock', 'stock_text', 'img', 'categories',
               'brand', 'sku', 'desc', 'spec')
PRODUCT_TYPES = ('Product', 'ProductGroup', 'IndividualProduct', 'ProductModel')
SKIP_REASONS = ('status_not_200', 'no_body', 'unreadable_body', 'no_product_data', 'duplicate_key')
MAX_SKIPPED_LISTED = 200
ORDER = ('config', 'json_attr', 'jsonld', 'microdata', 'og', 'default')

# generic defaults (step 5): common markup of common shop platforms, no shop words
DEFAULT_SPEC_TABLES = ('table.woocommerce-product-attributes', 'table.shop_attributes', 'dl.data-sheet',
                       'section.product-features dl', 'table.product-attributes', 'table.additional-info')
DEFAULT_DESC = ('#tab-description', 'div.woocommerce-Tabs-panel--description', 'div.woocommerce-product-details__short-description')
# ids and class words of a description / specification block (common shop platforms), read together with the structured text
_BLOCK_WORD = re.compile(r'descri(?:ption|ere|eri|ptif)|specificat|^(?:product|prod|pd|pdp)[-_]?(?:desc|specs?)$|(?:^|[-_])prod(?:uct|us)?[-_]?desc(?:$|[-_])', re.I)
_BLOCK_NOT = re.compile(r'cookie|consent|gdpr|cmplz|cli-|categor|collection|review|meta|title|heading|label|button|btn|toggle-text|modal|menu|sitemap|site-|shop-desc', re.I)
_FRAME_TAGS = ('header', 'footer', 'nav', 'aside', 'form', 'template', 'noscript')
_BLOCK_DROP = ('script', 'style', 'form', 'nav', 'button', 'select', 'template', 'noscript', 'iframe', 'svg')
MAX_BLOCK_CHARS = 20000     # more text than this is a page wrapper, not a description
MAX_SAME_BLOCK = 3          # the same block word on more elements than this (not nested) is a list of products
DEFAULT_BREADCRUMB = ('nav.woocommerce-breadcrumb a', 'ul.breadcrumb li', 'ol.breadcrumb li', '.breadcrumb li',
                      'nav[aria-label=breadcrumb] li', '.breadcrumbs a', '.breadcrumb a')
DEFAULT_PRICE = ('div.summary p.price ins .woocommerce-Price-amount', 'div.summary p.price .woocommerce-Price-amount')
DEFAULT_PRICE_OLD = ('div.summary p.price del .woocommerce-Price-amount',)
DEFAULT_SKU = ('div.summary .sku', '.product_meta .sku')

_NEG_AVAIL = re.compile(r'outofstock|out_of_stock|out of stock|soldout|sold_out|discontinued|unavailable', re.I)
_POS_AVAIL = re.compile(r'instock|in_stock|in stock|limitedavailability|preorder|last_remaining|available', re.I)
_NUM = re.compile(r'\d[\d.,   ]*\d|\d')
_SPACES = re.compile(r'\s+')
_ATTR_SEL = re.compile(r'^(.*)@([A-Za-z][\w:-]*)$')


# ---------------------------------------------------------------- small helpers
def _unescape(s):
    """decode HTML entities; a second pass only when the first one left an entity (some shops escape twice: &amp;quot;)"""
    once = htmllib.unescape(s)
    return htmllib.unescape(once) if once != s and re.search(r'&(?:#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);', once) else once


def text_lines(fragment):
    """HTML fragment -> list of text lines (block tags and <br> break lines)"""
    s = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', fragment or '', flags=re.S)
    s = re.sub(r'<br\s*/?>|</p>|</div>|</li>|</tr>|</h\d>|<(?:p|div|li|tr|h\d)\b[^>]*>', '\n', s, flags=re.I)
    s = re.sub(r'<[^>]+>', '', s)
    s = _unescape(s).replace('\xa0', ' ').replace('​', '')
    lines = [re.sub(r'[ \t]+', ' ', ln).strip() for ln in s.split('\n')]
    return [ln for ln in lines if ln]


def _strip(s):
    """a structured value (JSON-LD, embedded JSON): unescape entities and strip the ends; inner spaces stay as the shop wrote them"""
    return _unescape(str(s)).replace(' ', ' ').strip() if s is not None else ''


def _clean(s):
    return _SPACES.sub(' ', _unescape(str(s)).replace('\xa0', ' ')).strip() if s is not None else ''


def parse_number(v):
    """'48.97 Lei', '1.234,50', '1 234,5', 12, '12' -> float; None when there is no number"""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = _NUM.search(str(v))
    if not m:
        return None
    s = re.sub(r'[   ]', '', m.group(0))
    if ',' in s and '.' in s:
        dec = ',' if s.rfind(',') > s.rfind('.') else '.'
        s = s.replace('.' if dec == ',' else ',', '').replace(dec, '.')
    elif ',' in s:
        s = s.replace(',', '.') if s.count(',') == 1 else s.replace(',', '')
    elif s.count('.') > 1:
        s = s.replace('.', '')
    try:
        return float(s)
    except ValueError:
        return None


def availability(v):
    """a schema.org availability URL or a shop word -> True / False / None"""
    s = str(v or '')
    if not s.strip():
        return None
    if _NEG_AVAIL.search(s):
        return False
    return True if _POS_AVAIL.search(s) else None


def _as_list(v):
    return v if isinstance(v, list) else [] if v is None else [v]


def _first(*vals):
    for v in vals:
        if v not in (None, '', [], {}):
            return v
    return None


def _norm_name(s):
    return re.sub(r'\W+', '', str(s or '').lower())


def _selectors(v):
    return [] if v is None else [v] if isinstance(v, str) else list(v)


def _host(u):
    return (urlsplit(u).hostname or '').lower()


def select_text(soup, sels):
    """first non-empty text (or attribute, written 'css@attr') over the selector list -> str or None"""
    for sel in _selectors(sels):
        m = _ATTR_SEL.match(sel)
        css, attr = (m.group(1), m.group(2)) if m else (sel, None)
        for el in iselect(soup, css):          # lazy: stops at the first element with text
            if attr:
                v = el.get(attr)
                v = ' '.join(v) if isinstance(v, list) else v
            elif el.name == 'meta' and el.has_attr('content'):
                v = el['content']
            else:
                v = el.get_text(' ')
            v = _clean(v)
            if v:
                return v
    return None


def select_lines(soup, sels, drop_heading=False):
    """text lines of the INNER HTML of every element matched by the first selector that matches (nested matches skipped).
    drop_heading: the block's own first heading (a tab title like 'Description') is not product text"""
    for sel in _selectors(sels):
        els = select(soup, sel)
        if not els:
            continue
        ids = {id(e) for e in els}
        lines = []
        for e in els:
            if any(id(p) in ids for p in e.parents):
                continue
            inner = e.decode_contents()
            if drop_heading:
                inner = re.sub(r'^\s*<h\d[^>]*>.*?</h\d>', '', inner, count=1, flags=re.S)
            lines += text_lines(inner)
        if lines:
            return lines
    return []


def select_lines_after(soup, sels):
    """text lines of everything that follows the first element matched by the selector list (its later siblings, text nodes included)"""
    for sel in _selectors(sels):
        el = select_one(soup, sel)
        if el is not None:
            lines = text_lines(''.join(str(s) for s in el.next_siblings))
            if lines:
                return lines
    return []


# ---------------------------------------------------------------- JSON-LD
def _ld_image(v):
    for x in _as_list(v):
        if isinstance(x, str) and x.strip():
            return x.strip()
        if isinstance(x, dict):
            u = x.get('url') or x.get('contentUrl')
            if isinstance(u, str) and u.strip():
                return u.strip()
    return None


def _ld_offers(p):
    """every Offer-like dict of a Product / ProductGroup (variants and AggregateOffer included)"""
    out = []

    def add(o):
        for x in _as_list(o):
            if isinstance(x, dict):
                out.append(x)
                add(x.get('offers'))
    add(p.get('offers'))
    for v in _as_list(p.get('hasVariant')):
        if isinstance(v, dict):
            add(v.get('offers'))
    return out


def _price_of(o):
    spec = next((x for x in _as_list(o.get('priceSpecification')) if isinstance(x, dict) and x.get('price') not in (None, '')), {})
    lo = parse_number(_first(o.get('price'), o.get('lowPrice'), spec.get('price')))
    hi = parse_number(o.get('highPrice'))
    return lo, hi, _first(o.get('priceCurrency'), spec.get('priceCurrency'))


def _price_block(pairs):
    """[(low, high, currency)] -> {'price', 'pmax', 'currency'}: price = the lowest, pmax = the highest, only when it is higher"""
    vals = [v for v in pairs if v[0] is not None]
    if not vals:
        return {}
    price = min(v[0] for v in vals)
    top = max(max(v[0], v[1] if v[1] is not None else v[0]) for v in vals)
    return {'price': price, 'pmax': top if top > price else None, 'currency': next((v[2] for v in vals if v[2]), None)}


def _stock_of(avails):
    flags = [availability(a) for a in avails]
    if any(f is True for f in flags):
        return True
    if flags and all(f is False for f in flags):
        return False
    return None


def _pick_product_node(nodes, page_keys):
    prods = [n for n in nodes if any(t in PRODUCT_TYPES for t in _type_names(n)) and _strip(n.get('name'))]
    for n in prods:
        u = n.get('url') if isinstance(n.get('url'), str) else n.get('@id') if isinstance(n.get('@id'), str) else ''
        if u and product_key(u.split('#')[0]) in page_keys:
            return n
    return prods[0] if prods else None


def _ld_values(nodes, page_keys):
    p = _pick_product_node(nodes, page_keys)
    if not p:
        return {}
    offers = _ld_offers(p)
    brand = p.get('brand')
    brand = brand.get('name') if isinstance(brand, dict) else brand if isinstance(brand, str) else None
    spec = {}
    for ap in _as_list(p.get('additionalProperty')):
        if isinstance(ap, dict) and _strip(ap.get('name')) and ap.get('value') not in (None, ''):
            spec[_strip(ap['name'])] = _strip(ap['value']) + (' ' + _strip(ap['unitText']) if _strip(ap.get('unitText')) else '')
    sku = p.get('sku')
    desc = _strip(p.get('description')) if isinstance(p.get('description'), str) else None
    if desc and ('<' in desc or '\n' in desc):
        desc = ' | '.join(text_lines(p['description'])) if '<' in desc else ' | '.join(ln.strip() for ln in desc.splitlines() if ln.strip())
    d = {'title': _strip(p.get('name')), 'sku': _strip(sku) if isinstance(sku, (str, int, float)) and sku != '' else None,
         'id': _strip(_first(p.get('productID'), p.get('productGroupID'))) if isinstance(_first(p.get('productID'), p.get('productGroupID')), (str, int)) else None,
         'img': _ld_image(p.get('image')), 'brand': _strip(brand) or None, 'desc': desc,
         'url': _first(p.get('url') if isinstance(p.get('url'), str) else None, next((o['url'] for o in offers if isinstance(o.get('url'), str)), None)),
         'spec': spec, 'stock': _stock_of([o.get('availability') for o in offers])}
    d.update(_price_block([_price_of(o) for o in offers]))
    return d


def _crumbs_ld(nodes):
    """the first BreadcrumbList, or a longer one of the page that goes on from it (an SEO plugin writes Home > Shop > product,
    the shop itself the full path)"""
    lists = [_crumb_items(n) for n in nodes if 'BreadcrumbList' in _type_names(n)]
    best = lists[0] if lists else None
    for c in lists[1:]:
        if len(c) > len(best) and len(best) > 2 and _norm_name(c[1][0]) == _norm_name(best[1][0]):
            best = c
    return best


def _crumb_items(b):
    items = sorted((i for i in _as_list(b.get('itemListElement')) if isinstance(i, dict)), key=lambda x: parse_number(x.get('position')) or 0)
    out = []
    for it in items:
        item = it.get('item') if isinstance(it.get('item'), dict) else it
        link = it.get('item') if isinstance(it.get('item'), str) else item.get('@id') or item.get('url')
        out.append((_strip(item.get('name') or it.get('name')), bool(link)))
    return out


# ---------------------------------------------------------------- microdata
def _md_value(el):
    if el.has_attr('content'):
        return el['content']
    if el.name in ('img', 'source', 'embed', 'iframe'):
        return el.get('src')
    if el.name in ('a', 'link', 'area'):
        return el.get('href')
    if el.name in ('data', 'meter') and el.has_attr('value'):
        return el['value']
    if el.name == 'time' and el.has_attr('datetime'):
        return el['datetime']
    return _clean(el.get_text(' '))


def _scope_props(scope):
    """{itemprop: [value, or the nested itemscope element]} of the props whose NEAREST itemscope is `scope`"""
    props = {}
    for el in scope.find_all(attrs={'itemprop': True}):
        if el.find_parent(attrs={'itemscope': True}) is not scope:
            continue
        val = el if el.has_attr('itemscope') else _md_value(el)
        names = el['itemprop']
        for name in (names if isinstance(names, list) else str(names).split()):
            props.setdefault(name, []).append(val)
    return props


def _md_first(props, name):
    for v in props.get(name, []):
        if isinstance(v, str) and _clean(v):
            return _clean(v)
    return None


def _md_scope(soup, type_re):
    for el in soup.find_all(attrs={'itemscope': True}):
        if re.search(type_re, el.get('itemtype') or '', re.I):
            return el
    return None


def _md_offers(props):
    out = []

    def add(vals):
        for v in vals:
            if not isinstance(v, str):
                p = _scope_props(v)
                out.append(p)
                add(p.get('offers', []))
    add(props.get('offers', []))
    return out


_MD_PRODUCT = r'(^|\s)https?://(www\.)?schema\.org/Product(\s|$)'
# a block of other products: related / accessory / recommendation widgets (generic class or id words of shop themes)
_RELATED_BOX = re.compile(r'related|accessor|similar|recommend|up-?sell|cross-?sell|also|recent|viewed|bought|together|bundle|'
                          r'carousel|slider|swiper', re.I)
MIN_LISTING_BLOCKS = 3      # this many product blocks of other pages, outside a related box, and none is this product: a listing


def _url_keys(u):
    k = product_key(str(u).split('#')[0])
    return {k, k.split('?')[0]}


def _in_related_box(el):
    for a in el.parents:
        if getattr(a, 'attrs', None) is None:
            continue
        cls = a.get('class') or []
        words = ' '.join(cls if isinstance(cls, list) else [cls]) + ' ' + str(a.get('id') or '')
        if _RELATED_BOX.search(words):
            return True
    return False


def _md_product(soup, page_keys, h1):
    """the microdata Product block of THIS page -> (scope or None, kind). kind: 'page' (the block is this product), 'foreign'
    (only blocks of other products: accessory / related widgets), 'listing' (the page is a list of products), None (no block).
    A block is this product when its url / itemid is the page (or canonical) url, or its name is the h1 (or inside it).
    Else one block is read as before when it has no url of another page or the h1 is inside its name; anything else is not
    this product (its title, price, brand and image stay unknown here)."""
    tops = [el for el in soup.find_all(attrs={'itemscope': True}) if re.search(_MD_PRODUCT, el.get('itemtype') or '', re.I)
            and not any(re.search(_MD_PRODUCT, a.get('itemtype') or '', re.I) for a in el.find_parents(attrs={'itemscope': True}))]
    if not tops:
        return None, None
    keys = set()
    for k in page_keys:
        keys |= _url_keys(k)
    info = []
    for el in tops:
        props = _scope_props(el)
        urls = [u for u in [el.get('itemid')] + [v for v in props.get('url', []) if isinstance(v, str)] if u and _clean(u)]
        if any(_url_keys(_clean(u)) & keys for u in urls):
            return el, 'page'
        info.append((el, bool(urls), _norm_name(_md_first(props, 'name'))))
    h = _norm_name(h1)
    if not h:          # nothing to compare with: the first block outside a related box (the old reading)
        return next((el for el, _, _ in info if not _in_related_box(el)), tops[0]), 'page'
    for el, _, name in info:
        if name and (name == h or name in h):
            return el, 'page'
    if len(tops) == 1 and (not info[0][1] or (info[0][2] and h in info[0][2])):     # one block: no other url, or the h1 is inside its name
        return tops[0], 'page'
    main = [el for el, _, _ in info if not _in_related_box(el)]
    return None, 'listing' if len(main) >= MIN_LISTING_BLOCKS else 'foreign'


def _md_values(scope):
    """values of one microdata Product block (None -> {})"""
    if scope is None:
        return {}
    props = _scope_props(scope)
    offers = _md_offers(props)
    nested = next((v for v in props.get('brand', []) if not isinstance(v, str)), None)
    brand = _md_first(_scope_props(nested), 'name') if nested is not None else _md_first(props, 'brand')
    desc_el = next((e for e in scope.find_all(attrs={'itemprop': 'description'}) if e.find_parent(attrs={'itemscope': True}) is scope), None)
    d = {'desc_lines': text_lines(desc_el.decode_contents()) if desc_el is not None and not desc_el.has_attr('content') else [],
         'title': _md_first(props, 'name'), 'sku': _md_first(props, 'sku'), 'id': _md_first(props, 'productID'),
         'img': _md_first(props, 'image'), 'brand': brand, 'desc': _md_first(props, 'description'),
         'url': _md_first(props, 'url'), 'stock': _stock_of([_md_first(o, 'availability') for o in offers])}
    d.update(_price_block([(parse_number(_first(_md_first(o, 'price'), _md_first(o, 'lowPrice'))), parse_number(_md_first(o, 'highPrice')),
                            _md_first(o, 'priceCurrency')) for o in offers]))
    return d


def _crumbs_md(soup):
    scope = _md_scope(soup, r'(^|\s)https?://(www\.)?schema\.org/BreadcrumbList(\s|$)')
    if scope is None:
        return None
    items = []
    for it in _scope_props(scope).get('itemListElement', []):
        if isinstance(it, str):
            continue
        p = _scope_props(it)
        node = next((v for v in p.get('item', []) if not isinstance(v, str)), None)
        has_link = node is not None or any(isinstance(v, str) and v for v in p.get('item', []))
        name = _md_first(p, 'name') or (_md_first(_scope_props(node), 'name') if node is not None else None) or ''
        items.append((parse_number(_md_first(p, 'position')) or 0, name, has_link))
    items.sort(key=lambda x: x[0])
    return [(n, link) for _, n, link in items]


# ---------------------------------------------------------------- Open Graph
def _og_values(soup):
    def meta(*names):
        for n in names:
            m = soup.find('meta', attrs={'property': n}) or soup.find('meta', attrs={'name': n})
            if m and _clean(m.get('content')):
                return _clean(m['content'])
        return None
    price = parse_number(meta('product:price:amount', 'og:price:amount'))
    if not ((meta('og:type') or '').lower().startswith('product') or price is not None):
        return {'img': meta('og:image')}      # the saved page is a product page already; the other og tags carry the site name
    d = {'title': meta('og:title'), 'img': meta('og:image'), 'desc': meta('og:description'), 'url': meta('og:url'),
         'brand': meta('product:brand'), 'sku': meta('product:retailer_item_id', 'product:sku'),
         'stock': availability(meta('product:availability', 'og:availability'))}
    if price is not None:
        d.update({'price': price, 'pmax': None, 'currency': meta('product:price:currency', 'og:price:currency')})
    return d


# ---------------------------------------------------------------- embedded JSON (rows.json_attr)
def _path(obj, path):
    for part in str(path).split('.'):
        if isinstance(obj, dict):
            obj = obj.get(part)
        elif isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
            obj = obj[int(part)]
        else:
            return None
    return obj


def _paths(obj, paths_):
    return _first(*[_path(obj, p) for p in _selectors(paths_)])


def _scalar(v):
    return _strip(v) if isinstance(v, (str, int, float)) and not isinstance(v, bool) and v != '' else None


def _json_attr_values(soup, cfg):
    spec = (cfg or {}).get('json_attr')
    if not spec:
        return {}
    el = select_one(soup, spec['selector'])
    raw = el.get(spec['attr']) if el is not None else None
    if not raw:
        return {}
    try:
        obj = json.loads(raw)
    except ValueError:
        return {}
    f = spec.get('fields') or {}
    d = {k: _scalar(_paths(obj, f[fk])) if fk in f else None for k, fk in (('id', 'id'), ('title', 'title'), ('sku', 'sku'), ('img', 'image'), ('stock_text', 'stock_text'))}
    price = parse_number(_paths(obj, f['price'])) if 'price' in f else None
    if price is not None:
        old = None
        if 'price_old' in f and (not f.get('price_old_if') or _paths(obj, f['price_old_if'])):
            old = parse_number(_paths(obj, f['price_old']))
        d.update({'price': price, 'pmax': None, 'price_old': old})
    av = availability(_paths(obj, f['availability'])) if 'availability' in f else None
    qty = parse_number(_paths(obj, f['quantity'])) if 'quantity' in f else None
    d['stock'] = av if av is not None else (None if qty is None else qty > 0)
    d['desc_lines'] = [ln for p in _selectors(f.get('description')) for ln in text_lines(str(_path(obj, p) or ''))]
    sp = {}
    if 'spec_list' in f:
        for it in _as_list(_path(obj, f['spec_list'])):
            if isinstance(it, dict):
                _spec_add(sp, _strip(it.get(f.get('spec_key', 'name'))), _strip(it.get(f.get('spec_value', 'value'))))
    d['spec'] = sp
    return d


# ---------------------------------------------------------------- spec tables and breadcrumbs
def _spec_add(spec, k, v):
    k = k.rstrip(':').strip()
    if not k or not v:
        return
    if k in spec:
        if v not in spec[k]:
            spec[k] = spec[k] + ', ' + v
    else:
        spec[k] = v


def _cell(el):
    return _clean(el.get_text(' '))


def _spec_from(container, cfg):
    spec = {}
    dts = container.find_all('dt')
    if dts:
        for dt in dts:
            dd = dt.find_next_sibling('dd')
            if dd is not None:
                _spec_add(spec, _cell(dt), _cell(dd))
        return spec
    for r in container.select(cfg.get('spec_row') or 'tr'):
        if cfg.get('spec_row_key') and not cfg.get('spec_row_value'):
            k = r.select_one(cfg['spec_row_key'])      # a label block: the value is the block's text without its label
            if k is not None:
                _spec_add(spec, _cell(k), _clean(r.get_text(' ').replace(k.get_text(' '), ' ', 1)))
            continue
        if cfg.get('spec_row_key') or cfg.get('spec_row_value'):
            k = r.select_one(cfg.get('spec_row_key') or 'th, td')
            vs = r.select(cfg.get('spec_row_value') or 'td')
            v = vs[-1] if vs else None
        else:
            cells = r.find_all(['th', 'td'], recursive=False)
            k, v = (cells[0], cells[-1]) if len(cells) >= 2 else (None, None)
        if k is not None and v is not None and k is not v:
            _spec_add(spec, _cell(k), _cell(v))
    return spec


def _spec_tables(soup, sels, cfg):
    spec = {}
    for sel in _selectors(sels):
        for c in select(soup, sel):
            for k, v in _spec_from(c, cfg).items():
                _spec_add(spec, k, v)
    return spec


def _plain_spec(soup):
    """a plain 2-column table or definition list; used only when nothing better exists. Short keys, every row has 2 cells."""
    for t in soup.find_all(['table', 'dl']):
        if t.find_parent(['nav', 'header', 'footer']):
            continue
        s = _spec_from(t, {})
        two_cells = t.name == 'dl' or all(len(r.find_all(['th', 'td'], recursive=False)) == 2 for r in t.select('tr'))
        if s and two_cells and all(len(k) <= 60 for k in s):
            return s
    return {}


_KV_LINE = re.compile(r'^([^:|]{2,40}?)\s*:\s+(\S.{0,100})$')


def _spec_from_lines(lines, min_run=3):
    """description lines -> {key: value} from RUNS of at least `min_run` consecutive 'Key: value' lines (short key, at most 5 words)"""
    spec, run = {}, []
    for ln in list(lines) + [None]:
        m = _KV_LINE.match(ln) if ln else None
        if m and len(m.group(1).split()) <= 5:
            run.append((m.group(1).strip(), m.group(2).strip()))
            continue
        if len(run) >= min_run:
            for k, v in run:
                spec.setdefault(k, v)
        run = []
    return spec


def _crumbs_css(soup, sels):
    for sel in _selectors(sels):
        els = select(soup, sel)
        if els:
            return [(_cell(e), bool(e.name == 'a' and e.get('href') or e.find('a', href=True))) for e in els]
    return None


def _categories(crumbs, title, skip_first):
    """[(name, has_link)] -> category names. The first crumb (home) and the last one (the product: no link, or the title) are dropped."""
    if not crumbs:
        return []
    items = list(crumbs[1:] if skip_first else crumbs)
    if items and (not items[-1][1] or _norm_name(items[-1][0]) == _norm_name(title)):
        items = items[:-1]
    out = []
    for name, _ in items:
        if name and name not in out:
            out.append(name)
    return out


# ---------------------------------------------------------------- visible description / specification blocks
def _words_of(el):
    a = getattr(el, 'attrs', None) or {}
    cls = a.get('class') or []
    return ([str(a['id'])] if a.get('id') else []) + [str(c) for c in (cls if isinstance(cls, list) else str(cls).split())]


def _in_frame(el):
    for a in [el] + list(el.parents):
        if a.name in _FRAME_TAGS or any(re.search(r'cookie|consent|gdpr|cmplz|(?:^|[-_])(?:footer|reviews?|modal)(?:$|[-_])', w, re.I) for w in _words_of(a)
                                        if a.name not in ('html', 'body')):
            return True
    return _in_related_box(el)


def _table_lines(table):
    """rows of two cells -> 'key: value'; a header row and ONE data row -> 'header: cell'. A table of more rows and columns (a size
    chart) gives nothing: which row is this product is unknown"""
    rows = [[_cell(c) for c in r.find_all(['th', 'td'], recursive=False)] for r in table.find_all('tr')]
    rows = [r for r in rows if any(r)]
    if rows and all(len(r) <= 2 for r in rows):
        return [('%s: %s' % (r[0].rstrip(' :'), r[1]) if len(r) == 2 and r[0] and r[1] else ' '.join(x for x in r if x)) for r in rows]
    if len(rows) == 2 and len(rows[0]) == len(rows[1]):
        return ['%s: %s' % (k.rstrip(' :'), v) for k, v in zip(*rows) if k and v]
    return []


MIN_KV_ROWS = 3
MAX_KEY_CHARS, MAX_VALUE_CHARS = 40, 160


def _kv_row(el):
    """an element with exactly two child elements and no text of its own: (short key without a digit, value), else None"""
    if el.name not in ('div', 'li', 'p', 'tr') or any(isinstance(c, NavigableString) and c.strip() for c in el.children):
        return None
    kids = el.find_all(True, recursive=False)
    if len(kids) != 2:
        return None
    k, v = _cell(kids[0]).rstrip(' :'), _cell(kids[1])
    ok = k and v and len(k) <= MAX_KEY_CHARS and len(v) <= MAX_VALUE_CHARS and not re.search(r'\d', k)
    return (k, v) if ok else None


def _kv_groups(el):
    """[(element, 'key: value' lines)]: definition lists and runs of at least MIN_KV_ROWS two-element rows (a table made of div tags)"""
    out = []
    for box in [el] + el.find_all(True):
        if any(id(p) == id(b) for p in box.parents for b, _ in out):
            continue
        if box.name == 'dl':
            pairs = [(_cell(t).rstrip(' :'), _cell(t.find_next_sibling('dd'))) for t in box.find_all('dt') if t.find_next_sibling('dd') is not None]
        elif box.name in ('table', 'tbody', 'thead', 'tr'):
            continue
        else:
            kids = box.find_all(True, recursive=False)
            pairs = [_kv_row(k) for k in kids] if len(kids) >= MIN_KV_ROWS else []
            if None in pairs:
                continue
        pairs = [(k, v) for k, v in pairs if k and v]
        if pairs:
            out.append((box, ['%s: %s' % kv for kv in pairs]))
    return out


def _block_lines(el):
    el = copy.copy(el)
    for x in el.find_all(_BLOCK_DROP):
        x.decompose()
    for x in [x for x in el.find_all(True) if any(_RELATED_BOX.search(w) for w in _words_of(x))]:
        if not x.decomposed:
            x.decompose()
    for t in [t for t in el.find_all('table') if t.find('table') is None]:
        t.replace_with(NavigableString('\n' + '\n'.join(_table_lines(t)) + '\n'))
    for box, lines in _kv_groups(el):
        box.clear()
        box.append(NavigableString('\n' + '\n'.join(lines) + '\n'))
    return text_lines(re.sub(r'^\s*<h\d[^>]*>.*?</h\d>', '', el.decode_contents(), count=1, flags=re.S))      # its first heading is a tab title


def page_blocks(soup):
    """text lines of the visible description and specification blocks of a product page (outermost blocks, page order, each line once).
    Not read: the page frame, forms, cookie boxes, reviews, blocks of other products, a block word that repeats (a product list)"""
    found, count = [], Counter()
    for el in soup.find_all(True):
        if el.name in ('script', 'style', 'link', 'meta', 'a', 'button', 'input', 'body', 'html', 'main', 'img', 'li'):
            continue
        words = {w for w in _words_of(el) if _BLOCK_WORD.search(w) and not _BLOCK_NOT.search(w)}
        if not words and el.get('itemprop') != 'description' and not {'product', 'attribute', 'overview'} <= set(_words_of(el)):
            continue
        if any(id(p) == id(f) for p in el.parents for f, _ in found) or _in_frame(el):
            continue
        found.append((el, words))
        count.update(words)
    out, seen = [], set()
    for el, words in found:
        if any(count[w] > MAX_SAME_BLOCK for w in words) or len(el.get_text()) > MAX_BLOCK_CHARS:
            continue
        for ln in _block_lines(el):
            n = _norm_name(ln)
            if n and n not in seen:
                seen.add(n)
                out.append(ln)
    return out


def _with_blocks(desc, lines):
    """the structured text and the block lines, each fact once: the lines alone when they hold the text (a cut text too), else the text
    and the lines it lacks"""
    have = _norm_name(re.sub(r'(?:\.{3}|…)\s*$', '', desc or ''))
    if not have or have in ''.join(_norm_name(ln) for ln in lines):
        return ' | '.join(lines) or desc
    words = lambda t: ' %s ' % ' '.join(re.findall(r'\w+', t.lower()))      # whole words: '2 mm' is not inside '12 mm'
    return ' | '.join([desc] + [ln for ln in lines if words(ln) not in words(desc)])


# ---------------------------------------------------------------- one page
def _canonical(soup, base):
    link = soup.find('link', rel=lambda v: v and 'canonical' in (v if isinstance(v, list) else [v]))
    href = clean_url(link.get('href') or '') if link else ''
    full = urljoin(base, href) if href else None
    if not full or _host(full) != _host(base): return None
    if urlsplit(full).path in ('', '/') and not urlsplit(full).query and urlsplit(base).path not in ('', '/'): return None   # a shop that names its home page on every page
    return full


def extract_row(body, url, cfg=None, final_url=None):
    """one saved page -> (row or None, info). info = {'sources': {field: source}, 'skip': reason or None}"""
    cfg = cfg or {}
    soup = parse_html(body)
    base = final_url or url
    nodes, _ = ld_blocks(soup)
    srcs = {'config': {}, 'json_attr': _json_attr_values(soup, cfg), 'jsonld': _ld_values(nodes, {product_key(url), product_key(base)}),
            'microdata': {}, 'og': _og_values(soup), 'default': {}}
    h1 = select_text(soup, 'h1')
    canonical = _canonical(soup, base)
    md_scope, md_kind = _md_product(soup, {url, base} | ({canonical} if canonical else set()), h1)
    srcs['microdata'] = _md_values(md_scope)     # 'foreign' / 'listing': no microdata value of another product is taken
    c, d = srcs['config'], srcs['default']
    for k, sel in (('title', 'title'), ('sku', 'sku'), ('img', 'image'), ('brand', 'brand'), ('stock_text', 'stock'), ('id', 'id')):
        c[k] = select_text(soup, cfg.get(sel))
    if c['sku'] and cfg.get('sku_regex'):      # the sku sits inside a label text ('Code: AB-12')
        m = re.search(cfg['sku_regex'], c['sku'])
        c['sku'] = (m.group(1) if m.groups() else m.group(0)).strip() if m else None
    cp = parse_number(select_text(soup, cfg.get('price')))
    if cp is not None:
        c.update({'price': cp, 'pmax': None, 'price_old': parse_number(select_text(soup, cfg.get('price_old')))})
    c['desc_lines'] = select_lines(soup, cfg.get('desc')) or select_lines_after(soup, cfg.get('desc_after'))
    c['spec'] = _spec_tables(soup, cfg.get('spec_table'), cfg)
    d['title'] = h1
    d['sku'] = select_text(soup, DEFAULT_SKU)
    dp = parse_number(select_text(soup, DEFAULT_PRICE))
    if dp is not None:
        d.update({'price': dp, 'pmax': None, 'price_old': parse_number(select_text(soup, DEFAULT_PRICE_OLD))})
    d['desc_lines'] = select_lines(soup, DEFAULT_DESC, drop_heading=True)
    used = {}

    def pick(field):
        for s in ORDER:
            v = srcs[s].get(field)
            if v not in (None, '', [], {}):
                used[field] = s
                return v
        return None

    row = {k: None for k in FIELDS}
    row['title'] = pick('title')
    row['sku'] = pick('sku')
    # price: the first source with a price gives price, pmax and price_old together; the currency may come from any source
    ps = next((s for s in ORDER if srcs[s].get('price') is not None), None)
    if ps:
        used['price'] = ps
        row['price'], row['pmax'], row['price_old'] = srcs[ps]['price'], srcs[ps].get('pmax'), srcs[ps].get('price_old')
        if row['price_old'] is not None:
            used['price_old'] = ps
        # the price source's own currency, then the shop's fixed currency, then any other source
        cur = srcs[ps].get('currency')
        if cur:
            used['currency'] = ps
        elif cfg.get('currency'):
            cur, used['currency'] = cfg['currency'], 'config'
        else:
            cs = next((s for s in ORDER if srcs[s].get('currency')), None)
            cur, used['currency'] = (srcs[cs]['currency'], cs) if cs else (None, None)
        row['currency'] = cur
        if not cur:
            used.pop('currency', None)
    # stock: the shop's own words in the stock text first, then the sources
    row['stock_text'] = pick('stock_text')
    st = None
    if row['stock_text']:
        if cfg.get('stock_out_regex') and re.search(cfg['stock_out_regex'], row['stock_text']):
            st = False
        elif cfg.get('stock_in_regex') and re.search(cfg['stock_in_regex'], row['stock_text']):
            st = True
        if st is not None:
            used['stock'] = 'config'
    for s in ORDER if st is None else ():
        if srcs[s].get('stock') is not None:
            st, used['stock'] = srcs[s]['stock'], s
            break
    row['stock'] = st
    img = pick('img')
    row['img'] = urljoin(base, img) if img else None
    brand = pick('brand')
    if brand and _norm_name(brand) in {_norm_name(x) for x in cfg.get('brand_seller_names') or []}:
        row['brand_raw'], row['brand'] = brand, None
    else:
        row['brand'] = brand
    # description: lines of an HTML block, or one text
    row['desc'] = ''
    for s in ORDER:
        if srcs[s].get('desc_lines'):
            row['desc'], used['desc'] = ' | '.join(srcs[s]['desc_lines']), s
            break
        if srcs[s].get('desc'):
            row['desc'], used['desc'] = srcs[s]['desc'], s
            break
    if cfg.get('desc_merge') and used.get('desc') == 'config':      # the block first, then any other source text it does not hold
        for s in ORDER[1:]:
            extra = ' | '.join(srcs[s].get('desc_lines') or []) or srcs[s].get('desc')
            if extra and extra not in row['desc']:
                row['desc'] += ' | ' + extra
                break
    lines = []
    if used.get('desc') not in ('config', 'json_attr'):      # no selector of the shop: the visible blocks are read with the structured text
        lines = page_blocks(soup)
        if lines:
            row['desc'] = _with_blocks(row['desc'], lines)
            used.setdefault('desc', 'default')
    # spec: shop tables / embedded JSON / JSON-LD properties / generic tables; the first writer of a key wins
    spec = {}
    for s in ORDER:
        for k, v in (srcs[s].get('spec') or {}).items():
            spec.setdefault(k, v)
    for k, v in _spec_tables(soup, DEFAULT_SPEC_TABLES, cfg).items():
        spec.setdefault(k, v)
    if cfg.get('spec_from_desc'):
        for k, v in _spec_from_lines(srcs['config'].get('desc_lines') or []).items():
            spec.setdefault(k, v)
    if not spec:
        spec = _plain_spec(soup) or _spec_from_lines(lines)
    if cfg.get('spec_sku_key') and row['sku']:
        spec.setdefault(cfg['spec_sku_key'], row['sku'])
    row['spec'] = spec
    # evidence: a title and a price or a sku. A listing (product blocks of other pages, no product of this page) is not a row.
    if md_kind == 'listing' and not any(srcs[s].get('title') for s in ('config', 'json_attr', 'jsonld')):
        return None, {'sources': used, 'skip': 'no_product_data'}
    if not row['title'] or (row['price'] is None and not row['sku']):
        return None, {'sources': used, 'skip': 'no_product_data'}
    # url: canonical, else a same-host url of a source, else the page
    url_val = canonical
    for s in ORDER if not url_val else ():
        u = srcs[s].get('url')
        if u and _host(urljoin(base, u)) == _host(base):
            url_val = u
            break
    row['url'] = urljoin(base, clean_url(url_val) or base)
    # id: shop selector / embedded JSON / sources, then the id_from_url regex, then sku, then the url
    pid = pick('id')
    if not pid and cfg.get('id_from_url'):
        m = re.search(cfg['id_from_url'], base)
        if m:
            pid = m.groupdict().get('id') or (m.group(1) if m.groups() else m.group(0))
            used['id'] = 'id_from_url'
    if not pid:
        pid = row['sku'] or row['url']
        used['id'] = 'sku' if row['sku'] else 'url'
    row['id'] = str(pid)
    row['categories'] = []
    for src, fn in (('config', lambda: _crumbs_css(soup, cfg.get('breadcrumb'))), ('jsonld', lambda: _crumbs_ld(nodes)),
                    ('microdata', lambda: _crumbs_md(soup)), ('default', lambda: _crumbs_css(soup, DEFAULT_BREADCRUMB))):
        cats = _categories(fn(), row['title'], cfg.get('breadcrumb_skip_first', True))
        if cats and not row['categories']:   # a source whose crumbs hold only the home page and the product gives nothing: try the next one
            row['categories'], used['categories'] = cats, src
        elif len(row['categories']) == 1 and len(cats) > 1 and _norm_name(cats[0]) == _norm_name(row['categories'][0]):
            row['categories'], used['categories'] = cats, src   # the same path, but longer: the first source stopped at the shop page
        if src == 'config' and row['categories'] or len(row['categories']) > 1:
            break
    row['options'] = []
    row['variants'] = None
    for k in ('price', 'pmax', 'price_old'):
        if row[k] is not None:
            row[k] = round(float(row[k]), 4)
    return row, {'sources': used, 'skip': None}


# ---------------------------------------------------------------- the snapshot, read-only
def crawl_ids(shop):
    base = paths.CRAWL / shop
    return sorted(p.name for p in base.iterdir() if (p / 'pages.jsonl').is_file()) if base.is_dir() else []


def iter_product_pages(shop, crawl_id):
    """yield (index line, body) for every kind 'product' line of pages.jsonl, in file order. body: bytes, None (no body) or False (unreadable).
    Read-only: a cut last line (the crawler is still writing) is ignored, nothing is repaired."""
    d = paths.crawl_dir(shop, crawl_id)
    for chunk in (d / 'pages.jsonl').read_bytes().split(b'\n'):
        if not chunk.strip():
            continue
        try:
            line = json.loads(chunk.decode('utf-8'))
        except ValueError:
            continue
        if line.get('kind') != 'product':
            continue
        body = None
        if line.get('file'):
            try:
                body = gzip.decompress((d / line['file']).read_bytes())
            except (OSError, EOFError):
                body = False
        yield line, body


_VALIDATORS = {}


def _validator(name):
    """a schema validator, built once per process and schema file"""
    if name not in _VALIDATORS:
        _VALIDATORS[name] = jsonschema.Draft202012Validator(json.loads((paths.SCHEMA / name).read_text(encoding='utf-8')))
    return _VALIDATORS[name]


def build_rows(shop, crawl_id=None, out=None, shops_root=None):
    """saved pages of a shop -> rows file + report file. Returns the report dict (it names both files)."""
    _, cfg = _crawl.load_config(shop, shops_root)
    rows_cfg = cfg.get('rows') or {}
    ids = crawl_ids(shop)
    if crawl_id is None:
        if not ids:
            raise ValueError('no crawl found for %s under %s' % (shop, paths.CRAWL / shop))
        crawl_id = ids[-1]
    elif crawl_id not in ids:
        raise ValueError('crawl %s of %s has no pages.jsonl' % (crawl_id, shop))
    validator = _validator('raw_row.schema.json')
    out = Path(out) if out else paths.rows_path(shop)
    stats = Counter()
    skipped, lines, seen = [], [], set()
    fills, sources = Counter(), {}
    for line, body in iter_product_pages(shop, crawl_id):
        stats['product_pages'] += 1
        reason = row = info = None
        if line.get('status') != 200:
            reason = 'status_not_200'
        elif body is None:
            reason = 'no_body'
        elif body is False:
            reason = 'unreadable_body'
        elif line.get('key') in seen:
            reason = 'duplicate_key'
        else:
            row, info = extract_row(body, line['url'], rows_cfg, line.get('final_url'))
            reason = info['skip']
        if reason:
            stats['skipped_' + reason] += 1
            if len(skipped) < MAX_SKIPPED_LISTED:
                skipped.append({'url': line['url'], 'reason': reason})
            continue
        seen.add(line.get('key'))
        errs = sorted(validator.iter_errors(row), key=lambda e: list(e.path))
        if errs:
            raise ValueError('row of %s does not match schema/raw_row.schema.json: %s' % (line['url'], errs[0].message))
        if line.get('final_url') and product_key(line['final_url']) != line.get('key'):
            stats['redirected'] += 1
        lines.append(json.dumps(row, ensure_ascii=False))
        for f in FILL_FIELDS:
            if row.get(f) not in (None, '', [], {}):
                fills[f] += 1
        for f, s in info['sources'].items():
            sources.setdefault(f, Counter())[s] += 1
    text = ''.join(ln + '\n' for ln in lines)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + '.tmp')
    tmp.write_bytes(text.encode('utf-8'))
    tmp.replace(out)
    report_path = out.with_name(out.stem + '.report.json')
    report = {
        'format': 1, 'shop': shop, 'crawl_id': crawl_id, 'out': str(out), 'report': str(report_path),
        'sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(), 'rows_config': bool(rows_cfg),
        'pages': {'product_pages': stats['product_pages'], 'rows': len(lines), 'redirected_rows': stats['redirected'],
                  'skipped': {r: stats['skipped_' + r] for r in SKIP_REASONS if stats['skipped_' + r]}},
        'fill': {f: fills[f] for f in FILL_FIELDS},
        'sources': {f: dict(c) for f, c in sorted(sources.items())},
        'skipped_urls': skipped,
    }
    _validator('rows_report.schema.json').validate(report)
    report_path.write_bytes((json.dumps(report, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    return report


# ---------------------------------------------------------------- fact rows (task K2) and last read (task K3)
def _saved_other(d):
    """from the saved 'other' pages of a crawl folder: ({url: lastmod} of the sitemaps (and sitemap.json), [(url, fetched_at)] of the
    pages that are not sitemaps: candidates the product test rejected)"""
    from portmatch.extract.discover import body_text, parse_lastmods
    lastmods, others = {}, []
    for chunk in (d / 'pages.jsonl').read_bytes().split(b'\n'):
        try:
            line = json.loads(chunk.decode('utf-8')) if chunk.strip() else None
        except ValueError:
            continue
        if not line or line.get('kind') != 'other' or not line.get('file') or line.get('status') != 200:
            continue
        try:
            text = body_text(gzip.decompress((d / line['file']).read_bytes()))
        except (OSError, EOFError):
            continue
        head = text[:2000].lower()
        if '<urlset' in head:
            lastmods.update(parse_lastmods(text))
        elif '<sitemapindex' not in head and line.get('key'):
            others.append((line['url'], line['fetched_at']))
    if (d / _crawl.SITEMAP).is_file():
        lastmods.update({u: lm for u, lm in json.loads((d / _crawl.SITEMAP).read_text(encoding='utf-8'))['products'].items() if lm})
    return lastmods, others


def _full_crawl_day(d):
    """date of a crawl that read everything (no stop, no limit), from its crawl_notes.json; else None"""
    p = d / 'crawl_notes.json'
    if not p.is_file():
        return None
    n = json.loads(p.read_text(encoding='utf-8'))
    return n['finished_at'][:10] if n.get('stop') is None and 'limit none' in (n.get('notes') or []) else None


def iter_product_lines(d):
    """the kind 'product' index lines of a crawl folder, in file order (a cut last line is ignored)"""
    for chunk in (d / 'pages.jsonl').read_bytes().split(b'\n'):
        if not chunk.strip():
            continue
        try:
            line = json.loads(chunk.decode('utf-8'))
        except ValueError:
            continue
        if line.get('kind') == 'product':
            yield line


_CUES = {}


def _cues(market):
    from portmatch.extract import facts as F
    if market not in _CUES:
        _CUES[market] = F.load_cues(market)
    return _CUES[market]


def _parse_page(job):
    """one page = one unit of work: read the saved body, parse it once -> (raw row or None, fact row or None), or 'no_body'"""
    from portmatch.extract import facts as F
    d, line, rows_cfg, related, market = job
    try:
        body = gzip.decompress((Path(d) / line['file']).read_bytes())
    except (OSError, EOFError):
        return 'no_body'
    if not body:
        return 'no_body'
    row, _ = extract_row(body, line['url'], rows_cfg, line.get('final_url'))
    if row is None:
        return None, None
    return row, F.fact_row(row, _cues(market), _page_facts(body, line['url'], 'product', related))


POOL_MIN_PAGES = 64       # fewer pages than this are parsed in this process: a pool start costs more than it saves


def _parse_pages(jobs, market, workers=None):
    """results of _parse_page for every job, in job order. Many pages: a process pool over all cores (chunks of pages)."""
    workers = workers or os.cpu_count() or 1
    if workers < 2 or len(jobs) < POOL_MIN_PAGES:
        return (_parse_page(j) for j in jobs)
    from concurrent.futures import ProcessPoolExecutor
    pool = ProcessPoolExecutor(max_workers=workers)

    def gen():
        with pool:
            yield from pool.map(_parse_page, jobs, chunksize=max(1, min(32, len(jobs) // (workers * 4))))
    return gen()


def build_facts(shop, crawl_id=None, out=None, shops_root=None, last_read_out=None):
    """saved crawl(s) of a shop -> fact rows file + last_read.json (the one-time migration parser, task K5).
    crawl_id None = every crawl, oldest first: a newer row of the same product wins. A page saved with its body is parsed
    (extract_row -> facts.fact_row); a facts-only crawl gives the rows of its facts.jsonl. The crawl folders are only read.
    Returns a report dict (no report file)."""
    from portmatch.extract import facts as F
    from portmatch.extract import last_read as LR
    _, cfg = _crawl.load_config(shop, shops_root)
    rows_cfg = cfg.get('rows') or {}
    market = _crawl.shop_market(shop, shops_root)
    ids = crawl_ids(shop)
    if not ids:
        raise ValueError('no crawl found for %s under %s' % (shop, paths.CRAWL / shop))
    if crawl_id is not None and crawl_id not in ids:
        raise ValueError('crawl %s of %s has no pages.jsonl' % (crawl_id, shop))
    crawls = [crawl_id] if crawl_id else ids
    validator = _validator('fact_row.schema.json')
    out = Path(out) if out else paths.facts_path(shop)
    lr_path = Path(last_read_out) if last_read_out else paths.last_read_path(shop, shops_root)
    lr = LR.load(lr_path, shop)
    rows, stats = {}, Counter()
    desc_chars = fact_chars = 0

    def newer(url, at):
        old = lr['products'].get(product_key(url))
        return old is None or old['last_read'] <= at

    for cid in crawls:
        d = paths.crawl_dir(shop, cid)
        lastmods, others = _saved_other(d)
        if cfg.get('product_test'):
            for url, at in others:
                if product_key(url) not in lr['products']:
                    LR.note_other(lr, url, at)
        seen = set()
        todo = [ln for ln in iter_product_lines(d)]
        jobs = [(str(d), ln, rows_cfg, cfg.get('related_selectors'), market) for ln in todo if ln.get('status') == 200 and ln.get('file')]
        results = iter(_parse_pages(jobs, market))
        for line in todo:
            stats['product_pages'] += 1
            url, at, k = line['url'], line['fetched_at'], line.get('key')
            res = next(results) if (line.get('status') == 200 and line.get('file')) else None
            if k in seen:
                stats['duplicate_key'] += 1
                continue
            if line.get('status') in (404, 410):
                if newer(url, at):
                    LR.mark_gone(lr, url, at[:10], 'HTTP %d' % line['status'])
                continue
            if line.get('status') != 200 or res is None or res == 'no_body':
                stats['no_body' if line.get('status') == 200 else 'status_not_200'] += 1
                continue
            row, fr = res
            if row is None:
                if product_key(line.get('final_url') or url) != k and newer(url, at):
                    LR.mark_gone(lr, url, at[:10], 'redirect to a category')
                elif newer(url, at):
                    LR.record(lr, url, at, 200, None, None, None, lastmods.get(url))
                continue
            seen.add(k)
            desc_chars += len(row.get('desc') or '')
            fact_chars += len(F.row_desc(fr))
            rows[k] = fr
            if newer(url, at):
                LR.record(lr, url, at, 200, F.fact_sha(fr), None, None, lastmods.get(url))
        if (d / _crawl.FACT_ROWS).is_file():         # a facts-only crawl: its rows (its last read entries are already in last_read.json)
            for ln in (d / _crawl.FACT_ROWS).read_text(encoding='utf-8').splitlines():
                if ln.strip():
                    fr = json.loads(ln)
                    rows[product_key(fr['url'])] = fr
        day = _full_crawl_day(d)
        if day and (lr['last_full_crawl'] or '') < day:
            lr['last_full_crawl'] = day
    lines = []
    for fr in rows.values():
        errs = sorted(validator.iter_errors(fr), key=lambda e: list(e.path))
        if errs:
            raise ValueError('fact row of %s does not match schema/fact_row.schema.json: %s' % (fr['url'], errs[0].message))
        lines.append(json.dumps(fr, ensure_ascii=False))
    text = ''.join(ln + '\n' for ln in lines)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + '.tmp')
    tmp.write_bytes(text.encode('utf-8'))
    tmp.replace(out)
    LR.save(lr, lr_path)
    return {'shop': shop, 'crawls': crawls, 'out': str(out), 'last_read': str(lr_path), 'rows': len(lines),
            'sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(), 'product_pages': stats['product_pages'],
            'skipped': {r: stats[r] for r in ('duplicate_key', 'no_body', 'status_not_200') if stats[r]},
            'gone': len(lr['gone']), 'desc_chars': desc_chars, 'fact_chars': fact_chars}


def facts_summary(rep):
    """at most 10 short lines, the summary last"""
    lines = ['shop %s crawls %s' % (rep['shop'], ', '.join(rep['crawls']))]
    if rep['skipped']:
        lines.append('skipped: ' + ', '.join('%s %d' % kv for kv in rep['skipped'].items()))
    kept = 100.0 * rep['fact_chars'] / rep['desc_chars'] if rep['desc_chars'] else 0.0
    lines.append('description text kept as facts: %.1f%% of %d characters' % (kept, rep['desc_chars']))
    lines.append('last read: %s (gone %d)' % (rep['last_read'], rep['gone']))
    lines.append('fact rows: %d of %d product pages -> %s' % (rep['rows'], rep['product_pages'], rep['out']))
    return lines


def summary(report):
    """at most 10 short lines, the summary last"""
    pg, fill = report['pages'], report['fill']
    lines = ['shop %s crawl %s' % (report['shop'], report['crawl_id'])]
    if pg['skipped']:
        lines.append('skipped: ' + ', '.join('%s %d' % kv for kv in pg['skipped'].items()))
    lines.append('fill: ' + ' '.join('%s %d' % (f, fill[f]) for f in ('title', 'price', 'sku', 'categories', 'desc', 'spec', 'img')))
    lines.append('report: %s' % report['report'])
    lines.append('rows: %d of %d product pages -> %s' % (pg['rows'], pg['product_pages'], report['out']))
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m portmatch.extract.rows', description='saved crawl pages -> raw product rows (read-only, no network)')
    ap.add_argument('shop')
    ap.add_argument('--crawl-id', default=None, help='default: the newest crawl of the shop')
    ap.add_argument('--out', default=None, help='default: store/rows/<shop>/products.jsonl (with --facts: facts.jsonl)')
    ap.add_argument('--facts', action='store_true', help='write FACT rows (no description text) and shops/<shop>/last_read.json; default crawl: all, newest wins')
    ap.add_argument('--last-read', default=None, help='with --facts: where last_read.json goes (default shops/<shop>/last_read.json)')
    a = ap.parse_args(argv)
    if a.facts:
        try:
            rep = build_facts(a.shop, a.crawl_id, a.out, last_read_out=a.last_read)
        except ValueError as e:
            print('ERROR: %s' % e)
            return 2
        print('\n'.join(facts_summary(rep)))
        return 0 if rep['rows'] else 3
    try:
        report = build_rows(a.shop, a.crawl_id, a.out)
    except ValueError as e:
        print('ERROR: %s' % e)
        return 2
    print('\n'.join(summary(report)))
    return 0 if report['pages']['rows'] else 3


if __name__ == '__main__':
    sys.exit(main())
