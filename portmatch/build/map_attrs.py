#!/usr/bin/env python3
"""map_attrs.py - spec keys + title/description values -> the `sp` fields the pack rules read (ports), driven by the pack's `attr_synonyms` (see knowledge/<market>/pack/attr_synonyms.json).

  python -m portmatch.build.map_attrs canonical.json --pack knowledge/<market>/pack [--roles roles.json] --out mapped.json --review review_attrs.json

Rules (never invent a value; unknown stays absent):
  * source priority per attribute: shop SPEC table (key synonym) > TITLE > DESCRIPTION own sentence only (mention_scope: a mention that sits in a clause about ANOTHER product is dropped to review)
  * a title value and a spec/description value that DIFFER -> the attribute is UNKNOWN (absent from sp, both values kept in `conflicts`, listed in review)
  * units: converted with unit_in (cm -> mm ...)
  * every stored value has its quote (sp[key + '_q'] or the shape's q) so verdict texts can cite the page
  * `pair_keys` {keys, pick} on a number entry : a two-sided part writes «57,1/71,6» under one key; value `pick` (0 = first) is this side, one value alone is not read
  * a LIST of accepted values : enum `multi` + `sources` (e.g. no title), `list_cue` (in the text, only the values after the cue, to the end of the line),
    `same_list` (sheet and text must give the same list, else a conflict), `keep_quote` (sp[key + '_q'] = the page quote, for a `list` rule); `unread_lists` reports lists no port holds
  * a NUMBER entry: `sources` without 'desc' = the description is not read; `no_bare_number` = a matching spec key whose value the `re` does not
    match gives no value (no fallback to its first bare number: «600 × 2000 × 800» is not a depth of 600)
  * `sum_re` [{re, take, tol}] on a number entry: three groups a, b, c read only when b = a + 2c (inside `tol`): inside size, outside size, section;
    `take` = which of the three is this attribute. The same reading checks an AI answer
  * `re_by_role` {role: [regex]} on a number entry: for that role these regexes are read INSTEAD of `re` (like `enum_by_role` for an enum)
  * `spec_re` [regex] on a number or range entry: read ONLY in the value of a spec key that matches `keys` (never the title or the description):
    a bare value («0,6 mm», «60-80 °C») means the port only under its own key; a bare description line «1.75 mm» is another value
  * `veto` with `final: true`: holds for the AI reading and the family value too (export_data)
  * `veto` with `variants: true`: searched in the variant options of the row («Lungime: 50 cm ; 55 cm | ...»), not in the title or the text
  * `title_join` {title, rows[], unless[]} on a range entry: the title states ONE range {lo}-{hi}; a row of a size table of the page that holds the same
    figures gives the value (`rows`: regex templates with {lo}/{hi}; two groups = the value of that row, none = the title figures). Exactly one value, and
    no `unless` row may match too (the same figures under another measure). It wins over the text vetoes (the title picks the row), not over `variants`.
  * `within` {attr, roles}: for these roles a page value is cut to its overlap with the range the TITLE gives for `attr` (the narrower part)
  * `combine` {value: [members]} on an enum: one source that names all members gives `value` («câini și pisici»), not a conflict
  * the pack's `other_nouns` (regex stems) name ANOTHER product in a description (mention_scope); none = only the use cues decide
  * `fallback_enum` {value: [regex]} on an enum: when NO spec / title / description value exists, the words of the shop's own categories and of
    the URL path give it (prov category / url). Exactly one value in all of them, else none. `fallback_not_roles`: roles that never take it
  * `pick: "max"` on a number entry: a bound, not a value: the largest figure the `re` find in title, description and matching spec values.
    `title_fill` (one group, on the title) puts its figure into `{lo}` of each `re`; no single figure in the title = no value
  * `aux_of` <attr>: the value is kept only on a product that has <attr> (a bound of another value)
  * `title_join` may be a list; the first join that finds one row wins
Output mapped.json: {id: {sp, prov{key: spec|title|desc}, conflicts{key: {...}}}}, plus review items (ranked by products x (1 + rules affected))."""
import argparse, functools, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from portmatch.build.common import AutoError, fold, jdump, jload, load_pack
from portmatch.extract.facts import row_desc
from portmatch.text import mention_scope as MS
from portmatch.text import page_claims as PC

NUMRX = re.compile(r'\d+(?:[.,]\d+)?')
LEADZERO = re.compile(r'0\d+')   # class N7m (beads 17m): «gaura 07mm» is 0,7 mm with the dot lost, or 7? never read as its digits


def fnum(s):
    return float(str(s).replace(',', '.'))


def keymatch(speckey, keys):
    """does a shop's spec key name one of these pack keys (the whole key, or whole words of it)?"""
    return _keymatch(speckey, tuple(keys))


@functools.lru_cache(maxsize=262144)   # pure; the same spec keys meet the same pack keys again for every product
def _keymatch(speckey, keys):
    k = fold(speckey).strip(' :')
    for e in keys:
        e = fold(e)
        if k == e or re.search(r'(?<![a-z0-9])' + re.escape(e) + r'(?![a-z0-9])', k):
            return True
    return False


def spec_not_key(speckey, entry):
    """a spec key that matches one of the entry's `not_keys` carries another value («Total load» is not «load»), unless it is exactly one of
    the entry's keys (the pack names that key itself)"""
    nk = entry.get('not_keys')
    if not nk or not keymatch(speckey, nk): return False
    k = fold(speckey).strip(' :')
    return not any(k == fold(e) for e in entry.get('keys') or [])


def quote_around(text, m, w=60):
    a, b = max(0, m.start() - w), min(len(text), m.end() + w)
    q = text[a:b].strip()
    return q if len(text) > 2 * w + 20 else text.strip()


def cue_ok(text, m, cues):
    if not cues:
        return True
    pre = fold(text[max(0, m.start() - 40):m.start()])
    return any(c in pre for c in cues)


def seg_key(text, m):
    """the key of the «K: V» line (segments joined by ' | ') that holds match m, or None"""
    a = text.rfind('|', 0, m.start()) + 1
    k = re.match(r'\s*([^:|]{2,40}?)\s*:', text[a:m.start()])
    return k.group(1) if k else None


def find_numbers(entry, text, line_keys=False, amb=None):
    """-> [(value(s), quote)] using entry['re'] on the text. line_keys (the text, v20.17 L141, class B6): a number in a «K: V» line whose K matches
    the entry's `not_keys` belongs to that other value («Lungime șurub: 37 mm» is never a spacer thickness)"""
    out = []
    for rx in entry.get('re') or []:
        for m in re.finditer(rx, text, re.I):
            if not cue_ok(text, m, [fold(c) for c in entry.get('cue') or []]):
                continue
            if line_keys and entry.get('not_keys'):
                k = seg_key(text, m)
                if k and keymatch(k, entry['not_keys']) and not keymatch(k, entry.get('keys') or []):
                    continue
            if any(x and LEADZERO.fullmatch(x.strip()) for x in m.groups()):   # class N7m: an ambiguous number is not a value; it is reported
                if amb is not None: amb.append(quote_around(text, m))
                continue
            g = [fnum(x) for x in m.groups() if x and NUMRX.fullmatch(x.strip())]
            if not g:
                continue
            mult = 1.0
            tail = fold(text[m.end():m.end() + 3])
            for u, f in (entry.get('unit_in') or {}).items():
                if tail.startswith(fold(u)):
                    mult = f
            out.append(([x * mult for x in g], quote_around(text, m)))
    for t in entry.get('sum_re') or []:
        for m in re.finditer(t['re'], text, re.I):
            a, b, c = (fnum(x) for x in m.groups())
            if abs(a + 2 * c - b) <= t['tol']: out.append(([(a, b, c)[t['take']]], quote_around(text, m)))
    return out


def enum_hits(entry, text):
    f = fold(text)
    hits = {}
    for val, rxs in (entry.get('enum') or {}).items():
        for rx in rxs:
            m = re.search(rx, f, re.I)
            if m:
                hits.setdefault(val, quote_around(f, m) if False else _orig_quote(text, f, m))
                break
    return hits


def _orig_quote(text, folded, m):
    # folding keeps length for the characters we fold (diacritics -> base letter), so offsets carry over
    if len(text) == len(folded):
        return quote_around(text, m)
    return quote_around(folded, m)


def shape_apply(entry, value, quote=None, extra=None):
    sh = entry.get('shape')
    if not sh:
        return value
    ctx = {'$v': value, '$q': quote}
    ctx.update(extra or {})
    return {k: ctx.get(v, v) for k, v in sh.items()}


def variant_text(row):
    v = row.get('variants')
    return ' | '.join('%s: %s' % (k, ' ; '.join(str(x) for x in vals)) for k, vals in v.items()) if isinstance(v, dict) else ''


def veto_match(vt, row, title, desc, role=None):
    if vt.get('roles') and role not in vt['roles']: return None   # `roles`: the veto holds only for these roles (the head load of a tripod kit)
    if vt.get('joined'): texts = ('%s | %s' % (title or '', desc or ''),)   # `joined`: one pattern over the title and the text («37E» in the title, «28 zale» in the text)
    else: texts = (variant_text(row),) if vt.get('variants') else (title, desc)
    return next((m for x in texts for m in [re.search(vt['re'], fold(x or ''), re.I)] if m), None)


def final_veto(entry, row, role=None):
    """a `veto` marked `final` says that no single value holds for this page: nothing else (AI reading, family) may fill the port"""
    title = row.get('title') or ''
    final = [vt for vt in entry.get('veto') or [] if vt.get('final')]
    if not final: return False
    desc = PC.own_text(row_desc(row), title)
    return any(veto_match(vt, row, title, desc, role) for vt in final)


def title_join(join, title, text):
    """the value of the one size-table row of the page that carries the range of the title -> ([lo, hi], quote) | None"""
    ft, fx = fold(title or ''), fold(text or '')
    found = {(m.group(1), m.group(2)) for m in re.finditer(join['title'], ft, re.I)}
    if len(found) != 1: return None
    lo, hi = next(iter(found))
    fill = lambda t: t.replace('{lo}', re.escape(lo)).replace('{hi}', re.escape(hi))
    if any(re.search(fill(t), fx, re.I) for t in join.get('unless') or []): return None
    hits = {}
    for t in join['rows']:
        for m in re.finditer(fill(t), fx, re.I):
            g = m.groups() or (lo, hi)
            hits.setdefault((fnum(g[0]), fnum(g[1])), m.group(0)[:160])
    if len(hits) != 1: return None
    (a, b), q = next(iter(hits.items()))
    return ([a, b], q) if a <= b else None


def category_value(entry, row):
    """`fallback_enum`: the one value the shop's categories and URL path name -> (value, prov, quote) | None (none, or two of them)"""
    path = re.sub(r'^[a-z]+://[^/]+', '', str(row.get('url') or '')).split('?')[0]
    hits = {}
    for src, text in [('category', c) for c in row.get('categories') or []] + [('url', path)]:
        f = fold(str(text)).replace('_', ' ')
        for val, rxs in entry['fallback_enum'].items():
            if any(re.search(rx, f, re.I) for rx in rxs):
                hits.setdefault(val, (src, str(text)[:100]))
    if len(hits) != 1:
        return None
    val, (src, q) = next(iter(hits.items()))
    return val, src, q


def page_max(entry, title, desc, spec_items):
    """`pick: max` -> (largest figure, prov, quote) | None"""
    rxs = entry['re']
    if entry.get('title_fill'):
        found = set(re.findall(entry['title_fill'], fold(title)))
        if len(found) != 1: return None
        lo = re.escape(found.pop())
        rxs = [r.replace('{lo}', lo) for r in rxs]
    texts = [('title', title), ('desc', desc)] + [('spec', v) for _, v in spec_items]
    hits = [(v[-1], src, q) for src, t in texts for v, q in find_numbers(dict(entry, re=rxs), fold(str(t or '')))]
    return max(hits, key=lambda h: h[0]) if hits else None


# ------------------------------------------------------------------ per attribute
def extract_attr(key, entry, row, role, spec_by_key, own_terms, nouns=None):
    """-> (value, prov, conflict|None, notes[]); value None = unknown. nouns = the pack's `other_nouns` (mention_scope)"""
    typ = entry['type']
    cands = []       # (source, value, quote)
    notes = []
    title, desc = row['title'], PC.own_text(row_desc(row), row['title'])   # v20 (L121): never the values of OTHER products the description lists (variant tables, «Vezi si alte ...»)
    spec_items = [(k, v) for k, v in row['spec'].items() if keymatch(k, entry.get('keys') or []) and not spec_not_key(k, entry)]
    for grp in entry.get('compose') or []:   # v20 (L121): one value written over several spec lines («Metric : 14mm» + «Pas filet : 1,5mm») is read as ONE spec text
        parts = [(k, v) for g in grp for k, v in row['spec'].items() if keymatch(k, [g])]
        if len(parts) == len(grp): spec_items = spec_items + [(' + '.join(grp), ' '.join('%s %s' % (k, v) for k, v in parts))]
    spec_text = row.get('spec_text') or ''
    if typ == 'number' and entry.get('pick') == 'max':
        m = page_max(entry, title, desc, spec_items)
        return (m[0], m[1], None, notes) if m else (None, None, None, notes)
    if typ in ('number', 'range'):
        pk = entry.get('pair_keys') or {}   # v20.17 (L138): a two-sided part writes «A/B» under one key (car side / wheel side); ONE value there = which side? not read
        for k, v in (row['spec'].items() if pk.get('keys') else []):
            if keymatch(k, pk['keys']) and not keymatch(k, entry.get('keys') or []):
                m = re.match(r'\s*(\d{2,3}(?:[.,]\d+)?)\s*(?:mm)?\s*/\s*(\d{2,3}(?:[.,]\d+)?)\s*(?:mm)?\s*$', str(v))
                if m: cands.append(('spec', [fnum(m.group(1 + int(pk.get('pick', 0))))], '%s: %s' % (k, v)))
        amb = []
        spec_entry = dict(entry, re=list(entry.get('re') or []) + list(entry['spec_re'])) if entry.get('spec_re') else entry   # `spec_re`: read only in the value of a matching spec key
        title_entry = dict(entry, re=list(entry.get('re') or []) + list(entry['title_re'])) if entry.get('title_re') else entry   # `title_re`: read only in the title
        for src, text in [('spec', v) for _, v in spec_items] + [('title', title)]:
            for vals, q in find_numbers(spec_entry if src == 'spec' else title_entry, text, amb=amb):
                cands.append((src, vals, q))
            if src == 'spec' and not any(c[0] == 'spec' for c in cands) and typ == 'number' and not entry.get('no_bare_number'):   # `no_bare_number`: a spec value with several numbers («600 × 2000 × 800») whose regex did not match gives no value
                m = NUMRX.search(text)
                if m and LEADZERO.fullmatch(m.group()): amb.append(str(text)[:100]); m = None   # class N7m
                if m:   # N23w (wheels 26w, v20.21): the bare number of a spec value keeps its unit («Grosime distantiere: 2 cm» is 20 mm, never 2)
                    tail = fold(str(text)[m.end():m.end() + 4]).strip()
                    mult = next((f for u, f in (entry.get('unit_in') or {}).items() if tail.startswith(fold(u))), 1.0)
                    cands.append(('spec', [fnum(m.group()) * mult], text[:100]))
        if desc and entry.get('re') and 'desc' in (entry.get('sources') or ('desc',)):   # `sources` without 'desc': the description is not read
            attrs = {('g%d' % i): rx for i, rx in enumerate(entry['re'])}
            for h in MS.scope_mentions(desc, attrs, 'description', own_terms, nouns):
                if h['scope'] == 'own':
                    for vals, q in find_numbers(entry, h['sentence'], line_keys=True, amb=amb):
                        cands.append(('desc', vals, q)); break
                else:
                    notes.append(('scope', h['quote']))
        for q in dict.fromkeys(amb): notes.append(('ambiguous_number', q))
        per_variant = False
        for vt in entry.get('veto') or []:   # class N11m (beads 19m): a pack word that says the value does not apply as written («semigaurite»: the hole does not go through) -> unknown + a review item
            vm = veto_match(vt, row, title, desc, role)
            if vm: notes.append((vt['name'], vm.group(0)[:100])); cands = []; per_variant = bool(vt.get('variants')); break
        if typ == 'range' and entry.get('title_join') and not per_variant:
            joins = entry['title_join'] if isinstance(entry['title_join'], list) else [entry['title_join']]
            j = next((x for x in (title_join(t, title, desc) for t in joins) if x), None)
            if j: cands = [('desc', j[0], j[1])]
        norm = []
        for src, vals, q in cands:
            if typ == 'range':
                if len(vals) >= 2 and vals[0] <= vals[1]:
                    norm.append((src, vals[:2], q))
            else:
                norm.append((src, vals[0], q))
        cands = norm
    elif typ in ('enum', 'bool'):
        srcs = entry.get('sources') or ('spec', 'title', 'desc')   # v20.17 (L139): a list of ACCEPTED values is never read from a title (a spacer title thread is not its accepted bolts)
        for src, text in [('spec', v) for _, v in spec_items] + ([('title', title)] if 'title' in srcs else []):
            for val, q in enum_hits(entry, text).items():
                cands.append((src, val, q))
        if desc and entry.get('list_cue'):   # v20.17 (L139): in the text, only the values written after the list cue («Acceptă ... șuruburi: X și Y»), up to the end of that line
            fd = fold(desc); orig = desc if len(desc) == len(fd) else fd   # the buyer reads the page's own words in the quote
            for m in re.finditer(entry['list_cue'], fd):
                seg = fd[m.end():m.end() + 160].split('|')[0]
                for val, q in enum_hits(entry, seg).items():
                    cands.append(('desc', val, orig[m.start():m.end() + len(seg)].strip()[:160]))
        elif desc and entry.get('enum') and 'desc' in srcs:
            attrs = {val: '|'.join(rxs) for val, rxs in entry['enum'].items()}
            for h in MS.scope_mentions(fold(desc), attrs, 'description', own_terms, nouns):
                if h['scope'] == 'own':
                    cands.append(('desc', h['attr'], h['quote']))
                else:
                    notes.append(('scope', h['quote']))
        for vt in entry.get('veto') or []:   # the same pack word as for numbers; for an enum the matching spec values count too («Interfata: SAS»)
            vm = next((m for x in [title, desc] + [str(v) for _, v in spec_items] for m in [re.search(vt['re'], fold(x or ''), re.I)] if m), None)
            if vm: notes.append((vt['name'], vm.group(0)[:100])); cands = []; break
    elif typ == 'text':
        for _, v in spec_items:
            cands.append(('spec', v, v[:100]))
    if not cands and entry.get('fallback_enum') and role not in (entry.get('fallback_not_roles') or []):
        c = category_value(entry, row)
        if c: return shape_apply(entry, c[0], c[2]), c[1], None, notes
    if not cands:
        return None, None, None, notes
    for value, members in (entry.get('combine') or {}).items():
        if any(set(members) <= {c[1] for c in cands if c[0] == src} for src in {c[0] for c in cands}):
            cands = [(c[0], value if c[1] in members else c[1], c[2]) for c in cands]
    # priority and conflicts
    order = {'spec': 0, 'title': 1, 'desc': 2}
    cands.sort(key=lambda c: order[c[0]])
    vals = {}
    for src, v, q in cands:
        k = json.dumps(v, sort_keys=True)
        vals.setdefault(k, (src, v, q))
    if typ == 'enum' and entry.get('multi') and cands:   # v20 (L121): a LIST attribute (every bolt pattern a universal spacer lists): all values
        by = {}
        for c in cands: by.setdefault(c[0], set()).add(c[1])
        if by.get('title') and (by.get('spec') or by.get('desc')) and not (by['title'] & (by.get('spec') or set() | by.get('desc') or set())):   # v20 (L122): title and page name DIFFERENT lists = unknown
            return None, None, {'values': {s: sorted(v) for s, v in by.items()}, 'quotes': {c[0]: c[2] for c in cands}}, notes
        if entry.get('same_list') and len({frozenset(v) for v in by.values()}) > 1:   # v20.17 (L139): a list of ACCEPTED values: the sheet and the text must name the same list
            return None, None, {'values': {s: sorted(v) for s, v in by.items()}, 'quotes': {c[0]: c[2] for c in cands}}, notes
        if entry.get('keep_quote'): notes.append(('quote', cands[0][2]))   # the rule cites the page (basis list: a block needs its quote)
        allv = sorted({c[1] for c in cands}); return shape_apply(entry, allv, cands[0][2]), cands[0][0], None, notes
    if typ == 'enum' and entry.get('refine') and cands:   # v20 (L121): a more specific value of the same family wins («SFERIC» in the title, «cap sferic (R14)» on the page)
        distinct = {c[1] for c in cands}; ref = entry['refine']
        kids = {v for v in distinct if ref.get(v) in distinct}
        if len(kids) == 1 and all(v in kids or v == ref[next(iter(kids))] for v in distinct):
            k = next(iter(kids)); cands = [c for c in cands if c[1] == k]
    if typ in ('enum', 'bool'):
        distinct = {c[1] for c in cands}
        if len(distinct) > 1:
            by_src = {}
            for src, v, q in cands:
                by_src.setdefault(src, set()).add(v if not isinstance(v, list) else tuple(v))
            # several values inside ONE source (e.g. 'PLA / PETG' in the title) are an ambiguous claim, not a choice
            return None, None, {'values': {s: sorted(map(str, vs)) for s, vs in by_src.items()}, 'quotes': {c[0]: c[2] for c in cands}}, notes
    elif len(vals) > 1:
        by_src = {}
        for src, v, q in cands:
            by_src.setdefault(src, []).append(v)
        srcs = list(by_src)
        if len({c[2] for c in cands}) == 1 and len(srcs) == 1:   # v20.15 (L136): ONE quote that lists several values («5X112/5X100») is a list, not pages that disagree: unknown, no conflict
            notes.append(('list', cands[0][2])); return None, None, None, notes
        if len(srcs) > 1 or len({json.dumps(v) for v in by_src[srcs[0]]}) > 1:
            return None, None, {'values': {s: v[:3] for s, v in by_src.items()}, 'quotes': {c[0]: c[2] for c in cands}}, notes
    src, v, q = cands[0]
    if typ == 'range':
        return shape_apply(entry, v, q, {'$lo': v[0], '$hi': v[1]}), src, None, notes
    if typ in ('enum', 'bool'):
        return shape_apply(entry, v, q), src, None, notes
    return shape_apply(entry, v, q), src, None, notes


def own_terms_of(title):
    return [w for w in re.findall(r'[a-z]{4,}', fold(title))][:2]


def map_row(row, role, syn, nouns=None):
    sp, prov, conflicts, notes_all = {}, {}, {}, []
    spec_by_key = row['spec']
    for key, entry in syn.items():
        if entry.get('roles') and role and role not in entry['roles']:
            continue
        if (entry.get('enum_by_role') or {}).get(role):   # class N21m (beads 21m): enum values that hold only for one role (a stone word = no hole on a loose stone, not on its pendant)
            en = {k: list(v) for k, v in (entry.get('enum') or {}).items()}
            for k, v in entry['enum_by_role'][role].items(): en[k] = en.get(k, []) + list(v)
            entry = dict(entry, enum=en)
        if (entry.get('re_by_role') or {}).get(role):   # class B22m (beads 22m): a role's own number regexes, read INSTEAD of `re` (a crimp's «gaură» is its inside diameter; a ring blank's «interior» is no hole)
            entry = dict(entry, re=list(entry['re_by_role'][role]))
        try:
            val, src, conf, notes = extract_attr(key, entry, row, role, spec_by_key, own_terms_of(row['title']), nouns)
        except Exception as e:          # a parser slip must not drop the product or invent a value
            notes_all.append((key, 'error', '%s: %s' % (type(e).__name__, e))); continue
        for n in notes:
            if n[0] == 'quote': sp[key + '_q'] = n[1]; continue
            notes_all.append((key,) + n)
        if conf:
            conflicts[key] = conf
            continue
        if val is None:
            continue
        sp[key] = val
        prov[key] = src
    for key, entry in syn.items():
        if entry.get('aux_of') and entry['aux_of'] not in sp: sp.pop(key, None); prov.pop(key, None)
    for key, entry in syn.items():
        if sp.get(key): sp[key] = cut_within(entry, role, sp[key], sp, prov)
    conflict_bounds(sp, prov, conflicts, role, syn)
    return sp, prov, conflicts, notes_all


def cut_within(entry, role, val, sp, prov):
    """`within` {attr, roles}: a range cut to the part inside the range the TITLE gives in another attribute (no overlap: left as it is)"""
    w = entry.get('within') or {}
    b = sp.get(w.get('attr'))
    if role in (w.get('roles') or []) and b and prov.get(w['attr']) == 'title':
        lo, hi = max(val['lo'], b['lo']), min(val['hi'], b['hi'])
        if lo < hi and (lo, hi) != (val['lo'], val['hi']):
            return shape_apply(entry, [lo, hi], val.get('q'), {'$lo': lo, '$hi': hi})
    return val


def conflict_bounds(sp, prov, conflicts, role, syn):
    """class R17m (beads 17m): a range entry with `from_conflict: <number key>` keeps the page figures of a CONFLICT of that number as bounds
    {lo, hi, q, conflict: true} (one figure per source, 2+ sources, all different). The number stays unknown and its conflict stays for the admin;
    a written range of the entry wins. Rules may block above `hi` only and must stay unknown between the figures (never invent a value)."""
    for key, entry in syn.items():
        src = entry.get('from_conflict')
        if not src or key in sp or src not in conflicts or entry.get('type') != 'range' or (entry.get('roles') and role and role not in entry['roles']):
            continue
        vals, quotes = conflicts[src].get('values') or {}, conflicts[src].get('quotes') or {}
        if len(vals) < 2 or any(len(v) != 1 or isinstance(v[0], bool) or not isinstance(v[0], (int, float)) for v in vals.values()):
            continue
        nums = [v[0] for v in vals.values()]
        if len(set(nums)) != len(nums):
            continue
        lo, hi = min(nums), max(nums)
        q = ' | '.join(quotes[s] for s in vals if quotes.get(s))
        sp[key] = dict(shape_apply(entry, [lo, hi], q, {'$lo': lo, '$hi': hi}), conflict=True)
        prov[key] = '+'.join(vals) + ' (conflict)'


def variant_options(row, syn, role):
    """v20.17 (L140, class B1): -> {spec key: [values]} that the page sells as VARIANTS (the buyer picks one).
    Exact: the crawler's `variants` (Store API variation attributes). Older crawls: a PRICE RANGE (pmax > price) and a spec value that lists
    2-12 short values («5mm, 10mm», «M12x1.25, M12x1.5») under a key of a one-value port (never a list port such as the bolt patterns)."""
    v = row.get('variants')
    if isinstance(v, dict) and v:
        return {k: [str(x) for x in vals] for k, vals in v.items() if vals}
    try: rng = row.get('price') is not None and row.get('pmax') is not None and float(row['pmax']) > float(row['price'])
    except (TypeError, ValueError): rng = False
    if not rng: return {}
    out = {}
    for k, val in (row.get('spec') or {}).items():
        items = [x.strip() for x in re.split(r'\s*,\s+', str(val)) if x.strip()]   # «, » joins variant terms; «57,1» stays one number
        if not 2 <= len(items) <= 12 or any(len(x) > 30 for x in items): continue
        es = [e for e in syn.values() if keymatch(k, e.get('keys') or []) and not spec_not_key(k, e) and (not e.get('roles') or role in e['roles'])]
        if es and not any(e.get('multi') for e in es): out[k] = items
    return out


def map_row_variants(row, role, syn, cap=24, nouns=None):
    """map_row + the variants: -> (sp, prov, conflicts, notes, var). The values of a varying key come ONLY from its variant option
    (the title and the text describe every variant at once: never a conflict for the admin); a value equal in every variant stays on the product."""
    opts = variant_options(row, syn, role)
    mini = lambda spec: {a: x for a, x in map_row({'id': row['id'], 'title': '', 'desc': '', 'spec': spec}, role, syn, nouns)[0].items() if not a.endswith('_q')}
    opts = {k: vals for k, vals in opts.items() if any(mini({k: x}) for x in vals)}   # an option no port reads (colour) does not split the product
    if not opts:
        return map_row(row, role, syn, nouns) + ([],)
    sp, prov, conflicts, notes = map_row(dict(row, spec={k: v for k, v in row['spec'].items() if k not in opts}), role, syn, nouns)
    combos = [[]]
    for k, vals in opts.items():
        combos = [c + [(k, x)] for c in combos for x in vals][:cap]
    per = [(' / '.join(x for _, x in c), mini(dict(c))) for c in combos]
    attrs = set().union(*[set(s) for _, s in per])
    vary = {a for a in attrs if any(a not in s for _, s in per) or len({json.dumps(s[a], sort_keys=True) for _, s in per}) > 1}
    for a in attrs:
        conflicts.pop(a, None); prov[a] = 'variants'
        if a in vary: sp.pop(a, None)
        else: sp[a] = per[0][1][a]
    var = [{'l': l, 'sp': {a: s[a] for a in sorted(vary) if a in s}} for l, s in per] if vary else []
    return sp, prov, conflicts, notes, var


LIST_CUE = re.compile(r'(?:accept\w*|compatibil\w*|potrivit\w*\s+(?:cu|pentru)|se\s+potrives\w*\s+(?:cu|pentru))')


def unread_lists(row, role, syn, sp):
    """v20.17 (L139, class B2): a page phrase that names 2+ values of one enum port after a list cue («acceptă / compatibil cu X și Y»), while no list
    value of the product holds them -> [(attr, quote)]. Early detection: the list is read as one value or a conflict, and the rule that needs it is blind."""
    text = fold(' | '.join('%s: %s' % (k, v) for k, v in (row.get('spec') or {}).items()) + ' | ' + PC.own_text(row_desc(row), row['title']))
    held = [set(v) for v in sp.values() if isinstance(v, list) and v and all(isinstance(x, str) for x in v)]
    out = []
    for m in LIST_CUE.finditer(text):
        seg = text[m.end():m.end() + 160].split('|')[0]
        for key, e in syn.items():
            if e.get('type') != 'enum' or not isinstance(e.get('enum'), dict) or (e.get('roles') and role not in e['roles']) or key in [o[0] for o in out]:
                continue
            vals = set(enum_hits(e, seg))
            if len(vals) >= 2 and not any(vals <= h for h in held):
                out.append((key, (text[m.start():m.end()] + seg).strip()[:120]))
    return out


def rules_reading(pack, key):
    s = json.dumps((pack.get('engine') or {}).get('rules') or [])
    return sum(1 for r in (pack.get('engine') or {}).get('rules') or [] if re.search(r'sp\.%s(?![A-Za-z0-9_])' % re.escape(key), json.dumps(r)))


def rules_for_roles(pack, roles):
    n = 0
    for r in (pack.get('engine') or {}).get('rules') or []:
        rr = r.get('roles')
        if not rr or set(rr) & set(roles):
            n += 1
    return n


BUCKET_RX = re.compile(r'^\s*\d+(?:[.,]\d+)?\s*(?:mm|cm|m|g|kg|ml|l)?\s*(?:~|–|—|-|\.\.\.?|pana la)\s*\d+(?:[.,]\d+)?\s*(?:mm|cm|m|g|kg|ml|l)?\s*$', re.I)


def is_bucket_value(v):
    """class A10m: a RANGE of one quantity («1~3 mm», «20 - 29mm») is a size class of the shop's filter, not a value of the product (a product has one size)"""
    return bool(BUCKET_RX.match(str(v or '')))


def spec_key_stats(canonical, pack):
    rows = canonical['rows'] if isinstance(canonical, dict) else canonical
    syn = pack.get('attr_synonyms') or {}
    c, ex = Counter(), {}
    for r in rows:
        for k, v in r['spec'].items():
            if any(keymatch(k, e.get('keys') or []) for e in syn.values()):
                continue
            c[k] += 1
            ex.setdefault(k, v)
    return [{'key': k, 'products': n, 'example': ex[k][:60]} for k, n in c.most_common()]


TEMPLATE_MIN, TEMPLATE_RATE = 5, 0.3


def template_keys(rows, roles, syn, first, nouns=None):
    """class N20w (wheels 24w, v20.20): a spec key whose value was copied from a template product. Seen as: the key's value and the title's value of the
    same attribute DISAGREE on >= 30% (and >= 5) of the products where both exist. Such a key is not read for this shop (the title and the text still are);
    -> {(key, attr): (conflicts, both)}. Generic (no domain word)."""
    both, bad = Counter(), Counter()
    for r in rows:
        conf = first[r['id']][2]
        for a, e in syn.items():
            ks = [k for k in r['spec'] if keymatch(k, e.get('keys') or []) and not spec_not_key(k, e)]
            if not ks: continue
            c = conf.get(a)
            has_title = bool(c and 'title' in (c.get('values') or {})) or first[r['id']][1].get(a) == 'title'
            if not has_title:
                t = dict(r, spec={}, categories=[], url='')
                has_title = map_row(t, (roles or {}).get(r['id']), {a: e}, nouns)[0].get(a) is not None
            if not has_title: continue
            for k in ks:
                both[(k, a)] += 1
                if c and 'title' in (c.get('values') or {}) and 'spec' in (c.get('values') or {}): bad[(k, a)] += 1
    return {ka: (bad[ka], both[ka]) for ka in both if bad[ka] >= TEMPLATE_MIN and bad[ka] >= TEMPLATE_RATE * both[ka]}


def map_all(rows, pack, roles=None):
    syn = pack.get('attr_synonyms') or {}
    if not syn:
        raise AutoError('pack %s has no attr_synonyms (run seed_synonyms.py or new_domain_pack.py)' % pack.get('domain'))
    mapped, conf_by, scope_by, unmapped, qt_by = {}, defaultdict(list), defaultdict(list), Counter(), defaultdict(list)
    ex, rk, kroles, list_by = {}, defaultdict(set), defaultdict(set), defaultdict(list); nbucket = Counter()
    nouns = pack.get('other_nouns')   # the market's nouns of OTHER products (mention_scope)
    first = {r['id']: map_row_variants(r, (roles or {}).get(r['id']), syn, nouns=nouns) for r in rows}
    tkeys = template_keys(rows, roles, syn, first, nouns)   # class N20w: spec keys copied from a template product are not read for this shop
    drop = {k for k, _ in tkeys}
    for r in rows:
        role = (roles or {}).get(r['id'])
        if drop and any(k in r['spec'] for k in drop): r = dict(r, spec={k: v for k, v in r['spec'].items() if k not in drop})
        sp, prov, conflicts, notes, var = first[r['id']] if not drop else map_row_variants(r, role, syn, nouns=nouns)
        mapped[r['id']] = {'sp': sp, 'prov': prov, 'conflicts': conflicts}
        if var: mapped[r['id']]['var'] = var
        for a, q in unread_lists(r, role, syn, sp):
            list_by[a].append({'id': r['id'], 'title': r['title'][:70], 'quote': q})
        for k, c in conflicts.items():
            conf_by[k].append({'title': r['title'][:70], 'values': c['values']})
        for n in notes:
            if n[1] == 'scope':
                scope_by[n[0]].append({'id': r['id'], 'title': r['title'][:70], 'quote': n[2][:100]})
            elif n[1] in ('error', 'ambiguous_number') or n[1] in {v['name'] for e in syn.values() for v in e.get('veto') or []}:
                qt_by[n[0] + ':' + n[1]].append({'id': r['id'], 'title': r['title'][:70], 'detail': str(n[2])[:100]})
        for k, v in r['spec'].items():
            if any(keymatch(k, e.get('keys') or []) for e in syn.values()):
                continue
            unmapped[k] += 1; ex.setdefault(k, v); kroles[k].add(role); nbucket[k] += is_bucket_value(v)
    review = []
    for k, n in unmapped.items():
        rl = [x for x in kroles[k] if x]
        if n >= 5 and nbucket[k] >= 0.8 * n:   # class A10m: a filter bucket of the shop, reported as such: never a synonym, never sent to the AI key map
            review.append({'kind': 'unmapped_key', 'key': k, 'products': n, 'rules_affected': 0, 'example': ex[k][:80], 'roles': sorted(rl), 'bucket': True,
                           'hint': 'a filter bucket of the shop (a size class written as a range), not a value of the product: never map it to a port'})
            continue
        review.append({'kind': 'unmapped_key', 'key': k, 'products': n, 'rules_affected': rules_for_roles(pack, rl) if rl else 0, 'example': ex[k][:80], 'roles': sorted(rl),
                       'hint': 'unnamed feature column: name it once (a human), then add to attr_synonyms' if re.fullmatch(r'col\d+', k) else 'add a synonym to attr_synonyms or ignore'})
    for (k, a), (nb, nboth) in tkeys.items():
        review.append({'kind': 'spec_template_copy', 'key': k, 'attr': a, 'products': nb, 'rules_affected': rules_reading(pack, a),
                       'note': 'the sheet value disagrees with the title on %d of %d products (copied from a template product?): the key is not read for this shop; the shop admin should correct the sheet' % (nb, nboth)})
    for k, lst in conf_by.items():
        review.append({'kind': 'conflict_title_vs_other', 'attr': k, 'products': len(lst), 'rules_affected': rules_reading(pack, k), 'examples': lst[:3], 'note': 'attribute left UNKNOWN until a human decides'})
    for k, lst in scope_by.items():
        review.append({'kind': 'uncertain_scope', 'attr': k, 'products': len({x['id'] for x in lst}), 'rules_affected': rules_reading(pack, k), 'examples': lst[:3], 'note': 'value sits in a clause about another product: not used'})
    for k, lst in list_by.items():
        review.append({'kind': 'list_unread', 'attr': k, 'products': len(lst), 'rules_affected': rules_reading(pack, k), 'examples': lst[:3],
                       'note': 'the page lists several accepted values; no list port of the role holds them (add a multi entry with list_cue + a list rule, class B2)'})
    for k, lst in qt_by.items():
        review.append({'kind': 'uncertain_value', 'attr': k, 'products': len({x['id'] for x in lst}), 'rules_affected': rules_reading(pack, k.split(':')[0]), 'examples': lst[:3]})
    for x in review:
        x['score'] = x['products'] * (1 + x['rules_affected'])
    review.sort(key=lambda x: -x['score'])
    return mapped, review


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('canonical'); ap.add_argument('--pack', required=True); ap.add_argument('--roles'); ap.add_argument('--out', default='mapped.json'); ap.add_argument('--review', default='review_attrs.json')
    a = ap.parse_args(argv)
    can = jload(a.canonical)
    pack = jload(a.pack) if a.pack.endswith('.json') else load_pack(a.pack)
    roles = jload(a.roles) if a.roles else None
    if isinstance(roles, dict) and 'roles' in roles:
        roles = roles['roles']
    mapped, review = map_all(can['rows'], pack, roles)
    jdump(mapped, a.out); jdump(review, a.review)
    n_sp = sum(1 for m in mapped.values() if m['sp'])
    print('mapped %d products with sp (%d total), review items %d' % (n_sp, len(mapped), len(review)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
