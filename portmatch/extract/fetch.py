"""The one fetcher for read-only crawls (plan: docs/CRAWL_PLAN.md, section B).

Rules, all enforced here and nowhere else:
- GET only. One request at a time. At least max(delay, robots Crawl-delay) between two requests to the host.
- robots.txt is read once (`load_robots`) through the same opener and checked per path for our user agent.
  Extra stops ported from v1 (`robots_stop`): a group that names an AI agent and disallows "/", a group for
  "*" that disallows "/", and a `Content-Signal` line with `ai-input=no`.
  Missing robots.txt (404, 410) = allowed. Any other 4xx, a 5xx after the retries, a bot page = STOP.
- Never requested: another host, a disallowed path, a search / cart / checkout / account / login / register URL.
  These raise `UrlRefused` (a normal skip, not a stop). No request is sent.
- Conditional GET (`fetch(url, etag, last_modified)`): a 304 is a normal result (unchanged). ETag and Last-Modified
  of every answer are kept in the FetchResult.
- Retry 2 times (3 tries in all) with backoff on 5xx or timeout only. After that: `FetchError`. A network error (connection reset, a
  body cut short: `http.client.IncompleteRead` and the other `http.client.HTTPException`s) is a `FetchError` at once, never a crash.
- Hard STOP (`CrawlStop`): 403, 429, any other 4xx except 404/410 on robots only, a bot-check or CAPTCHA page,
  a redirect to a login/account URL or to another host, an age-gate page. 404 is a normal result.
- Every request sends `Accept-Encoding: gzip`; an answer with `Content-Encoding: gzip` is decoded here (a bad gzip body stays as it is).
- URLs are cleaned before every request (`safe_url`): zero-width characters (also as latin-1 mojibake or %XX) are dropped,
  non-ASCII in path and query is percent-encoded, an IDN host becomes punycode. The default opener cleans a redirect
  Location the same way. Any encode error (a header or URL http.client cannot send) is a `FetchError` for that URL, never a crash.
- Request cap (`max_requests`, None or 0 = none): EVERY GET this fetcher sends counts (robots.txt, sitemaps, feeds, pages,
  each retry). The request that would pass the cap is not sent: `RequestCapReached` (not a CrawlStop: the caller ends cleanly).
- The default opener uses `urllib.request` only. Tests inject a fake opener, `sleep`, `clock` and `now`.
"""
from __future__ import annotations

import gzip
import hashlib
import http.client
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone

DEFAULT_USER_AGENT = 'portmatch-research/2 (read-only)'

# Bot / CAPTCHA pages (v1 BOT regex, plus a few generic words). Checked on the first 6000 characters, and only
# when the page has no JSON-LD (a real page that mentions the word in a script is not a challenge).
BOT = re.compile(
    r'just a moment|attention required|verify you are human|captcha|cf-turnstile|challenge-platform'
    r'|cloudflare[^<]{0,40}(?:challenge|ray id)|access denied|checking your browser|are you a robot',
    re.I,
)
# Age-gate pages (generic words, English and Romanian). Same window as BOT, but no JSON-LD exception.
AGE_GATE = re.compile(
    r'age[ _-]?verification|verify your age|confirm your age|are you (?:over )?(?:18|21)\b|you must be (?:18|21)'
    r'|verificare[a]? v[aâ]rst|confirm[aă] (?:c[aă] )?ai (?:peste )?(?:18|21)|ai peste (?:18|21) de ani',
    re.I,
)
# Names of AI agents (v1 AI_AGENTS).
AI_AGENTS = re.compile(
    r'claudebot|claude-web|anthropic|gptbot|chatgpt|oai-searchbot|perplexity|google-extended|ccbot|ai2bot|bytespider', re.I
)

# Generic URL words we never request. Path segments (or the start of a segment before - . _) ...
_SEG = (
    r'search|cart|basket|checkout|login|logon|signin|sign-in|register|signup|sign-up|account|my-account|wishlist'
    r'|compare|cautare|cauta|cos|cos-de-cumparaturi|comanda|autentificare|inregistrare|cont|contul-meu'
)
_PATH_BAD = re.compile(r'(?:^|/)(?:%s)(?:[/.]|$)' % _SEG, re.I)
# (a whole segment, so a product slug that only starts with such a word is fine) ... and query keys that mean a search or a flow step.
_QUERY_BAD = re.compile(
    r'(?:^|[?&])(?:search|q|s|keyword|keywords|query|searchword|route=(?:checkout|account|product/search|common/search)'
    r'|controller=(?:cart|search|order|authentication|my-account|registration|history|identity|address)'
    r'|mode=(?:cart|search|checkout|login))(?:[=&/]|$)',
    re.I,
)
# A redirect that lands here is a login wall.
_LOGIN_PATH = re.compile(
    r'(?:^|/)(?:login|logon|signin|sign-in|register|signup|account|my-account|autentificare|inregistrare|contul-meu|authentication)(?:[/.]|$)',
    re.I,
)
_LOGIN_QUERY = re.compile(r'(?:route=account/(?:login|register)|controller=(?:authentication|my-account|registration))', re.I)


class CrawlStop(Exception):
    """The crawl must stop now. `reason` says why. Never pass a bot check, never retry."""

    def __init__(self, reason: str, url: str | None = None, status: int | None = None):
        super().__init__(reason)
        self.reason = reason
        self.url = url
        self.status = status


class RequestCapReached(Exception):
    """The request cap is reached. No request was sent for `url`. Not a CrawlStop: the run ends cleanly."""

    def __init__(self, url: str | None = None):
        super().__init__('request cap reached')
        self.reason = 'request cap reached'
        self.url = url


class UrlRefused(Exception):
    """We will not request this URL (off host, robots, search/cart/login). No request was sent. A normal skip."""

    def __init__(self, reason: str, url: str):
        super().__init__('%s: %s' % (reason, url))
        self.reason = reason
        self.url = url


class FetchError(Exception):
    """The request failed after the retries (5xx, timeout, network error). Not a stop; the caller may skip the URL."""

    def __init__(self, reason: str, url: str, status: int | None = None):
        super().__init__('%s: %s' % (reason, url))
        self.reason = reason
        self.url = url
        self.status = status


@dataclass
class FetchResult:
    url: str
    final_url: str
    status: int
    fetched_at: str  # UTC ISO, seconds
    body: bytes
    content_type: str
    etag: str = ''            # validators for a later conditional GET ('' = none sent)
    last_modified: str = ''


# Zero-width characters and the BOM: invisible, never part of a real URL, but shops paste them into links and redirects.
# Matched raw, as their UTF-8 bytes read as latin-1 (http.client decodes headers as ISO-8859-1) and percent-encoded.
_ZW_CHARS = '\u200b\u200c\u200d\u2060\ufeff'
_ZW = re.compile('|'.join([re.escape(c) for c in _ZW_CHARS] + [re.escape(c.encode('utf-8').decode('latin-1')) for c in _ZW_CHARS]))
_ZW_PCT = re.compile('|'.join(''.join('%%%02X' % b for b in c.encode('utf-8')) for c in _ZW_CHARS), re.I)


def clean_url(url):
    """a URL taken from a page, sitemap, feed, list or redirect without zero-width characters and outer whitespace"""
    if not isinstance(url, str):
        return url
    return _ZW_PCT.sub('', _ZW.sub('', url)).strip()


def _ascii_host(netloc: str) -> str:
    """an IDN host -> punycode (user info and port kept); left as it is when IDNA refuses it"""
    if netloc.isascii():
        return netloc
    user, at, hostport = netloc.rpartition('@')
    host, colon, port = hostport.partition(':') if not hostport.startswith('[') else (hostport, '', '')
    try:
        host = host.encode('idna').decode('ascii')
    except UnicodeError:
        return netloc
    return user + at + host + colon + port


def safe_url(url: str) -> str:
    """Clean (`clean_url`), then percent-encode only what is not ASCII-safe (spaces, non-ASCII). An existing %XX stays
    (port of v1 safe_url). An IDN host becomes punycode."""
    url = clean_url(url)
    p = urllib.parse.urlsplit(url)
    if p.netloc and not p.netloc.isascii():
        url = urllib.parse.urlunsplit(p._replace(netloc=_ascii_host(p.netloc)))
    return urllib.parse.quote(url, safe=":/?&=%#+,;@!$'()*[]~-._")


def robots_groups(robots: str) -> list[tuple[list[str], list[tuple[str, str]]]]:
    """The groups of a robots.txt: [(agents, [(rule, value)])]; rule = 'allow', 'disallow' or 'crawl-delay'."""
    groups: list[tuple[list[str], list[tuple[str, str]]]] = []
    for line in robots.splitlines():
        line = line.split('#', 1)[0].strip().lstrip('\ufeff')
        m = re.match(r'(?i)(user-agent|disallow|allow|crawl-delay)\s*:\s*(.*)$', line)
        if not m:
            continue
        k, v = m.group(1).lower(), m.group(2).strip()
        if k == 'user-agent':
            if groups and not groups[-1][1]:
                groups[-1][0].append(v)
            else:
                groups.append(([v], []))
        elif groups:
            groups[-1][1].append((k, v))
    return groups


class Robots:
    """The per-path rules of a robots.txt, read as RFC 9309 says (the parser of the standard library reads only the first
    `*` group and takes `*` and `$` in a path as plain characters).
    All groups that name our agent count as one group; with none, all `*` groups count as one. The longest matching
    rule wins; on a tie Allow wins. Crawl-delay: the largest of the group."""

    def __init__(self, text: str):
        self._groups = robots_groups(text)

    def _rules(self, agent: str) -> list[tuple[str, str]]:
        ua = agent.lower()
        own = [r for names, rules in self._groups if any(n and n != '*' and n.lower() in ua for n in names) for r in rules]
        named = any(n and n != '*' and n.lower() in ua for names, _ in self._groups for n in names)
        return own if named else [r for names, rules in self._groups if '*' in names for r in rules]

    def can_fetch(self, agent: str, url: str) -> bool:
        u = urllib.parse.urlsplit(url)
        path = urllib.parse.unquote((u.path or '/') + ('?' + u.query if u.query else ''))
        best, ok = -1, True
        for k, v in self._rules(agent):
            if k == 'crawl-delay' or not v:
                continue
            end = v.endswith('$')
            rx = '.*'.join(re.escape(x) for x in urllib.parse.unquote(v[:-1] if end else v).split('*')) + (r'\Z' if end else '')
            if len(v) >= best and re.match(rx, path, re.S):
                ok = k == 'allow' or (ok and len(v) == best)
                best = len(v)
        return ok

    def crawl_delay(self, agent: str) -> float | None:
        out = []
        for k, v in self._rules(agent):
            if k == 'crawl-delay' and re.fullmatch(r'\d+(?:\.\d+)?', v):
                out.append(float(v))
        return max(out) if out else None


def robots_stop(robots: str) -> str | None:
    """Why robots.txt forbids the crawl as a whole, or None (port of v1 `robots_stop`, whole-site reading only).

    Prudent reading: a group with `Disallow: /` for "*", or for a named AI agent, stops. A `Content-Signal`
    line with `ai-input=no` stops. Per-path rules are not read here; `Fetcher.allowed` does that.
    """
    groups = robots_groups(robots)
    for agents, rules in groups:
        whole = any(k == 'disallow' and v == '/' for k, v in rules)
        if whole and any(a == '*' for a in agents):
            return 'robots.txt disallows everything for all agents'
        if whole and any(AI_AGENTS.search(a) for a in agents):
            return 'robots.txt disallows an AI agent (%s)' % ', '.join(a for a in agents if AI_AGENTS.search(a))
    if re.search(r'(?im)^\s*content-signal\s*:.*\bai-input\s*=\s*no', robots):
        return 'robots.txt content signal ai-input=no'
    return None


class _CleanRedirect(urllib.request.HTTPRedirectHandler):
    """urllib's redirect handler, but the Location is cleaned first (`clean_url`): a zero-width space in a redirect host
    once made http.client fail to encode the Host header (latin-1)."""

    def http_error_302(self, req, fp, code, msg, headers):
        for name in ('location', 'uri'):
            v = headers.get(name)
            if v is not None and clean_url(v) != v:
                headers.replace_header(name, clean_url(v))
        return super().http_error_302(req, fp, code, msg, headers)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


_URLLIB = urllib.request.build_opener(_CleanRedirect)


def default_opener(url: str, headers: dict, timeout: float):
    """GET with urllib. Returns (status, final_url, headers, body). HTTP errors return their status; a timeout raises TimeoutError."""
    req = urllib.request.Request(url, headers=headers, method='GET')
    try:
        with _URLLIB.open(req, timeout=timeout) as r:
            return r.status, r.geturl(), dict(r.headers.items()), r.read()
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b''
        return e.code, e.geturl() or url, dict(e.headers.items()) if e.headers else {}, body
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise TimeoutError(str(e.reason)) from e
        raise
    except socket.timeout as e:
        raise TimeoutError(str(e)) from e


def _hdr(headers: dict, name: str) -> str:
    for k, v in (headers or {}).items():
        if k.lower() == name:
            return v
    return ''


def _unzip(body: bytes, headers: dict) -> bytes:
    """decode a body that the server sent with Content-Encoding: gzip; anything else (or a broken gzip) is returned as it is"""
    if 'gzip' in _hdr(headers, 'content-encoding').lower() and body[:2] == b'\x1f\x8b':
        try:
            return gzip.decompress(body)
        except (OSError, EOFError):
            return body
    return body


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Fetcher:
    """One polite, read-only fetcher for one origin. `opener(url, headers, timeout) -> (status, final_url, headers, body)`."""

    def __init__(
        self,
        origin: str,
        user_agent: str = DEFAULT_USER_AGENT,
        delay: float = 1.0,
        timeout: float = 40.0,
        opener=None,
        sleep=time.sleep,
        clock=time.monotonic,
        now=_utc_now,
        retries: int = 2,
        backoff: float = 2.0,
        accept_language: str = 'ro-RO,ro;q=0.9,en;q=0.5',
        max_requests: int | None = None,
    ):
        if not user_agent:
            raise ValueError('user_agent is required (an honest bot name)')
        p = urllib.parse.urlsplit(origin)
        if p.scheme not in ('http', 'https') or not p.netloc:
            raise ValueError('origin must be http(s)://host: %r' % origin)
        self.origin = '%s://%s' % (p.scheme, p.netloc)
        self.host = p.netloc.lower()
        self.user_agent = user_agent
        self.delay = float(delay)
        self.timeout = timeout
        self.opener = opener or default_opener
        self.sleep = sleep
        self.clock = clock
        self.now = now
        self.retries = retries
        self.backoff = backoff
        self.accept_language = accept_language
        self.requests_sent = 0
        self.max_requests = max_requests
        self._last: float | None = None
        self._rp: Robots | None = None
        self.robots_text: str | None = None
        self.robots_sha256: str | None = None
        self.robots_status: int | None = None
        self.crawl_delay: float | None = None

    # ---- robots.txt ----
    def load_robots(self) -> None:
        """Read robots.txt once through the same opener. Raises CrawlStop on the stop rules in the module doc."""
        url = self.origin + '/robots.txt'
        try:
            res = self._request(url, is_robots=True)
        except FetchError as e:
            raise CrawlStop('robots.txt unreadable (%s)' % e.reason, url, e.status) from e
        self.robots_status = res.status
        if res.status in (404, 410):
            text = ''
        elif res.status == 200:
            text = res.body.decode('utf-8', errors='replace')
        else:
            raise CrawlStop('robots.txt gave HTTP %d' % res.status, url, res.status)
        self.robots_text = text
        self.robots_sha256 = hashlib.sha256(res.body if res.status == 200 else b'').hexdigest()
        why = robots_stop(text)
        if why:
            raise CrawlStop(why, url)
        self._rp = Robots(text)
        self.crawl_delay = self._rp.crawl_delay(self.user_agent)

    @property
    def min_interval(self) -> float:
        return max(self.delay, self.crawl_delay or 0.0)

    def allowed(self, url: str) -> bool:
        """Does robots.txt allow this URL for our agent? (Loads robots.txt first if needed.)"""
        if self._rp is None:
            self.load_robots()
        return self._rp.can_fetch(self.user_agent, safe_url(urllib.parse.urljoin(self.origin + '/', url)))

    # ---- URL rules ----
    def refusal(self, url: str) -> str | None:
        """Why we will not request this URL, or None. Does not read robots.txt."""
        u = urllib.parse.urlsplit(safe_url(urllib.parse.urljoin(self.origin + '/', url)))
        if u.scheme not in ('http', 'https'):
            return 'not an http(s) URL'
        if u.netloc.lower() != self.host:
            return 'outside the origin host'
        if _PATH_BAD.search(u.path) or _QUERY_BAD.search('?' + u.query if u.query else ''):
            return 'search, cart, account or form URL'
        return None

    # ---- the GET ----
    def fetch(self, url: str, etag: str | None = None, last_modified: str | None = None) -> FetchResult:
        """GET one URL. Raises UrlRefused (no request sent), CrawlStop, or FetchError.
        With `etag` / `last_modified` (from an earlier read) it is a conditional GET (If-None-Match / If-Modified-Since):
        an answer 304 (status 304, empty body) means the page did not change. Still a GET, with every rule above."""
        full = safe_url(urllib.parse.urljoin(self.origin + '/', url))
        why = self.refusal(full)
        if why:
            raise UrlRefused(why, url)
        if not self.allowed(full):
            raise UrlRefused('disallowed by robots.txt', url)
        extra = {}
        if etag:
            extra['If-None-Match'] = etag
        if last_modified:
            extra['If-Modified-Since'] = last_modified
        return self._request(full, extra=extra)

    def _wait(self) -> None:
        if self._last is not None:
            gap = self.min_interval - (self.clock() - self._last)
            if gap > 0:
                self.sleep(gap)

    def _request(self, url: str, is_robots: bool = False, extra: dict | None = None) -> FetchResult:
        headers = {'User-Agent': self.user_agent, 'Accept-Language': self.accept_language, 'Accept-Encoding': 'gzip', 'Accept': '*/*' if is_robots else 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.5'}
        headers.update(extra or {})
        last_reason, last_status = 'no try', None
        for attempt in range(self.retries + 1):
            if self.max_requests and self.requests_sent >= self.max_requests:
                raise RequestCapReached(url)
            if attempt:
                self.sleep(self.backoff * (2 ** (attempt - 1)))
            self._wait()
            try:
                self.requests_sent += 1
                status, final_url, rheaders, body = self.opener(url, headers, self.timeout)
            except (TimeoutError, socket.timeout):
                self._last = self.clock()
                last_reason, last_status = 'timeout', None
                continue
            except ValueError as e:     # UnicodeEncodeError and the like: a URL or header http.client cannot send. This URL fails, the crawl goes on
                self._last = self.clock()
                raise FetchError('bad URL or header (%s)' % e, url) from e
            except (OSError, http.client.HTTPException) as e:  # URLError, connection reset, a chunked body cut short (IncompleteRead): not retried, not a stop
                self._last = self.clock()
                raise FetchError('network error (%s)' % e, url) from e
            self._last = self.clock()
            if status >= 500:
                last_reason, last_status = 'HTTP %d' % status, status
                continue
            return self._judge(url, status, final_url or url, rheaders or {}, _unzip(body or b'', rheaders), is_robots)
        raise FetchError('gave up after %d tries (%s)' % (self.retries + 1, last_reason), url, last_status)

    def _judge(self, url, status, final_url, rheaders, body, is_robots) -> FetchResult:
        if status in (403, 429):
            raise CrawlStop('HTTP %d (blocked or rate limited; never passed)' % status, url, status)
        if status >= 400 and status not in (404, 410):
            if is_robots:
                raise CrawlStop('robots.txt gave HTTP %d' % status, url, status)
            raise CrawlStop('HTTP %d' % status, url, status)
        fu = urllib.parse.urlsplit(final_url)
        if fu.netloc.lower() != self.host:
            raise CrawlStop('redirect to another host (%s)' % fu.netloc, url, status)
        if not is_robots and final_url != url and (_LOGIN_PATH.search(fu.path) or _LOGIN_QUERY.search(fu.query)) and not _LOGIN_PATH.search(urllib.parse.urlsplit(url).path):
            raise CrawlStop('redirect to a login or account URL (%s)' % final_url, url, status)
        head = body[:6000].decode('utf-8', errors='replace')
        if status == 200 and (not is_robots or '<html' in head.lower()):
            # BOT keeps the v1 JSON-LD exception (a real product page is not a bot check); an age gate never has one:
            # a page that holds data behind an age gate is still an age gate, and we never read past it (hard rule).
            if 'ld+json' not in head.lower() and BOT.search(head):
                raise CrawlStop('bot check or CAPTCHA page (never passed)', url, status)
            if AGE_GATE.search(head):
                raise CrawlStop('age gate page (never passed)', url, status)
        return FetchResult(
            url=url,
            final_url=final_url,
            status=status,
            fetched_at=self.now().astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            body=body,
            content_type=_hdr(rheaders, 'content-type'),
            etag=_hdr(rheaders, 'etag'),
            last_modified=_hdr(rheaders, 'last-modified'),
        )
