"""Bug (real-shop run, 2026-12-11): a pack's `not_keys` worked only on «K: V» lines of the description. A structured spec key that holds a
key synonym inside a not_key («Total load» holds «load») was still read as the port. The not_keys now apply to spec keys too: a spec key
that matches a not_key is not read, unless it is exactly one of the entry's keys. Invented pack, no market words."""
from portmatch.build import map_attrs

SYN = {'load': {'type': 'number', 'shape': {'v': '$v', 'q': '$q'}, 'keys': ['load', 'load rating', 'total'],
                'not_keys': ['total load', 'total', 'peak'], 're': [r'(\d+)\s*kg\b']},
       'tint': {'type': 'enum', 'keys': ['tint'], 'not_keys': ['frame tint'], 'enum': {'red': [r'\bred\b'], 'blue': [r'\bblue\b']}}}


def row(spec, title='Widget', desc=''):
    return {'id': '1', 'title': title, 'desc': desc, 'spec': spec}


def test_a_spec_key_with_a_not_key_is_not_read():
    sp = map_attrs.map_row(row({'Total load': '40 kg'}), 'w', SYN)[0]
    assert 'load' not in sp
    sp = map_attrs.map_row(row({'Peak load rating': '40 kg'}), 'w', SYN)[0]
    assert 'load' not in sp
    sp = map_attrs.map_row(row({'Frame tint': 'blue'}), 'w', SYN)[0]
    assert 'tint' not in sp


def test_the_own_key_is_still_read_next_to_a_not_key():
    sp, prov, conf, _ = map_attrs.map_row(row({'Load': '25 kg', 'Total load': '40 kg'}), 'w', SYN)
    assert sp['load'] == {'v': 25.0, 'q': '25 kg'} and not conf
    sp = map_attrs.map_row(row({'Load rating': '25 kg'}), 'w', SYN)[0]
    assert sp['load']['v'] == 25.0
    sp = map_attrs.map_row(row({'Total': '30 kg'}), 'w', SYN)[0]   # exactly one of the keys: the pack lists it as a key, so it is read
    assert sp['load']['v'] == 30.0
    sp = map_attrs.map_row(row({'Tint': 'red', 'Frame tint': 'blue'}), 'w', SYN)[0]
    assert sp['tint'] == 'red'
