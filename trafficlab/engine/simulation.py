import pandas as pd

from trafficlab.engine.corridor import DIRECTIONS, WEST
from trafficlab.engine.micro import Lane
from trafficlab.engine.results import POSITION_COLUMNS, QUEUE_COLUMNS, TRIP_COLUMNS, SimResult

MAX_CLEARING_TIME = 900


def run_micro(corridor, arrivals, duration, dt=0.5, keep_positions=False):
    """Run the microscopic model until every car that arrived has left.

    arrivals maps each direction to the sorted times (in seconds) at which
    cars show up at the entrance. Queues, and positions if asked for, are
    sampled once per simulated second.
    """
    lanes=[Lane(direction, corridor, arrivals[direction]) for direction in DIRECTIONS]
    steps_per_second=round(1 / dt)
    queues=[]
    positions=[]

    step=0
    while True:
        t=step*dt
        road_is_empty=all(lane.is_empty() for lane in lanes)
        if(t>=duration and road_is_empty) or t>=duration+MAX_CLEARING_TIME:
            break

        if step % steps_per_second==0:
            for lane in lanes:
                queues += _queue_rows(lane, t)
                if keep_positions:
                    positions += _position_rows(lane, t)

        for lane in lanes:
            lane.step(t, dt)
        step += 1

    trips = [trip for lane in lanes for trip in lane.trips]
    return SimResult(
        trips=pd.DataFrame(trips, columns=TRIP_COLUMNS),
        queues=pd.DataFrame(queues, columns=QUEUE_COLUMNS),
        positions=pd.DataFrame(positions, columns=POSITION_COLUMNS) if keep_positions else None,
    )


def _queue_rows(lane, t):
    return [
        (t, lane.direction, line.intersection, queue)
        for line, queue in zip(lane.stop_lines, lane.queue_lengths())
    ]


def _position_rows(lane, t):
    rows = []
    for car in lane.cars:
        # positions are stored on the map
        x = lane.length - car.x if lane.direction == WEST else car.x
        rows.append((t, lane.direction, car.id, x, car.speed))
    return rows
