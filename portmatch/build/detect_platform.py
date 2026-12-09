#!/usr/bin/env python3
"""detect_platform.py - decide the shop platform from a SAMPLE of saved pages / rows and write crawl_plan.json for the builder agent.

  python -m portmatch.build.detect_platform SAMPLE_DIR_OR_FILE [--origin https://shop-f.example.test] [--out crawl_plan.json]

SAMPLE: *.html / *.htm (saved listing or product pages), and/or row files (*.jsonl, *.tsv, CHUNK files).
Platforms: shopify | prestashop | woocommerce | opencart | cscart | jsonld | html | unknown. The plan names the extractor to paste in the browser,
its CFG (selectors verified against the saved HTML when there is any), listing URLs found in the sample, pagination, and the evidence (every signal that voted).
The plan is a PROPOSAL: the builder still reads ONE listing page and ONE product page before the full crawl (see docs/HANDOFF.md). Nothing here fetches anything.
Exit 0 always when a decision was possible; exit 2 when the sample is empty."""
import argparse, json, re, sys
from pathlib import Path
from portmatch.build.common import AutoError, jdump, fold

# signal -> (platform, weight, label)
HTML_SIGNALS = [
    (r'cdn\.shopify\.com|Shopify\.theme|myshopify\.com|shopify-section|name="shopify-', 'shopify', 3, 'shopify cdn/theme markers'),
    (r'/collections/[a-z0-9\-]+/products/|"/products/[a-z0-9\-]+"', 'shopify', 2, 'shopify /collections/x/products/y urls'),
    (r'<meta name="generator" content="PrestaShop|prestashop\.|id="js-product-list"|class="[^"]*product-miniature|data-id-product-attribute|id="blockcart-modal"|/themes/[a-z0-9_\-]+/assets/', 'prestashop', 3, 'prestashop markers'),
    (r'data-id-product=', 'prestashop', 1, 'data-id-product'),
    (r'woocommerce|wp-content/plugins/woocommerce|class="[^"]*type-product|add_to_cart_button|wc-block-', 'woocommerce', 3, 'woocommerce markers'),
    (r'wp-content|wp-json', 'woocommerce', 1, 'wordpress'),
    (r'catalog/view/theme/|index\.php\?route=(?:product|common|extension)|journal3|route=product/product', 'opencart', 3, 'opencart markers'),   # v20.15 (L136): shop-h.example.test
    (r'/js/tygh/|assets/js/tygh/|\bTygh\b|dispatch=products\.', 'cscart', 3, 'cs-cart (tygh) markers'),   # class F7m (beads): shop-d.example.test was «jsonld» with no crawler
    (r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>[^<]*"@type"\s*:\s*"(?:Product|ItemList)"', 'jsonld', 2, 'JSON-LD Product/ItemList'),
    (r'__NEXT_DATA__|window\.__NUXT__|id="__next"|data-reactroot', 'jsonld', 1, 'JS-rendered app (SEO data in server HTML)'),
]

CRAWLER = 'portmatch.extract.crawl'   # the one v2 crawler (GET only, robots.txt per path); config in shops/<id>/crawl.json
EXTRACTORS = {p: CRAWLER for p in ('shopify', 'prestashop', 'opencart', 'cscart', 'woocommerce', 'html', 'jsonld')}
CRAWL_STEPS = ['write shops/<id>/crawl.json from listing_urls and cfg below (read ONE listing page and ONE product page first)',
               'python -m portmatch.extract.crawl <shop> --limit 20   (dry run), then the full run at night',
               'stop on a robots.txt disallow / 403 / 429 / bot check / login / age gate (never bypass)']

# starting CFG per platform (html_crawl.js window.CFG); candidates are VERIFIED against saved html when present
CFG_CANDIDATES = {
    'prestashop': {'card': ['article.product-miniature', '.product-miniature', '.ajax_block_product', '.product-container'], 'title': ['.product-title a', 'h3 a', 'h2 a', '.product-name'],
                   'price': ['.price', 'span.price', '.product-price'], 'img': ['img'], 'link': ['a.thumbnail', '.product-title a', 'a'], 'brand': ['.product-brand', '.manufacturer'],
                   'spec': ['.data-sheet dt', '.product-features li', 'section.product-features dl'], 'pageSuffix': "p => '?page=' + p", 'flagsStock': '.product-available, .in-stock, .availability .available'},
    'woocommerce': {'card': ['li.product', '.products .product', 'ul.products > li'], 'title': ['.woocommerce-loop-product__title', 'h2', '.product-title'],
                    'price': ['.price', 'span.woocommerce-Price-amount'], 'img': ['img'], 'link': ['a.woocommerce-LoopProduct-link', 'a'], 'brand': ['.product-brand'],
                    'spec': ['.woocommerce-product-attributes-item', 'table.shop_attributes tr'], 'specK': ['.woocommerce-product-attributes-item__label', 'th'], 'specV': ['.woocommerce-product-attributes-item__value', 'td'],
                    'pageSuffix': "p => '/page/' + p + '/'", 'flagsStock': '.in-stock, .instock'},
    'html': {'card': ['.product-item', '.product', '.product-card', 'article', '.item', 'li.product'], 'title': ['.product-title', '.title', 'h2', 'h3', 'a'],
             'price': ['.price', '.product-price', '[class*=price]'], 'img': ['img'], 'link': ['a[href]'], 'brand': ['.brand'], 'spec': ['table tr', '.specs li', '.product-attributes li'],
             'pageSuffix': "p => '?page=' + p", 'flagsStock': '.in-stock'},
}

LISTING_HINT = re.compile(r'/(collections|categorie|categorii|category|c|cat|product-category|produse|shop|magazin)/[^"\'#?\s<>]+', re.I)


def _html_files(p):
    p = Path(p)
    if p.is_file():
        return [p] if p.suffix.lower() in ('.html', '.htm') else []
    return sorted(x for x in p.rglob('*') if x.suffix.lower() in ('.html', '.htm'))


def _row_files(p):
    p = Path(p)
    fs = [p] if p.is_file() else sorted(x for x in p.rglob('*') if x.is_file())
    return [f for f in fs if f.suffix.lower() in ('.jsonl', '.tsv', '.txt')]


def sniff_rows(files):
    """Platform votes from row files (the output of an extractor)."""
    votes, ev = {}, []
    for f in files[:6]:
        head = f.read_text(encoding='utf-8', errors='replace')[:6000]
        first = next((l for l in head.split('\n') if l.strip()), '')
        if first.startswith('CHUNK '):
            ev.append('%s: CHUNK transfer file (rows inside; decoded by normalize)' % f.name)
            continue
        if first.startswith('{'):
            try:
                o = json.loads(first)
            except Exception:
                continue
            ks = set(o)
            if {'pmin', 'h', 'vt'} <= ks or {'handle', 'variants', 'vendor'} <= ks or 'product_type' in ks:
                votes['shopify'] = votes.get('shopify', 0) + 4; ev.append('%s: Shopify row keys %s' % (f.name, sorted(ks)[:8]))
            elif ('offers' in ks and ('@type' in ks or 'name' in ks)):
                votes['jsonld'] = votes.get('jsonld', 0) + 4; ev.append('%s: JSON-LD Product object' % f.name)
            else:
                ev.append('%s: dict rows with keys %s (generic)' % (f.name, sorted(ks)[:10]))
        elif first.startswith('[') and '"' in first and 'handle' not in first[:50]:
            votes['shopify'] = votes.get('shopify', 0) + 1; ev.append('%s: compact array rows (shopify_crawl.js?)' % f.name)
        else:
            cols = first.split('\t')
            if len(cols) == 8 and cols[0] == 'P':
                votes['jsonld'] = votes.get('jsonld', 0) + 4; ev.append('%s: jsonld_crawl.js TSV (kind=P, 8 columns)' % f.name)
            elif len(cols) == 8:
                votes['html'] = votes.get('html', 0) + 3; ev.append('%s: html_crawl.js TSV (8 columns)' % f.name)
            elif len(cols) > 1:
                votes['html'] = votes.get('html', 0) + 1; ev.append('%s: TSV with %d columns (shop-specific; columns sniffed by normalize.py)' % (f.name, len(cols)))
    return votes, ev


def verify_selectors(platform, html_texts):
    """Pick, per CFG key, the first candidate selector that matches in the saved HTML; report which were not verifiable."""
    try:
        from bs4 import BeautifulSoup
    except Exception:
        return None, ['bs4 not installed: selectors NOT verified (builder must test them in the page)']
    cand = CFG_CANDIDATES.get(platform) or CFG_CANDIDATES['html']
    cfg, notes = {}, []
    soups = [BeautifulSoup(t, 'html.parser') for t in html_texts[:6]]
    for k in ('card', 'title', 'price', 'img', 'link', 'brand', 'spec', 'specK', 'specV'):
        opts = cand.get(k)
        if opts is None:
            continue
        best = None
        for sel in opts:
            try:
                n = sum(len(s.select(sel)) for s in soups)
            except Exception:
                n = 0
            if n:
                best = (sel, n); break
        if best:
            cfg[k] = best[0]; notes.append('%s: %s matched %d' % (k, best[0], best[1]))
        else:
            cfg[k] = opts[0]; notes.append('%s: NO candidate matched in the sample; default %s kept UNVERIFIED' % (k, opts[0]))
    return cfg, notes


def listing_urls(html_texts, origin=''):
    c = {}
    for t in html_texts:
        for m in LISTING_HINT.finditer(t):
            u = m.group(0)
            if re.search(r'\.(?:jpg|png|css|js|svg|webp)\b', u, re.I) or '/products/' in u:
                continue
            c[u] = c.get(u, 0) + 1
    return [u for u, _ in sorted(c.items(), key=lambda kv: -kv[1])[:40]]


def detect(sample, origin=''):
    sample = Path(sample)
    if not sample.exists():
        raise AutoError('sample %s does not exist' % sample)
    htmls = _html_files(sample)
    rows = _row_files(sample) if not htmls or sample.is_dir() else []
    votes, evidence = {}, []
    texts = [h.read_text(encoding='utf-8', errors='replace') for h in htmls]
    for t in texts:
        for rx, plat, w, label in HTML_SIGNALS:
            if re.search(rx, t, re.I):
                votes[plat] = votes.get(plat, 0) + w
                evidence.append('%s: %s' % (plat, label))
    rv, rev = sniff_rows(rows)
    for k, v in rv.items():
        votes[k] = votes.get(k, 0) + v
    evidence += rev
    if not htmls and not rows:
        raise AutoError('empty sample (no html, jsonl, tsv or chunk files in %s)' % sample)
    # a JSON-LD vote only wins when no store platform has a clear vote (a Shopify page also carries JSON-LD)
    store = {k: v for k, v in votes.items() if k in ('shopify', 'prestashop', 'woocommerce', 'opencart', 'cscart')}
    if store and max(store.values()) >= 3:
        platform = max(store, key=store.get)
    elif votes.get('jsonld'):
        platform = 'jsonld'
    elif votes.get('html'):
        platform = 'html'
    elif texts:
        platform = 'html'; evidence.append('no platform marker: plain HTML')
    else:
        platform = 'unknown'
    plan = {'platform': platform, 'votes': votes, 'evidence': sorted(set(evidence)), 'origin': origin or None,
            'extractor': EXTRACTORS.get(platform), 'sample_files': [str(x.name) for x in (htmls + rows)][:20]}
    if platform == 'opencart':
        plan['steps'] = list(CRAWL_STEPS)
        plan['listing_urls'] = ['/index.php?route=extension/feed/google_sitemap']
    elif platform == 'cscart':
        plan['steps'] = list(CRAWL_STEPS)
        plan['listing_urls'] = ['/sitemap.xml']
    elif platform == 'shopify':
        plan['cfg'] = {'handles_from': '/collections.json?limit=250&page=N', 'products': '/collections/<handle>/products.json?limit=250&page=N', 'cap': 700}
        plan['listing_urls'] = ['/collections.json']
        plan['pagination'] = {'param': 'page', 'size': 250, 'stop': 'empty products[]'}
        plan['notes'] = ['keep collections of every product (category signal)', 'variants[].grams is shipping weight, never pack weight']
        plan['steps'] = list(CRAWL_STEPS)
    elif platform == 'jsonld':
        plan['cfg'] = {'origin': origin or 'location.origin', 'listPaths': listing_urls(texts, origin) or ['<fill from one listing page>'], 'pageParam': 'page', 'maxPages': 6, 'cap': 600, 'delayMs': 250, 'detail': False}
        plan['listing_urls'] = plan['cfg']['listPaths']
        plan['pagination'] = {'param': 'page', 'note': 'check the log: +0 on page 1 = wrong param or no JSON-LD'}
        plan['steps'] = list(CRAWL_STEPS)
    elif platform in ('prestashop', 'woocommerce', 'html'):
        cfg, notes = verify_selectors(platform, texts) if texts else (None, ['no saved HTML: selectors are the platform defaults, UNVERIFIED'])
        base = CFG_CANDIDATES[platform]
        cfg = cfg or {k: (v[0] if isinstance(v, list) else v) for k, v in base.items()}
        cfg['pageSuffix'] = base['pageSuffix']
        if base.get('flagsStock'):
            cfg['flagsStock'] = base['flagsStock']
        cfg.update({'detail': True, 'cap': 600, 'delay': 250})
        lu = listing_urls(texts, origin)
        cfg['cats'] = [{'rc': 'c%d' % (i + 1), 'path': u, 'pages': 5} for i, u in enumerate(lu[:12])] or [{'rc': 'c1', 'path': '<fill from the shop menu>', 'pages': 5}]
        plan['cfg'], plan['selector_notes'] = cfg, notes
        plan['listing_urls'] = [c['path'] for c in cfg['cats']]
        plan['pagination'] = {'suffix_js': base['pageSuffix'], 'stop': 'no cards on the page'}
        plan['steps'] = list(CRAWL_STEPS)
    else:
        plan['steps'] = ['platform unknown: read one listing and one product page by hand, then rerun with saved html']
    plan['guard'] = 'read-only GET; stop on CAPTCHA, bot check, age gate or login; never bypass'
    return plan


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('sample'); ap.add_argument('--origin', default=''); ap.add_argument('--out', default='crawl_plan.json')
    a = ap.parse_args(argv)
    plan = detect(a.sample, a.origin)
    jdump(plan, a.out)
    print('platform=%s extractor=%s votes=%s -> %s' % (plan['platform'], plan.get('extractor'), plan['votes'], a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
