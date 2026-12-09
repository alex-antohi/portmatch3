"""Owner report on a tiny synthetic build (invented products, example.test)."""
import json

import pytest

from portmatch.report import owner


def _prod(i, role, ports, source='page', title=None):
    return {'id': 'p%d' % i, 'url': 'https://shop.example.test/p%d' % i, 'title': title or 'Produs %d' % i, 'role': role, 'role_source': source,
            'price': 1.0, 'currency': 'RON', 'categories': [], 'ports': ports}


MISS = {'source': 'missing', 'value': None}
OK = {'source': 'page', 'value': 1.0, 'where': 'title'}
NA = {'source': 'not_applicable', 'value': None}


@pytest.fixture()
def build(tmp_path):
    b = tmp_path / 'b'
    (b / 'data').mkdir(parents=True)
    ps = [_prod(i, 'alpha', {'hole': MISS, 'size': OK, 'other': NA}) for i in range(25)]
    ps += [_prod(100 + i, 'alpha', {'hole': OK, 'size': OK}) for i in range(5)]
    ps += [_prod(200 + i, 'beta', {'width': MISS}) for i in range(2)]
    ps += [_prod(300, 'beta', {'width': OK})]
    ps += [_prod(400 + i, 'uncertain', {}, source='none', title='Obiect <b>%d</b>' % i) for i in range(3)]
    (b / 'data' / 'products.json').write_text(json.dumps({'format': 1, 'site': 'x', 'pack': None, 'products': ps}), encoding='utf-8')
    items = [{'id': 'a1', 'type': 'role', 'audience': 'owner', 'status': 'open', 'question': 'Ce fel de produs este «Obiect 0»?',
              'fields': [{'attr': 'role', 'label': 'tip', 'kind': 'enum', 'options': ['alpha'], 'option_labels': {'alpha': 'Tip A', 'beta': 'Tip B'}}],
              'products': [{'u': 'p400', 't': 'Obiect 0'}], 'why': 'x', 'impact': 1},
             {'id': 'a2', 'type': 'conflict', 'audience': 'owner', 'status': 'open', 'question': 'Care valoare e corectă?', 'fields': [],
              'products': [{'u': 'p1', 't': 'Produs 1'}], 'why': 'x', 'impact': 1},
             {'id': 'a3', 'type': 'portmatch_port_missing_on_role', 'audience': 'portmatch', 'status': 'open', 'question': 'internal', 'fields': [],
              'products': [], 'why': 'x', 'impact': 0},
             {'id': 'a4', 'type': 'missing', 'audience': 'owner', 'status': 'answered', 'question': 'Răspuns dat deja', 'fields': [], 'products': [], 'why': 'x', 'impact': 1}]
    (b / 'review_queue.json').write_text(json.dumps({'format': 2, 'site': 'x', 'queue_version': 1, 'items': items}), encoding='utf-8')
    return b


def test_gaps_counts_and_examples(build, tmp_path):
    r = owner.write_report('s1', build, tmp_path / 'out', name='Magazin Test')
    assert r['products_read'] == 36
    g = r['gaps']
    assert [(x['role'], x['port'], x['missing'], x['of']) for x in g] == [('alpha', 'hole', 25, 30), ('beta', 'width', 2, 3)]
    assert g[0]['role_label'] == 'Tip A' and len(g[0]['examples']) == 5
    assert g[0]['examples'][0] == {'title': 'Produs 0', 'url': 'https://shop.example.test/p0'}
    assert all(x['missing'] > 0 for x in g)


def test_unknown_role_not_in_gaps_and_queue_filter(build, tmp_path):
    r = owner.write_report('s1', build, tmp_path / 'out')
    assert r['role_unknown']['count'] == 3 and len(r['role_unknown']['examples']) == 3
    assert [q['type'] for q in r['questions']] == ['conflict', 'role']   # owner + open only; no portmatch, no answered
    role = next(q for q in r['questions'] if q['type'] == 'role')
    assert role['examples'][0]['products'] == [{'title': 'Obiect 0', 'url': 'https://shop.example.test/p400'}]


def test_fix_list_romanian_numbers(build, tmp_path):
    r = owner.write_report('s1', build, tmp_path / 'out')
    texts = [f['text'] for f in r['fix_list']]
    assert 'Adăugați hole în descriere la 25 de produse.' in texts
    assert 'Adăugați width în descriere la 2 produse.' in texts
    assert any('la 3 produse' in t and 'ce fel de produs' in t for t in texts)
    assert owner._ro_count(1) == 'un produs' and owner._ro_count(19) == '19 produse' and owner._ro_count(120) == '120 de produse' and owner._ro_count(111) == '111 produse'


def test_files_written_valid_and_escaped(build, tmp_path):
    out = tmp_path / 'out'
    owner.write_report('s1', build, out, name='Magazin <Test>')
    owner.validate(json.loads((out / 'report.json').read_text(encoding='utf-8')))
    html = (out / 'report.html').read_text(encoding='utf-8')
    assert '<html lang="ro">' in html and 'Magazin &lt;Test&gt;' in html
    assert '<b>0</b>' not in html and 'Obiect &lt;b&gt;0&lt;/b&gt;' in html
    assert 'https://shop.example.test/p0' in html and '0%' not in html
    assert b'\r\n' not in (out / 'report.json').read_bytes() and b'\r\n' not in (out / 'report.html').read_bytes()


def test_no_gaps_no_empty_sections(tmp_path):
    b = tmp_path / 'b'; (b / 'data').mkdir(parents=True)
    (b / 'data' / 'products.json').write_text(json.dumps({'format': 1, 'site': 'x', 'pack': None, 'products': [_prod(1, 'alpha', {'hole': OK})]}), encoding='utf-8')
    r = owner.write_report('s1', b, tmp_path / 'o')
    assert r['gaps'] == [] and r['questions'] == [] and r['fix_list'] == []
    html = (tmp_path / 'o' / 'report.html').read_text(encoding='utf-8')
    assert 'Valori care lipsesc' not in html and 'Ce puteți face' not in html


def test_cli_prints_short(build, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('PORTMATCH2_BUILD', str(tmp_path / 'bb'))
    (tmp_path / 'bb').mkdir()
    import shutil
    shutil.copytree(build, tmp_path / 'bb' / 's9')
    assert owner.main(['s9', '--out', str(tmp_path / 'o')]) == 0
    out = capsys.readouterr().out
    assert len(out.splitlines()) <= 10 and 'products read: 36' in out


def test_labels_of_synonym_keys_from_the_pack(tmp_path):
    """a port the build names by its reader key (diameter_mm reads thickness_mm) or a key with only an attr_labels entry gets a Romanian label"""
    b = tmp_path / 'b'; (b / 'data').mkdir(parents=True)
    ps = [_prod(1, 'beading_wire', {'diameter_mm': MISS}), _prod(2, 'jump_ring', {'ring_wire_mm': MISS})]
    (b / 'data' / 'products.json').write_text(json.dumps({'format': 1, 'site': 'x', 'pack': 'craft', 'products': ps}), encoding='utf-8')
    r = owner.write_report('s1', b, tmp_path / 'o')
    labels = {g['port']: g['label'] for g in r['gaps']}
    assert labels['diameter_mm'] not in ('diameter_mm', 'diameter mm')
    assert labels['ring_wire_mm'] not in ('ring_wire_mm', 'ring wire mm')
