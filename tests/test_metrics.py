import pandas as pd
import pytest

from trafficlab.analysis import metrics
from trafficlab.engine.corridor import EAST, WEST, build_corridor
from trafficlab.engine.results import SimResult

@pytest.fixture
def corridor():
    return build_corridor(intersections=4, spacing=300, speed_kmh=54)

@pytest.fixture
def result():
    trips = pd.DataFrame(
        {
            "vehicle": [0, 1, 0, 1],
            "direction": [EAST, EAST, WEST, WEST],
            "entered_at": [0.0, 30.0, 10.0, 70.0],
            "exited_at": [110.0, 150.0, 150.0, 230.0],
            "travel_time": [110.0, 120.0, 140.0, 160.0],
            "stops": [0, 1, 2, 3],
        }
    )
    queues = pd.DataFrame(
        {
            "time": [0, 0, 1, 1],
            "direction": [EAST, WEST, EAST, WEST],
            "intersection": [1, 1, 1, 1],
            "queue": [0, 2, 4, 6],
        }
    )
    return SimResult(trips, queues)

def test_summarize(result, corridor):
    summary = metrics.summarize(result, corridor)
    assert summary["vehicles"] == 4
    assert summary["travel_time"] == pytest.approx(132.5)
    assert summary["delay"] == pytest.approx(32.5)
    assert summary["stops"] == pytest.approx(1.5)
    assert summary["mean_queue"] == pytest.approx(3)
    assert summary["max_queue"] == 6

def test_summary_by_direction(result, corridor):
    table = metrics.summary_by_direction(result, corridor).set_index("direction")
    assert table.loc[EAST, "delay"] == pytest.approx(15)
    assert table.loc[WEST, "delay"] == pytest.approx(50)
    assert table.loc[WEST, "vehicles"] == 2

def test_queues_by_intersection(result):
    table = metrics.queues_by_intersection(result).set_index("direction")
    assert table.loc[EAST, "mean_queue"] == pytest.approx(2)
    assert table.loc[WEST, "max_queue"] == 6

def test_travel_time_by_minute(result):
    table = metrics.travel_time_by_minute(result)
    east = table[table.direction == EAST]
    assert list(east.minute) == [0]
    assert east.travel_time.iloc[0] == pytest.approx(115)
    assert list(table[table.direction == WEST].minute) == [0, 1]