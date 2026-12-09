"""Build memo: one build folder per shop and input key.

  python -m portmatch.build.cache <shop>... [--cold]   build these shops (cold = force a rebuild), one line per shop
  python -m portmatch.build.cache --all [--background]   rebuild every shop in the data folder on all cores

Layout: <CACHE>/build/<shop>/<key16>/MANIFEST.json + <key16>/<shop>/ (the full build folder). The folder keeps the shop name
because the outputs write the folder name into the data.
Key = sha256 over the sorted (label, content sha) of every input, plus Python X.Y, `node -v` and the jsonschema version.
A change of code or knowledge changes the key: the shop is rebuilt from its saved rows. Nothing is compared with old output."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from portmatch import paths

SETS = (('holdout', 'holdout_result.json'), ('holdout_final', 'final_result.json'))   # (held-out set name, golden result file)
KEEP = 3
PRUNE_GRACE = 3600      # seconds: an entry used in the last hour may be read by another worker, so it is never pruned
MANIFEST = 'MANIFEST.json'
CODE_DIRS = ('build', 'engine', 'text', 'ai', 'review', 'measure')
CODE_FILES = ('__init__.py', 'ids.py', 'packs.py', 'paths.py', '__main__.py', 'extract/__init__.py', 'extract/facts.py', 'extract/page_facts.py')


class CacheBuildError(RuntimeError):
    pass


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _files(root, glob='**/*'):
    root = Path(root)
    if root.is_file():
        return [root]
    return sorted(f for f in root.glob(glob) if f.is_file() and '__pycache__' not in f.parts and f.suffix != '.pyc') if root.is_dir() else []


def _market(shop):
    sj = paths.shop_dir(shop) / 'shop.json'
    return (json.loads(sj.read_text(encoding='utf-8')).get('pack') if sj.is_file() else None) or None


def input_files(shop):
    """{label: absolute path} of every file in the key: shop data, knowledge of the shop's market, engine code, schemas"""
    out = {}
    sd = paths.shop_dir(shop)

    def add(base, label, files):
        for f in files:
            out['%s/%s' % (label, f.relative_to(base).as_posix())] = f
    add(sd, 'shops/' + shop, _files(sd / 'raw') + _files(sd / 'ai') + _files(sd / 'shop.json'))
    add(sd, 'shops/' + shop, [sd / 'golden' / (n + '.json') for n, _ in SETS if (sd / 'golden' / (n + '.json')).is_file()])
    market = _market(shop)
    if market:
        add(paths.KNOWLEDGE, 'knowledge', _files(paths.KNOWLEDGE / market))
    add(paths.KNOWLEDGE, 'knowledge', _files(paths.KNOWLEDGE / 'roles.json'))
    code = paths.ROOT / 'portmatch'
    for d in CODE_DIRS:
        add(paths.ROOT, '', _files(code / d))
    for n in CODE_FILES:
        add(paths.ROOT, '', _files(code / n))
    add(paths.SCHEMA, 'schema', _files(paths.SCHEMA))
    return {k.lstrip('/'): v for k, v in out.items()}


@lru_cache(maxsize=None)
def _node_version():
    try:
        r = subprocess.run(['node', '-v'], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() or 'none'
    except (OSError, subprocess.SubprocessError):
        return 'none'


def _jsonschema_version():
    try:
        from importlib.metadata import version
        return version('jsonschema')
    except Exception:
        return 'none'


def key(shop):
    """(key_hex, inputs): inputs = {label: sha256 (or the version string for the '@env/...' labels)}; the key hashes the sorted pairs"""
    inputs = {label: _sha(f) for label, f in input_files(shop).items()}
    inputs['@env/python'] = '%d.%d' % sys.version_info[:2]
    inputs['@env/node'] = _node_version()
    inputs['@env/jsonschema'] = _jsonschema_version()
    h = hashlib.sha256()
    for k in sorted(inputs):
        h.update(('%s\0%s\n' % (k, inputs[k])).encode('utf-8'))
    return h.hexdigest(), inputs


def _outputs(folder):
    folder = Path(folder)
    return {f.relative_to(folder).as_posix(): _sha(f) for f in sorted(folder.rglob('*')) if f.is_file()}


def _run_steps(shop, tmp, b):
    """the build steps of tests/e2e/test_acceptance.py, in child processes; `tmp` = PORTMATCH2_BUILD, `b` = tmp/<shop>"""
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(paths.ROOT), PORTMATCH2_BUILD=str(tmp))

    def run(*a, ok=(0,)):
        r = subprocess.run([sys.executable, '-m', *a], cwd=str(paths.ROOT), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode not in ok:
            raise CacheBuildError('%s: step %s exit %s\n%s%s' % (shop, ' '.join(a[:2]), r.returncode, r.stdout[-800:], r.stderr[-1500:]))
    run('portmatch', 'build', shop)
    run('portmatch.build.export_data', str(b))
    # export_data already writes review_queue.json and REVIEW_QUEUE.md (it calls review_queue.build), so no separate step
    (b / 'golden').mkdir(exist_ok=True)   # measuring outputs; the build itself never sees golden/
    for name, out in SETS:
        g = paths.shop_dir(shop) / 'golden' / (name + '.json')
        if g.is_file():
            run('portmatch.measure.golden', str(b), str(g), '--out', str(b / 'golden' / out), ok=(0, 1))   # golden exits 1 on a missing case


def _entry(shop, k):
    return paths.build_cache_dir(shop) / k[:16]


def _read_entry(entry, shop, k):
    """the build folder of a cache entry when its manifest has this key, else None"""
    mf = entry / MANIFEST
    try:
        if json.loads(mf.read_text(encoding='utf-8'))['key'] != k or not (entry / shop).is_dir():
            return None
    except Exception:
        return None
    try:
        os.utime(mf)   # newest use = kept longest
    except OSError:
        pass
    return entry / shop


def _drop(p):
    shutil.rmtree(p, ignore_errors=True)


def _discard(entry):
    """remove a BROKEN entry: move it aside first, so the name is free at once"""
    aside = entry.parent / ('tmp-%d-gone-%s' % (os.getpid(), uuid.uuid4().hex[:8]))
    try:
        os.replace(entry, aside)
    except OSError:
        return
    _drop(aside)


def _publish(tmp, entry):
    """os.replace tmp -> entry. True = ours is in place; False = another process won (ours is dropped)."""
    for i in range(6):
        if entry.exists():
            _drop(tmp); return False
        try:
            os.replace(tmp, entry); return True
        except OSError:
            if entry.exists():
                _drop(tmp); return False
            time.sleep(0.2 * (i + 1))   # Windows: a scanner or a child may still hold a file open
    raise CacheBuildError('cannot move %s to %s' % (tmp, entry))


def _prune(shop, keep_name):
    base = paths.build_cache_dir(shop)
    if not base.is_dir():
        return
    now = time.time(); ents = []
    for d in list(base.iterdir()):
        try:
            if d.is_file():
                continue
            if d.name.startswith('tmp-'):
                if now - d.stat().st_mtime > 86400:
                    _drop(d)   # a build that died long ago
                continue
            mf = d / MANIFEST
            ents.append((mf.stat().st_mtime if mf.is_file() else 0, d))
        except OSError:
            continue
    ents.sort(key=lambda t: t[0], reverse=True)
    for t, d in ents[KEEP:]:
        if d.name != keep_name and now - t > PRUNE_GRACE:
            _drop(d)


def cached_build_info(shop, cold=False, session=None):
    """(path of the build folder, 'hit' | 'miss'). The folder is shared and read-only: use copy_build to write.
    cold=True forces a rebuild (no compare). `session` is accepted and ignored."""
    k, inputs = key(shop)
    entry = _entry(shop, k)
    if not cold:
        b = _read_entry(entry, shop, k)
        if b:
            return b, 'hit'
    base = paths.build_cache_dir(shop); base.mkdir(parents=True, exist_ok=True)
    tmp = base / ('tmp-%d-%s' % (os.getpid(), uuid.uuid4().hex[:8]))
    b = tmp / shop; b.mkdir(parents=True)
    try:
        _run_steps(shop, tmp, b)
        m = {'format': 1, 'shop': shop, 'key': k, 'inputs': inputs, 'outputs': _outputs(b), 'built_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
        (tmp / MANIFEST).write_text(json.dumps(m, indent=1, sort_keys=True), encoding='utf-8', newline='\n')
    except BaseException:
        _drop(tmp); raise
    if entry.exists():
        won = None if cold else _read_entry(entry, shop, k)
        if won:   # another process published a valid entry while we built: keep it, other workers may be reading it
            _drop(tmp)
            return won, 'miss'
        _discard(entry)   # a cold rebuild, or a broken entry: ours replaces it
    if _publish(tmp, entry):
        _prune(shop, entry.name)
        return entry / shop, 'miss'
    for _ in range(3):   # another process won: use its folder
        b = _read_entry(entry, shop, k)
        if b:
            return b, 'miss'
        time.sleep(0.3)
    raise CacheBuildError('%s: the cache entry %s is not valid after a lost race' % (shop, entry))


def cached_build(shop, cold=False, session=None):
    """the full build folder of a shop for its current inputs (built once, then read from the cache)"""
    return cached_build_info(shop, cold, session)[0]


def copy_build(shop, dest, names=None, src=None):
    """copy the cached build to <dest>/<shop> (shutil.copy2: mtimes stay; engine/bundle.py compares them) for a test that writes.
    `names` = top-level files or folders to copy (default all); `src` = a build folder already known. Returns <dest>/<shop>."""
    src = Path(src) if src else cached_build(shop)
    out = Path(dest) / shop
    out.mkdir(parents=True, exist_ok=True)
    for n in (names if names is not None else sorted(p.name for p in src.iterdir())):
        s = src / n
        if s.is_dir():
            shutil.copytree(s, out / n, copy_function=shutil.copy2, dirs_exist_ok=True)
        else:
            shutil.copy2(s, out / n)
    return out


def _one(args):
    shop, cold = args
    t = time.time()
    try:
        p, st = cached_build_info(shop, cold)
        return '%-6s %-5s %6.1fs  %s' % (shop, st, time.time() - t, p.parent.name)
    except Exception as e:
        return '%-6s FAIL  %6.1fs  %s' % (shop, time.time() - t, str(e).splitlines()[0][:150] if str(e) else type(e).__name__)


def build_many(shops, cold=False):
    """build shops in processes, one per CPU; returns one line per shop"""
    shops = list(shops)
    if not shops:
        return []
    with ProcessPoolExecutor(min(len(shops), os.cpu_count() or 1)) as ex:
        return list(ex.map(_one, [(s, cold) for s in shops]))


def all_shops():
    return sorted(d.name for d in paths.SHOPS.iterdir() if (d / 'shop.json').is_file()) if paths.SHOPS.is_dir() else []


def main(argv=None):
    ap = argparse.ArgumentParser(prog='portmatch.build.cache', description='build shops into the cache; one line per shop')
    ap.add_argument('shops', nargs='*'); ap.add_argument('--cold', action='store_true', help='force a rebuild')
    ap.add_argument('--all', action='store_true', help='every shop in the data folder (forces a rebuild)')
    ap.add_argument('--background', action='store_true', help='with --all: start detached, log to store/')
    a = ap.parse_args(argv)
    if a.background:
        if not a.all:
            ap.error('--background needs --all')
        log = paths.STORE / ('rebuild_all_%s.log' % time.strftime('%Y%m%d_%H%M%S'))
        log.parent.mkdir(parents=True, exist_ok=True)
        fl = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == 'nt' else 0
        with open(log, 'w', encoding='utf-8', newline='\n') as f:
            subprocess.Popen([sys.executable, '-m', 'portmatch.build.cache', '--all'], cwd=str(paths.ROOT), stdout=f, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, creationflags=fl, start_new_session=(os.name != 'nt'),
                             env=dict(os.environ, PYTHONUTF8='1', PYTHONPATH=str(paths.ROOT)))
        print('started; log: %s' % log)
        return 0
    shops = all_shops() if a.all else a.shops
    if not shops:
        ap.error('give shops or --all (no shops found in %s)' % paths.SHOPS)
    t = time.time()
    lines = build_many(shops, a.cold or a.all)
    print('\n'.join(lines))
    print('total %d shops, %.1fs' % (len(lines), time.time() - t))
    return 1 if any(' FAIL ' in l for l in lines) else 0


if __name__ == '__main__':
    sys.exit(main())
