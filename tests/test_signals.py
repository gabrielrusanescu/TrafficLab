from trafficlab.engine.signals import TrafficLight


def test_green_then_red():
    light = TrafficLight(position=300, cycle=60, green=25)
    assert light.is_green(0)
    assert light.is_green(24.9)
    assert not light.is_green(25)
    assert not light.is_green(59)
    assert light.is_green(60)


def test_offset_shifts_the_green():
    light = TrafficLight(position=300, cycle=60, green=25, offset=10)
    assert not light.is_green(5)
    assert light.is_green(10)
    assert light.is_green(34)
    assert not light.is_green(35)


def test_next_green_while_green_is_now():
    light = TrafficLight(position=300, cycle=60, green=25)
    assert light.next_green(12) == 12


def test_next_green_while_red_is_next_cycle():
    light = TrafficLight(position=300, cycle=60, green=25, offset=10)
    assert light.next_green(40) == 70
    assert light.next_green(3) == 10
