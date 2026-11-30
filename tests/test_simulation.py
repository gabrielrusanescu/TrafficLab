import numpy as np

from trafficlab.engine.corridor import EAST,WEST,build_corridor
from trafficlab.engine.simulation import run_micro



def some_arrivals(duration=300,every=6.0):
    return {EAST:np.arange(0,duration,every),WEST:np.arange(1,duration,every)}



def test_every_car_that_arrives_finishes_its_trip():
    corridor=build_corridor(intersections=4,spacing=250)
    arrivals=some_arrivals()
    result=run_micro(corridor,arrivals,duration=300)

    assert len(result.trips)==len(arrivals[EAST])+len(arrivals[WEST])
    assert set(result.trips.direction)=={EAST,WEST}
    assert (result.trips.travel_time>=corridor.free_flow_time()-1).all()



def test_queues_are_sampled_every_second_for_each_stop_line():
    corridor=build_corridor(intersections=4,spacing=250)
    result=run_micro(corridor,some_arrivals(),duration=300)

    first_second=result.queues[result.queues.time==0]
    assert len(first_second)==2*4
    assert result.queues.time.max()>=299
    assert result.queues.queue.max()>0



def test_positions_are_on_the_map():
    corridor=build_corridor(intersections=4,spacing=250)
    result=run_micro(corridor,some_arrivals(),duration=120,keep_positions=True)

    positions=result.positions
    assert positions.x.between(0,corridor.length).all()

    one_west_car=positions[(positions.direction==WEST)&(positions.vehicle==0)]
    assert one_west_car.x.is_monotonic_decreasing



def test_positions_are_skipped_unless_asked_for():
    corridor=build_corridor(intersections=4,spacing=250)
    result=run_micro(corridor,some_arrivals(),duration=60)
    assert result.positions is None
