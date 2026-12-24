#!/usr/bin/env python3
"""Mention scope (iter 08, L76): an attribute found in a DESCRIPTION belongs to THIS product only when it sits in the product's own spec text
(title, the subject of a sentence, a 'Dimensiuni: ...' / 'Tip filet: ...' line) and NOT in a clause that names ANOTHER product
('se folosește cu ...', 'se înșurubează în aspersorul pop-up cu filet interior', 'folosind un start conector cu filet interior', 'legătură țeavă - aspersor 1/2" FI').

it08 failure: 'Cot Stut Asamblare Aspersor' (own thread: exterior 1/2") and 'Teu Bandă Picurare' (own thread: exterior 3/4") were marked 'both'
(interior AND exterior) because the description also mentioned the thread of the sprinkler / the start connector they plug into.
Two male threads do not screw together -> the site said 'se potrivește' on a male-to-male pair (2 false allows found by a tester).

API (all pure functions, no I/O; Python only: the JS twin and thread_gender / assigned_to_other were removed in P2c, beads does not use them):
  split_sentences(text)                      -> [sentence]
  scope_mentions(text, attrs, source='description', own_terms=(), other_nouns=None) -> [{attr, value, quote, scope: own|other|ambiguous, why}]
        attrs = {'fe': regex, 'fi': regex}  (attr key -> regex); scope 'own' | 'other' | 'ambiguous'
        other_nouns = the pack's `other_nouns` (regex stems of nouns that name ANOTHER product); None = none
"""
import re

GEN = {'fe': r'filet(?:ul)?\s*[:\-]?\s*exterior|filete\s+exterioare|\bmasculin\b|\bmale\b|\bexterior\b(?=\s+(?:de\s+)?\d)',
       'fi': r'filet(?:ul)?\s*[:\-]?\s*interior|filete\s+interioare|\bfeminin\b|\bfemale\b|\binterior\b(?=\s+(?:de\s+)?\d)'}
# bare codes are matched CASE-SENSITIVELY (the Romanian verb 'fi' = to be must not read as FI)
CODES = {'fe': r'\bFE\b', 'fi': r'\bFI\b'}
# nouns of OTHER products a part is plugged into: market words, so they live in the pack (key `other_nouns`, a list of regex stems,
# matched on the diacritics-folded text). None or [] = no noun names another product (only the use cues and labels below decide).
NO_NOUN = r'(?!x)x'   # a pattern that never matches


def nouns_rx(other_nouns):
    """the pack's `other_nouns` (list of regex stems) -> one alternation; empty -> a pattern that never matches"""
    return '|'.join(other_nouns) if other_nouns else NO_NOUN


FOLD = str.maketrans({'ă': 'a', 'â': 'a', 'î': 'i', 'ș': 's', 'ş': 's', 'ț': 't', 'ţ': 't', 'Ă': 'A', 'Â': 'A', 'Î': 'I', 'Ș': 'S', 'Ț': 'T'})
fold = lambda s: (s or '').translate(FOLD)
# the clause that names another product: preposition + (up to 3 words) + other noun, with the attribute AFTER it in the same clause
PREP = r'(?:cu|pe|la|in|intr\w*|spre|catre|pentru|de\s+la|dintre|si|sau|folosind|prin|fata\s+de|la\s+nivelul)'
SUBJECT_END = r'\b(?:este|sunt|are|au|dispune|ofera|permite|vine|se\s+(?:livreaza|poate|monteaza|foloseste|conecteaza|inseruba|insurubeaza|infileteaza)|face|asigura)\b'
USE_CUES = r'(?:se\s+(?:foloseste|monteaza|conecteaza|insurubeaza|infileteaza|potriveste|ataseaza|racordeaza|cupleaza)\s+(?:cu|pe|la|in|intr\w*)|compatibil\w*\s+cu|folosind|utilizat\w*\s+(?:cu|pe|la)|se\s+leaga\s+(?:de|la|cu)|pentru\s+(?:a\s+)?(?:conecta|racorda|lega|monta))'
POSSESSIVE = re.compile(r'^(?:are|au|dispune|ofera|prezinta|include|vine\s+cu)\b', re.I)
GENERIC_SUBJ = re.compile(r'\b(?:piesa|produsul|acesta|aceasta|modelul|articolul|elementul|el|ea)\b\s*$', re.I)
SPEC_LABEL = re.compile(r'^\s*(?:Dimensiuni|Dimensiune|Tip\s+filet|Filet(?:ul)?|Racord|Conexiune|Conexiuni|Capat|Capete|Variante?|Tip\s+racord|Tip\s+conexiune|Model|Specificatii|Caracteristici)\s*[:\-]', re.I)
UTIL_LABEL = re.compile(r'(?:Utilizare|Montaj|Compatibilitate|Recomandat|Se\s+foloseste|Potrivit)\s*[:\-]', re.I)


def split_sentences(text):
    t = re.sub(r'\s+', ' ', text or '').strip()
    if not t: return []
    t = re.sub(r'(?<=[a-zăâîșț\)"”])\.(?=[A-ZĂÂÎȘȚ])', '. ', t)           # 'montaj rapid.Avantajele' glued sentences
    # class N15m (beads 19m): «Dimensiune orificiu: aprox. 1,5 mm.» - an abbreviation before a number never ends the sentence
    # aquarium review round 3: «Recomandare: max. 150 L» - «max.» before a number never ends the sentence (before a word it still can)
    # class B22m (beads 22m): ' | ' joins the blocks of a description (page_claims.cells); a block boundary ends the sentence
    parts = re.split(r'\s+\|\s+|(?<![Aa]prox\.)(?<![Cc]ca\.)(?<![Nn]r\.)(?<![Ee]x\.)(?<![Dd]iam\.)(?<![Bb]uc\.)(?!(?<=[Mm][Aa][Xx]\.)\s+\d)(?<=[.!?])\s+(?=[A-ZĂÂÎȘȚ✔✅•\-–]|\d)|\s*[✔✅•]\s*|\s+(?=(?:Caracteristici\s+tehnice|Montaj\s+și\s+utilizare|Tips\s*&\s*Tricks|Utilizare\s+recomandat\w*|Avantaje|Specificații|Dimensiuni|Utilizare|Material|Rezistență|Montaj)\s*:)', t)
    out = []
    for p in parts:
        if p is None: continue
        p = p.strip()
        if p: out.append(p)
    return out


def _hits(sentence, attrs):
    res = []
    for k, rx in attrs.items():
        for m in re.finditer(rx, sentence, re.I):
            res.append((m.start(), m.end(), k, m.group(0)))
        if attrs is GEN:
            for m in re.finditer(CODES[k], sentence): res.append((m.start(), m.end(), k, m.group(0)))
    res.sort()
    return res


def _classify(sentence, start, source, own_terms=(), nouns=NO_NOUN):
    """-> (scope, why) for the attribute mention at char index `start` of `sentence`."""
    f = fold(sentence); pre = f[:start]
    if source == 'title':
        if re.match(r'(?:FE|FI)\s*[xX×]', sentence[start:start + 8]) or re.search(r'[xX×]\s*$', sentence[:start]) and re.match(r'(?:FE|FI)\b', sentence[start:start + 3]): return 'own', 'title: cod FI/FE al piesei'
        if re.search(r'\bpentru\s+(?:' + nouns + r')\b[^,;]*$', pre, re.I): return 'other', 'title: «pentru <alt produs> ...»'
        if re.search(r'\b(?:cu|pe|la)\s+(?:' + nouns + r')\b(?:\s+\w+){0,2}\s*$', pre, re.I): return 'other', 'title: atribut al altui produs'
        return 'own', 'title'
    mv = re.search(SUBJECT_END, f, re.I)
    if UTIL_LABEL.search(pre) and not re.search(SUBJECT_END, pre, re.I): return 'other', 'utilizare / montaj: se leagă de alt produs'
    cue = re.search(USE_CUES, pre, re.I)
    if cue: return 'other', 'propoziție de folosire («%s»)' % f[cue.start():cue.end()]
    if SPEC_LABEL.match(f): return 'own', 'spec-label'
    if mv is not None and start < mv.start():          # subject phrase of the sentence ('Teul pentru bandă de picurare cu filet exterior 3/4" este ...'): the product itself, if the subject names it
        subj = f[:start]
        if not own_terms or not subj.strip() or any(t[:4] in subj.lower() for t in own_terms): return 'own', 'subiectul propoziției'
    if mv is not None and mv.start() < start and POSSESSIVE.search(f[mv.start():mv.end() + 14]) and not re.search(r'(?:' + nouns + r')(?:\s+[\w\-/"\'.]+){0,2}\s*$', pre[mv.end():], re.I):
        subj = f[:mv.start()]
        if not subj.strip() or GENERIC_SUBJ.search(subj) or not own_terms or any(t[:4] in subj.lower() for t in own_terms): return 'own', 'piesa «are» atributul'
    # attribute inside a noun phrase of another product, introduced by a preposition: 'in aspersorul pop-up cu filet interior', 'un start conector cu filet interior'
    m = None
    for m in re.finditer(r'(?:\b' + PREP + r'\s+(?:un|o|niste|de|toate|ambele)?\s*|[-–—]\s*)(?:' + nouns + r')(?:\s+[\w\-/"\'.,0-9]+){0,3}\s*(?:cu\s+|de\s+)?$', pre, re.I): pass
    if m: return 'other', 'substantiv de alt produs înaintea atributului («%s»)' % f[m.start():].strip()[:50]
    if re.search(r'(?:' + nouns + r')(?:\s+[\w\-/"\'.]+){0,2}\s*$', pre, re.I) and mv and mv.start() < start: return 'other', 'după verb, lângă alt produs'
    if mv is None or start < mv.start(): return 'own', 'subiectul propoziției'
    return 'ambiguous', 'nu se vede al cui e atributul'


def scope_mentions(text, attrs=None, source='description', own_terms=(), other_nouns=None):
    attrs = attrs or GEN; out = []; nouns = nouns_rx(other_nouns)
    sents = [text] if source == 'title' else split_sentences(text)
    for s in sents:
        for st, en, k, g in _hits(s, attrs):
            sc, why = _classify(s, st, source, own_terms, nouns)
            a, b = max(0, st - 45), min(len(s), en + 45)
            out.append({'attr': k, 'value': g, 'quote': s if len(s) <= 120 else s[a:b].strip(), 'sentence': s, 'scope': sc, 'why': why})
    return out
