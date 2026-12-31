"""rows: the visible description and specification blocks of a page are read together with the structured text (JSON-LD, meta tags)."""
import pytest

from portmatch.extract import rows as R

U = 'https://shop.test/p/item-1'
LD = '<script type="application/ld+json">{"@type":"Product","name":"T","sku":"S","description":%s}</script>'


def desc(body, ld='"Short text."', cfg=None):
    r, info = R.extract_row(('<html><head>%s</head><body><h1>T</h1>%s</body></html>' % (LD % ld if ld else '', body)).encode('utf-8'), U, cfg)
    return r['desc'] if r else None


@pytest.mark.parametrize('block', [
    '<div id="tab-description">%s</div>', '<div class="product attribute description"><div class="value">%s</div></div>',
    '<div class="product__description rte">%s</div>', '<div id="content_description">%s</div>', '<div class="tab-pane" id="description">%s</div>',
    '<div class="description-tab"><div class="_descriptionTab">%s</div></div>', '<div class="pr-descriere">%s</div>',
    '<div id="tab-specification">%s</div>', '<div class="woocommerce-product-details__short-description">%s</div>'])
def test_the_page_block_is_added_to_the_structured_text(block):
    assert desc(block % '<p>Width: 12 cm</p><p>Second line.</p>') == 'Short text. | Width: 12 cm | Second line.'


def test_a_block_that_holds_the_structured_text_replaces_it():
    assert desc('<div id="tab-description"><p>Short text.</p><p>Width: 12 cm</p></div>') == 'Short text. | Width: 12 cm'
    assert desc('<div id="tab-description"><p>Short text with more.</p><p>Width: 12 cm</p></div>', '"Short text with..."') == 'Short text with more. | Width: 12 cm'


def test_a_line_the_structured_text_holds_is_not_written_twice():
    assert desc('<div id="tab-description"><p>Width: 12 cm</p><p>New.</p></div>', '"Intro. Width: 12 cm."') == 'Intro. Width: 12 cm. | New.'


def test_a_short_value_is_not_lost_inside_a_longer_number():
    assert desc('<div id="tab-description"><p>2 mm</p></div>', '"Hole 12 mm."') == 'Hole 12 mm. | 2 mm'


def test_two_blocks_and_nested_blocks_give_each_line_once():
    b = '<div class="product-short-description">Brief 5 mm.</div><div class="product-description"><div class="description">Long text.</div></div>'
    assert desc(b) == 'Short text. | Brief 5 mm. | Long text.'


def test_blocks_of_other_products_cookies_and_page_frame_are_not_read():
    for wrap in ('<div class="related-products">%s</div>', '<div class="cookie-notice">%s</div>', '<footer>%s</footer>', '<nav>%s</nav>', '<form>%s</form>'):
        assert desc(wrap % '<div class="product-description">Other 9 cm.</div>') == 'Short text.'
    inner = '<div id="tab-description">Own text.<div class="related">Other 9 cm.</div><script>var x = 1</script><form>Ask us</form></div>'
    assert desc(inner) == 'Short text. | Own text.'


def test_a_block_class_that_repeats_is_a_list_of_products():
    assert desc('<div class="product-description">Other 9 cm.</div>' * 4) == 'Short text.'


def test_table_rows_keep_their_cells_apart():
    two = '<div id="tab-description"><table><tr><th>Width</th><td>12 cm</td></tr><tr><td>Mass:</td><td>3 kg</td></tr></table></div>'
    assert desc(two) == 'Short text. | Width: 12 cm | Mass: 3 kg'


def test_a_table_with_one_data_row_is_read_and_a_size_chart_is_not():
    one = '<table><tr><th>Size</th><th>Width</th><th>Neck</th></tr><tr><td>L</td><td>2 cm</td><td>40 cm</td></tr></table>'
    assert desc('<div id="tab-description">%s</div>' % one) == 'Short text. | Size: L | Width: 2 cm | Neck: 40 cm'
    chart = one.replace('</table>', '<tr><td>XL</td><td>3 cm</td><td>50 cm</td></tr></table>')
    assert desc('<div id="tab-description">Intro. %s</div>' % chart) == 'Short text. | Intro.'      # which row is this product: unknown


def test_the_shop_selector_still_wins_alone():
    assert desc('<div id="d">Shop block.</div><div id="tab-description">Other tab.</div>', cfg={'desc': '#d'}) == 'Shop block.'


def test_a_very_long_block_is_a_page_wrapper_and_is_not_read():
    assert desc('<div class="description">%s</div>' % ('<p>Many words here 12 cm.</p>' * 2000)) == 'Short text.'


KV = ('<div class="r"><span>Ports</span><span>8 x RJ-45</span></div>', '<div class="r"><span>Speed:</span><span>1000 Mbps</span></div>',
      '<div class="r"><span>Mass</span><span>60 g</span></div>')


def test_rows_of_two_elements_are_key_value_lines():
    assert desc('<div id="tab-description"><p>Text.</p><div>%s</div></div>' % ''.join(KV), '"Intro."') == 'Intro. | Text. | Ports: 8 x RJ-45 | Speed: 1000 Mbps | Mass: 60 g'
    dl = '<dl><dt>Ports</dt><dd>8</dd><dt>Mass</dt><dd>60 g</dd></dl>'
    assert desc('<div id="tab-description">%s</div>' % dl) == 'Short text. | Ports: 8 | Mass: 60 g'


def test_two_such_elements_are_no_table():
    assert desc('<div id="tab-description"><div>%s</div></div>' % ''.join(KV[:2])) == 'Short text. | Ports8 x RJ-45 | Speed:1000 Mbps'


def test_block_rows_are_the_spec_when_the_page_has_no_other_spec():
    html = '<html><head>%s</head><body><h1>T</h1><div id="tab-specification"><div>%s</div></div></body></html>' % (LD % '"Short."', ''.join(KV))
    assert R.extract_row(html.encode(), U)[0]['spec'] == {'Ports': '8 x RJ-45', 'Speed': '1000 Mbps', 'Mass': '60 g'}
    woo = html.replace('</body>', '<table class="shop_attributes"><tr><th>Colour</th><td>Red</td></tr></table></body>')
    assert R.extract_row(woo.encode(), U)[0]['spec'] == {'Colour': 'Red'}
