"""craft role rules from the 24m crawl, classes N24w: a stone name alone is weak; a stone name with a strand, a cut or one bead size proves a bead."""
import pytest
from portmatch.packs import load_pack
from portmatch.build.classify_role import classify_row

RR = load_pack('craft')['role_rules']


def role(title):
    return classify_row({'id': '1', 'title': title, 'categories': [], 'spec': {}, 'desc': ''}, RR)[0]


@pytest.mark.parametrize('title', [
    'Labradorit fatetat, 4mm-sir 94 buc 1 buc',
    'Hematit electroplacat argintiu deschis, 6mm-sir 68 buc 1 buc',
    'Ametist fatetat, 8mm 1 buc',
    'Ochi de pisica verde, 10 mm 1 buc',
    'Jasp leopard, 4.5mm-sir 95 buc 1 buc',
    'Chips agat verde 6~12mm-sir 83 cm 1 buc',
    'Chips rodonit roz-sir 80 cm 1 buc',
    'Sidef alb cu ochi Horus, ochi de cal 14x7x4.5mm-sir 28 buc 1 buc',
    'Aventurin disc(Heishi), 4x2.5mm-sir 160 buc 1 buc',
    'Cuart roz, inima 7x7x2.5mm-sir 68 buc 1 buc',
    'Ancora bronz, SLIDE, 17x13mm, orificiu 11x3mm 1 buc',
])
def test_gemstone_strands_and_beads(title):
    assert role(title) == 'bead'


@pytest.mark.parametrize('title', [
    'Hematit cap de tigru, 12x12x7.5mm 1 buc',   # a shape with no strand and no hole: bead or pendant is not said
    'Hematit negru, cruce 34x22x4.5mm 1 buc',
    'Delfin rasina turcoaz, 23x9x12mm 1 buc',
    'Semn carte, argintiu antichizat, 12.5x2mm 1 buc',
])
def test_a_stone_or_shape_alone_stays_uncertain(title):
    assert role(title) == 'uncertain'


@pytest.mark.parametrize('title,want', [
    ('Satin verde-lime, 16 mm-rola 22 metri 1 buc', 'trim'),
    ('Tinte sintetice, aurii, pt. lipit, 9x6mm 1 buc', 'jewelry_blank'),
    ('Semn carte argintiu antichizat, 83x28mm, pt. cabochon 20mm 1 buc', 'jewelry_blank'),
    ('Buton auriu 18x18mm, pt.cabochon 16m 1 buc', 'jewelry_blank'),
    ('Inel otel inoxidabil 201, interior 17.5mm, pt.cabochon 12mm 1 buc', 'jewelry_blank'),
    ('Clama prindere par, argintiu inchis, 50mm, platou 8mm 1 buc', 'jewelry_blank'),
    ('Platou cu orificii pt.inele sau brosa, 14x1mm, argintiu inchis 1 buc', 'jewelry_blank'),
    ('Ac pt. brosa, auriu, ac 8x1mm, platou 4.5mm 1 buc', 'jewelry_blank'),
    ('Rhinestone sticla, rosu, 12x6mm 1 buc', 'jewelry_blank'),
    ('Capat prindere snur argintiu 12x5mm, interior 4mm 10 buc', 'cord_end'),
    ('Capat prindere panglica, argintiu, 35x8x5mm 1 buc', 'cord_end'),
    ('Ace cu bumb, otel inoxidabil 304, 40x0.5mm 10 buc', 'headpin'),
    ('Dop silicon pt. cercei, alb, 5x5mm cca 50 buc', 'finding'),
    ('Zala pt. breloc otel inoxidabil 304, tarnish resistant, 20x2.5mm 1 buc', 'finding'),
    ('Trotite cercei otel inoxidabil, 17x10mm 2 buc', 'earring_hook'),
    ('Nasturi plastic alb, floare 15x2.5mm 1 buc', 'button'),
    ('Fir lurex auriu, 0.8mm 1 m', 'cord'),
    ('Fir lurex rosu plat, 3 mm 1 m', 'flat_cord'),
    ('Inel otel inoxidabil 304 reglabil, floare de lotus, interior 16.5mm 1 buc', 'finished_jewelry'),
    ('Rozar otel inoxidabil 304, 52.5cm 1 buc', 'finished_jewelry'),
    ('Set otel inoxidabil 304, lantisor cu pandantiv si cercei cu 3 flori, 1 set', 'finished_jewelry'),
    ('Carton martisor alb cu ghiocei, 9.2x5.5cm 10 buc', 'packaging'),
    ('Craciunita alba cu glitter, 24~25 cm 1 buc', 'christmas_decor'),
    ('Ornament pt, Craciun, frunza crem deschis cu glitter, 22x20cm + codita 20cm 1 buc', 'christmas_decor'),
    ('Felicitare carton cu flori, 7x5.5cm, model 1 1 buc', 'greeting_card'),
    ('Placa sablon Quilling din material plastic alb, 105x105x8mm 1 buc', 'tool'),
])
def test_other_24m_classes(title, want):
    assert role(title) == want


@pytest.mark.parametrize('title,want', [
    ('Hematit electroplacat albastru cu basorelief cruce, moneda 8x3mm-sir 49 buc 1 buc', 'bead'),   # a strand proves it
    ('Hematit negru cu 2 orificii, 6x3x2~3.3mm 1 buc', 'bead'),
    ('Ochi de taur 8mm-sir 46 buc 1 buc', 'bead'),
    ('Chips light ametist 6~10mm -sir 82cm 1 buc', 'bead'),
    ('Turcoaz sintetic, albastru, cruce 16x12x4mm 1 buc', 'uncertain'),
    ('Cuart roz chery, fara orificiu, 20mm 1 buc', 'uncertain'),
    ('Dop cercei otel inoxidabil 304, 5.5x4.5mm 1 buc', 'finding'),
    ('Nasturi lemn NR.2, 28x30mm 1 buc', 'button'),
    ('Ornament brad din lemn, clopotel 50x42x3mm 1 buc', 'craft_shape'),
])
def test_edges(title, want):
    assert role(title) == want
