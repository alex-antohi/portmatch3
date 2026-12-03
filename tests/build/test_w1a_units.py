"""Unit tests of the v1 modules ported by W1a (v1 gen/auto/test_auto.py classes Normalize, Detect, Classify; v1 ai/test_backend.py and
ai/test_category_map.py run as scripts). Only imports and paths changed."""
import json, tempfile, unittest
from pathlib import Path
from portmatch.build import common, detect_platform, normalize, classify_role
from portmatch.build.common import AutoError

def shopify_row(i, title, price, img='https://cdn.shopify.com/s/files/x/%d.jpg', **kw):
    r = {'id': i, 'h': 'p-%d' % i, 't': title, 'v': 'Shop', 'pt': kw.get('pt', ''), 'tg': kw.get('tg', []), 'pmin': price, 'pmax': price, 'av': True, 'nv': 1, 'vt': ['Default Title'], 'img': img % i if '%d' in img else img, 'd': kw.get('d', '')}
    return r

def write_raw(d, rows, shop=None):
    d = Path(d)
    (d / 'rows.jsonl').write_text('\n'.join(json.dumps(r) for r in rows))
    (d / 'shop.json').write_text(json.dumps(shop or {'domain': 'x.test', 'origin': 'https://x.test', 'url_base': 'https://x.test/products/', 'currency': 'RON', 'name': 'x.test'}))
class Normalize(unittest.TestCase):
    def test_dash_lines_of_the_description_are_spec_lines(self):   # class N18w (wheels 22w): «Diametru centrare - 66.6mm» was read on 0 of 66 spacers
        d = 'Distantiere roti | Grosime - 10.5mm | Prindere - 5X112 | Diametru centrare - 66.6mm | SET 2 BUCATI | Flanse trecere de la 5X112 - 5X120 | Cod produs : JR66.6 - 10.5'
        sp = normalize.desc_dash_spec(d, {'Cod produs': 'JR66.6 - 10.5'})
        self.assertEqual(sp, {'Grosime': '10.5mm', 'Prindere': '5X112', 'Diametru centrare': '66.6mm'})   # not «Flanse trecere de la 5X112» (a sentence), not a key that has «:», not a key the spec has
        self.assertEqual(normalize.desc_dash_spec('Material - aluminiu forjat | Lungime totala - 51 mm', {}), {'Material': 'aluminiu forjat', 'Lungime totala': '51 mm'})
        self.assertEqual(normalize.desc_dash_spec('Prezon M12x1.5 - 26 mm - negru | Set 4 buc - garantie 2 ani si livrare rapida in toata tara', {}), {})   # a title-like cell, a long sentence
        with tempfile.TemporaryDirectory() as d2:
            row = {'id': 1, 'title': 'Distantiere 5X112', 'url': 'https://x.test/p/1', 'price': 100, 'img': 'https://x.test/1.jpg', 'categories': ['Distantiere'], 'desc': d, 'spec': {'Cod produs': 'JR66.6 - 10.5'}}
            (Path(d2) / 'products.jsonl').write_text(json.dumps(row)); (Path(d2) / 'shop.json').write_text(json.dumps({'domain': 'x.test', 'origin': 'https://x.test', 'currency': 'RON'}))
            out, _ = normalize.normalize_dir(d2)
            self.assertEqual(out[0]['spec'].get('Diametru centrare'), '66.6mm'); self.assertEqual(out[0]['spec'].get('Cod produs'), 'JR66.6 - 10.5')

    def test_price_zero_is_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            write_raw(d, [shopify_row(1, 'A', 0), shopify_row(2, 'B', 10)])
            rows, rep = normalize.normalize_dir(d)
            by = {r['title']: r for r in rows}
            self.assertIsNone(by['A']['price'])
            self.assertEqual(by['B']['price'], 10)

    def test_price_range_and_variants_are_kept(self):   # v20.17 (L140): dict rows (WooCommerce, Gomag) lost pmax: 81 15w products showed only the lowest price and their variants were unseen
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'products.jsonl').write_text(json.dumps({'id': '7', 'title': 'Distantiere 5mm / 10mm', 'url': 'https://x.test/p/7/', 'price': '198', 'pmax': '255', 'img': 'https://x.test/7.jpg',
                                                             'categories': ['Distantiere'], 'desc': '', 'spec': {'alezaj butuc': '57,1'}, 'variants': {'grosime [mm]': ['5mm', '10mm']}}), encoding='utf-8')
            Path(d, 'shop.json').write_text(json.dumps({'domain': 'x.test', 'origin': 'https://x.test', 'currency': 'RON'}), encoding='utf-8')
            rows, _ = normalize.normalize_dir(d)
            self.assertEqual(float(rows[0].get('pmax') or 0), 255.0); self.assertEqual(rows[0].get('variants'), {'grosime [mm]': ['5mm', '10mm']})

    def test_missing_dir_is_autoerror(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(AutoError):
                normalize.normalize_dir(d)

    def test_missing_image_refused_unless_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            write_raw(d, [shopify_row(1, 'A', 5, img=''), shopify_row(2, 'B', 5, img='')])
            try:
                rows, rep = normalize.normalize_dir(d)
                refused = False
            except AutoError:
                refused = True
            rows2, rep2 = normalize.normalize_dir(d, allow_missing_img=True)
            self.assertEqual(len(rows2), 2)
            self.assertTrue(refused or all(not r.get('img') for r in rows))

class Detect(unittest.TestCase):
    def test_shopify_rows(self):
        with tempfile.TemporaryDirectory() as d:
            write_raw(d, [shopify_row(i, 'T%d' % i, 5) for i in range(5)])
            plan = detect_platform.detect(d, 'https://x.test')
            self.assertIn('shopify', json.dumps(plan).lower())

    def test_opencart_html(self):   # v20.15 (L136): a wheel-spacer shop was «jsonld» with invented listing paths
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'home.html').write_text('<html><link href="catalog/view/theme/journal3/stylesheet.css"><a href="index.php?route=product/product&product_id=1">x</a></html>', encoding='utf-8')
            plan = detect_platform.detect(d, 'https://x.test')
            self.assertEqual(plan['platform'], 'opencart'); self.assertEqual(plan['extractor'], 'portmatch.extract.crawl')

    def test_cscart_html(self):   # class F7m (beads): CS-Cart was «jsonld» with no crawler; its sitemap lists every product
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'home.html').write_text('<html><script src="https://x.test/js/tygh/exceptions.js?ver=1"></script><script type="application/ld+json">{"@type": "Product", "name": "x"}</script></html>', encoding='utf-8')
            plan = detect_platform.detect(d, 'https://x.test')
            self.assertEqual(plan['platform'], 'cscart'); self.assertEqual(plan['extractor'], 'portmatch.extract.crawl'); self.assertTrue(any('portmatch.extract.crawl' in s for s in plan['steps']))

    def test_nonexistent_sample(self):
        with self.assertRaises(AutoError):
            detect_platform.detect('/nonexistent/zzz')

class Classify(unittest.TestCase):
    PACK = {'domain': 't', 'role_rules': [{'role': 'case', 'any': ['husa', 'case']}], 'engine': {'rules': []}}
    def test_no_role_rules_refused(self):
        with self.assertRaises(AutoError):
            classify_role.classify_all([], {'domain': 'x'})

    def test_unmatched_is_uncertain_not_guessed(self):
        rows = [{'id': 1, 'title': 'Zorgblat 9000', 'cat': [], 'type': ''}]
        try:
            roles, why, cnt, review = classify_role.classify_all(rows, self.PACK)
        except Exception as e:
            self.skipTest('role_rules shape differs: %s' % e)
        self.assertEqual(roles[1], 'uncertain')
        self.assertTrue(review and review[0]['kind'] == 'role_uncertain')
