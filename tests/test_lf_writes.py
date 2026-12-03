"""Every text file portmatch writes has LF line endings on every OS: each Path.write_text / open(..., 'w') call in portmatch/
passes newline='\\n' (on Windows the default turns '\\n' into CRLF, so stage hashes would differ by OS)."""
import ast

from portmatch import paths


def text_writes_without_lf():
    bad = []
    for f in sorted((paths.ROOT / 'portmatch').rglob('*.py')):
        tree = ast.parse(f.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            kw = {k.arg for k in node.keywords}
            fn = node.func
            is_write_text = isinstance(fn, ast.Attribute) and fn.attr == 'write_text'
            mode = None
            if isinstance(fn, ast.Name) and fn.id == 'open':
                m = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == 'mode'), None)
                mode = m.value if isinstance(m, ast.Constant) and isinstance(m.value, str) else None
            is_text_open = mode is not None and ('w' in mode or 'a' in mode) and 'b' not in mode
            if (is_write_text or is_text_open) and 'newline' not in kw:
                bad.append('%s:%d' % (f.relative_to(paths.ROOT).as_posix(), node.lineno))
    return bad


def test_every_text_write_uses_lf():
    assert text_writes_without_lf() == []
