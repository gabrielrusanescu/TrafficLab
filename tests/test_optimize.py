import numpy as np
import pytest

from trafficlab.analysis.demand import default_profiles
from trafficlab.analysis.optimize import (
    OPTIMIZERS,
    best_strategy,
    coordinate_search,
    hill_climb,
    mean_delay,
    random_search,
    training_demands,
)
from trafficlab.analysis.strategies import STRATEGIES, apply_strategy, green_wave_east
from trafficlab.engine.corridor import EAST, WEST, build_corridor


@pytest.fixture(scope="module")
def corridor():
    return build_corridor(intersections=4, spacing=300, cycle=60, green=30)


@pytest.fixture(scope="module")
def demands():
    return training_demands(default_profiles(), start_hour=8, duration=600, samples=2)


@pytest.fixture(scope="module", params=list(OPTIMIZERS))
def result(request, corridor, demands):
    return OPTIMIZERS[request.param](corridor, demands)


def test_training_demands_are_reproducible():
    first = training_demands(default_profiles(), 8, 300, samples=2)
    again = training_demands(default_profiles(), 8, 300, samples=2)
    assert len(first) == 2
    assert np.array_equal(first[1][EAST], again[1][EAST])
    assert not np.array_equal(first[0][EAST], first[1][EAST])


def test_optimizer_beats_the_uncoordinated_start(result, corridor, demands):
    start = mean_delay(corridor, corridor.offsets, demands)
    assert result.delay < start
    assert result.delay == pytest.approx(mean_delay(corridor, result.offsets, demands))


def test_offsets_are_valid(result, corridor):
    assert len(result.offsets) == 4
    assert result.offsets[0] == corridor.offsets[0]
    assert all(0 <= offset <= corridor.cycle for offset in result.offsets)


def test_history_never_gets_worse(result, corridor, demands):
    history = result.history
    assert history[0] == pytest.approx(mean_delay(corridor, corridor.offsets, demands))
    assert all(later <= earlier for earlier, later in zip(history, history[1:]))
    assert history[-1] == pytest.approx(result.delay)


def test_evaluations_are_counted(result):
    assert result.evaluations > 1


def test_best_strategy_has_the_smallest_delay(corridor, demands):
    best = best_strategy(corridor, demands)
    delays = [mean_delay(corridor, offsets(corridor), demands) for offsets in STRATEGIES.values()]
    assert best in STRATEGIES
    assert mean_delay(corridor, STRATEGIES[best](corridor), demands) == min(delays)


@pytest.mark.parametrize("name", OPTIMIZERS)
def test_starting_from_a_strategy_never_ends_worse(name, corridor, demands):
    start = apply_strategy(best_strategy(corridor, demands), corridor)
    result = OPTIMIZERS[name](start, demands)
    assert result.delay <= mean_delay(start, start.offsets, demands)


@pytest.mark.parametrize("optimizer", [random_search, hill_climb])
def test_same_seed_gives_the_same_result(optimizer, corridor, demands):
    first = optimizer(corridor, demands, seed=3)
    again = optimizer(corridor, demands, seed=3)
    assert first.offsets == again.offsets
    assert first.delay == again.delay


def test_random_search_counts_its_trials(corridor, demands):
    result = random_search(corridor, demands, trials=5)
    assert result.evaluations == 6
    assert len(result.history) == 6


def test_hill_climb_counts_its_iterations(corridor, demands):
    result = hill_climb(corridor, demands, iterations=5)
    assert result.evaluations == 6
    assert len(result.history) == 6


def test_one_way_traffic_leads_to_a_green_wave(corridor):
    one_way = [{EAST: np.arange(0, 600, 8.0), WEST: np.array([])}]
    result = coordinate_search(corridor, one_way)
    wave = mean_delay(corridor, green_wave_east(corridor), one_way)

    assert result.delay <= wave + 1