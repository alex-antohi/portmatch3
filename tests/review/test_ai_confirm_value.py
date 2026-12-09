"""The ai_confirm question shows the bare value, not the pack's shaped dict ({'mm': 0.8, 'q': ...})."""
from portmatch.review.review_queue import shown_value


def test_shaped_value_is_shown_bare():
    assert shown_value({'mm': 0.8, 'q': 'diametru: 0.8mm'}) == '0.8'
    assert shown_value({'k': 'solid', 'q': 'fir solid'}) == 'solid'
    assert shown_value(2.5) == '2.5'
    assert shown_value(['cat6']) == 'cat6'
    assert shown_value({'q': 'x'}) == "{'q': 'x'}"
