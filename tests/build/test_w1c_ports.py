"""market_ports: the ports of the craft pack give the attributes of a role."""
from portmatch.build import ports
from portmatch.packs import load_pack


def test_port_attrs():
    mp = ports.market_ports(load_pack('craft'))
    assert ports.port_attrs(mp, 'bead')
