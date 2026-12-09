"""golden.find_product: a held-out URL and the crawled URL of the same product can differ in the category folder or in a code
after the slug (PrestaShop: `/<category>/<id>-<slug>[-<ean>].html`; the shop answers every form). The leading numeric id of the
last path part is the shop's own product id: when no URL matches, it finds the product, and it must be exactly one."""
from portmatch.measure import golden

P = [{'u': 'piatra-hematit/878-hematit-magnetic-auriu-0684611955975.html', 't': 'Margele hematit'},
     {'u': 'margele/964-chipsuri-granat-0684611955807.html', 't': 'Chipsuri granat'},
     {'u': 'margele/96-alt-produs.html', 't': 'Alt produs'},
     {'u': 'a/500-x.html', 't': 'X'}, {'u': 'b/500-y.html', 't': 'Y'}]


def test_path_id_finds_the_product_in_another_category_with_a_code():
    assert golden.find_product(P, 'https://shop.example.test/margele-pietre-semipretioase/878-hematit-magnetic-auriu.html')[0] == P[0]['u']
    assert golden.find_product(P, 'https://shop.example.test/margele/964-chipsuri-granat.html')[0] == P[1]['u']


def test_path_id_is_exact_and_unique():
    assert golden.find_product(P, 'https://s.ro/margele/9-nimic.html')[1] == 'product not found'   # 9 is not 96 nor 964
    assert golden.find_product(P, 'https://s.ro/c/500-z.html')[1] == 'ambiguous (2 products)'


def test_exact_url_still_wins():
    Q = P + [{'u': 'c/878-hematit.html', 't': 'Hematit 2'}]
    assert golden.find_product(Q, 'https://s.ro/c/878-hematit.html')[0] == 'c/878-hematit.html'


def test_title_text_ignores_double_spaces():
    R = [{'u': 'x/1-a.html', 't': 'Mărgele hematit auriu  8mm 40cm'}]
    assert golden.find_product(R, 'hematit auriu 8mm')[0] == 'x/1-a.html'
