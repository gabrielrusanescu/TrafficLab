import numpy as np
import pytest

from trafficlab.engine.corridor import EAST, build_corridor
from trafficlab.engine.micro import CAR_LENGTH, Lane, safe_speed

DT = 0.5


def drive(lane, seconds, start=0.0, check=None):
    for step in range(int(seconds / DT)):
        lane.step(start + step * DT, DT)
        if check:
            check(lane)


def test_safe_speed_grows_with_the_gap():
    assert safe_speed(0) == 0
    assert safe_speed(-3) == 0
    assert 0 < safe_speed(10) < safe_speed(50)
    assert safe_speed(10, obstacle_speed=10) > safe_speed(10)


def test_lone_car_on_green_drives_at_the_speed_limit():
    corridor = build_corridor(intersections=4, spacing=300, cycle=60, green=60)
    lane = Lane(EAST, corridor, arrivals=[0.0])
    drive(lane, 150)

    assert len(lane.trips) == 1
    trip = lane.trips[0]
    assert trip["travel_time"] == pytest.approx(corridor.free_flow_time(), abs=1)
    assert trip["stops"] == 0


def test_car_stops_before_a_red_light():
    corridor = build_corridor(intersections=4, spacing=300, cycle=60, green=0)
    lane = Lane(EAST, corridor, arrivals=[0.0])
    drive(lane, 60)

    car = lane.cars[0]
    assert car.speed == pytest.approx(0, abs=0.01)
    assert 295 < car.x <= 300
    assert car.stops == 1
    assert lane.queue_lengths() == [1, 0, 0, 0]


def test_queue_leaves_when_the_light_turns_green():
    corridor = build_corridor(intersections=4, spacing=300, cycle=120, green=60)
    corridor = corridor.with_offsets([60, 0, 0, 0])
    lane = Lane(EAST, corridor, arrivals=[0, 2, 4, 6, 8])

    drive(lane, 60)
    assert lane.queue_lengths()[0] == 5

    drive(lane, 60, start=60)
    assert lane.queue_lengths()[0] == 0
    assert all(car.x > 300 for car in lane.cars)


def test_cars_never_overlap():
    rng = np.random.default_rng(1)
    arrivals = np.sort(rng.uniform(0, 300, 150))
    corridor = build_corridor(intersections=5, spacing=250, cycle=60, green=25)
    lane = Lane(EAST, corridor, arrivals)

    def check(lane):
        positions = [car.x for car in lane.cars]
        gaps = -np.diff(positions)
        assert (gaps >= CAR_LENGTH).all()

    drive(lane, 600, check=check)
    assert len(lane.trips) > 50
