import json

import pytest
from jsonschema import validate

from portmatch import paths
from portmatch.packs import PackError, load_pack, split_pack, attr_labels



def _orders(a, b, where='root'):
    if isinstance(a, dict):
        assert list(a) == list(b), 'key order differs at ' + where
        for k in a:
            _orders(a[k], b[k], where + '/' + k)
    elif isinstance(a, list):
        assert len(a) == len(b)
        for i, (x, y) in enumerate(zip(a, b)):
            _orders(x, y, '%s[%d]' % (where, i))


def test_round_trip_synthetic(tmp_path):
    pack = {
        'name': 'ăș',
        'big': {'a': {'x': list(range(50))}, 'b': [1, 2], 'c': {}, 'z': 'last'},
        'rules': [{'id': 'r/1 x', 'v': 1}, {'id': 'r2'}, {'noid': True}],
        'empty': [],
        'flag': False,
        'first': 1,
    }
    split_pack(pack, tmp_path, max_bytes=40)
    idx = json.loads((tmp_path / '_index.json').read_text(encoding='utf-8'))
    assert idx['entries']['big']['mode'] == 'dict'
    assert idx['entries']['rules']['mode'] == 'list'
    assert idx['entries']['name']['mode'] == 'file'
    assert (tmp_path / 'rules' / '0002_r2.json').exists()
    schema = json.loads((paths.SCHEMA / 'pack_index.schema.json').read_text(encoding='utf-8'))
    validate(idx, schema)
    # load through the same code path the market loader uses
    from portmatch import packs
    got = packs._load_entry(idx, tmp_path)
    assert got == pack
    _orders(got, pack)


def test_missing_market():
    with pytest.raises(PackError):
        load_pack('no_such_market')


def test_missing_index(tmp_path, monkeypatch):
    (tmp_path / 'm' / 'pack').mkdir(parents=True)
    monkeypatch.setattr(paths, 'KNOWLEDGE', tmp_path)
    with pytest.raises(PackError, match='_index.json'):
        load_pack('m')


def test_pack_files_valid():
    d = paths.pack_dir('craft')
    schema = json.loads((paths.SCHEMA / 'pack_index.schema.json').read_text(encoding='utf-8'))
    validate(json.loads((d / '_index.json').read_text(encoding='utf-8')), schema)
    files = list(d.rglob('*.json'))
    assert len(files) > 10
    for f in files:
        json.loads(f.read_text(encoding='utf-8'))


@pytest.mark.parametrize('market', ['craft', 'network', 'wheels', 'carbulbs', '3dprint', 'aquarium', 'irrigation', 'powertools', 'coffee', 'bike', 'electronics', 'pets', 'chainsaw', 'photo', 'plumbing', 'locks', 'lighting', 'bearings'])
def test_every_attr_has_a_romanian_label(market):
    """every port and every attr_synonyms key has a label, so no page shows a raw key («diameter mm»)"""
    pack = load_pack(market)
    keys = {p['key'] for p in pack['ports']} | set(pack.get('attr_synonyms') or {})
    for product in (False, True):
        lab = attr_labels(pack, product=product)
        assert sorted(k for k in keys if not lab.get(k)) == []


def test_attr_label_rules():
    pack = {'ports': [{'key': 'thick', 'label_ro': 'grosime', 'label_product_ro': 'grosimea'}, {'key': 'hole', 'label_ro': 'gaura'}],
            'attr_synonyms': {'wire_d': {'port': 'thick'}, 'lone': {'port': 'lone'}, 'hole': {'port': 'hole'}},
            'attr_labels': {'lone': 'singur', 'hole': 'gaura proprie'}}
    assert attr_labels(pack) == {'thick': 'grosime', 'hole': 'gaura proprie', 'wire_d': 'grosime', 'lone': 'singur'}
    assert attr_labels(pack, product=True)['wire_d'] == 'grosimea'
    assert attr_labels({}) == {}


@pytest.mark.parametrize('market', ['craft', 'network', 'wheels', 'carbulbs', '3dprint', 'aquarium', 'irrigation', 'powertools', 'coffee', 'bike', 'electronics', 'pets', 'chainsaw', 'photo', 'plumbing', 'locks', 'lighting', 'bearings'])
def test_attr_labels_file_valid(market):
    f = paths.pack_dir(market) / 'attr_labels.json'
    if f.is_file():
        schema = json.loads((paths.SCHEMA / 'pack_attr_labels.schema.json').read_text(encoding='utf-8'))
        validate(json.loads(f.read_text(encoding='utf-8')), schema)
