#!/usr/bin/env python3
"""normalize.py - raw crawl rows of ANY extractor format -> canonical rows.

  python -m portmatch.build.normalize RAW_DIR [--shop shop.json] --out canonical.json [--allow-missing-img]

Canonical row: {id, title, url, slug, price, currency, img, brand, stock, categories[], desc, spec{key: value}, src}  (+ optional: pmax, nv, spec_text, title_alt)
Inputs understood (auto-detected per file, several files may be joined by id/url):
  * Shopify rows: dict-per-line JSONL ({id,h,t,v,pt,tg,pmin,pmax,av,nv,img,d}), or compact arrays of shopify_crawl.js; collections_map.json {handle:[collections]} adds categories
  * html_crawl.js TSV (rc, slug, title, price, flags, img, brand, k=v|k=v or description)   * jsonld_crawl.js TSV (kind=P, slug, category, seller, name, price, currency, description)
  * any other TSV: columns are SNIFFED from the values (url, title, price, stock, image, category, id, brand, description); shop.json `columns` overrides
  * CHUNK transfer files (portmatch/text/chunk_transfer.py): verified (sha/sha1/row count) and decoded; a bad or missing chunk stops the run
  * detail TSVs keyed by id/url of the main table (description, flat 'Key: value' spec text, unnamed feature columns)
shop.json (optional): {domain, origin, url_base, img_base, currency, pack, allow_missing_img, columns}.
LOUD failures (exit 2): no title or price column, image missing for a product, image relative without a base (origin/img_base). --allow-missing-img turns the missing-image failure into a counted warning
(the report keeps the number; relative-without-base stays fatal)."""
import argparse, json, re, sys
from collections import Counter
from pathlib import Path
from portmatch.build.common import AutoError, fold, jdump, jload, num, slug_of
from portmatch.extract.facts import row_desc

SKIP_NAMES = re.compile(r'^(shop|crawl_plan|canonical.*|review.*|auto_report|site_config|gate_spec.*|gate_result.*|data_site|mapped.*|roles.*|collections_map)\.', re.I)
IMG_RX = re.compile(r'\.(?:jpe?g|png|webp|gif|avif|svg)(?:\?|$)', re.I)
STOCK_YES = re.compile(r'\b(in stoc|in stock|disponibil|instock|available|pe stoc|la comanda)\b', re.I)
STOCK_NO = re.compile(r'\b(epuizat|stoc epuizat|indisponibil|out of stock|outofstock|nu este in stoc|soldout)\b', re.I)
STOCK_UNK = re.compile(r'intreaba|întreabă|la cerere|ask', re.I)


# ------------------------------------------------------------------ reading
def read_lines(path):
    """-> (lines, kind). CHUNK files are verified and decoded (never partially)."""
    txt = Path(path).read_text(encoding='utf-8', errors='replace')
    if 'CHUNK ' in txt and re.search(r'CHUNK \d+/\d+ rows=\d+ sha=', txt):
        from portmatch.text import chunk_transfer as C
        rows, rep = C.verify([str(path)])
        if rep.get('bad') or rep.get('missing') or rep.get('problems'):
            raise AutoError('chunk file %s is damaged: bad=%s missing=%s problems=%s (re-fetch the chunks, never patch by hand)' % (path, rep.get('bad'), rep.get('missing'), rep.get('problems')))
        return rows, 'chunk'
    return [l for l in txt.split('\n') if l.strip() != ''], 'plain'


def classify_lines(lines):
    first = lines[0].lstrip() if lines else ''
    if first.startswith('{'):
        return 'dict'
    if first.startswith('['):
        return 'array'
    return 'tsv'


# ------------------------------------------------------------------ column sniffing
def _col(rows, i):
    return [(r[i] if i < len(r) else '').strip() for r in rows]


def sniff_columns(rows):
    """rows: list of lists. -> ({role: index}, notes). Roles: url title price stock img category crumb id brand desc."""
    n = max(len(r) for r in rows)
    N = len(rows)
    stats = []
    for i in range(n):
        v = _col(rows, i); ne = [x for x in v if x]
        s = {'i': i, 'fill': len(ne) / N, 'uniq': (len(set(ne)) / len(ne)) if ne else 0, 'avg': (sum(len(x) for x in ne) / len(ne)) if ne else 0, 'vals': v, 'ne': ne}
        s['img'] = sum(1 for x in ne if IMG_RX.search(x)) / len(ne) if ne else 0
        nums = [num(x) for x in ne]
        s['num'] = sum(1 for x in nums if x is not None and re.fullmatch(r'[\d.,\s]+(?:lei|ron|eur)?', x2(ne[nums.index(x)] if False else '0') or '0') or x is not None) / len(ne) if ne else 0
        s['num'] = sum(1 for x in ne if re.fullmatch(r'\d+(?:[.,]\d+)?', x)) / len(ne) if ne else 0
        s['intish'] = sum(1 for x in ne if re.fullmatch(r'\d+', x)) / len(ne) if ne else 0
        s['dec'] = sum(1 for x in ne if re.fullmatch(r'\d+[.,]\d+', x)) / len(ne) if ne else 0
        s['slug'] = sum(1 for x in ne if re.fullmatch(r'[/a-z0-9._~%\-]+/?', x)) / len(ne) if ne else 0
        s['space'] = sum(1 for x in ne if ' ' in x) / len(ne) if ne else 0
        s['stock'] = sum(1 for x in ne if STOCK_YES.search(x) or STOCK_NO.search(x) or STOCK_UNK.search(x) or re.match(r'stoc\b', x, re.I)) / len(ne) if ne else 0
        s['flag'] = 1.0 if ne and set(ne) <= {'0', '1'} else 0
        stats.append(s)
    roles, notes, used = {}, [], set()

    def take(role, cond, key, rev=True):
        c = [s for s in stats if s['i'] not in used and cond(s)]
        if c:
            c.sort(key=key, reverse=rev)
            roles[role] = c[0]['i']; used.add(c[0]['i'])
    take('img', lambda s: s['img'] >= 0.5, lambda s: s['img'])
    take('stock', lambda s: s['stock'] >= 0.5 or s['flag'], lambda s: (s['stock'], s['flag']))
    # id: digits, unique, no decimals
    take('id', lambda s: s['intish'] >= 0.95 and s['uniq'] >= 0.98 and s['avg'] >= 3 and not s['flag'], lambda s: s['uniq'])
    # price: numeric, prefers decimals/duplicates, non-empty
    take('price', lambda s: s['num'] >= 0.8 and s['fill'] >= 0.5 and not s['flag'], lambda s: (s['fill'], s['dec'], 1 - s['uniq']))
    # url: slug-like unique
    take('url', lambda s: s['slug'] >= 0.9 and s['uniq'] >= 0.95 and s['avg'] >= 6, lambda s: (s['uniq'], s['avg']))
    take('category', lambda s: s['slug'] >= 0.9 and s['uniq'] <= 0.6 and s['fill'] >= 0.5, lambda s: s['fill'])
    take('desc', lambda s: s['avg'] >= 120 and s['space'] >= 0.8, lambda s: s['avg'])
    take('crumb', lambda s: s['space'] >= 0.8 and s['uniq'] <= 0.6 and 3 <= s['avg'] <= 120 and any(fold(x).startswith('acasa') or ' > ' in x or '/' in x for x in s['ne'][:20]), lambda s: s['fill'])
    take('title', lambda s: s['space'] >= 0.5 and s['uniq'] >= 0.8 and s['avg'] < 200 and s['fill'] >= 0.8, lambda s: (s['fill'], -s['i']), rev=True)
    # second title-like column (h1): kept as title_alt
    c2 = [s for s in stats if s['i'] not in used and s['space'] >= 0.5 and s['uniq'] >= 0.8 and s['avg'] < 200 and s['fill'] >= 0.8]
    if c2:
        roles['title_alt'] = c2[0]['i']; used.add(c2[0]['i'])
    take('brand', lambda s: 0.01 <= s['uniq'] <= 0.5 and s['avg'] <= 30 and s['fill'] >= 0.4 and s['num'] < 0.5 and s['slug'] < 0.9, lambda s: s['fill'])
    for r in ('title', 'price'):
        if r not in roles:
            notes.append('NO %s column found' % r)
    return roles, notes


def x2(x):
    return x


# ------------------------------------------------------------------ flat spec text 'Key: v Key2: v2'
KEY_WORD = r"[A-ZĂÂÎȘŞȚŢ][^\s:|;]*"


def split_flat_spec(texts):
    """Frequency-based splitter for flat spec text ('Culoare: Albastru Modele Compatibile: iPhone 16 Pro').
    -> list of dict (one per text). Key phrases are the longest capitalised suffix before a colon whose corpus frequency stays near the best one."""
    cand_rx = re.compile(r'((?:%s(?:\s+|(?=:))){1,4}):' % KEY_WORD)
    cnt = Counter()
    per = []
    for t in texts:
        found = []
        for m in re.finditer(r'((?:[^\s:|;]+\s){0,3}[^\s:|;]+):\s', t + ' '):
            words = m.group(1).split()
            sufs = [' '.join(words[-k:]) for k in range(1, len(words) + 1)]
            sufs = [s for s in sufs if all(w[:1].isupper() for w in s.split())]
            if not sufs:
                continue
            found.append((m.start(1), m.end(), sufs))
            for s in set(sufs):
                cnt[s] += 1
        per.append(found)
    out = []
    for t, found in zip(texts, per):
        pairs, marks = {}, []
        for st, en, sufs in found:
            best = max(cnt[s] for s in sufs)
            thr = max(2, 0.8 * best) if best >= 2 else 1
            ok = [s for s in sufs if cnt[s] >= thr] or sufs[:1]
            key = max(ok, key=lambda s: len(s.split()))
            ks = (t + ' ').find(key + ':', st)
            marks.append((ks if ks >= 0 else st, en, key))
        marks.sort()
        for j, (ks, en, key) in enumerate(marks):
            end = marks[j + 1][0] if j + 1 < len(marks) else len(t)
            v = t[en:end].strip(' |;')
            k = key.strip()
            if k and v and k not in pairs:
                pairs[k] = v[:400]
        out.append(pairs)
    return out


def parse_kv_pipe(s):
    sp = {}
    for part in (s or '').split('|'):
        if '=' in part:
            k, v = part.split('=', 1)
            if k.strip() and v.strip():
                sp[k.strip()] = v.strip()
    return sp


def looks_kv_pipe(s):
    return bool(s) and '=' in s and len(re.findall(r'[^|=]{1,40}=[^|=]+', s)) >= 1 and len(s) < 600 and not re.search(r'[.!?] [A-Z]', s)


# ------------------------------------------------------------------ canonical assembly
def stock_of(v):
    if v is None:
        return None
    s = str(v).strip()
    if s in ('1', 'true', 'True'):
        return True
    if s in ('0', 'false', 'False'):
        return False
    if STOCK_UNK.search(fold(s)):
        return None
    if STOCK_NO.search(fold(s)):
        return False
    if STOCK_YES.search(fold(s)):
        return True
    return None


def absolutize_img(img, shop, row_desc):
    """-> (url|None, problem|None)"""
    img = (img or '').strip()
    if not img:
        return None, 'missing'
    img = img.split(' ')[0]
    if img.startswith('http://') or img.startswith('https://'):
        return img, None
    if img.startswith('//'):
        return 'https:' + img, None
    base = shop.get('img_base') or ''
    origin = (shop.get('origin') or '').rstrip('/')
    if img.startswith('/'):
        if origin:
            return origin + img, None
        if base:
            return base.rstrip('/') + img, None
        return None, 'relative without base (%s)' % img[:60]
    if base:
        return base.rstrip('/') + '/' + img, None
    if origin:
        return None, 'relative file name %r and no img_base (origin alone cannot place it)' % img[:60]
    return None, 'relative without base (%s)' % img[:60]


def make_url(slug, shop):
    if re.match(r'https?://', slug or ''):
        return slug
    ub = shop.get('url_base')
    origin = (shop.get('origin') or '').rstrip('/')
    s = (slug or '').lstrip('/')
    if ub:
        return ub.rstrip('/') + '/' + s
    if origin:
        return origin + '/' + s
    return s


def from_dict_rows(lines, shop, colmap):
    out = []
    for ln in lines:
        try:
            o = json.loads(ln)
        except Exception:
            raise AutoError('unparseable JSON row: %s' % ln[:120])
        if 'pmin' in o or ('h' in o and 't' in o):   # shopify_crawl rows (expanded)
            h = o.get('h') or ''
            cats = [o.get('pt')] + list(o.get('tg') or []) + list(colmap.get(h, []))
            out.append({'id': str(o.get('id')), 'title': o.get('t'), 'slug': h, 'price': o.get('pmin'), 'pmax': o.get('pmax'), 'nv': o.get('nv'), 'brand': o.get('v'),
                        'stock': bool(o.get('av')) if 'av' in o else None, 'img': (o.get('img') or '').split('?')[0], 'categories': cats, 'desc': o.get('d') or '',
                        'spec': {}, 'options': o.get('opt'), 'src': 'shopify'})
        else:
            g = lambda *ks: next((o[k] for k in ks if k in o and o[k] not in (None, '')), None)
            offers = o.get('offers') if isinstance(o.get('offers'), dict) else (o.get('offers') or [{}])[0] if o.get('offers') else {}
            out.append({'id': str(g('id', 'sku', 'productID') or ''), 'title': g('title', 'name', 't'), 'slug': slug_of(g('url', 'link', 'href', 'slug') or ''), 'url_raw': g('url', 'link'),
                        'price': g('price', 'p') if g('price', 'p') is not None else (offers or {}).get('price'), 'currency': g('currency', 'priceCurrency') or (offers or {}).get('priceCurrency'),
                        'brand': (g('brand', 'vendor', 'manufacturer') if not isinstance(g('brand'), dict) else g('brand').get('name')), 'stock': g('stock', 'available', 'in_stock'),
                        'img': g('img', 'image', 'image_url') if not isinstance(g('image'), list) else g('image')[0], 'categories': g('categories', 'category') or [],
                        'desc': g('desc', 'description', 'd') or row_desc(o), 'spec': g('spec', 'attributes', 'specs') or {}, 'src': 'dict',   # K2: a fact row has `facts`, no `desc`
                        'pmax': g('pmax', 'price_max'), 'variants': o.get('variants') if isinstance(o.get('variants'), dict) else None})   # v20.17 (L140): the price range and the variant options were lost
    return out


def from_array_rows(lines):
    out = []
    for ln in lines:
        txt = ln.strip().rstrip(',')
        try:
            arr = json.loads(txt)
        except Exception:
            continue
        rows = arr if (arr and isinstance(arr[0], list)) else [arr]
        for r in rows:
            if not isinstance(r, list) or len(r) < 9:
                continue
            pid, title, handle, vendor, ptype, tags, variants, img, cols = r[:9]
            pr = [v[2] for v in variants if len(v) > 2]
            out.append({'id': str(pid), 'title': title, 'slug': handle, 'brand': vendor, 'categories': [ptype] + [t for t in str(tags).split('|') if t] + list(cols or []),
                        'price': min(pr) if pr else None, 'pmax': max(pr) if pr else None, 'nv': len(variants), 'stock': any(v[3] for v in variants) if variants else None,
                        'img': ('https://cdn.shopify.com/s/files/1/' + img) if img and not img.startswith('http') else img, 'desc': '', 'spec': {}, 'src': 'shopify_compact'})
    return out


def from_tsv_rows(rows, shop, notes):
    """rows: list of lists. Returns canonical-ish dicts."""
    ncol = Counter(len(r) for r in rows).most_common(1)[0][0]
    cm = shop.get('columns')
    fmt = None
    if cm:
        roles = {r: i for i, r in enumerate(cm) if r and r != '-'}
        fmt = 'columns(shop.json)'
    elif ncol == 8 and rows[0][0] == 'P' and all(r[0] == 'P' for r in rows[:50]):
        roles = {'kind': 0, 'url': 1, 'category': 2, 'brand': 3, 'title': 4, 'price': 5, 'currency': 6, 'desc': 7}; fmt = 'jsonld_crawl.js TSV'
    elif ncol == 8 and sum(1 for r in rows[:200] if len(r) == 8 and re.fullmatch(r'\d+(?:\.\d+)?', r[3] or 'x') and r[4] in ('0', '1', '')) >= 0.8 * min(len(rows), 200):
        roles = {'category': 0, 'url': 1, 'title': 2, 'price': 3, 'stock': 4, 'img': 5, 'brand': 6, 'tail': 7}; fmt = 'html_crawl.js TSV'
    else:
        roles, nt = sniff_columns(rows); fmt = 'sniffed columns'; notes.extend(nt)
    notes.append('tsv format: %s roles=%s' % (fmt, roles))
    g = lambda r, k: (r[roles[k]].strip() if k in roles and roles[k] < len(r) else '')
    out = []
    for r in rows:
        if 'title' not in roles or 'price' not in roles:
            raise AutoError('cannot find %s column in a TSV with %d columns (roles %s); set `columns` in shop.json' % ('title' if 'title' not in roles else 'price', ncol, roles))
        tail = g(r, 'tail')
        spec, desc = {}, g(r, 'desc')
        if tail:
            if looks_kv_pipe(tail):
                spec = parse_kv_pipe(tail)
            else:
                desc = tail
        cats = []
        for k in ('category', 'crumb'):
            v = g(r, k)
            if v:
                cats += [x for x in re.split(r'\s*>\s*|/', v) if x] if k == 'category' else [v]
        out.append({'id': g(r, 'id'), 'title': g(r, 'title'), 'title_alt': g(r, 'title_alt') or None, 'slug': g(r, 'url').lstrip('/'), 'price': num(g(r, 'price')), 'currency': g(r, 'currency') or None,
                    'brand': g(r, 'brand') or None, 'stock': stock_of(g(r, 'stock')) if g(r, 'stock') != '' else None, 'img': g(r, 'img'), 'categories': cats, 'desc': desc, 'spec': spec,
                    'src': fmt, 'cat_raw': g(r, 'category') or None})
    return out


def read_table_rows(lines):
    return [l.split('\t') for l in lines]


def join_details(main, tables, notes):
    """tables: list of row-lists whose join column is a key of main. Adds desc / spec_text / spec / categories."""
    keys = {}
    for m in main:
        for k in (m.get('id'), m.get('slug'), slug_of(m.get('slug'))):
            if k:
                keys.setdefault(str(k), m)
    joined = 0
    for rows in tables:
        n = max(len(r) for r in rows)
        jc = None
        for i in range(min(n, 3)):
            hit = sum(1 for r in rows if i < len(r) and r[i] in keys)
            if hit >= 0.6 * len(rows):
                jc = i; break
        if jc is None:
            notes.append('table with %d rows could not be joined to the main table (no key column)' % len(rows)); continue
        rest = [i for i in range(n) if i != jc]
        sample = [r for r in rows if len(r) == n][:300] or rows
        info = {}
        for i in rest:
            v = [(r[i] if i < len(r) else '').strip() for r in sample]
            ne = [x for x in v if x]
            avg = sum(len(x) for x in ne) / len(ne) if ne else 0
            colon = sum(1 for x in ne if re.search(r'[A-ZĂÂÎȘȚ][^\s:]*(?: \S+){0,3}: ', x)) / len(ne) if ne else 0
            info[i] = {'avg': avg, 'colon': colon, 'uniq': (len(set(ne)) / len(ne)) if ne else 0, 'fill': len(ne) / max(1, len(v))}
        spec_cols = [i for i in rest if info[i]['colon'] >= 0.5 and info[i]['avg'] > 30]
        desc_cols = [i for i in rest if i not in spec_cols and info[i]['avg'] > 60]
        feat_cols = [i for i in rest if i not in spec_cols and i not in desc_cols]
        flat = split_flat_spec([r[i] if i < len(r) else '' for r in rows for i in spec_cols[:1]]) if spec_cols else []
        for ri, r in enumerate(rows):
            m = keys.get(r[jc])
            if not m:
                continue
            joined += 1
            for i in desc_cols[:1]:
                d = re.sub(r'^Descriere[-:\s]+', '', r[i].strip()) if i < len(r) else ''
                if d and not m.get('desc'):
                    m['desc'] = d
            if spec_cols:
                m['spec_text'] = r[spec_cols[0]].strip() if spec_cols[0] < len(r) else ''
                for k, v in (flat[ri] if ri < len(flat) else {}).items():
                    m['spec'].setdefault(k, v)
            for j, i in enumerate(feat_cols):
                v = (r[i] if i < len(r) else '').strip()
                if not v:
                    continue
                if info[i]['uniq'] < 0.15 and re.search(r'[a-zA-ZĂ-ț]', v) and not re.fullmatch(r'[\d\s\-.,]+', v):
                    if v not in m['categories']:
                        m['categories'].append(v)           # low-cardinality label (e.g. a product type column)
                else:
                    m['spec'].setdefault('col%d' % (j + 2), v)  # unnamed feature column: left for review (named by a human once)
        notes.append('details joined: %d rows (join col %d; spec cols %s, desc cols %s, feature cols %s)' % (len(rows), jc, spec_cols, desc_cols, feat_cols))
    return joined


# ------------------------------------------------------------------ main entry
def desc_dash_spec(desc, spec):
    """class N18w (wheels 22w, v20.20): a description written as «Key - value» lines («Grosime - 10.5mm | Diametru centrare - 66.6mm») holds spec lines that
    no reader took (they read «Key: value»). A cell is a line when its key is 1-4 words of letters with no digit and its value is short; a key the spec already has,
    or one with «:», is left alone. Generic (no domain word).
    N18w came back (wheels 26w, v20.21): a list bullet before the key («- interior - 74,1», «• grosime - 2 cm») is the same line."""
    out = {}
    have = {str(k).strip().lower() for k in (spec or {})}
    for c in str(desc or '').split('|'):
        m = re.fullmatch(r'\s*(?:[-–•*·]\s+)?([A-Za-zĂÂÎȘȚăâîșțŞŢşţ]{2,}(?:\s+[A-Za-zĂÂÎȘȚăâîșțŞŢşţ()]{1,}){0,3})\s+[-–]\s+([^|:]{1,40}?)\s*', c)
        if not m: continue
        k, v = m.group(1).strip(), m.group(2).strip()
        if k.lower() in have or k in out or len(v.split()) > 5: continue
        out[k] = v
    return out


def drop_listing_rows(rows):
    """a category page that carries the facts of its first product: a row at a one-part path that repeats title and price of a row deeper in the shop.
    -> (rows without them, how many were dropped)"""
    def depth(m):
        u = m.get('url_raw') or ''
        return len([x for x in re.split(r'[?#]', u)[0].split('/')[3:] if x]) if u.startswith('http') else 0
    deep = {(m.get('title'), str(m.get('price'))) for m in rows if depth(m) > 1}
    kept = [m for m in rows if not (depth(m) == 1 and (m.get('title'), str(m.get('price'))) in deep)]
    return kept, len(rows) - len(kept)


def normalize_dir(raw, shop=None, allow_missing_img=False):
    raw = Path(raw)
    shop = dict(shop or {})
    if not shop and (raw / 'shop.json').exists():
        shop = jload(raw / 'shop.json')
    allow_missing_img = allow_missing_img or bool(shop.get('allow_missing_img'))
    files = [raw] if raw.is_file() else sorted(p for p in raw.iterdir() if p.is_file() and not SKIP_NAMES.match(p.name) and not p.name.startswith(('.', '_')) and p.suffix.lower() in ('.jsonl', '.tsv', '.txt', '.ndjson'))
    if not files:
        raise AutoError('no raw row files in %s' % raw)
    colmap = jload(raw / 'collections_map.json', {}) if raw.is_dir() else {}
    notes, main, details, per_file = [], [], [], {}
    tsv_tables = []
    for f in files:
        lines, how = read_lines(f)
        if not lines:
            notes.append('%s: empty' % f.name); continue
        k = classify_lines(lines)
        per_file[f.name] = {'kind': k, 'transfer': how, 'rows': len(lines)}
        if k == 'dict':
            main += from_dict_rows(lines, shop, colmap)
        elif k == 'array':
            main += from_array_rows(lines)
        else:
            tsv_tables.append((f.name, read_table_rows(lines)))
    # TSV tables: the table that has price+title is main; others are details
    tsv_main = []
    for name, rows in tsv_tables:
        ncol = Counter(len(r) for r in rows).most_common(1)[0][0]
        looks_main = ncol >= 6 and (shop.get('columns') or sum(1 for r in rows[:100] if any(re.fullmatch(r'\d+(?:[.,]\d+)?', c.strip()) for c in r)) >= 60 and ncol >= 7)
        if looks_main:
            tsv_main.append((name, rows))
        else:
            details.append((name, rows))
    if tsv_main:
        # biggest main first; secondary mains are details too only when they lack a price column
        tsv_main.sort(key=lambda t: -len(t[1]))
        name, rows = tsv_main[0]
        main += from_tsv_rows(rows, shop, notes)
        for n2, r2 in tsv_main[1:]:
            details.append((n2, r2))
    if not main:
        raise AutoError('no product table found (every TSV looks like a detail table): %s' % [n for n, _ in details])
    if details:
        join_details(main, [r for _, r in details], notes)
    main, listings = drop_listing_rows(main)
    # canonical
    seen, out, dup, problems = {}, [], 0, Counter()
    if listings:
        problems['listing_page'] = listings
    missing_img, rel_img = [], []
    for i, m in enumerate(main):
        title = (m.get('title') or '').strip()
        if not title:
            problems['no_title'] += 1; continue
        slug = m.get('slug') or ''
        key = m.get('id') or slug or title
        if key in seen:
            dup += 1; continue
        seen[key] = 1
        img, why = absolutize_img(m.get('img'), shop, title)
        if why == 'missing':
            missing_img.append(title)
        elif why:
            rel_img.append('%s: %s' % (title[:50], why))
        cur = m.get('currency') or shop.get('currency') or ('RON' if re.search(r'\.ro\b', (shop.get('origin') or shop.get('domain') or '')) else None)
        spec = {str(k): str(v) for k, v in (m.get('spec') or {}).items()}
        spec.update(desc_dash_spec(m.get('desc'), spec))   # class N18w: «Key - value» lines of the description
        cats = []
        for c in m.get('categories') or []:
            c = str(c or '').strip()
            if c and c not in cats:
                cats.append(c)
        pz = m.get('price') not in (None, '') and (num(m.get('price')) or 0) <= 0
        if pz:
            problems['price_zero_to_unknown'] += 1
        row = {'id': str(m.get('id') or slug or i), 'title': title, 'url': m.get('url_raw') if (m.get('url_raw') or '').startswith('http') else make_url(slug, shop), 'slug': slug, 'price': (None if m.get('price') in (None, '') or pz else num(m.get('price'))),
               'currency': cur, 'img': img, 'brand': (m.get('brand') or None), 'stock': m.get('stock'), 'categories': cats, 'desc': (m.get('desc') or '').strip(), 'spec': spec, 'src': m.get('src')}
        for k in ('pmax', 'nv', 'spec_text', 'title_alt', 'options', 'cat_raw', 'variants'):
            if m.get(k) not in (None, '', [], {}):
                row[k] = num(m[k]) if k == 'pmax' and isinstance(m[k], str) else m[k]
        out.append(row)
    if rel_img:
        raise AutoError('%d images are relative and no img_base/origin can place them, e.g. %s. Put img_base (or origin) in shop.json.' % (len(rel_img), rel_img[:3]))
    if missing_img and not allow_missing_img:
        raise AutoError('%d of %d products have NO image URL (e.g. %s). The cards would show placeholders. Capture images in the crawl, or pass --allow-missing-img (shop.json allow_missing_img) to accept it explicitly.' % (len(missing_img), len(out), missing_img[:3]))
    rep = {'files': per_file, 'rows': len(out), 'duplicates_dropped': dup, 'dropped': dict(problems), 'img_missing': len(missing_img), 'img_missing_allowed': bool(missing_img) and allow_missing_img,
           'notes': notes, 'price_zero_to_unknown': problems.get('price_zero_to_unknown', 0), 'with_price': sum(1 for r in out if r['price'] is not None), 'with_desc': sum(1 for r in out if r['desc']), 'with_spec': sum(1 for r in out if r['spec']),
           'with_brand': sum(1 for r in out if r['brand']), 'with_categories': sum(1 for r in out if r['categories']), 'with_stock': sum(1 for r in out if r['stock'] is not None)}
    return out, rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('raw'); ap.add_argument('--shop'); ap.add_argument('--out', default='canonical.json'); ap.add_argument('--allow-missing-img', action='store_true')
    a = ap.parse_args(argv)
    shop = jload(a.shop) if a.shop else None
    rows, rep = normalize_dir(a.raw, shop, a.allow_missing_img)
    jdump({'rows': rows, 'report': rep}, a.out)
    print('canonical rows=%d price=%d desc=%d spec=%d img_missing=%d -> %s' % (len(rows), rep['with_price'], rep['with_desc'], rep['with_spec'], rep['img_missing'], a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
