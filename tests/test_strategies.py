import numpy as np
import pytest

from trafficlab.analysis import strategies
from trafficlab.analysis.strategies import STRATEGIES, apply_strategy
from trafficlab.engine.corridor import EAST, WEST, build_corridor
from trafficlab.engine.simulation import run_micro

@pytest.fixture
def corridor():
    return build_corridor(intersections=4, spacing=250, cycle=60, green=30, speed_kmh=45)

def test_simultaneous_and_alternating(corridor):
    assert strategies.simultaneous(corridor) == [0, 0, 0, 0]
    assert strategies.alternating(corridor) == [0, 30, 0, 30]

def test_green_wave_follows_the_travel_time(corridor):
    assert strategies.green_wave_east(corridor) == pytest.approx([20, 40, 0, 20])
    assert strategies.green_wave_west(corridor) == pytest.approx([20, 0, 40, 20])

def test_random_offsets_stay_inside_the_cycle(corridor):
    offsets = strategies.random_offsets(corridor, seed=5)
    assert len(offsets) == 4
    assert all(0 <= offset < 60 for offset in offsets)
    assert offsets == strategies.random_offsets(corridor, seed=5)

@pytest.mark.parametrize("name", STRATEGIES)
def test_every_strategy_gives_one_offset_per_light(name, corridor):
    plan = apply_strategy(name, corridor)
    assert len(plan.offsets) == len(corridor.lights)

def test_green_wave_lets_its_direction_through_without_stops(corridor):
    arrivals = {EAST: np.arange(0, 600, 12.0), WEST: np.arange(0, 600, 12.0)}
    result = run_micro(apply_strategy("green_wave_east", corridor), arrivals, duration=600)
    stops = result.trips.groupby("direction").stops.mean()

    # going east a car may wait at the first light, after that it's all green
    assert stops[EAST] <= 1
    assert stops[WEST] > stops[EAST]