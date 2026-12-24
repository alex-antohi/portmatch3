"""mention_scope (the build uses split_sentences and scope_mentions): an attribute found in a description belongs to THIS product
only when it sits in its own text, not in a clause about another product."""
import json
import re

import jsonschema

from portmatch import paths
from portmatch.packs import load_pack
from portmatch.text import mention_scope as M

ATTRS = {'fe': M.GEN['fe'], 'fi': M.GEN['fi']}


def test_split_sentences_splits_glued_sentences():
    assert len(M.split_sentences('Montaj rapid.Avantajele includ durabilitate. Se folosește cu robinet.')) == 3


def test_own_and_other_scope():
    d = 'Cotul are filet exterior 1/2". Se înșurubează în aspersorul pop-up cu filet interior.'
    hits = {h['attr']: h['scope'] for h in M.scope_mentions(d, ATTRS, 'description', [])}
    assert hits == {'fe': 'own', 'fi': 'other'}


def test_title_mention_is_own():
    hits = M.scope_mentions('Hole size 5 mm', {'hole': r'\d+ mm'}, 'title', [])
    assert [(h['attr'], h['scope'], h['value']) for h in hits] == [('hole', 'own', '5 mm')]


# ---------- the nouns of OTHER products come from the pack (`other_nouns`), not from the code ----------
DEPTH = {'d': r'ad[aâ]ncime\w*(?:\s+de)?\s*:?\s*(\d+)\s*(?=mm)'}
LEGACY = (r'aspersoar\w*|aspersor\w*|pop-?up\w*|microaspersoar\w*|robinet\w*|cismea\w*|start\s*conector\w*|conector\w*|layflat|lay-flat|furtun\w*|teav\w*|tub(?:ul|uri|uri?lor)?\b|'
          r'pomp\w*|electrovan\w*|electroventil\w*|valv\w*|fiting\w*|fitinguri\w*|racord\w*|adaptor\w*|filtr\w*|regulator\w*|programator\w*|rezervor\w*|hidrofor\w*|piulit\w*|nipl\w*|mufa\w*|mufe\w*|cot\w*|teu\w*|dop\w*|banda\w*|benzi\w*|banzi\w*|colector\w*|coloan\w*|instalati\w*|sistem\w*')


def test_code_holds_no_noun_list():
    assert not hasattr(M, 'OTHER_NOUNS')
    assert 'robinet' not in open(M.__file__, encoding='utf-8').read()


def test_craft_pack_keeps_the_old_list_exactly():
    assert M.nouns_rx(load_pack('craft')['other_nouns']) == LEGACY   # craft output stays byte-identical


def test_other_nouns_schema_and_regex():
    schema = json.loads((paths.SCHEMA / 'pack_other_nouns.schema.json').read_text(encoding='utf-8'))
    for market in ('craft', 'network'):
        nouns = load_pack(market)['other_nouns']
        jsonschema.validate(nouns, schema)
        re.compile(M.nouns_rx(nouns))


def test_without_nouns_no_noun_makes_a_mention_other():
    t = 'Garnitura pentru robinet 1/2"'
    assert [h['scope'] for h in M.scope_mentions(t, {'t': r'1/2"'}, 'title', [])] == ['own']
    assert [h['scope'] for h in M.scope_mentions(t, {'t': r'1/2"'}, 'title', [], load_pack('craft')['other_nouns'])] == ['other']


def test_network_nouns_name_another_product():
    t = 'Raftul se recomandă pentru switch-uri cu adâncime de 300 mm.'
    assert [h['scope'] for h in M.scope_mentions(t, DEPTH, 'description', [])] == ['own']
    assert [h['scope'] for h in M.scope_mentions(t, DEPTH, 'description', [], load_pack('network')['other_nouns'])] == ['other']


def test_network_nouns_never_name_the_shops_own_products():
    rx = re.compile(r'(?:%s)' % M.nouns_rx(load_pack('network')['other_nouns']), re.I)
    for w in ('mufa', 'mufe', 'conector', 'cablu', 'cablul', 'rack', 'rackul', 'dulap', 'cabinet', 'priza', 'prize', 'stecher', 'keystone', 'patch panel', 'pdu', 'raft'):
        assert not rx.match(w), w
    t = 'Mufă RJ45 Cat6 pentru cablu 23 AWG'
    assert [h['scope'] for h in M.scope_mentions(t, {'a': r'\d{2}\s*AWG'}, 'title', [], load_pack('network')['other_nouns'])] == ['own']


def test_max_before_a_number_does_not_end_the_sentence():
    from portmatch.text.mention_scope import split_sentences
    assert split_sentences('Potrivit pentru acvarii: maxim 300L | Recomandare: max. 150 L') == ['Potrivit pentru acvarii: maxim 300L', 'Recomandare: max. 150 L']
    assert split_sentences('Debit max. Pentru acvarii mici.') == ['Debit max.', 'Pentru acvarii mici.']
