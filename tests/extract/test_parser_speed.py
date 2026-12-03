"""Parser speed: a page is parsed once (shared lxml parse) and a schema validator is built once. Synthetic pages, no shop data."""
import json
import time

import jsonschema

from portmatch.extract import page_facts as PF
from portmatch.extract import rows as R

URL = 'https://www.shop-b.example.test/p/cord-set-12/'
LD = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"Cord &amp; set %d","sku":"AB-%d",'
      '"offers":{"@type":"Offer","price":"12,50","priceCurrency":"RON","availability":"https://schema.org/InStock"}}</script>')


def synthetic_page(i):
    rows = ''.join('<tr><td>Key %d</td><td>Value %d mm</td></tr>' % (n, n) for n in range(25))
    menu = ''.join('<li><a href="/c/%d">Category %d</a></li>' % (n, n) for n in range(60))
    return ('<html><head><title>x</title>' + LD % (i, i) + '</head><body><ul class="menu">' + menu + '</ul><div id="main"><h1>Cord set %d</h1>'
            '<table class="spec">' % i + rows + '</table><div id="rel_1"><a href="/p-1/">One</a><a href="/p-2/">Two</a></div></div></body></html>').encode('utf-8')


def test_one_page_is_parsed_once_for_row_and_facts(monkeypatch):
    calls = []
    real = PF.BeautifulSoup
    monkeypatch.setattr(PF, 'BeautifulSoup', lambda *a, **k: calls.append(1) or real(*a, **k))
    PF._last[:] = [None, None]
    body = synthetic_page(1)
    R.extract_row(body, URL, {})
    PF.page_facts(body, URL, 'product')
    assert len(calls) == 1
    PF.page_facts(synthetic_page(1), URL, 'product')     # another body object: parsed again
    assert len(calls) == 2


def test_str_and_bytes_bodies_give_the_same_row():
    body = synthetic_page(2)
    assert R.extract_row(body, URL, {}) == R.extract_row(body.decode('utf-8'), URL, {})


def test_schema_validator_is_built_once(monkeypatch):
    built = []
    real = jsonschema.Draft202012Validator
    monkeypatch.setattr(PF.jsonschema, 'Draft202012Validator', lambda *a, **k: built.append(1) or real(*a, **k))
    monkeypatch.setattr(PF, '_VALIDATOR', None)
    for i in range(3):
        PF.page_facts(synthetic_page(i), URL, 'product')
    assert len(built) == 1


def test_a_bad_facts_dict_still_fails_the_schema():
    f = PF.page_facts(synthetic_page(3), URL, 'product')
    assert not list(PF._validator().iter_errors(f))
    assert list(PF._validator().iter_errors(dict(f, related=[{'block': 'x'}])))


def test_pages_per_second_is_not_slow():
    pages = [synthetic_page(i) for i in range(60)]
    t = time.perf_counter()
    for b in pages:
        R.extract_row(b, URL, {})
        PF.page_facts(b, URL, 'product')
    rate = len(pages) / (time.perf_counter() - t)
    assert rate > 5, '%.0f pages/s' % rate       # a loose floor, far below the usual speed: it only catches a return to the slow path


def test_selector_prefilter_only_skips_selectors_that_cannot_match():
    soup = PF.parse_html(b'<div id="a1" class="box wide"><p class="x">t</p><span data-k="v.w">s</span></div>')
    assert PF.select(soup, 'div.box p.x') and PF.select(soup, '#a1 > p') and PF.select(soup, 'span[data-k="v.w"]')
    assert PF.select(soup, 'p.missing') == [] and PF.select(soup, 'p.x, p.missing') and PF.select_one(soup, '.nope') is None
    assert not PF.may_match(soup, 'div.box.gone') and PF.may_match(soup, 'p:not(.gone)') and PF.may_match(soup, 'p:first-child.gone')
    assert list(PF.iselect(soup, '.box')) and list(PF.iselect(soup, '.nope')) == []
