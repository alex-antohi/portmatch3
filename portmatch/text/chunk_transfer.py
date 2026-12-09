#!/usr/bin/env python3
"""Receiver for chunk_transfer.js (iter 03, L46; per-chunk ack/retry iter 05, L57).  python -m portmatch.text.chunk_transfer unpack out.tsv chunk_*.txt --expect N [--ack ack.json]
Each chunk file holds one line 'CHUNK i/n rows=k sha=xxxxxxxx [sha1=<40 hex>] <base64(gzip(tsv))>' (sha1 = SHA-1 of the UTF-8 text of the chunk; optional for old chunks, checked whenever present).
Verifies per chunk: base64+gzip valid, row count == k, FNV-1a == sha, sha1 == sha1 (if present); then all i in 1..n present, total >= --expect.
Exit 2 on any problem; never fills gaps by hand.
PROCEDURE WITHOUT HAND RETYPING (iter 06, L66; the v1 skill step 1e): chunks are ~2.5 KB (a few KB of base64 never needs retyping). In the page run `await window.__pack(rows)`; it returns {chunks, rows, sha1} (print `window.__manifest()` and keep it).
Then EITHER (A) one call `JSON.stringify(window.__chunks)` / `window.__chunks.join('\n')`: when the result is large the harness saves it to a file (path in the tool output) -> give THAT path to `unpack` (the reader scans the whole file for CHUNK records,
JSON quotes and wrappers are ignored), OR (B) loop `window.__get(i)` for i = 1..n (one chunk + its sha1 per call, a few KB), pasting each result unchanged into a Write call. Finish with
`unpack out.tsv files... --expect N --total-sha1 <manifest.sha1>`; exit 2 names the chunk to `window.__get(i)` again. Never edit, wrap or re-type a chunk by hand: a chunk that fails sha is fetched again.
ACK / RETRY loop: after every pass the receiver prints (and with --ack writes) {ok:[...], bad:[{i,why}], missing:[...], rerequest:[...], rerequest_js:"..."}. Paste rerequest_js in the page
(window.__rechunk([3,7]) returns exactly those CHUNK lines, ~6 KB each), save each with Write as chunk_retry_<i>.txt and run unpack again with ALL files (a later GOOD copy replaces a bad one; a bad copy never replaces a good one).
Also: `python -m portmatch.text.chunk_transfer ack chunk_*.txt` (verify only, no output file) and `python -m portmatch.text.chunk_transfer pack in.tsv outdir [maxchars]` (python-side packer for tests)."""
import sys, re, gzip, base64, os, json, hashlib
def fnv(s):
    h = 0x811c9dc5
    b = s.encode('utf-16-le')
    for k in range(0, len(b), 2):
        h ^= b[k] | (b[k + 1] << 8); h = (h * 16777619) & 0xffffffff
    return '%08x' % h
CHUNK_ANY = re.compile(r'CHUNK \d+/\d+ rows=\d+ sha=[0-9a-f]{8}(?: sha1=[0-9a-f]{40})? [A-Za-z0-9+/=]+')
def check_line(ln):
    """-> (i, n, rows|None, why|None). rows is None when the chunk is bad (why says how)."""
    m = re.match(r'CHUNK (\d+)/(\d+) rows=(\d+) sha=([0-9a-f]{8})(?: sha1=([0-9a-f]{40}))? (\S+)$', ln.strip())
    if not m: return None
    i, n, k, sha, sha1, b64 = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5), m.group(6)
    try: txt = gzip.decompress(base64.b64decode(b64, validate=True)).decode('utf-8')
    except Exception as e: return i, n, None, f'undecodable ({type(e).__name__})'
    rows = txt.split('\n')
    if len(rows) != k: return i, n, None, f'rows {len(rows)} != {k}'
    if fnv(txt) != sha: return i, n, None, 'sha mismatch'
    if sha1 and hashlib.sha1(txt.encode('utf-8')).hexdigest() != sha1: return i, n, None, 'sha1 mismatch'
    return i, n, rows, None
def verify(files, expect=0):
    """Pass over all files. Good copies win over bad ones whatever the file order. Returns (rows, report)."""
    got, bad, n_decl = {}, {}, 0
    for f in files:
        txt_all = open(f, encoding='utf-8', errors='replace').read()
        # iter 06 (L66): scan the WHOLE text, not line starts: a tool result saved by the harness may wrap chunks in JSON/quotes/other text ('...CHUNK 3/9 rows=...')
        for ln in [m.group(0) for m in CHUNK_ANY.finditer(txt_all)]:
            r = check_line(ln)
            if not r: continue
            i, n, rows, why = r; n_decl = max(n_decl, n)
            if rows is None: bad.setdefault(i, why)
            elif i not in got: got[i] = rows
    bad = {i: w for i, w in bad.items() if i not in got}
    missing = [i for i in range(1, n_decl + 1) if i not in got and i not in bad]
    rows = [r for i in sorted(got) for r in got[i]]
    problems = [f'chunk {i}: {w} - re-fetch' for i, w in sorted(bad.items())] + ([f'missing chunks {missing}'] if missing else [])
    if expect and len(rows) < expect: problems.append(f'rows {len(rows)} < expected {expect}')
    rr = sorted(set(bad) | set(missing))
    rep = {'chunks_declared': n_decl, 'ok': sorted(got), 'bad': [{'i': i, 'why': w} for i, w in sorted(bad.items())], 'missing': missing, 'rows': len(rows), 'expect': expect or None,
           'rerequest': rr, 'rerequest_js': (f'window.__rechunk({rr})' if rr else None), 'problems': problems, 'complete': not problems}
    return rows, rep
def unpack(out, files, expect=0, ack=None, total_sha1=None):
    rows, rep = verify(files, expect)
    if total_sha1 and rep['complete']:   # end-to-end check against window.__manifest().sha1 (SHA-1 of rows.join('\n') in the page)
        got = hashlib.sha1('\n'.join(rows).encode('utf-8')).hexdigest()
        if got != total_sha1: rep['problems'].append(f'total sha1 {got} != {total_sha1}'); rep['complete'] = False
    open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(rows) + '\n')
    if ack: open(ack, 'w', encoding='utf-8', newline='\n').write(json.dumps(rep, ensure_ascii=False, indent=1))
    print(f"{rep['rows']} rows from {len(rep['ok'])}/{rep['chunks_declared']} chunks;", 'OK' if rep['complete'] else 'PROBLEMS: ' + '; '.join(rep['problems']))
    if rep['rerequest_js']: print('RE-REQUEST in the page:', rep['rerequest_js'])
    return 0 if rep['complete'] else 2
def ack(files, expect=0):
    rows, rep = verify(files, expect); print(json.dumps(rep, ensure_ascii=False)); return 0 if rep['complete'] else 2
def pack(inp, outdir, maxchars=2500):
    rows = [l for l in open(inp, encoding='utf-8').read().split('\n') if l]; os.makedirs(outdir, exist_ok=True)
    chunks, cur, ln = [], [], 0
    for r in rows:
        if ln + len(r) > maxchars * 2.2 and cur: chunks.append(cur); cur, ln = [], 0
        cur.append(r); ln += len(r) + 1
    if cur: chunks.append(cur)
    for i, c in enumerate(chunks, 1):
        t = '\n'.join(c); open(f'{outdir}/chunk_{i:03d}.txt', 'w', newline='\n').write(f'CHUNK {i}/{len(chunks)} rows={len(c)} sha={fnv(t)} sha1={hashlib.sha1(t.encode()).hexdigest()} ' + base64.b64encode(gzip.compress(t.encode(), 9)).decode() + '\n')
    return len(chunks)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'unpack':
        exp = 0
        if '--expect' in a: j = a.index('--expect'); exp = int(a[j + 1]); a = a[:j] + a[j + 2:]
        ak = None
        if '--ack' in a: j = a.index('--ack'); ak = a[j + 1]; a = a[:j] + a[j + 2:]
        ts = None
        if '--total-sha1' in a: j = a.index('--total-sha1'); ts = a[j + 1]; a = a[:j] + a[j + 2:]
        sys.exit(unpack(a[1], a[2:], exp, ak, ts))
    if a and a[0] == 'ack':
        exp = 0
        if '--expect' in a: j = a.index('--expect'); exp = int(a[j + 1]); a = a[:j] + a[j + 2:]
        sys.exit(ack(a[1:], exp))
    if a and a[0] == 'pack': print(pack(a[1], a[2], int(a[3]) if len(a) > 3 else 2500)); sys.exit(0)
    print('usage: python -m portmatch.text.chunk_transfer unpack OUT.tsv chunk_*.txt [--expect N] [--ack ack.json] [--total-sha1 SHA]')
    print('       python -m portmatch.text.chunk_transfer ack chunk_*.txt [--expect N]')
    print('       python -m portmatch.text.chunk_transfer pack IN.tsv OUTDIR [MAXCHARS]')
    print('The full procedure is in the docstring of portmatch/text/chunk_transfer.py.')
