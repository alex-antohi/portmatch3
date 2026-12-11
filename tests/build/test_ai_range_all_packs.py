"""Every pack's range ports (2026-12-11): an AI range reading reaches the same lo/hi fields that the pack's rules read (sp.<attr>.lo / .hi),
and one number the page states becomes the range n-n, never wider than the quote. A range rule fits only inside [lo, hi], so a reading
never wider than the page gives no fit the page range would not give. Reads the packs in knowledge/ (no market word in this test)."""
import json, re

from portmatch import paths
from portmatch.packs import load_pack
from portmatch.build.export_data import ai_value


def markets():
    return sorted(p.parent.name for p in paths.KNOWLEDGE.glob('*/pack') if p.is_dir())


def range_paths(market):
    """{attr: {fields the pack's rules read on sp.<attr>.<field>}} for the range attrs of the pack"""
    syn = load_pack(market).get('attr_synonyms') or {}
    text = '\n'.join(f.read_text(encoding='utf-8') for f in paths.pack_dir(market).rglob('*.json'))
    out = {}
    for a, e in syn.items():
        if isinstance(e, dict) and e.get('type') == 'range':
            out[a] = set(re.findall(r'sp\.%s\.(lo|hi)\b' % re.escape(a), text))
    return out


def test_range_readings_reach_the_rule_fields_and_never_widen():
    seen = 0
    for m in markets():
        syn = load_pack(m).get('attr_synonyms') or {}
        for a, fields in range_paths(m).items():
            e = syn[a]
            two, one = ai_value(e, [10.0, 20.0], 'q'), ai_value(e, [15.0], 'q')
            for f in fields:
                seen += 1
                assert two[f] == {'lo': 10.0, 'hi': 20.0}[f], (m, a, f)
                if one is not None:
                    assert one['lo'] == one['hi'] == 15.0, (m, a)   # one number: the point, never a wider range
            assert ai_value(e, 15.0, 'q') is None, (m, a)            # an old one-number reading is not a range
    assert seen   # at least one pack has a range rule
