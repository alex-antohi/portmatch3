"""keymatch: a spec key names a pack key as whole words; the memo never gives an answer for another key list."""
from portmatch.build import map_attrs as M


def test_whole_words_only():
    assert M.keymatch('Diametru gaură:', ['diametru gaura'])
    assert M.keymatch('Grosime fir (mm)', ['grosime'])
    assert not M.keymatch('Grosimea', ['grosime'])
    assert not M.keymatch('Culoare', [])


def test_a_changed_key_list_is_read_again():
    keys = ['latime']
    assert not M.keymatch('Grosime', keys)
    keys.append('grosime')
    assert M.keymatch('Grosime', keys)


def test_a_repeated_question_is_not_matched_again():
    M._keymatch.cache_clear()
    for _ in range(50):
        M.keymatch('Grosime fir', ['latime', 'grosime'])
    assert M._keymatch.cache_info().misses == 1
