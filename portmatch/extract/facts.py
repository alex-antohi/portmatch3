"""facts: keep facts, not crawled text (docs/DATA_KEEP_DESIGN.md, Part B).

A description becomes FACT CELLS: its ' | ' blocks, each cut to the WHOLE sentences (portmatch.text.mention_scope.split_sentences,
the units the build reads; each sentence at most 200 characters, a longer one cut at ', ' / '; ') that are kept:
  - a «Key: value» or «Key - value» sentence;
  - a sentence that states a number with a unit (generic SI / IT units here, extra units in knowledge/<market>/pack/fact_cues.json);
  - a sentence that matches a cue of the pack (a negative fact, a material, a standard), or a cross-sell cue
    (kept so the build still cuts what follows it: portmatch.text.page_claims.own_text);
  - the sentence before a kept one that starts with a connector word of the pack («acesta», «pentru»);
  - every sentence of a cell up to its last cue sentence (the build reads cue words per cell; its scope looks at the words before);
  - in a cell that keeps something: each sentence with a context word of the pack (a word a pack rule reads to EXCLUDE a value),
    so a fact never changes meaning because its context was cut.
Everything else (the prose) is dropped. Contact details (phone numbers, e-mail addresses) and HTML tags are removed first.

A fact row = the raw row (schema/raw_row.schema.json) without `desc`; in its place `facts` (list of cells, a cell = list of sentences)
and `desc_sha256` (schema/fact_row.schema.json). An optional `page` block (task K4, `page_info`) holds what the market files
(feed_readiness, related_fit) read: yes/no markup flags, the NAMES of JSON-LD additionalProperty entries (never their values) and
the related product links of the page. A row without `page` is byte-for-byte what it was before (same `fact_sha`). `row_desc(row)` is the one reader of a row's text for the build: `desc`, else the
cells (sentences joined with ' ', cells with ' | ').
No shop name and no domain word belongs in this file: they live in the pack.
"""
from __future__ import annotations

import hashlib
import html as htmllib
import json
import re
from dataclasses import dataclass, field

from portmatch import paths
from portmatch.build.common import fold
from portmatch.extract import page_facts as _pf
from portmatch.text.mention_scope import split_sentences
from portmatch.text.page_claims import CROSS_SELL

MAX_SNIPPET = 200
MAX_NAME = 60               # a property name of the page block (a label, not text)
MAX_PROPERTY_NAMES = 40
GENERIC_UNITS = ('mm', 'cm', 'dm', 'm', 'km', 'um', 'µm', 'mm2', 'mm²', 'm2', 'm²', 'm3', 'g', 'kg', 'mg', 'l', 'ml', 'cl', 'oz', 'lb',
                 'v', 'kv', 'mv', 'a', 'ma', 'mah', 'w', 'kw', 'wh', 'kwh', 'hz', 'khz', 'mhz', 'ghz', 'ohm', 'Ω', 'lm', 'lx',
                 'b', 'kb', 'mb', 'gb', 'tb', 'kbps', 'mbps', 'gbps', 'ms', 's', 'h', 'min', 'pcs', 'pc', 'inch', 'ft',
                 '%', '°c', '°', '"', '″', '”', "''")
FIELDS = ('id', 'title', 'url', 'price', 'pmax', 'price_old', 'currency', 'stock', 'stock_text', 'img', 'categories',
          'brand', 'brand_raw', 'sku', 'facts', 'desc_sha256', 'spec', 'options', 'variants')

_EMAIL = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+')
_PHONE_INTL = re.compile(r'(?<![\w.,])(?:\+|00)\d{2,3}[\s.\-/]?\(?\d{1,4}\)?(?:[\s.\-/]?\d{2,4}){2,4}(?!\w)')
_PHONE_LOCAL = re.compile(r'(?<![\w.,])0\d{2,3}[\s.\-/]?\d{3}[\s.\-/]?\d{3,4}(?![\w.,]?\d)')
_BLOCK_TAG = re.compile(r'<\s*(?:br|/?p|/?div|/?li|/?tr|/?h\d)\b[^>]*>', re.I)
_TAG = re.compile(r'<[A-Za-z/!][^>]*>')
_CELLS = re.compile(r'\s*\|\s*|\n+')
_KV_COLON = re.compile(r'^\s*(?:[-–•*·]\s+)?([^\W\d_][^:|.!?;]{1,39}?)\s*:\s*\S')
_KV_DASH = re.compile(r'^\s*(?:[-–•*·]\s+)?([^\W\d_]{2,}(?:\s+[^\W\d_()]{1,}){0,3})\s+[-–]\s+([^|:]{1,40}?)\s*$')
_NUM = r'(?<![\w.,])\d+(?:[.,]\d+)?\s*'


@dataclass
class Cues:
    """what a fact is in one market: extra `units` (plain words), `cues`, `context` (regexes on the folded text) and
    `connectors` (plain words that start a sentence about the sentence before)"""
    units: list = field(default_factory=list)
    cues: list = field(default_factory=list)
    context: list = field(default_factory=list)
    connectors: list = field(default_factory=list)

    def __post_init__(self):
        units = sorted({fold(u) for u in list(GENERIC_UNITS) + list(self.units)}, key=lambda u: (-len(u), u))
        self.unit_rx = re.compile(_NUM + '(?:%s)(?![^\\W_])' % '|'.join(re.escape(u) for u in units), re.I)
        either = lambda rxs: re.compile('|'.join('(?:%s)' % c for c in rxs), re.I) if rxs else None
        self.cue_rx = either(self.cues)
        self.context_rx = either(self.context)
        words = sorted({fold(w) for w in self.connectors}, key=lambda w: (-len(w), w))
        self.connector_rx = re.compile(r'\W*(?:%s)(?![^\W_])' % '|'.join(re.escape(w) for w in words), re.I) if words else None


def load_cues(market):
    """Cues of a market from knowledge/<market>/pack/fact_cues.json; the generic units only when there is none"""
    p = paths.pack_dir(market) / 'fact_cues.json' if market else None
    if not p or not p.is_file():
        return Cues()
    d = json.loads(p.read_text(encoding='utf-8'))
    return Cues(units=d.get('units') or [], cues=d.get('cues') or [], context=d.get('context') or [], connectors=d.get('connectors') or [])


def _same_len_fold(s):
    """fold() character by character, so match positions stay the positions of the original text"""
    return ''.join((fold(c) or ' ')[0] for c in s)


def strip_contacts(text):
    """phone numbers and e-mail addresses out"""
    t = _EMAIL.sub(' ', str(text or ''))
    t = _PHONE_INTL.sub(' ', t)
    return _PHONE_LOCAL.sub(' ', t)


def _clean(text):
    t = _BLOCK_TAG.sub(' | ', str(text or ''))
    t = htmllib.unescape(_TAG.sub('', t))
    return _TAG.sub('', t)      # a tag that was written escaped (&lt;b&gt;)


def _pieces(sent):
    """a sentence of at most 200 characters, or its pieces cut at the last ', ' or '; ' before 200 (else the last space; never mid-word)"""
    out, rest = [], sent
    while len(rest) > MAX_SNIPPET:
        cut = max(rest.rfind(', ', 0, MAX_SNIPPET), rest.rfind('; ', 0, MAX_SNIPPET))
        if cut <= 0:
            cut = rest.rfind(' ', 0, MAX_SNIPPET)
        if cut <= 0:
            cut = MAX_SNIPPET - 1
        out.append(rest[:cut + 1].strip())
        rest = rest[cut + 1:].strip()
    if rest:
        out.append(rest)
    return out


def _is_kv(line):
    m = _KV_COLON.match(line)
    if m and len(m.group(1).split()) <= 5:
        return True
    return bool(_KV_DASH.match(line))


def _is_fact(s, cues):
    if _is_kv(s):
        return True
    f = _same_len_fold(s)
    return bool(cues.unit_rx.search(f) or (cues.cue_rx and cues.cue_rx.search(f)) or CROSS_SELL.search(f))


def _has_context(s, cues):
    return bool(cues.context_rx and cues.context_rx.search(_same_len_fold(s)))


def _starts_with_connector(s, cues):
    return bool(cues.connector_rx and cues.connector_rx.match(_same_len_fold(s)))


def snippets(desc, cues):
    """description text -> fact cells: a list of cells, each a list of sentences (each at most 200 characters), page order.
    Cells are the ' | ' blocks of the description; sentences come from portmatch.text.mention_scope.split_sentences (the units
    the build reads). Kept: a sentence with a fact; the sentence before a kept one that starts with a connector word; in a cell
    that keeps something, every sentence with a context word (the words a pack rule looks for to EXCLUDE a value in that cell).
    A long fact sentence keeps its pieces from its start to its last piece with a fact (the words before a value stay)."""
    out, seen = [], set()
    for cell in _CELLS.split(_clean(desc)):
        cell = re.sub(r'\s+', ' ', strip_contacts(cell)).strip()
        if not cell:
            continue
        sents = split_sentences(cell)
        keep = {i for i, s in enumerate(sents) if _is_fact(s, cues)}
        cue_at = [i for i, s in enumerate(sents) if cues.cue_rx and cues.cue_rx.search(_same_len_fold(s))]
        if cue_at:          # the build reads cue words per CELL (its scope looks at the words before them): keep the cell up to the last cue
            keep |= set(range(cue_at[-1] + 1))
        for i in sorted(keep):
            if i > 0 and _starts_with_connector(sents[i], cues):
                keep.add(i - 1)
        if keep:
            keep |= {i for i, s in enumerate(sents) if _has_context(s, cues)}
        kept = []
        for i in sorted(keep):
            ps = _pieces(sents[i])
            marks = [j for j, p in enumerate(ps) if _is_fact(p, cues) or _has_context(p, cues)]
            kept += ps[:marks[-1] + 1] if marks else ps
        k = tuple(kept)
        if kept and k not in seen:
            seen.add(k)
            out.append(kept)
    return out


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def page_info(page):
    """page_facts dict of a product page -> the `page` block of a fact row: {key, markup, related, related_blocks_found}.
    markup = the yes/no flags of page_facts.product_readiness + `fit_property_names` (names of the JSON-LD Product's
    additionalProperty entries, name or propertyID, each once, sorted, at most MAX_NAME characters, at most MAX_PROPERTY_NAMES).
    No page text, no price value: flags and links only."""
    names = set()
    for node in page.get('jsonld') or []:
        if 'Product' not in _pf._type_names(node):
            continue
        ap = node.get('additionalProperty')
        for item in ap if isinstance(ap, list) else [ap]:
            if isinstance(item, dict):
                for k in ('name', 'propertyID'):
                    v = item.get(k)
                    if isinstance(v, str) and v.strip():
                        names.add(re.sub(r'\s+', ' ', v).strip()[:MAX_NAME])
    markup = dict(_pf.product_readiness(page), fit_property_names=sorted(names)[:MAX_PROPERTY_NAMES])
    related = [{'block': r.get('block'), 'href': r.get('href'), 'key': r.get('key')} for r in page.get('related') or [] if isinstance(r, dict)]
    return {'key': page.get('key'), 'markup': markup, 'related': related, 'related_blocks_found': list(page.get('related_blocks_found') or [])}


def fact_row(row, cues, page=None):
    """raw row -> fact row (a new dict; the raw row is not changed). `page` (a page_facts dict of the product page) adds the `page` block."""
    desc = row.get('desc') or ''
    out = {}
    for k in FIELDS:
        if k == 'facts':
            out[k] = snippets(desc, cues)
        elif k == 'desc_sha256':
            out[k] = _sha(desc) if desc else None
        elif k == 'spec':
            out[k] = {str(a): re.sub(r'\s+', ' ', strip_contacts(v)).strip() for a, v in (row.get('spec') or {}).items()}
        else:
            out[k] = row.get(k)
    if page is not None:
        out['page'] = page_info(page)
    return out


def fact_sha(row):
    """sha256 of a fact row (canonical JSON), for last_read.json"""
    return _sha(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')))


def row_desc(row):
    """the text of a row for the build: `desc` when the row has one, else the fact cells: sentences of a cell joined with ' ',
    cells with ' | ' (the cell bounds of the page stay)"""
    d = row.get('desc')
    if d or 'facts' not in row:
        return d or ''
    return ' | '.join(' '.join(c) if isinstance(c, list) else str(c) for c in row.get('facts') or [])
