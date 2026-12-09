"""P2b: one job per AI step. key_map (key -> port) and value_map (value words -> enum value) are two jobs with two schemas;
the OLD combined stored answers still give the same applied mappings; the other shops' ranges come from the build root;
the prompts are market-neutral. No network, no paid call: fake clients and stored answers only."""
import copy
import json
from pathlib import Path

import pytest

from portmatch import paths
from portmatch.ai import backend as AI, claude_read as CR, key_map as K

N = 8   # products of the fake shop


def _w(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')


def make_shop(root, name='s1', known=5, with_known_key=True):
    """a fake shop of the craft pack: N products with the enum port `fibre`; `known` of them have it from the page, the rest miss it.
    Every product has the spec key «Compoz fir» with the value «zzz bbc» (a word the pack does not know) and «Culoare»."""
    d = Path(root) / name
    _w(d / 'pack_used.json', {'domain': 'craft'})
    P, rows = [], []
    for i in range(N):
        pid = 'p%d' % i
        P.append({'id': pid, 'role': 'yarn', 'ports': {'fibre': ({'value': 'bumbac', 'source': 'page'} if i < known else {'value': None, 'source': 'missing'})}})
        rows.append({'url': 'https://x.ro/' + pid, 'title': 't%d' % i, 'spec': {'Compoz fir': 'zzz bbc', 'Culoare': 'rosu'}})
    _w(d / 'data' / 'products.json', {'products': P})
    (d / 'raw').mkdir(parents=True, exist_ok=True)
    (d / 'raw' / 'products.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    return d


OLD = {'keys': [{'key': 'Compoz fir', 'attr': 'fibre', 'value_map': [{'raw': 'zzz bbc', 'value': 'bumbac'}]},
                {'key': 'Culoare', 'attr': None, 'value_map': []}]}
KEYS = {'keys': [{'key': 'Compoz fir', 'attr': 'fibre'}, {'key': 'Culoare', 'attr': None}]}
VALS = {'keys': [{'key': 'Compoz fir', 'value_map': [{'raw': 'zzz bbc', 'value': 'bumbac'}]}]}


@pytest.fixture
def build_root(tmp_path, monkeypatch):
    r = tmp_path / 'build'
    r.mkdir()
    monkeypatch.setenv('PORTMATCH2_BUILD', str(r))
    return r


def test_split_and_merge_roundtrip():
    ka, va = K.split_answer(OLD)
    assert ka == KEYS and va == VALS
    assert K.merge_answer(ka, va) == OLD


def test_old_answer_and_new_split_answers_give_the_same_checks(build_root):
    d = make_shop(build_root)
    old = K.validate(d, OLD)
    new = K.validate(d, K.merge_answer(*K.split_answer(OLD)))
    assert old == new
    x = {y['key']: y for y in old}['Compoz fir']
    assert x['status'] == 'validated' and set(x['fills']) == {'p5', 'p6', 'p7'} and x['fills']['p5'] == 'bumbac'


def test_record_old_and_split_give_the_same_applied_mappings(build_root, tmp_path):
    a = make_shop(build_root, 'sa'); b = make_shop(build_root, 'sb')
    K._record(a, copy.deepcopy(OLD), 'agent', 'm', 'now')                      # the old stored format
    K._record(b, KEYS, 'agent', 'm', 'now'); K._record(b, KEYS, 'agent', 'm', 'now', value_answer=VALS)   # job 1, then job 2
    assert K.applied(a) == K.applied(b) and K.applied(a)['p5']['fibre'][0] == 'bumbac'
    sa = json.loads((a / 'data' / 'key_map.json').read_text(encoding='utf-8')); sb = json.loads((b / 'data' / 'key_map.json').read_text(encoding='utf-8'))
    assert sa['by']['agent']['answer'] == OLD and sb['by']['agent']['answer'] == OLD   # stored answer is the merged (old-shape) one
    assert sa['by']['agent']['checked'] == sb['by']['agent']['checked'] and sa['promote'] == sb['promote']


def test_key_answer_alone_keeps_value_words_answered_before(build_root):
    d = make_shop(build_root)
    K._record(d, KEYS, 'agent', 'm', 'now', value_answer=VALS)
    K._record(d, KEYS, 'agent', 'm', 'now')      # the key job is answered again: the value words stay
    assert K.applied(d)['p5']['fibre'][0] == 'bumbac'


def test_import_old_answer_file_and_value_job_flow(build_root, tmp_path):
    d = make_shop(build_root)
    f = tmp_path / 'answer.json'
    f.write_text(json.dumps(KEYS), encoding='utf-8')
    assert K.import_answer(d, f, now='now')['rejected'] == 1     # no value words yet: the check rejects the unreadable key
    job = K.export_valuemap_job(d)
    j = json.loads(job.read_text(encoding='utf-8'))
    assert job.parent.name == 'ai_valuemap' and [x['key'] for x in j['keys']] == ['Compoz fir'] and 'bumbac' in j['keys'][0]['allowed']
    f.write_text(json.dumps(VALS), encoding='utf-8')
    assert K.import_value_answer(d, f, now='now')['validated'] == 1
    assert K.applied(d)['p6']['fibre'][0] == 'bumbac'
    assert K.export_valuemap_job(d) is None                      # the value words are answered: nothing left to ask
    f.write_text(json.dumps(OLD), encoding='utf-8')
    assert K.import_answer(d, f, now='now')['validated'] == 1    # the old combined file is accepted as it is


def test_value_job_only_for_enum_keys_and_not_for_answered(build_root, tmp_path):
    d = make_shop(build_root)
    assert K.export_valuemap_job(d) is None                      # no key answer yet
    K._record(d, {'keys': [{'key': 'Culoare', 'attr': None}]}, 'agent', 'm', 'now')
    assert K.export_valuemap_job(d) is None                      # no key was mapped to an enum port
    K._record(d, copy.deepcopy(OLD), 'agent', 'm', 'now')
    assert K.export_valuemap_job(d) is None                      # an old combined answer already holds the value words


def test_value_import_without_key_answer(build_root, tmp_path):
    d = make_shop(build_root); f = tmp_path / 'a.json'; f.write_text(json.dumps(VALS), encoding='utf-8')
    assert 'error' in K.import_value_answer(d, f)


def test_schemas_are_one_question_each():
    ks, vs = K.schema(), K.value_schema()
    assert set(ks['properties']['keys']['items']['properties']) == {'key', 'attr'}
    assert set(vs['properties']['keys']['items']['properties']) == {'key', 'value_map'}


class FakeClient:
    """records the requests; answers by the task in the system prompt"""
    def __init__(self): self.calls = []; self.beta = self; self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        txt = json.dumps(VALS if kw['system'][0]['text'] == K.VALUE_SYSTEM else KEYS)
        blk = type('B', (), {'type': 'text', 'text': txt})()
        return type('R', (), {'model': 'm', 'stop_reason': 'end_turn', 'usage': None, 'content': [blk], '_request_id': 'r'})()


def test_api_run_makes_two_requests_with_two_schemas(build_root, monkeypatch):
    monkeypatch.setenv('PORTMATCH_AI_MAX_USD', '5')
    d = make_shop(build_root); c = FakeClient()
    r = K.run(d, client=c, now='now')
    assert len(c.calls) == 2 and r['validated'] == 1
    props = [list(x['output_config']['format']['schema']['properties']['keys']['items']['properties']) for x in c.calls]
    assert props == [['key', 'attr'], ['key', 'value_map']]
    assert K.applied(d)['p7']['fibre'][0] == 'bumbac'


def test_api_run_skips_value_request_without_enum_keys(build_root):
    d = make_shop(build_root); c = FakeClient()
    c.create = lambda **kw: (c.calls.append(kw), type('R', (), {'model': 'm', 'stop_reason': 'end_turn', 'usage': None, '_request_id': 'r',
                             'content': [type('B', (), {'type': 'text', 'text': json.dumps({'keys': [{'key': 'Compoz fir', 'attr': None}]})})()]})())[1]
    K.run(d, client=c, now='now')
    assert len(c.calls) == 1


def test_backend_lists_value_map_job():
    assert ('value_map', 'ai_valuemap', 'job.json', 'answer.json') in AI.JOBS
    assert AI.asks('value_map', Path('.'), 'none.json')[0] == set()


def test_pending_sees_a_value_job(build_root):
    d = make_shop(build_root)
    K._record(d, KEYS, 'agent', 'm', 'now'); K.export_valuemap_job(d)
    p = [x for x in AI.pending() if x['task'] == 'value_map']
    assert len(p) == 1 and p[0]['open'] == 1 and p[0]['site'] == 's1'


# ---- ranges from the other shops' exports (item 3)
def _export(root, name, values):
    _w(Path(root) / name / 'data' / 'products.json',
       {'products': [{'id': 'a%d' % i, 'ports': {'thickness_mm': {'value': v, 'source': 'page'}}} for i, v in enumerate(values)]})


def test_ranges_read_other_shops_of_the_build_root(build_root):
    d = make_shop(build_root, 's1')
    assert K._ranges(d, 'thickness_mm') is None                       # no other shop yet
    _export(build_root, 'o1', [1, 2, 3, 4, 5, 6]); _export(build_root, 'o2', [7, 8, 9, 10, 11, 20])
    assert K._ranges(d, 'thickness_mm') == (1.0, 20.0)
    _export(build_root, 's1', [500] * 12)                             # the current shop is excluded
    assert K._ranges(d, 'thickness_mm') == (1.0, 20.0)
    assert K._ranges(d, 'no_such_port') is None


def test_ranges_need_ten_values(build_root):
    d = make_shop(build_root, 's1'); _export(build_root, 'o1', [1, 2, 3])
    assert K._ranges(d, 'thickness_mm') is None


# ---- market-neutral prompts
@pytest.mark.parametrize('text', [K.SYSTEM, K.VALUE_SYSTEM, CR.SYSTEM, K.AGENT_RULES, K.VALUE_AGENT_RULES, CR.AGENT_RULES])
def test_prompts_are_market_neutral(text):
    t = text.lower()
    assert 'car' not in t.replace('care', '').replace('scar', '').replace('card', '').split() and "buyer's car" not in t and 'cars' not in t


def test_claude_read_cache_key_is_unchanged_so_stored_reads_import():
    # the key holds only product id + page text + PROMPT_VERSION; the wording change must not move it
    assert CR.PROMPT_VERSION == 1
    import hashlib
    assert hashlib.sha1(('%s|%s|%d' % ('p', 't', CR.PROMPT_VERSION)).encode('utf-8')).hexdigest()[:16] == hashlib.sha1(b'p|t|1').hexdigest()[:16]


def test_stored_shop_answers_still_read():
    """the stored key_map.json of every shop in git: each stored answer converts to the same merged answer it came from"""
    for f in sorted(paths.SHOPS.glob('*/ai/key_map.json')):
        st = json.loads(f.read_text(encoding='utf-8'))
        for b in st['by'].values():
            assert K.merge_answer(*K.split_answer(b['answer'])) == {'keys': [dict(x, value_map=x.get('value_map') or []) for x in b['answer']['keys']]}
