"""The network catch-alls `other_cable` / `other_device` are split into named catalogue roles (K1 follow-up, 2026-12-03).
A shop category outside the market gives no role by itself: the title names the thing, else the product stays `uncertain`.
None of the new roles has a port or a rule in the network pack, so none is in its scope (never a gift, the engine says «nu știm»)."""
import pytest

from portmatch.build import classify_role as CR
from portmatch.build import make_data
from portmatch.packs import in_scope, load_pack, load_roles


@pytest.fixture(scope='module')
def pack():
    return load_pack('network')


ROWS = [   # (title, shop categories, role)
    ('Cablu HDMI 2.0 4K Ultra HD 20m', ['Cabluri', 'Cablu HDMI'], 'hdmi_cable'),
    ('Cablu alarma 4×0.22 LiYStY Brandx, ecranat, rola 100m', ['Cabluri', 'Cabluri de alarma'], 'alarm_cable'),
    ('Cablu boxe 2×1.5mm2, Profesional, CCA', ['Cabluri', 'Cablu boxe'], 'speaker_cable'),
    ('Cablu incendiu E90 JE-H(St)H FE180 PH120, 1x2x0.8, rola 100m', ['Cabluri', 'Cabluri de incendiu'], 'fire_alarm_cable'),
    ('Cablu TV coaxial RG6, 75 ohm, rola 100m', ['Cabluri', 'Cablu coaxial'], 'coax_cable'),
    ('Cablu SPHD la 1 x USB + VGA, ATEN', ['Accesorii cabinete rack 19”', 'Cabluri KVM switch'], 'pc_cable'),
    ('Cablu solar Topsolar H1Z2Z2-K 1X6 Cca rosu C100', ['Cabluri de Date'], 'solar_cable'),
    ('Access Point cAP AC Mikrotik', ['Wireless Access Point', 'Access point Dual Band'], 'access_point'),
    ('Router / Access Point Wireless hAP AC Lite Mikrotik', ['Retelistica', 'Routere', 'Cu Wireless'], 'router'),
    ('Router hEX Mikrotik', ['Retelistica', 'Switch-uri', 'Fara PoE'], 'router'),   # a router in a switch category
    ('Antena AirFiber 5GHz, 23dBi, Slant 45 Ubiquiti', ['Antene Wireless', 'Antene Wireless 5 GHz'], 'antenna'),
    ('Adaptor 48V 2A 96W Mikrotik', ['Accesorii Retele Date', 'Surse de Alimentare', 'Surse de Alimentare 48-57V'], 'power_supply'),
    ('Acumulator Stationar VRLA AGM 12V - 2.7Ah TED', ['Accesorii Retele Date', 'Surse de Alimentare'], 'battery'),
    ('UPS CyberPower UT2200E 1320W', ['Accesorii Retele Date', 'UPS', 'UPS 220V'], 'ups'),
    ('Camera de supraveghere Dahua IPC-HDBW1431E-0280B-S4, IP Dome 4MP', ['Camere supraveghere'], 'camera'),
    ('NVR Dahua 32 canale, 4k NVR4232-4KS2/L, 4k', ['DVR si NVR'], 'video_recorder'),
    ('Sistem supraveghere Hikvision 6 camere Turbo HD 2MP', ['Supraveghere', 'Kit supraveghere Hikvision'], 'cctv_kit'),
    ('Display LED profesional Dahua DHI-PHMIA108-CC, 108 inch', ['Accesorii Montaj CCTV', 'Monitoare'], 'display'),
    ('Detector de miscare PIR exterior, unghi 120°', ['Detectie efractie', 'Detectori efractie'], 'alarm_device'),
    ('Invertor solar Hibrid 1KW 12V PWM REVO VP', ['Panouri solare si accesorii', 'Transformatoare si Invertoare'], 'solar_equipment'),
    ('Kit automatizare poarta culisanta 400KG - DITEC DITION4LS', ['Automatizare Porti'], 'gate_automation'),
    ('Cititor amprenta Dahua ASI1212A-D', ['Control acces', 'Cititoare'], 'access_control'),
    ('Lanternă LED 5W cu zoom și husă, Rebel Power, IP20', ['Scule si unelte', 'Iluminat profesional'], 'lighting'),
    ('Mediaconvertor POE Gigabit - SFP fibra optica - TRENDnet', ['Retelistica', 'Mediaconvertoare'], 'media_converter'),
    ('Adaptor Telefonie IP HT 502 ATA GrandStream', ['Telefonie IP'], 'voip_adapter'),
    ('Adaptor RPSMA Female / N Female', ['Cabluri de Date', 'Mufe si Adaptoare pentru Cabluri de Date'], 'connector_adapter'),
    ('Mufa RCA Male cu Surub', ['Cabluri de Date', 'Mufe si Adaptoare pentru Cabluri de Date'], 'connector_adapter'),
    ('Cartela Yoxo', ['Magazin'], 'uncertain'),   # the words prove nothing: never guessed
]


@pytest.mark.parametrize('title,cats,want', ROWS)
def test_former_catch_all_products(pack, title, cats, want):
    assert CR.classify_row({'id': '1', 'title': title, 'categories': cats}, pack['role_rules'])[0] == want


def test_new_roles_are_out_of_the_network_scope(pack):
    sc = in_scope(pack)
    assert not {w for _, _, w in ROWS if w != 'uncertain'} & sc
    assert not {r for r in sc if r.startswith('other')}


def test_an_out_of_scope_cable_is_no_gift(pack):
    """before, `other_cable` (a consumable role) made every HDMI or alarm cable a gift candidate"""
    rows = [{'id': '1', 'title': 'Cablu HDMI 2.0 4K Ultra HD 2m', 'url': 'https://s.test/p1', 'categories': ['Cablu HDMI'], 'spec': {}}]
    roles, why, _, _ = CR.classify_all(rows, pack)
    data, _ = make_data.build_data(rows, roles, {}, pack, {'url_base': 'https://s.test/'}, why)
    assert data['P'][0]['r'] == 'hdmi_cable' and not data['P'][0]['finished'] and data['FORBID']['gift'] == []
