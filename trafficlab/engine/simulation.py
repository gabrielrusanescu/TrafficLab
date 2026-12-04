import pandas as pd

from trafficlab.engine.corridor import DIRECTIONS, WEST
from trafficlab.engine.micro import Lane
from trafficlab.engine.results import POSITION_COLUMNS, QUEUE_COLUMNS, TRIP_COLUMNS, SimResult

MAX_CLEARING_TIME = 900


def run_micro(corridor, arrivals, duration, dt=0.5, keep_positions=False):
    # rulam pana iese ultima masina (dar nu mai mult de MAX_CLEARING_TIME dupa duration)
    # arrivals[directie] = momentele sortate (in secunde) cand intra masinile
    benzi = []
    for directie in DIRECTIONS:
        benzi.append(Lane(directie, corridor, arrivals[directie]))
    pasipesecunda = round(1 / dt)
    cozi = []
    pozitii = []

    pas = 0
    while True:
        t = pas * dt
        drumgol = True
        for banda in benzi:
            if not banda.is_empty():
                drumgol = False
        if (t >= duration and drumgol) or t >= duration + MAX_CLEARING_TIME:
            break

        # salvez cozile/pozitiile o data pe secunda, nu la fiecare pas
        if pas % pasipesecunda == 0:
            for banda in benzi:
                cozi += _queue_rows(banda, t)
                if keep_positions:
                    pozitii += _position_rows(banda, t)

        for banda in benzi:
            banda.step(t, dt)
        pas += 1

    drumuri = []
    for banda in benzi:
        for drum in banda.trips:
            drumuri.append(drum)

    if keep_positions:
        tabelpozitii = pd.DataFrame(pozitii, columns=POSITION_COLUMNS)
    else:
        tabelpozitii = None

    return SimResult(
        trips=pd.DataFrame(drumuri, columns=TRIP_COLUMNS),
        queues=pd.DataFrame(cozi, columns=QUEUE_COLUMNS),
        positions=tabelpozitii,
    )


def _queue_rows(lane, t):
    randuri = []
    lungimi = lane.queue_lengths()
    for i in range(len(lane.stop_lines)):
        randuri.append((t, lane.direction, lane.stop_lines[i].intersection, lungimi[i]))
    return randuri


def _position_rows(lane, t):
    randuri = []
    for masina in lane.cars:
        # pe banda spre vest x e masurat de la capatul celalalt, il intorc ca sa fie ca pe harta
        if lane.direction == WEST:
            x = lane.length - masina.x
        else:
            x = masina.x
        randuri.append((t, lane.direction, masina.id, x, masina.speed))
    return randuri