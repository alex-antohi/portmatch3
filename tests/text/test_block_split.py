"""Shop 22m (class B22m): a description is a list of blocks joined with ' | ' (the crawler's cell separator, page_claims.cells).
A block boundary ends a sentence: a value in the block «Dimensiuni aproximative: ... gaură 2 mm.» belongs to that block, never to the
verb of the block before it («Mărgelele sunt ...»). And «Recomandari: <a usage sentence>» is advice, not a cross-sell list."""
from portmatch.text import mention_scope as M
from portmatch.text import page_claims as PC

HOLE = {'g0': r'g[aă]ur\w*\s*(\d+(?:[.,]\d+)?)\s*mm'}


def test_block_separator_ends_a_sentence():
    t = 'Mărgelele sunt aproape sferice (mai înguste de-a lungul firului). | Dimensiuni aproximative: diametru 10 mm, gaură 2 mm. | Preț pe 25 grame.'
    assert M.split_sentences(t) == ['Mărgelele sunt aproape sferice (mai înguste de-a lungul firului).',
                                    'Dimensiuni aproximative: diametru 10 mm, gaură 2 mm.', 'Preț pe 25 grame.']


def test_value_in_its_own_block_is_own():
    t = ('Margele de nisip, din sticla. Sunt prezente mai multe culori, va rugam sa va alegeti culoarea. | '
         'Diametru 1.8 mm, lungime 6 mm, gaura 0.6 mm. | Pret pe o punguta.')
    assert [h['scope'] for h in M.scope_mentions(t, HOLE, 'description', ['marg', 'nisi'])] == ['own']


def test_a_sentence_without_blocks_is_unchanged():
    assert M.split_sentences('Cotul are filet exterior 1/2". Se înșurubează în aspersor.') == ['Cotul are filet exterior 1/2".', 'Se înșurubează în aspersor.']


def test_recommendation_sentence_is_not_cross_sell():
    d = 'Capacele margele argint tibetan. | Recomandari: capacelul se foloseste in confectionarea colierelor. | Dimensiuni aproximative: diametru 8mm, gaura 2mm.'
    assert PC.own_text(d, 'Capacele margele 8mm') == d


def test_recommendation_heading_is_advice_too():
    d = 'Margele jad 4mm. | Recomandari: | Aceste margele sunt recomandate pentru bijuterii. | Dimensiuni: | Margele diametru 4 mm, gaura 0.8 mm.'
    assert PC.own_text(d, 'Margele jad 4mm') == d


def test_recommended_products_still_cut_the_list():
    d = 'Capacele margele argint tibetan, gaura 2mm. | Produse recomandate | Capacele mari 10mm, gaura 3mm'
    assert PC.own_text(d, 'Capacele margele 8mm') == 'Capacele margele argint tibetan, gaura 2mm.'
