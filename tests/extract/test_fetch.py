"""Tests for portmatch.extract.fetch. No network: a fake opener, a fake clock and a fake sleep."""
import hashlib

import pytest

from portmatch.extract.fetch import CrawlStop, FetchError, Fetcher, UrlRefused, robots_stop, safe_url

ORIGIN = 'https://shop.example'
OK_HTML = b'<html><head><title>Item</title></head><body>hello</body></html>'


class Fake:
    """Routes: url -> (status, final_url, headers, body) | list of such | Exception. Records every call."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []
        self.now = 1000.0
        self.sleeps = []

    def opener(self, url, headers, timeout):
        self.calls.append((url, headers))
        r = self.routes.get(url, self.routes.get('*'))
        if isinstance(r, list):
            r = r.pop(0) if len(r) > 1 else r[0]
        if isinstance(r, Exception):
            raise r
        if r is None:
            r = (404, url, {}, b'')
        status, final, hdrs, body = r
        return status, final or url, hdrs, body

    def sleep(self, s):
        self.sleeps.append(s)
        self.now += s

    def clock(self):
        return self.now

    def urls(self):
        return [c[0] for c in self.calls]


def page(url=None, body=OK_HTML, status=200):
    return (status, url, {'Content-Type': 'text/html; charset=utf-8'}, body)


def make(routes, robots=b'User-agent: *\nDisallow: /private/\n', **kw):
    routes = dict(routes)
    if robots is not None and (ORIGIN + '/robots.txt') not in routes:
        routes[ORIGIN + '/robots.txt'] = (200, None, {}, robots)
    f = Fake(routes)
    fetcher = Fetcher(ORIGIN, user_agent='portmatch-research/2 (read-only)', opener=f.opener, sleep=f.sleep, clock=f.clock, **kw)
    return fetcher, f


def test_user_agent_required():
    with pytest.raises(ValueError):
        Fetcher(ORIGIN, user_agent='')


def test_ok_result_fields_and_headers():
    fx, f = make({ORIGIN + '/p/1': page()})
    r = fx.fetch('/p/1')
    assert (r.url, r.final_url, r.status, r.body) == (ORIGIN + '/p/1', ORIGIN + '/p/1', 200, OK_HTML)
    assert r.content_type.startswith('text/html')
    assert r.fetched_at.endswith('Z') and len(r.fetched_at) == 20
    assert f.calls[-1][1]['User-Agent'] == 'portmatch-research/2 (read-only)'


def test_robots_loaded_once_with_text_and_hash():
    fx, f = make({ORIGIN + '/a': page(), ORIGIN + '/b': page()})
    fx.fetch('/a')
    fx.fetch('/b')
    assert f.urls().count(ORIGIN + '/robots.txt') == 1
    assert fx.robots_text.startswith('User-agent')
    assert fx.robots_sha256 == hashlib.sha256(fx.robots_text.encode()).hexdigest()


def test_robots_path_deny_sends_no_request():
    fx, f = make({ORIGIN + '/private/x': page()})
    with pytest.raises(UrlRefused) as e:
        fx.fetch('/private/x')
    assert 'robots' in e.value.reason
    assert ORIGIN + '/private/x' not in f.urls()
    assert fx.allowed('/public/x') and not fx.allowed('/private/x')


def test_crawl_delay_honoured():
    fx, f = make({ORIGIN + '/a': page(), ORIGIN + '/b': page()}, robots=b'User-agent: *\nCrawl-delay: 5\n', delay=1.0)
    fx.fetch('/a')
    fx.fetch('/b')
    assert fx.crawl_delay == 5.0
    assert max(f.sleeps) == pytest.approx(5.0)


def test_small_crawl_delay_does_not_lower_our_delay():
    fx, f = make({ORIGIN + '/a': page()}, robots=b'User-agent: *\nCrawl-delay: 1\n', delay=3.0)
    fx.fetch('/a')
    assert fx.min_interval == 3.0


def test_delay_between_requests():
    fx, f = make({ORIGIN + '/a': page(), ORIGIN + '/b': page()}, delay=2.0)
    fx.fetch('/a')
    n = len(f.sleeps)
    fx.fetch('/b')
    assert f.sleeps[n:] == [pytest.approx(2.0)]


def test_no_wait_when_enough_time_passed():
    fx, f = make({ORIGIN + '/a': page(), ORIGIN + '/b': page()}, delay=2.0)
    fx.fetch('/a')
    n = len(f.sleeps)
    f.now += 10
    fx.fetch('/b')
    assert len(f.sleeps) == n


@pytest.mark.parametrize('status', [429, 403])
def test_block_status_stops(status):
    fx, f = make({ORIGIN + '/a': (status, None, {}, b'no')})
    with pytest.raises(CrawlStop) as e:
        fx.fetch('/a')
    assert e.value.status == status
    assert f.urls().count(ORIGIN + '/a') == 1  # no retry


@pytest.mark.parametrize('body', [
    b'<html><body>Please verify you are human</body></html>',
    b'<html><title>Just a moment...</title></html>',
    b'<html><div class="g-recaptcha">captcha</div></html>',
    b'<html><h1>Access Denied</h1></html>',
])
def test_bot_page_stops(body):
    fx, _ = make({ORIGIN + '/a': page(body=body)})
    with pytest.raises(CrawlStop) as e:
        fx.fetch('/a')
    assert 'bot' in e.value.reason


def test_bot_word_on_real_jsonld_page_is_not_a_stop():
    body = b'<html><script type="application/ld+json">{}</script><script>var captcha=1</script></html>'
    fx, _ = make({ORIGIN + '/a': page(body=body)})
    assert fx.fetch('/a').status == 200


@pytest.mark.parametrize('final', [ORIGIN + '/login?back=x', ORIGIN + '/index.php?route=account/login', ORIGIN + '/autentificare'])
def test_login_redirect_stops(final):
    fx, _ = make({ORIGIN + '/a': page(url=final)})
    with pytest.raises(CrawlStop) as e:
        fx.fetch('/a')
    assert 'login' in e.value.reason


def test_redirect_to_other_host_stops():
    fx, _ = make({ORIGIN + '/a': page(url='https://other.example/a')})
    with pytest.raises(CrawlStop):
        fx.fetch('/a')


def test_normal_redirect_is_kept():
    fx, _ = make({ORIGIN + '/a': page(url=ORIGIN + '/b')})
    r = fx.fetch('/a')
    assert r.final_url == ORIGIN + '/b' and r.url == ORIGIN + '/a'


def test_age_gate_stops():
    body = b'<html><body><h2>Age verification</h2> Are you over 18?</body></html>'
    fx, _ = make({ORIGIN + '/a': page(body=body)})
    with pytest.raises(CrawlStop) as e:
        fx.fetch('/a')
    assert 'age gate' in e.value.reason


def test_retry_503_then_success():
    fx, f = make({ORIGIN + '/a': [page(status=503, body=b'x'), page()]})
    r = fx.fetch('/a')
    assert r.status == 200
    assert f.urls().count(ORIGIN + '/a') == 2
    assert 2.0 in f.sleeps  # backoff


def test_retry_gives_up_after_two_retries():
    fx, f = make({ORIGIN + '/a': page(status=503, body=b'x')})
    with pytest.raises(FetchError) as e:
        fx.fetch('/a')
    assert e.value.status == 503
    assert f.urls().count(ORIGIN + '/a') == 3
    assert not isinstance(e.value, CrawlStop)


def test_timeout_retried_then_ok():
    fx, f = make({ORIGIN + '/a': [TimeoutError('slow'), page()]})
    assert fx.fetch('/a').status == 200
    assert f.urls().count(ORIGIN + '/a') == 2


def test_timeout_gives_up():
    fx, f = make({ORIGIN + '/a': TimeoutError('slow')})
    with pytest.raises(FetchError):
        fx.fetch('/a')
    assert f.urls().count(ORIGIN + '/a') == 3


def test_network_error_not_retried():
    fx, f = make({ORIGIN + '/a': ConnectionResetError('reset')})
    with pytest.raises(FetchError):
        fx.fetch('/a')
    assert f.urls().count(ORIGIN + '/a') == 1


def test_cut_chunked_body_is_a_fetch_error():
    """Bug (real crawl, 2026-12-11): a chunked body cut short (http.client.IncompleteRead) crashed the whole crawl. It is a fetch error of that URL."""
    import http.client
    fx, f = make({ORIGIN + '/a': http.client.IncompleteRead(b'<html>part', 500)})
    with pytest.raises(FetchError) as e:
        fx.fetch('/a')
    assert 'network error' in e.value.reason and f.urls().count(ORIGIN + '/a') == 1


def test_default_opener_cut_body_is_a_fetch_error(monkeypatch):
    """the real opener: urlopen answers, then read() of the body raises IncompleteRead"""
    import http.client
    import urllib.request
    from portmatch.extract import fetch as FX

    class Resp:
        status = 200
        headers = {'Content-Type': 'text/html'}
        def geturl(self): return ORIGIN + '/a'
        def read(self): raise http.client.IncompleteRead(b'<html>part', 500)
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr(urllib.request, 'urlopen', lambda req, timeout=None: Resp())
    fx = Fetcher(ORIGIN, opener=FX.default_opener, sleep=lambda s: None)
    fx._rp, fx.robots_status = FX.Robots(''), 200
    with pytest.raises(FetchError):
        fx.fetch('/a')


def test_off_host_refused_without_request():
    fx, f = make({})
    for u in ('https://other.example/x', 'http://evil.example/'):
        with pytest.raises(UrlRefused) as e:
            fx.fetch(u)
        assert 'host' in e.value.reason
    assert f.calls == []  # not even robots.txt


@pytest.mark.parametrize('u', [
    '/search?q=abc', '/cautare/x', '/cart', '/checkout/step1', '/my-account', '/login', '/register',
    '/index.php?route=checkout/cart', '/catalog?search=abc', '/index.php?controller=cart', '/cos',
])
def test_search_cart_account_refused(u):
    fx, f = make({})
    with pytest.raises(UrlRefused):
        fx.fetch(u)
    assert f.calls == []


@pytest.mark.parametrize('u', ['/piese-sticla/', '/p/cartof-123', '/produse/search-engine-optim', '/categorie?page=2'])
def test_normal_urls_pass_the_pattern(u):
    fx, f = make({'*': page()})
    assert fx.refusal(u) is None


def test_non_ascii_url_made_safe():
    assert safe_url('https://shop.example/piese décor/a b') == 'https://shop.example/piese%20d%C3%A9cor/a%20b'
    assert safe_url('https://shop.example/a%20b') == 'https://shop.example/a%20b'
    fx, f = make({'*': page()})
    r = fx.fetch('/piese-décor 1')
    assert f.urls()[-1] == ORIGIN + '/piese-d%C3%A9cor%201'
    assert r.url == ORIGIN + '/piese-d%C3%A9cor%201'


def test_404_is_a_normal_result():
    fx, _ = make({ORIGIN + '/gone': (404, None, {}, b'not found')})
    r = fx.fetch('/gone')
    assert r.status == 404 and r.body == b'not found'


def test_robots_5xx_stops():
    fx, f = make({ORIGIN + '/robots.txt': (503, None, {}, b'')}, robots=None)
    with pytest.raises(CrawlStop) as e:
        fx.fetch('/a')
    assert 'robots' in e.value.reason
    assert ORIGIN + '/a' not in f.urls()


def test_robots_403_stops():
    fx, _ = make({ORIGIN + '/robots.txt': (403, None, {}, b'')}, robots=None)
    with pytest.raises(CrawlStop):
        fx.load_robots()


def test_robots_404_allows_all():
    fx, f = make({ORIGIN + '/robots.txt': (404, None, {}, b''), ORIGIN + '/private/x': page()}, robots=None)
    assert fx.fetch('/private/x').status == 200
    assert fx.robots_status == 404 and fx.robots_text == ''


def test_robots_disallow_all_stops():
    fx, _ = make({}, robots=b'User-agent: *\nDisallow: /\n')
    with pytest.raises(CrawlStop):
        fx.load_robots()


def test_ai_agent_group_stops():
    fx, _ = make({}, robots=b'User-agent: GPTBot\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: *\nDisallow:\n')
    with pytest.raises(CrawlStop) as e:
        fx.load_robots()
    assert 'AI agent' in e.value.reason


def test_ai_agent_partial_disallow_does_not_stop():
    assert robots_stop('User-agent: GPTBot\nDisallow: /private/\n') is None


def test_content_signal_ai_input_no_stops():
    fx, _ = make({}, robots=b'User-agent: *\nAllow: /\nContent-Signal: search=yes, ai-train=no, ai-input=no\n')
    with pytest.raises(CrawlStop) as e:
        fx.load_robots()
    assert 'content signal' in e.value.reason


def test_content_signal_ai_train_no_alone_is_fine():
    assert robots_stop('Content-Signal: search=yes, ai-train=no, ai-input=yes\n') is None


def test_own_agent_group_disallow_path():
    fx, f = make({ORIGIN + '/x/1': page()}, robots=b'User-agent: portmatch-research\nDisallow: /x/\n')
    with pytest.raises(UrlRefused):
        fx.fetch('/x/1')
    assert ORIGIN + '/x/1' not in f.urls()


def test_robots_two_star_groups_count_as_one():
    """a shop repeats `User-agent: *` further down with a delay and more rules: both groups count (RFC 9309, 2.2.1)"""
    txt = b'User-agent: *\nDisallow: /a/\n\nUser-agent: OtherBot\nAllow: /\nCrawl-delay: 1\n\nUser-agent: *\nDisallow: /b/\nCrawl-delay: 10\n'
    fx, f = make({}, robots=txt, delay=1.0)
    assert not fx.allowed('/a/x') and not fx.allowed('/b/x') and fx.allowed('/c')
    assert fx.min_interval == 10


@pytest.mark.parametrize('path, ok', [
    ('/x?filter_color=1', False), ('/x?a=1&filter_size=2', False), ('/x?page=2', True),     # `*` is any text
    ('/doc/a.pdf', False), ('/doc/a.pdf?v=1', True),                                        # `$` is the end
    ('/shop/open/x', True), ('/shop/x', False),                                             # the longest rule wins, in any order
    ('/same', True),                                                                        # a tie: allow wins
    ('/p%C4%83/x', False), ('/pă/x', False),                                                # the two spellings are one path
])
def test_robots_wildcards_and_the_longest_rule(path, ok):
    txt = ('User-agent: *\nDisallow: /*?filter_\nDisallow: /*&filter_\nDisallow: /*.pdf$\nDisallow: /shop/\nAllow: /shop/open/\n'
           'Disallow: /same\nAllow: /same\nDisallow: /pă/\nDisallow:\n').encode()
    fx, _ = make({}, robots=txt)
    assert fx.allowed(path) is ok


def test_robots_a_group_for_our_name_replaces_the_star_group():
    fx, _ = make({}, robots=b'User-agent: *\nDisallow: /a/\nCrawl-delay: 9\n\nUser-agent: portmatch-research\nDisallow: /b/\n', delay=1.0)
    assert fx.allowed('/a/x') and not fx.allowed('/b/x') and fx.min_interval == 1.0


def test_robots_fetch_uses_same_opener_and_agent():
    fx, f = make({})
    fx.load_robots()
    assert f.calls[0][0] == ORIGIN + '/robots.txt'
    assert f.calls[0][1]['User-Agent'].startswith('portmatch-research/2')


def test_age_gate_stops_even_with_product_jsonld():
    # lead decision: a page that holds JSON-LD behind an age gate is still an age gate; we never read past it
    body = (b'<html><head><script type="application/ld+json">{"@type": "Product", "name": "x"}</script></head>'
            b'<body><div class="modal">Are you over 18? Please confirm your age.</div></body></html>')
    fx, f = make({ORIGIN + '/p/9': page(body=body)})
    with pytest.raises(CrawlStop) as e:
        fx.fetch('/p/9')
    assert 'age' in e.value.reason


# ---- conditional GET (task K3) ----
def test_validators_kept_and_conditional_get_sends_them():
    hdrs = {'Content-Type': 'text/html', 'ETag': '"v1"', 'Last-Modified': 'Tue, 01 Dec 2026 10:00:00 GMT'}
    fx, f = make({ORIGIN + '/p/1': [(200, None, hdrs, OK_HTML), (304, None, {'ETag': '"v1"'}, b'')]})
    r = fx.fetch('/p/1')
    assert (r.etag, r.last_modified) == ('"v1"', 'Tue, 01 Dec 2026 10:00:00 GMT')
    assert 'If-None-Match' not in f.calls[-1][1] and 'If-Modified-Since' not in f.calls[-1][1]
    r2 = fx.fetch('/p/1', etag=r.etag, last_modified=r.last_modified)
    assert r2.status == 304 and r2.body == b'' and r2.etag == '"v1"'
    sent = f.calls[-1][1]
    assert sent['If-None-Match'] == '"v1"' and sent['If-Modified-Since'] == 'Tue, 01 Dec 2026 10:00:00 GMT'


def test_conditional_get_keeps_every_rule():
    fx, f = make({})
    with pytest.raises(UrlRefused):
        fx.fetch('/private/x', etag='"a"')
    assert ORIGIN + '/private/x' not in f.urls()
    fx2, _ = make({ORIGIN + '/p/2': (403, None, {}, b'no')})
    with pytest.raises(CrawlStop):
        fx2.fetch('/p/2', etag='"a"')


def test_gzip_is_asked_for_and_decoded():
    import gzip
    sent = []

    def opener(url, headers, timeout):
        sent.append(headers)
        if url.endswith('/robots.txt'):
            return 200, url, {}, b'User-agent: *\nAllow: /\n'
        return 200, url, {'Content-Encoding': 'gzip', 'Content-Type': 'text/html'}, gzip.compress('<html>café</html>'.encode('utf-8'))
    f = Fetcher('https://shop.example.test', opener=opener, sleep=lambda s: None)
    res = f.fetch('/p1')
    assert res.body == '<html>café</html>'.encode('utf-8')
    assert all(h['Accept-Encoding'] == 'gzip' for h in sent)


def test_broken_gzip_body_is_kept_as_it_is():
    def opener(url, headers, timeout):
        if url.endswith('/robots.txt'):
            return 404, url, {}, b''
        return 200, url, {'content-encoding': 'gzip'}, b'\x1f\x8bnot gzip'
    assert Fetcher('https://shop.example.test', opener=opener, sleep=lambda s: None).fetch('/p1').body == b'\x1f\x8bnot gzip'


# ---- zero-width and non-ASCII characters in URLs (bug: feed_scan died with UnicodeEncodeError '​') ----
ZW = '​'


def test_clean_url_strips_zero_width_in_every_form():
    from portmatch.extract.fetch import clean_url
    assert clean_url(ZW + 'https://shop.example.test/p‌/1﻿ ') == 'https://shop.example.test/p/1'
    # the same character as UTF-8 bytes read as latin-1 (how http.client decodes a Location header) and percent-encoded
    assert clean_url('http://\xe2\x80\x8bwww.shop.example.test/robots.txt') == 'http://www.shop.example.test/robots.txt'
    assert clean_url('https://shop.example.test/%E2%80%8Bp/%e2%80%8b1') == 'https://shop.example.test/p/1'
    assert clean_url('https://shop.example.test/cafea-%C3%AEn') == 'https://shop.example.test/cafea-%C3%AEn'   # real %XX stays


def test_safe_url_percent_encodes_non_ascii_path_and_query_and_drops_zero_width():
    u = safe_url('https://shop.example.test/cafea-boabe/' + ZW + 'espresso-ăîș?culoare=roșu' + ZW)
    assert u.isascii() and '%E2%80%8B' not in u.upper()
    assert u == 'https://shop.example.test/cafea-boabe/espresso-%C4%83%C3%AE%C8%99?culoare=ro%C8%99u'
    assert safe_url('https://xn--caf-dma.example.test/a') == 'https://xn--caf-dma.example.test/a'
    assert safe_url('https://café.example.test/a') == 'https://xn--caf-dma.example.test/a'   # an IDN host -> punycode, not %XX


def test_fetch_sends_only_ascii_urls_without_zero_width():
    fx, f = make({ORIGIN + '/p/espresso-%C4%83': page()})
    assert fx.fetch('/p/' + ZW + 'espresso-ă' + ZW).status == 200
    assert all(c[0].isascii() for c in f.calls)


def test_an_encode_error_in_the_opener_is_a_fetch_error_not_a_crash():
    fx, f = make({ORIGIN + '/p/1': UnicodeEncodeError('latin-1', ZW, 0, 1, 'ordinal not in range(256)')})
    with pytest.raises(FetchError) as e:
        fx.fetch('/p/1')
    assert 'latin-1' in e.value.reason
    fx2, _ = make({ORIGIN + '/p/2': ValueError('bad header')})
    with pytest.raises(FetchError):
        fx2.fetch('/p/2')


def test_robots_encode_error_is_a_stop_not_a_crash():
    fx, _ = make({ORIGIN + '/robots.txt': UnicodeEncodeError('latin-1', ZW, 0, 1, 'x')}, robots=None)
    with pytest.raises(CrawlStop) as e:
        fx.load_robots()
    assert 'robots.txt unreadable' in e.value.reason


def test_default_opener_follows_a_redirect_whose_location_has_a_zero_width_space():
    # a local server (127.0.0.1, no shop) answers 301 with Location: http://<U+200B in UTF-8>127.0.0.1:<port>/ok, as one real shop did
    import http.server
    import threading
    from portmatch.extract.fetch import default_opener

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/start':
                self.send_response(301)
                self.send_header('Location', 'http://\xe2\x80\x8b127.0.0.1:%d/ok' % self.server.server_port)   # latin-1 str = raw UTF-8 bytes
                self.send_header('Content-Length', '0')
                self.end_headers()
            else:
                body = b'User-agent: *\n'
                self.send_response(200)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(('127.0.0.1', 0), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        status, final, _, body = default_opener('http://127.0.0.1:%d/start' % srv.server_port, {'User-Agent': 'x'}, 10)
    finally:
        srv.shutdown()
        srv.server_close()
    assert (status, body) == (200, b'User-agent: *\n')
    assert final == 'http://127.0.0.1:%d/ok' % srv.server_port


def test_request_cap_holds_in_the_fetcher_for_every_get():
    """Bug (dry run 2026-12-11): --max-requests 150 sent 729 requests (feed probing used the bare fetcher).
    The cap lives in the Fetcher: robots.txt, every page and every retry count; no request past the cap."""
    from portmatch.extract.fetch import RequestCapReached
    fetcher, f = make({ORIGIN + '/a': page(), ORIGIN + '/b': page(status=503)}, max_requests=3)
    fetcher.fetch('/a')                     # robots 1 + /a 1
    with pytest.raises(RequestCapReached) as e:
        fetcher.fetch('/b')                 # 1 try, then the cap stops the retries
    assert e.value.url == ORIGIN + '/b' and len(f.calls) == 3 and fetcher.requests_sent == 3
    with pytest.raises(RequestCapReached):
        fetcher.fetch('/a')
    assert len(f.calls) == 3


def test_request_cap_none_or_zero_is_no_cap():
    fetcher, f = make({'*': page()}, max_requests=0)
    for i in range(5):
        fetcher.fetch('/p%d' % i)
    assert len(f.calls) == 6
