"""Market packs: stored as many small JSON files, loaded back as ONE dict identical to the v1 pack.

Layout of knowledge/<market>/pack/:
  _index.json          top-level key order and how each key is stored (see schema/pack_index.schema.json)
  <key>.json           a key stored as a plain file
  <key>/...            a big dict stored as a folder (its own _index entries), or a big list as a folder of
                       NNNN_<id>.json files (the numeric prefix keeps the order)
"""
import json
import re
from pathlib import Path

from portmatch import paths

MAX_BYTES = 40_000
_SAFE = re.compile(r'[^A-Za-z0-9._-]+')


class PackError(Exception):
    pass


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + '\n'


def _write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dump(obj), encoding='utf-8', newline='\n')


def _read(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise PackError('pack file missing: %s' % path)


def _size(obj):
    return len(_dump(obj).encode('utf-8'))


def _safe(name):
    s = _SAFE.sub('_', str(name)).strip('_')
    return s[:60] or 'item'


def _split_value(value, base, max_bytes):
    """Write `value` under `base` (path without .json); return its index entry."""
    if _size(value) <= max_bytes:
        _write(base.with_name(base.name + '.json'), value)
        return {'mode': 'file'}
    if isinstance(value, dict) and value:
        entries = {}
        for k, v in value.items():
            if k != _safe(k):
                raise PackError('key not usable as a file name: %r' % k)
            entries[k] = _split_value(v, base / k, max_bytes)
        return {'mode': 'dict', 'keys': list(value), 'entries': entries}
    if isinstance(value, list) and value:
        files = []
        for i, item in enumerate(value, 1):
            ident = item.get('id') if isinstance(item, dict) else None
            name = '%04d_%s.json' % (i, _safe(ident)) if ident else '%04d.json' % i
            _write(base / name, item)
            files.append(name)
        return {'mode': 'list', 'files': files}
    _write(base.with_name(base.name + '.json'), value)
    return {'mode': 'file'}


def split_pack(pack, out_dir, max_bytes=MAX_BYTES):
    """Write `pack` (a dict) as small files in out_dir, with _index.json. Inverse of load_pack."""
    out = Path(out_dir)
    entry = _split_value_top(pack, out, max_bytes)
    _write(out / '_index.json', entry)


def _split_value_top(pack, out, max_bytes):
    entries = {}
    for k, v in pack.items():
        if k != _safe(k):
            raise PackError('key not usable as a file name: %r' % k)
        entries[k] = _split_value(v, out / k, max_bytes)
    return {'mode': 'dict', 'keys': list(pack), 'entries': entries}


def _load_entry(entry, base):
    mode = entry['mode']
    if mode == 'file':
        return _read(base.with_name(base.name + '.json'))
    if mode == 'dict':
        return {k: _load_entry(entry['entries'][k], base / k) for k in entry['keys']}
    if mode == 'list':
        return [_read(base / f) for f in entry['files']]
    raise PackError('unknown storage mode %r' % mode)


def load_pack(market):
    """The pack of a market as one dict (same content and key order as the v1 pack json)."""
    d = paths.pack_dir(market)
    if not d.is_dir():
        raise PackError('no pack for market %r (missing %s)' % (market, d))
    idx = d / '_index.json'
    if not idx.exists():
        raise PackError('pack of market %r has no _index.json (%s)' % (market, idx))
    return _load_entry(_read(idx), d)


def attr_labels(pack, product=False):
    """{attr: Romanian label} for every port and every attr_synonyms key of a pack. product=True prefers label_product_ro (a page about
    products) over label_ro (speaks to a buyer). A synonym key takes the label of the port it reads (`attr_synonyms[k].port`, «diameter_mm»
    reads «thickness_mm»); the pack key attr_labels (schema/pack_attr_labels.schema.json) names the rest and wins over both."""
    ports = {}
    for p in pack.get('ports') or []:
        if isinstance(p, dict) and p.get('key'):
            label = (product and p.get('label_product_ro')) or p.get('label_ro')
            if label:
                ports[p['key']] = label
    out = dict(ports)
    for k, s in (pack.get('attr_synonyms') or {}).items():
        label = ports.get(k) or ports.get((s or {}).get('port'))
        if label:
            out[k] = label
    out.update(pack.get('attr_labels') or {})
    return out


# ---------- one role catalogue for all markets (docs/DATA_KEEP_DESIGN.md, Part A) ----------
NOT_ROLES = ('uncertain', 'drop')   # `uncertain`: the rules could not decide; `drop`: left out of the build. Neither is a catalogue role.


def roles_file():
    return paths.KNOWLEDGE / 'roles.json'


def load_roles():
    """{role id: {id, label_ro, family}} of knowledge/roles.json (schema/roles.schema.json)"""
    return {e['id']: e for e in _read(roles_file())['roles']}


def in_scope(pack):
    """the set of roles the market judges (pack key `scope` = scope.json `in_scope`), or None when the pack names no scope (every role is judged)"""
    sc = (pack or {}).get('scope')
    return set(sc['in_scope']) if sc and sc.get('in_scope') is not None else None


def judged(pack, role):
    """True when the market judges products of `role`: a decided role inside the pack's scope. A role outside it keeps its name but
    gets no ports, is never a gift candidate, and the engine answers «nu știm»."""
    if not role_decided(role):
        return False
    sc = in_scope(pack)
    return sc is None or role in sc


def role_decided(role):
    """the roles gate: only no role and `uncertain` are a miss; every catalogue role counts as decided"""
    return role not in (None, '', 'uncertain')


def roles_pct(P):
    """percent of products (data_site.json P) with a decided role, one decimal; None for no products"""
    return round(100.0 * sum(1 for p in P if role_decided(p.get('r'))) / len(P), 1) if P else None
