"""One role catalogue for all markets (docs/DATA_KEEP_DESIGN.md, Part A; task K1).
knowledge/roles.json lists every role; a pack judges only the roles of its scope.json; no rule gives a catch-all `other`."""
import json

import pytest
from jsonschema import validate

from portmatch import paths
from portmatch.build import classify_role as CR
from portmatch.packs import NOT_ROLES, in_scope, judged, load_pack, load_roles

MARKETS = ['craft', 'network', 'wheels', 'carbulbs', '3dprint', 'aquarium', 'irrigation', 'powertools', 'coffee', 'bike', 'electronics', 'pets', 'chainsaw', 'photo', 'plumbing', 'locks', 'lighting', 'bearings']


def _schema(name):
    return json.loads((paths.SCHEMA / name).read_text(encoding='utf-8'))


def roles_used(pack):
    """every role id a pack names: role rules (role and veto target), scope, groups, engine rules, role kinds, type_roles, role_labels"""
    rr = pack.get('role_rules') or {}; tr = pack.get('type_roles') or {}
    used = {x['role'] for k in ('categories', 'title') for x in rr.get(k) or []}
    used |= {x['role'] for x in rr.get('veto') or []} | {x['to'] for x in rr.get('veto') or []}
    used |= {x['role'] for x in rr.get('suspect') or []}
    used |= set((pack.get('scope') or {}).get('in_scope') or [])
    for _, rs in pack.get('groups') or []:
        used |= set(rs)
    for r in (pack.get('engine') or {}).get('rules') or []:
        used |= set(r.get('roles') or [])
    for ts in (pack.get('roles') or {}).values():
        for t in ts:
            s = t.split('.', 1)[-1]; used.add(tr.get(s, s))
    used |= set(tr.values()) | set(pack.get('role_labels') or {})
    return used - set(NOT_ROLES)


def test_catalogue_is_valid_and_unique():
    doc = json.loads((paths.KNOWLEDGE / 'roles.json').read_text(encoding='utf-8'))
    validate(doc, _schema('roles.schema.json'))
    ids = [e['id'] for e in doc['roles']]
    assert len(ids) == len(set(ids))
    assert 'other' not in ids and not set(NOT_ROLES) & set(ids)


def test_schema_refuses_a_catch_all_role():
    from jsonschema import ValidationError
    with pytest.raises(ValidationError):
        validate({'roles': [{'id': 'other', 'label_ro': 'Alte produse', 'family': 'x'}]}, _schema('roles.schema.json'))


@pytest.mark.parametrize('market', MARKETS)
def test_every_role_a_pack_uses_is_in_the_catalogue(market):
    missing = roles_used(load_pack(market)) - set(load_roles())
    assert not missing, (market, sorted(missing))


def test_no_role_id_starts_with_other():
    """no catch-all under another name (`other_cable`, `other_device`, ...)"""
    assert not [r for r in load_roles() if r.startswith('other')]
    for m in MARKETS:
        assert not [r for r in roles_used(load_pack(m)) if r.startswith('other')], m


@pytest.mark.parametrize('market', MARKETS)
def test_no_rule_gives_other(market):
    pack = load_pack(market); rr = pack['role_rules']
    assert not [x for k in ('categories', 'title') for x in rr[k] if x['role'] == 'other']
    assert not [x for x in rr['veto'] if 'other' in (x['role'], x['to'])]
    assert 'other' not in (pack.get('type_roles') or {}).values() and 'other' not in (pack.get('role_labels') or {})


@pytest.mark.parametrize('market', MARKETS)
def test_scope_is_loaded_valid_and_in_the_catalogue(market):
    pack = load_pack(market)
    validate(pack['scope'], _schema('pack_scope.schema.json'))
    sc = in_scope(pack)
    assert sc and sc <= set(load_roles())
    # every role that has a fit rule, a port or a shelf of its own is judged
    for r in pack['engine']['rules']:
        assert set(r.get('roles') or []) <= sc, r.get('id')
    for _, rs in pack.get('groups') or []:
        assert set(rs) <= sc


def test_judged():
    pack = {'scope': {'in_scope': ['bead']}}
    assert judged(pack, 'bead') and not judged(pack, 'sequins')
    assert not judged(pack, 'uncertain') and not judged(pack, None)
    assert judged({}, 'sequins')   # a pack with no scope judges every decided role


CRAFT = [   # (title, categories, role): the products that the catch-all `other` held before K1
    ('Pastă de modelaj FIMO Soft 57g', [], 'modelling_clay'),
    ('Fimo Soft alb, nuanta 0', [], 'modelling_clay'),
    ('Lut polimeric FIMOair Light 125g', [], 'modelling_clay'),
    ('FIMO glob de zăpadă mare', [], 'clay_accessory'),
    ('FIMO matriță 872520 steluțe', [], 'clay_tool'),            # the tool title rule, moved by the FIMO veto
    ('FIMO set 3 cuttere 8700-04', [], 'clay_tool'),
    ('Fimo Soft alb, nuanta 0', ['Unelte'], 'modelling_clay'),   # modelling clay in a tools category
    ('Hartie quilling  3*390mm -120buc', [], 'quilling_paper'),
    ('Paiete 6mm -10g', [], 'sequins'),
    ('Autocolant de mulțumire 25mm autoadeziv 500 bucăți pe rolă 175139', [], 'sticker'),
    ('Creangă decorativă de pin de Crăciun 30cm 185008', [], 'christmas_decor'),
    ('Ghirlandă de Crăciun 180 cm 185037', [], 'garland'),
    ('Ghirlanda pene rosii, lungime 2 metri 1 buc', [], 'garland'),
    ('Conuri de pin aurii pe sârmă 24x40-120mm 6 bucăți 185041', [], 'natural_decor'),
    ('Mușchi natural pentru decor 30 grame 175159', [], 'natural_decor'),
    ('Rafie naturală pentru decor 50 grame 175158', [], 'natural_decor'),
    ('Bețișoare de scorțișoară pentru decor 8cm 1 pachet 5 buc 182186', [], 'natural_decor'),
    ('Betisoare parfumate Palo Santo, pachet de 9 buc, durata 2 ore/buc', [], 'incense'),
    ('Iarba colorata (paie) 10 grame', [], 'decor_grass'),
    ('Stamine plastic violet, 8-9 cm, bobite 4-5mm 1 buc', [], 'flower_stamen'),
    ('Stamen aurii 12 bucăți 181131', [], 'flower_stamen'),
    ('Pene albe 10-15cm, 1 pachet. 181528', [], 'feather'),
    ('Hârtie creponată ghiocel 130 mm 1 pachet 10 buc 181543', [], 'crepe_paper'),
    ('Buchet 12 flori bordo, din stamine, 7-8 cm 1 set', [], 'artificial_flower'),
    ('Felicitare carton cu flori, 7x5.5cm, model 1 1 buc', [], 'greeting_card'),
    ('Craciunita fucsia, 10-11cm 1 buc', [], 'christmas_decor'),
    ('Ornament brad rosu cu glitter, 55cm +codita 40cm, bobite poliestiren de 1cm 1 buc', [], 'christmas_decor'),
    ('Ace de cusut', ['ace/ace-de-cusut-manual'], 'sewing_needle'),
    ('Elastic 2 cm', ['elastic-si-benzi-elastice'], 'sewing_elastic'),
    ('Goblen flori', ['goblen-si-broderie'], 'embroidery_supply'),
    ('Marcator ochiuri', ['accesorii-tricotat-crosetat'], 'knitting_accessory'),
]


@pytest.mark.parametrize('title,cats,want', CRAFT)
def test_former_other_products_get_a_named_role(title, cats, want):
    rr = load_pack('craft')['role_rules']
    assert CR.classify_row({'id': '1', 'title': title, 'categories': cats}, rr)[0] == want


def test_former_other_roles_are_out_of_the_craft_scope():
    sc = in_scope(load_pack('craft'))
    assert not {w for _, _, w in CRAFT} & sc


def test_a_category_that_proves_no_role_stays_uncertain():
    rr = load_pack('craft')['role_rules']
    assert CR.classify_row({'id': '1', 'title': 'Margele', 'categories': ['Materiale pentru confectionat bijuterii']}, rr)[0] == 'uncertain'
