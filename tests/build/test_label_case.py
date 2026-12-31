"""the text form of a slot label: a plain word goes to lower case, a code keeps its letters"""
from portmatch.build.make_config import say_label


def test_codes_keep_their_letters():
    assert say_label('Tip SSD M.2') == 'tip SSD M.2'
    assert say_label('Format ATX') == 'format ATX'
    assert say_label('Lungimea plăcii video') == 'lungimea plăcii video'
    assert say_label('Șină') == 'șină'
    assert say_label('Soclu LGA1700') == 'soclu LGA1700'
