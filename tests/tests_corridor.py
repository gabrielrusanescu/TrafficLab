import pytest

from trafficlab.engine.corridor import EAST, WEST, build_corridor


def test_build_corridor_places_lights_evenly():
    corridor = build_corridor(intersections=4, spacing=250)
    assert [light.position for light in corridor.lights] == [250, 500, 750, 1000]
    assert corridor.length == 1250
    assert corridor.speed_limit == pytest.approx(13.89, abs=0.01)


def test_westbound_drivers_meet_the_lights_in_reverse():
    corridor = build_corridor(intersections=3, spacing=200)
    east = corridor.stop_lines(EAST)
    west = corridor.stop_lines(WEST)

    assert [line.intersection for line in east] == [1, 2, 3]
    assert [line.intersection for line in west] == [3, 2, 1]
    assert [line.distance for line in west] == [200, 400, 600]
    assert west[0].light is east[2].light


def test_with_offsets_keeps_the_original_untouched():
    corridor = build_corridor(intersections=3, cycle=60)
    shifted = corridor.with_offsets([0, 20, 70])

    assert shifted.offsets == [0, 20, 10]
    assert corridor.offsets == [0, 0, 0]
