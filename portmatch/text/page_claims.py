"""Page text helpers of the build. v1 also read compatibility claims, negations and host tables here; that was car and printer logic and is gone (P2c).

  own_text(desc, title)  -> the part of a description that is about THIS product (no cross-sell tail, no variant table, no cell about another product's code)
  fold(s), cells(text)   -> lower case without diacritics (ONE output character per input character); the cells of a «a | b» text
"""
import functools, re, unicodedata


@functools.lru_cache(maxsize=None)   # G18: a pure function of one character; the build folds ~45 million characters
def _f1(c):
    d = unicodedata.normalize('NFD', c.lower())
    b = ''.join(x for x in d if unicodedata.category(x) != 'Mn')
    return b[0] if len(b) == 1 else (b[:1] if b else c[:1] or ' ')


def fold(s):
    """lower case without diacritics, ONE output character per input character (positions stay aligned with the original text, so a quote is cut from the original)"""
    return ''.join(_f1(c) for c in str(s or ''))


def cells(text):
    return [c.strip() for c in re.split(r'\s*\|\s*|\n+', str(text or '')) if c.strip()]


# class B22m (beads 22m): «Recomandari» is advice about THIS product on shop 22m (as a heading or «Recomandari: <usage>»), never a cut; «produse recomandate» cuts
CROSS_SELL = re.compile(r'\b(?:vezi\s+(?:si|și)\b|produse\s+similare|alte\s+variante|alte\s+modele\s+din|produse\s+recomandate|see\s+also|related\s+products|you\s+may\s+also|consulta\s+(?:si\s+)?sectiune\w*|verifica\s+suplimentar)', re.I)
CODE = re.compile(r'(?<![a-z0-9])([a-z]{1,5}-?\d{3,}[a-z0-9\-]*)(?![a-z0-9])')


@functools.lru_cache(maxsize=4096)   # G18: pure; map_attrs asks it once per attribute of the same row (10 times per product)
def own_text(desc, title=''):
    """v20 (L121): the part of a description that is about THIS product. Dropped: a cross-sell tail («Vezi si alte Distantiere 5×112», «Produse similare»: from the cue to the end),
    a variant table (a run of 8+ short cells: «| 20 | m12x1,25 | 45 | 69 | p142550ic | ...»), a cell that names another product's code (a code that is not the one in the title).
    Generic (no domain word); the cells stay verbatim, joined with ' | '."""
    cs = cells(desc)
    if not cs: return desc or ''
    own = {m.group(1) for m in CODE.finditer(fold(title))}
    for i, c in enumerate(cs):
        if CROSS_SELL.search(fold(c)): cs = cs[:i]; break
    short = [len(c) <= 14 and ':' not in c for c in cs]; drop = set(); i = 0
    while i < len(cs):
        if short[i]:
            j = i
            while j < len(cs) and short[j]: j += 1
            if j - i >= 8: drop.update(range(i, j))
            i = j
        else: i += 1
    out = []
    for i, c in enumerate(cs):
        if i in drop: continue
        codes = {m.group(1) for m in CODE.finditer(fold(c))}
        if own and codes and not (codes & own) and not re.match(r'\s*cod\w*\s*(?:produs)?\s*:', fold(c)): continue
        out.append(c)
    return ' | '.join(out)
