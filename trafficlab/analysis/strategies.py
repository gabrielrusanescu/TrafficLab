import numpy as np

from trafficlab.engine.corridor import EAST, WEST

# strategiile de coordonare, fiecare intoarce decalajele (offset-urile) semafoarelor


def simultaneous(corridor):
    # toate se fac verzi in acelasi moment
    offsets = []
    for i in range(len(corridor.lights)):
        offsets.append(0.0)
    return offsets


def alternating(corridor):
    # din doi in doi, semafoarele sunt decalate cu jumatate de ciclu
    jumatate = corridor.cycle / 2
    offsets = []
    for i in range(len(corridor.lights)):
        if i % 2 == 0:
            offsets.append(0.0)
        else:
            offsets.append(jumatate)
    return offsets


def green_wave(corridor, direction):
    # fiecare semafor se face verde exact cand ajung masinile de la cel dinainte
    linii = list(corridor.stop_lines(direction))
    # le pun in ordinea intersectiilor
    for i in range(len(linii)):
        for j in range(i + 1, len(linii)):
            if linii[j].intersection < linii[i].intersection:
                aux = linii[i]
                linii[i] = linii[j]
                linii[j] = aux

    offsets = []
    for linie in linii:
        timpdrum = linie.distance / corridor.speed_limit
        offsets.append(timpdrum % corridor.cycle)
    return offsets


def green_wave_east(corridor):
    return green_wave(corridor, EAST)


def green_wave_west(corridor):
    return green_wave(corridor, WEST)


def random_offsets(corridor, seed=0):
    # fara nicio coordonare, ca si cum fiecare semafor ar fi fost reglat separat
    rng = np.random.default_rng(seed)
    valori = rng.uniform(0, corridor.cycle, len(corridor.lights))
    return list(valori)


STRATEGIES = {
    "simultaneous": simultaneous,
    "alternating": alternating,
    "green_wave_east": green_wave_east,
    "green_wave_west": green_wave_west,
    "random": random_offsets,
}


def apply_strategy(name, corridor):
    offsets = STRATEGIES[name](corridor)
    return corridor.with_offsets(offsets)