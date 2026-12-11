"""page_facts: offline, HTML bytes -> structured facts (JSON-LD, microdata, Open Graph).

No network. `related` comes from the shop's `related_selectors` (none given -> []).
`facets` (filter GROUP names) and `facet_values_count` ({group: number of options}) come from the shop's `facet_selectors`
(none given -> [] and {}). Counts only: no option text, no price, no product data is stored.
`product_readiness(facts)` gives yes/no flags only. It never returns or stores a price value.
"""
import json
import re
from urllib.parse import urldefrag, urljoin, urlsplit

import jsonschema
from bs4 import BeautifulSoup

from portmatch import paths
from portmatch.extract.fetch import clean_url
from portmatch.ids import key as product_key

KINDS = ('product', 'listing', 'other')
GTIN_KEYS = ('gtin', 'gtin8', 'gtin12', 'gtin13', 'gtin14')
READINESS_FIELDS = ('name', 'image', 'description', 'sku', 'gtin', 'mpn', 'brand', 'offers', 'price_present',
                    'price_currency', 'availability', 'additional_property')
_PRODUCT_MICRODATA = re.compile(r'(^|\s)https?://(www\.)?schema\.org/Product(\s|$)', re.I)
_WRAP_START = re.compile(r'^\s*(?:<!--|//\s*<!\[CDATA\[|/\*\s*<!\[CDATA\[\s*\*/|<!\[CDATA\[)\s*')
_WRAP_END = re.compile(r'\s*(?://\s*-->|-->|//\s*\]\]>|/\*\s*\]\]>\s*\*/|\]\]>)\s*$')


def _clean_json_text(raw):
    """strip a BOM and HTML comment / CDATA wrappers around a JSON text"""
    s = (raw or '').replace('﻿', '').strip()
    for _ in range(3):
        t = _WRAP_END.sub('', _WRAP_START.sub('', s, count=1)).strip()
        if t == s:
            break
        s = t
    return s


def _nodes(j):
    """flatten a parsed JSON-LD value: a dict, a list, an @graph (nested too) -> list of dict nodes"""
    if isinstance(j, list):
        return [n for x in j for n in _nodes(x)]
    if not isinstance(j, dict):
        return []
    g = j.get('@graph')
    if isinstance(g, (list, dict)):
        rest = {k: v for k, v in j.items() if k != '@graph'}
        return ([rest] if any(k != '@context' for k in rest) else []) + _nodes(g)
    return [j]


def ld_blocks(soup):
    """-> (nodes, errors). nodes = dict nodes of every parseable ld+json script; errors = scripts that did not parse"""
    nodes, errors = [], 0
    for tag in soup.find_all('script'):
        if 'ld+json' not in (tag.get('type') or '').lower():
            continue
        text = _clean_json_text(tag.string if tag.string is not None else tag.get_text())
        if not text:
            continue
        try:
            nodes.extend(_nodes(json.loads(text)))
        except ValueError:
            errors += 1
    return nodes, errors


def _type_names(node):
    t = node.get('@type')
    vals = t if isinstance(t, list) else [t]
    return [re.split(r'[/#]', v.strip())[-1] for v in vals if isinstance(v, str) and v.strip()]


def _present(v):
    if v is None or v is False:
        return False
    if isinstance(v, str):
        return bool(v.strip())
    if isinstance(v, (list, dict)):
        return bool(v)
    return True


def _microdata(soup):
    """-> (has a Product itemscope, sorted itemprop names with a value, inside the first Product itemscope)"""
    scope = None
    for el in soup.find_all(attrs={'itemscope': True}):
        if _PRODUCT_MICRODATA.search(el.get('itemtype') or ''):
            scope = el
            break
    if scope is None:
        return False, []
    props = set()
    for el in scope.find_all(attrs={'itemprop': True}):
        if el.has_attr('content'):
            val = el['content']
        elif el.name in ('img', 'source', 'embed', 'iframe'):
            val = el.get('src')
        elif el.name in ('a', 'link', 'area'):
            val = el.get('href')
        elif el.name == 'data' and el.has_attr('value'):
            val = el['value']
        else:
            val = el.get_text(' ', strip=True)
        if el.has_attr('itemscope') or _present(val):
            names = el.get('itemprop')
            props.update(names if isinstance(names, list) else str(names).split())
    return True, sorted(props)


def _og_type(soup):
    m = soup.find('meta', attrs={'property': 'og:type'})
    v = (m.get('content') or '').strip() if m else ''
    return v or None


_VALIDATOR = None


def _validator():
    """the schema validator, built once per process (jsonschema.validate would rebuild it for every page)"""
    global _VALIDATOR
    if _VALIDATOR is None:
        schema = json.loads((paths.SCHEMA / 'crawl_page_facts.schema.json').read_text(encoding='utf-8'))
        _VALIDATOR = jsonschema.Draft202012Validator(schema)
    return _VALIDATOR


def _id_starts(el, prefixes):
    i = el.get('id')
    return isinstance(i, str) and any(i.startswith(p) for p in prefixes)


def _excluded(el, prefixes):
    """True when the element or one of its parents has an id that starts with an excluded prefix"""
    return bool(prefixes) and (_id_starts(el, prefixes) or any(_id_starts(a, prefixes) for a in el.parents))


def _block_elements(soup, block):
    has_id, has_css = bool(block.get('id_prefix')), bool(block.get('css'))
    if has_id == has_css:
        raise ValueError('a block or container needs exactly one of id_prefix / css: %r' % (block,))
    if has_css:
        return select(soup, block['css'])
    pre = block['id_prefix']
    return soup.find_all(id=lambda v: isinstance(v, str) and v.startswith(pre))


def _clean_url(href):
    return urldefrag(clean_url(href))[0].split('?', 1)[0]


def _related(soup, url, selectors):
    """-> (related items in document order, block kinds found). Same host only; no query or fragment."""
    if not selectors:
        return [], []
    excl = list(selectors.get('exclude_id_prefixes') or [])
    host = (urlsplit(url).hostname or '').lower()
    own = _clean_url(url).rstrip('/')
    items, found = [], []
    for block in selectors.get('blocks') or []:
        kind = block['kind']
        seen = set()
        for el in _block_elements(soup, block):
            if _excluded(el, excl):
                continue
            if kind not in found:
                found.append(kind)
            for a in el.find_all('a', href=True):
                raw = (a['href'] or '').strip()
                if not raw or raw.startswith('#'):
                    continue
                href = _clean_url(urljoin(url, raw))
                sp = urlsplit(href)
                if sp.scheme not in ('http', 'https') or (sp.hostname or '').lower() != host or not host:
                    continue
                if href.rstrip('/') == own or href in seen:
                    continue
                seen.add(href)
                items.append({'block': kind, 'href': href, 'key': product_key(href) or None})
    return items, found


_SPACES = re.compile(r'\s+')


def _norm(text):
    return _SPACES.sub(' ', (text or '').replace('\xa0', ' ')).strip()


def _facets(soup, selectors):
    """-> (group names, {group: option count}). Rules:
    - containers = elements of selectors['container'] (exactly one of id_prefix / css); none found -> ([], {}).
    - group = each element of group_title_css inside a container; the name is its text (spaces collapsed); an empty name is skipped.
    - options of a group = elements of option_css (default 'li') inside the title's PARENT element. When that parent holds
      more than one title, only the options after this title and before the next title count.
    - a title with no options gives count 0 (the box is there but empty). A repeated group name keeps its first count."""
    if not selectors:
        return [], {}
    opt_css = selectors.get('option_css') or 'li'
    title_css = selectors['group_title_css']
    names, counts, seen_titles = [], {}, set()
    for cont in _block_elements(soup, selectors['container']):
        order = {id(e): i for i, e in enumerate(cont.descendants)}
        for title in cont.select(title_css):
            if id(title) in seen_titles:
                continue
            seen_titles.add(id(title))
            name = _norm(title.get_text(' '))
            if not name:
                continue
            parent = title.parent or cont
            titles = parent.select(title_css)
            opts = [o for o in parent.select(opt_css) if o is not title and title not in o.parents and o not in title.descendants]
            if len(titles) > 1:
                start = order.get(id(title), -1)
                later = [order[id(t)] for t in titles if order.get(id(t), -1) > start]
                end = min(later) if later else None
                opts = [o for o in opts if order.get(id(o), -1) > start and (end is None or order.get(id(o), -1) < end)]
            if name not in counts:
                names.append(name)
                counts[name] = len(opts)
    return names, counts


_PARSER = 'lxml'
_last = [None, None]     # (body, soup) of the last parse: extract_row and page_facts read the same body one after the other; nothing mutates a soup


_ATTR_PART = re.compile(r'\[[^\]]*\]')
_NAME_TOKEN = re.compile(r'[.#]([A-Za-z0-9_-]+)')


def _alt_may_match(alt, raw):
    if '(' in alt or ':' in alt.replace('::', ''):
        return True            # a pseudo-class (:not, :nth-child ...) is not read: ask the parser
    return all(t in raw for t in _NAME_TOKEN.findall(_ATTR_PART.sub('', alt)))


def may_match(soup, css):
    """False only when `css` cannot match anything in the page: a class or id named in it is not in the page source.
    A cheap test that saves a full-tree CSS scan for the many default selectors that name a platform class the page does not have."""
    raw = getattr(soup, 'pm_raw', None)
    return True if raw is None else any(_alt_may_match(a, raw) for a in css.split(','))


def select(soup, css):
    return soup.select(css) if may_match(soup, css) else []


def select_one(soup, css):
    return soup.select_one(css) if may_match(soup, css) else None


def iselect(soup, css):
    return soup.css.iselect(css) if may_match(soup, css) else iter(())


def parse_html(body):
    """HTML (bytes or str) -> BeautifulSoup. The parse of the last body is reused, so one page is parsed once."""
    if _last[0] is body:
        return _last[1]
    text = body if isinstance(body, (bytes, bytearray)) else str(body)
    soup = BeautifulSoup(text, _PARSER)
    soup.pm_raw = text.decode('utf-8', 'replace') if isinstance(text, (bytes, bytearray)) else text
    _last[0], _last[1] = body, soup
    return soup


def page_facts(html_bytes, url, kind, related_selectors=None, facet_selectors=None):
    """HTML bytes of one page -> facts dict (validated against schema/crawl_page_facts.schema.json).
    `related_selectors` = the shop's crawl.json related_selectors (or None -> related is []).
    `facet_selectors` = the shop's crawl.json facet_selectors (or None -> facets [] and facet_values_count {})."""
    if kind not in KINDS:
        raise ValueError('kind must be one of %s, got %r' % (KINDS, kind))
    soup = parse_html(html_bytes)
    nodes, errors = ld_blocks(soup)
    has_md, md_props = _microdata(soup)
    related, found = _related(soup, url, related_selectors)
    facets, facet_counts = _facets(soup, facet_selectors)
    facts = {
        'key': product_key(url) or None,
        'url': url,
        'kind': kind,
        'jsonld': nodes,
        'jsonld_types': sorted({t for n in nodes for t in _type_names(n)}),
        'jsonld_errors': errors,
        'has_microdata_product': has_md,
        'microdata_product_props': md_props,
        'og_type': _og_type(soup),
        'related': related,
        'related_blocks_found': found,
        'facets': facets,
        'facet_values_count': facet_counts,
    }
    _validator().validate(facts)
    return facts


def _offers(prod):
    o = prod.get('offers')
    return [x for x in (o if isinstance(o, list) else [o]) if isinstance(x, dict)]


def _ld_flags(prods):
    f = dict.fromkeys(READINESS_FIELDS, False)
    for p in prods:
        for k in ('name', 'image', 'description', 'sku', 'mpn', 'brand', 'offers'):
            f[k] = f[k] or _present(p.get(k))
        f['gtin'] = f['gtin'] or any(_present(p.get(k)) for k in GTIN_KEYS)
        f['additional_property'] = f['additional_property'] or _present(p.get('additionalProperty'))
        for o in _offers(p):
            f['price_present'] = f['price_present'] or _present(o.get('price')) or _present(o.get('lowPrice'))
            f['price_currency'] = f['price_currency'] or _present(o.get('priceCurrency'))
            f['availability'] = f['availability'] or _present(o.get('availability'))
            f['gtin'] = f['gtin'] or any(_present(o.get(k)) for k in GTIN_KEYS)
    return f


def _md_flags(props):
    s = set(props)
    f = {k: k in s for k in ('name', 'image', 'description', 'sku', 'mpn', 'brand', 'offers')}
    f['gtin'] = bool(s & set(GTIN_KEYS))
    f['price_present'] = bool(s & {'price', 'lowPrice'})
    f['price_currency'] = 'priceCurrency' in s
    f['availability'] = 'availability' in s
    f['additional_property'] = 'additionalProperty' in s
    return f


def product_readiness(facts):
    """facts -> yes/no flags only (all bool). The price value is never read into the result."""
    prods = [n for n in facts.get('jsonld', []) if 'Product' in _type_names(n)]
    has_md = bool(facts.get('has_microdata_product'))
    ld = _ld_flags(prods)
    md = _md_flags(facts.get('microdata_product_props') or []) if has_md else dict.fromkeys(READINESS_FIELDS, False)
    out = {'has_product_jsonld': bool(prods), 'has_product_microdata': has_md}
    for k in READINESS_FIELDS:
        out[k] = bool(ld[k] or md[k])
    return out
