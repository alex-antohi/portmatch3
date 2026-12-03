"""Snapshot store of one crawl: gzip pages, an append-only index (pages.jsonl) and crawl_notes.json (format 2).

Folder: crawl_dir(shop, crawl_id), or <root>/<shop>/<crawl_id> when `root` is given (tests use a temp root).
No network here. The fetcher gives a result; `save` stores it.

A result is a dict or an object with: url, final_url (optional), status, body (bytes or None),
content_type (optional), fetched_at (optional, ISO UTC; now when missing).

`save(result, kind, keep_body=False)` (the default since task K2) writes ONLY the index line: size and sha256 of the body,
no gzip file (docs/DATA_KEEP_DESIGN.md, Part B: no page bodies are kept). `keep_body=True` keeps the old gzip snapshot.

Same URL twice: the FIRST save wins. The second `save` is a no-op and returns False. Resume relies on this.
"""
import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator

from portmatch.ids import key
from portmatch.paths import SCHEMA, crawl_dir

KINDS = ('product', 'listing', 'other', 'robots')
PAGES = 'pages.jsonl'
NOTES = 'crawl_notes.json'


def _schema(name):
    return Draft202012Validator(json.loads((SCHEMA / name).read_text(encoding='utf-8')))


_LINE = _schema('crawl_pages.schema.json')
_NOTES = _schema('crawl_notes2.schema.json')


def _check(validator, data, what):
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        e = errors[0]
        raise ValueError('%s: %s (at %s)' % (what, e.message, '/'.join(str(p) for p in e.path) or '.'))


def page_file(url):
    """relative path of the gzip file of a URL"""
    h = hashlib.sha1(url.encode('utf-8')).hexdigest()
    return 'pages/%s/%s.html.gz' % (h[:2], h)


def _get(result, name, default=None):
    if isinstance(result, dict):
        return result.get(name, default)
    return getattr(result, name, default)


def _url_key(url):
    """ids.key(url) when the URL is an http(s) URL with a path, else None"""
    if not str(url).lower().startswith(('http://', 'https://')):
        return None
    return key(url) or None


class Snapshot:
    def __init__(self, shop, crawl_id, root=None):
        self.shop = shop
        self.crawl_id = crawl_id
        self.dir = Path(root) / shop / crawl_id if root is not None else crawl_dir(shop, crawl_id)
        self.warnings = []     # for example a cut last line found on open
        self._index = {}       # url -> index line
        self._load()

    # -- open / resume
    def _load(self):
        path = self.dir / PAGES
        if not path.exists():
            return
        raw = path.read_bytes()
        good_end = 0
        pos = 0
        n = 0
        while pos < len(raw):
            nl = raw.find(b'\n', pos)
            end = len(raw) if nl < 0 else nl + 1
            chunk = raw[pos:end]
            n += 1
            try:
                line = json.loads(chunk.decode('utf-8'))
                _check(_LINE, line, 'pages.jsonl line %d' % n)
            except ValueError:      # includes UnicodeDecodeError and JSONDecodeError
                if end == len(raw):     # last line only: a crash cut it
                    self.warnings.append('pages.jsonl: cut last line (line %d, %d bytes) ignored and removed' % (n, len(chunk)))
                    break
                raise
            self._index.setdefault(line['url'], line)
            good_end = end
            pos = end
        if good_end < len(raw):
            with open(path, 'r+b') as f:      # drop the cut tail so the next append starts clean
                f.truncate(good_end)
        elif good_end and not raw.endswith(b'\n'):   # a whole last line without LF
            with open(path, 'ab') as f:
                f.write(b'\n')

    def seen(self, url):
        return url in self._index

    def __len__(self):
        return len(self._index)

    # -- write
    def save(self, result, kind, keep_body=False):
        """store a fetch result (the index line; the gzip body only with keep_body); True when saved, False when the URL was already there"""
        if kind not in KINDS:
            raise ValueError('bad kind: %r' % (kind,))
        url = _get(result, 'url')
        if not url:
            raise ValueError('result has no url')
        if self.seen(url):
            return False
        body = _get(result, 'body')
        rel = None
        sha = None
        gz_len = 0
        if body:
            body = bytes(body)
            sha = hashlib.sha256(body).hexdigest()
            if keep_body:
                gz = gzip.compress(body, compresslevel=6, mtime=0)
                rel = page_file(url)
                gz_len = len(gz)
        line = {
            'url': url,
            'final_url': _get(result, 'final_url') or None,
            'key': None if kind == 'robots' else _url_key(url),
            'kind': kind,
            'status': _get(result, 'status'),
            'fetched_at': _get(result, 'fetched_at') or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'content_type': _get(result, 'content_type') or None,
            'bytes': len(body) if body else 0,
            'gz_bytes': gz_len,
            'sha256': sha,
            'file': rel,
        }
        _check(_LINE, line, 'page line')      # before any write, so a bad result leaves no file
        if rel:
            target = self.dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + '.tmp')
            tmp.write_bytes(gz)
            tmp.replace(target)
        self.dir.mkdir(parents=True, exist_ok=True)
        data = (json.dumps(line, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')
        with open(self.dir / PAGES, 'ab') as f:
            f.write(data)
            f.flush()
        self._index[url] = line
        return True

    def write_notes(self, notes):
        _check(_NOTES, notes, 'crawl notes')
        self.dir.mkdir(parents=True, exist_ok=True)
        text = json.dumps(notes, ensure_ascii=False, indent=1) + '\n'
        tmp = self.dir / (NOTES + '.tmp')
        tmp.write_bytes(text.encode('utf-8'))
        tmp.replace(self.dir / NOTES)

    def read_notes(self):
        path = self.dir / NOTES
        return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None

    # -- read
    def line(self, url):
        return self._index.get(url)

    def read(self, url):
        """raw body bytes of a saved URL; KeyError when unknown, None when the URL has no body"""
        line = self._index[url]
        if not line['file']:
            return None
        return gzip.decompress((self.dir / line['file']).read_bytes())

    def iter_pages(self, kind=None):
        """yield (index line, body bytes or None) in save order; kind filters"""
        for url, line in list(self._index.items()):
            if kind is not None and line['kind'] != kind:
                continue
            yield line, self.read(url)
