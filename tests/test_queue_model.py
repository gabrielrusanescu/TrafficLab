import numpy as np
import pytest

from trafficlab.analysis.demand import default_profiles,generate_demand
from trafficlab.analysis.metrics import summarize
from trafficlab.engine.corridor import EAST,WEST,build_corridor
from trafficlab.engine.queue_model import (
    SATURATION_HEADWAY,
    departures,
    mean_travel_time,
    run_queue_model,
)
from trafficlab.engine.signals import TrafficLight
from trafficlab.engine.simulation import run_micro

def test_car_arriving_on_green_is_not_held():
    light=TrafficLight(position=0,cycle=60,green=30)
    left=list(departures([5.0],light))
    assert left==[5.0]

def test_car_arriving_on_red_waits_for_green():
    light=TrafficLight(position=0,cycle=60,green=30)
    left=list(departures([40.0],light))
    assert left==[60.0]

def test_queue_empties_one_car_per_headway():
    light=TrafficLight(position=0,cycle=60,green=30)
    arrivals=[31.0,35.0,40.0]
    leave=departures(arrivals,light)
    assert np.allclose(np.diff(leave),SATURATION_HEADWAY)
    assert leave[0]==60

def test_cars_that_do_not_fit_in_one_green_wait_for_the_next():
    light=TrafficLight(position=0,cycle=60,green=10)
    arrivals=np.full(10,30.0)
    leave=departures(arrivals,light)
    assert (leave<70).sum()==6
    assert leave[6]==120

def test_free_road_gives_free_flow_travel_time():
    corridor=build_corridor(intersections=4,spacing=300,cycle=60,green=60)
    arrivals={EAST:np.arange(0,300,10.0),WEST:np.arange(0,300,10.0)}
    result=run_queue_model(corridor,arrivals,duration=300)

    assert np.allclose(result.trips.travel_time,corridor.free_flow_time())
    assert result.queues.queue.max()==0
    avg_time=mean_travel_time(corridor,arrivals)
    assert avg_time==pytest.approx(corridor.free_flow_time())

def test_a_direction_without_cars_is_fine():
    corridor=build_corridor(intersections=4)
    arrivals={EAST:np.arange(0,120,6.0),WEST:np.array([])}
    result=run_queue_model(corridor,arrivals,duration=120)
    assert set(result.trips.direction)=={EAST}

def test_delay_is_close_to_the_microscopic_model():
    corridor=build_corridor(intersections=5,spacing=300)
    profiles=default_profiles()
    arrivals=generate_demand(profiles,start_hour=8,duration=900,seed=2)

    micro_res=run_micro(corridor,arrivals,900)
    queue_res=run_queue_model(corridor,arrivals,900)
    micro=summarize(micro_res,corridor)
    queue=summarize(queue_res,corridor)

    assert queue["vehicles"]==micro["vehicles"]
    assert queue["delay"]==pytest.approx(micro["delay"],rel=0.15)
