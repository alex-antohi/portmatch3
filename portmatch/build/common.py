"""Shared helpers of the build (portmatch/build). No shop name, no domain word in here."""
import functools
import json, re, sys, unicodedata
from pathlib import Path

from portmatch import paths

AUTO = Path(__file__).resolve().parent          # portmatch/build
LEVERS = paths.ROOT / 'portmatch'               # the code package
EXT = LEVERS / 'text'                           # Python parsers (portmatch/text)
GEN = LEVERS / 'engine'                         # the engine bundle (portmatch/engine)


class AutoError(SystemExit):
    """Loud failure: message on stderr, exit code 2 (data problem) - never a silent fallback."""
    def __init__(self, msg, code=2):
        sys.stderr.write('AUTO ERROR: %s\n' % msg)
        super().__init__(code)


@functools.lru_cache(maxsize=65536)   # G18: pure; the same spec keys and pack keys are folded again for every product
def _fold(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if not unicodedata.combining(c))


def fold(s):
    return _fold(str(s or ''))


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding='utf-8'))


def jdump(obj, path):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


def load_pack(domain):
    from portmatch.packs import load_pack as _load   # v2: the pack is split under knowledge/<market>/pack/
    return _load(domain)


def save_pack(domain, pack):
    raise AutoError('v2: packs are not written by the build (v1 save_pack was used only by pack drafting tools)')


def num(s):
    """'1.234,50' / '29.00' / '1 299' -> float or None."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = re.sub(r'[^\d,.\-]', '', str(s).replace('\xa0', ' ').replace(' ', ''))
    if not t or t in '-.,':
        return None
    if ',' in t and '.' in t:
        t = t.replace('.', '').replace(',', '.') if t.rfind(',') > t.rfind('.') else t.replace(',', '')
    elif ',' in t:
        t = t.replace(',', '.')
    try:
        return float(t)
    except ValueError:
        return None


def slug_of(url):
    u = re.sub(r'^https?://[^/]+', '', str(url or ''))
    return u.split('?')[0].strip('/').split('/')[-1]
