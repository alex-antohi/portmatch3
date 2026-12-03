"""craft role rules from the 23m crawl (machine-translated titles), classes N23m: a title gets a role only when its words prove it; unclear stays uncertain."""
import pytest
from portmatch.packs import load_pack
from portmatch.build.classify_role import classify_row

RR = load_pack('craft')['role_rules']


def role(title):
    return classify_row({'id': '1', 'title': title, 'categories': [], 'spec': {}, 'desc': ''}, RR)[0]


@pytest.mark.parametrize('title', [
    'Terra Nova alb 100% acrilic 50g.160m. 431023',
    'Fir Sirma argintiu 90% lamă 10% poliamidă 50g ~120m 431307',
    'Brad roșu Bombay 0,7 mm. -100g. -550m. 431034',
    'Macrame 1mm alb 100g 170 metri 431074',
])
def test_yarn_sold_by_weight_is_knitting_yarn(title):
    assert role(title) == 'knitting_yarn'


@pytest.mark.parametrize('title', [
    'Pâslă Natura Living roșie 100% lână 50 grame 431443',   # «филц» (felting wool), as «lana pentru impaslit»
    'Pâslă 1mm A4 20x30cm 1 buc 461103',
    'Pompom 10mm MIX 1 pachet 100 buc 461451',
    'Roz satinat bordo ~25mm 1 pachet 10 buc 461401',
])
def test_felt_pompoms_and_satin_roses_are_trim(title):
    assert role(title) == 'trim'


@pytest.mark.parametrize('title,want', [
    ('Cablu 5-6mm 50 metri 403013', 'cord'),
    ('Cablu de 1,5 mm cu lamelă, 50 de metri, 401061', 'cord'),
    ('Cablu plat 5mm PAN 25 metri 404020', 'flat_cord'),
    ('Fir împletit lamé argintiu 1.5mm 1 bobină ~100m 441426', 'cord'),
    ('Cauciuc silicon 0,8 mm. 10 metri. 441001', 'elastic_cord'),
])
def test_cords_by_diameter_and_length(title, want):
    assert role(title) == want


def test_a_cable_of_metal_or_power_is_not_a_cord():
    assert role('Cablu de alimentare 1.5mm 50 metri 401105') == 'uncertain'
    assert role('Cablu otel 1mm 10 metri') != 'cord'


@pytest.mark.parametrize('title', [
    'Inel metalic 10x0.7mm auriu 100 buc 301502',
    'Inel metalic, cupru 6mm. 200 buc. 5710',
    'Inel 4x0.7mm oțel 100 buc 309468',
    'Inel metalic grafit dublu 5mm. 200 buc. 301143',
    'Inel din steel 6mm argintiu doua spirale 1 pachet 100 buc 307697',
])
def test_small_metal_rings_by_the_hundred_are_jump_rings(title):
    assert role(title) == 'jump_ring'


def test_other_rings_are_not_jump_rings():
    assert role('Inel metalic cu cristal 1 bucată 200401') == 'finished_jewelry'
    assert role('Inel OȚEL (304) 17mm bază pentru lipire 8mm 1 pachet 4 buc 305880') == 'jewelry_blank'
    assert role('Inel metalic pentru carte, diametru interior 25 mm, 5 buc. 302271') == 'uncertain'


@pytest.mark.parametrize('title', [
    'Pendant iepure din rășină ~28x~16mm gaură 2mm 1 paquet 2 buc 335873',
    'Pendant 17x16x13mm resin mixtă cu forme de rață, gaură 2.5mm, 1 pack, 4 pcs. 335854',
    'LAMPĂ PENDANTĂ 17x11mm stea cocktail gaură 2mm 2 buc 335932',
    'Monede metalice 15mm culoare argintie 50 bucati 302245',
])
def test_pendants(title):
    assert role(title) == 'pendant'


@pytest.mark.parametrize('title', [
    'Pendant 18x14.5x3mm bronz antic base de montare 12mm 1 pachet 10 buc 306182',
    'Vârf cercei baza OȚEL pentru încrustare 12mm 1 pachet 2 buc 305835',
    'Base tip cercei pentru incrustare 12mm 1 pachet 10 bucati 301827',
    'Pietricele acrilice 10x8x4mm violet pentru lipit 1 pachet 50 buc 151590',
    'Pietricele de sticlă (cristal) SS-16 - Fixare rapidă 1 pachet 40 buc 151563',
    'Placa de sticla (cristal) 25x18x8mm aurie pentru incrustare 1 buc 151230',
    'Emisferă perlata crem 10mm. 50 buc. 7487',
    'Pieptene metalic pentru păr 48x36x1mm negru 1 buc 302186',
    'Tiara metalică 6x110~125mm color argintie 1 buc 301756',
])
def test_setting_bases_glue_on_stones_and_hair_blanks_are_jewelry_blanks(title):
    assert role(title) == 'jewelry_blank'


@pytest.mark.parametrize('title,want', [
    ('Element metalic de conectare 15x10mm floare 5 bucati 304387', 'connector'),
    ('Burete metalic de conectare 19x13mm 5 bucati 304282', 'connector'),
    ('Connecting element metalic inimă cu lalea 18x12mm 5 buc 304306', 'connector'),
    ('șaibă 10x3.5mm cu cristale AB aurii 10 buc 301398', 'bead'),
    ('Separator metalic din cristal 13x7x3mm alb (2 găuri x 1.5mm) 10 buc 301911', 'bead'),
    ('Dop de cercei 4.5x5x3mm OȚEL (304) placat cu aur 20 bucăți 305988', 'finding'),
])
def test_jewelry_components(title, want):
    assert role(title) == want


@pytest.mark.parametrize('title', [
    'Fluture metalic Element 23x15mm 1 pachet 5 buc 304075',   # «element» alone does not prove a connector
    'Trifoi Element 19.5x13mm cu bubble 5 buc 307353',
    'Placă de sticlă (cristal) 10x4mm transparentă 1 pachet 5 bucăți 151365',   # sew-on or not: the title does not say
    'Clemă metalică argintie 25mm 1 pachet 20 buc 301967',
])
def test_unclear_titles_stay_uncertain(title):
    assert role(title) == 'uncertain'


@pytest.mark.parametrize('title', [
    'Martenitsa 1 pachet 12 buc 104507',
    'Martenitsa pentru copii 10 buc (1 box) 107161',
    'Collier din oțel 6x1.5mm lungime 55cm 1 buc 281050',
])
def test_finished_jewelry(title):
    assert role(title) == 'finished_jewelry'


@pytest.mark.parametrize('title', [
    'Figurină din lemn 38x19x2.5mm gaură 2mm 1 pack 5 pcs 182220',
    'Bilă din polystyrene expandat 25 mm pentru decorare, albă, 1 paquet, 20 pieces, 181724',
    'Inimă din polystyrene expandat 20mm brocart argintiu 1 pachet 12 bucăți 181290',
    'Trandafiri de hartie ~18mm albi 12 bucati 181061',
    'Om de snow 95x70mm textil moale 5 bucati 182826',
])
def test_decorative_shapes_are_craft_shapes(title):
    assert role(title) == 'craft_shape'


@pytest.mark.parametrize('title,want', [
    ('Autocolant 3D pentru decorarea manichiurii 1 bucată 181361', 'sticker'),
    ('Creangă decorativă de pin de Crăciun 20cm 185024', 'christmas_decor'),
    ('Iarbă de cocos pentru decor, color albă, 50 de grame 175152', 'decor_grass'),
    ('Pene albastre 10-15cm 1 pachet 181838', 'feather'),
    ('Instrument de quilling 112mm pentru înfășurarea benzilor de quilling de până la 10mm 1 buc 171094', 'tool'),
])
def test_off_market_goods_and_quilling_tools(title, want):
    assert role(title) == want


@pytest.mark.parametrize('title,want', [
    ('Martenița pentru copii - moale 10 buc (1 cutie) 107108', 'finished_jewelry'),
    ('Glass pendant 14-11mm cu fructe 2 buc.335628', 'pendant'),
    ('Lampă suspendată 20x13mm borcan cocktail 1 pachet 2 buc 335606', 'pendant'),
    ('Fir răsucit cu șchiopă 50g. 170 de metri. 431127', 'knitting_yarn'),
    ('Pendantiv 35x27mm base bronz antic pentru installation 25mm 1 pachet 3 buc 306814', 'jewelry_blank'),
    ('Pâslă de brad 41x34mm 1 pachet 10 bucăți 182203', 'craft_shape'),
    ('Brad 68x60mm textil roșu moale 5 bucăți 182821', 'craft_shape'),
])
def test_spelling_variants(title, want):
    assert role(title) == want


@pytest.mark.parametrize('title', [
    'Figurină metalică roche 30x25x9mm color argintie 1 buc 307755',   # a metal figure is not a wood/felt shape
    'Inele de prindere cu silicon, pt bratari cu snur, 4X2 mm, interior 2 mm, 4 buc',   # 17m: a silicone stopper, not a jump ring
    'Expozor din lemn de bambus pentru coliere, 27X10 cm, 1 buc',   # 17m: a display
    'Roses Montees SS16 - Crystal & Silver',   # 19m: a sew-on stone, not a glue-on one
])
def test_guards_from_other_shops(title):
    assert role(title) not in ('craft_shape', 'jump_ring', 'jewelry_blank')
