import numpy as np
import pandas as pd

from trafficlab.engine.corridor import DIRECTIONS
from trafficlab.engine.results import SimResult

# model alternativ cu cozi punctuale: masinile nu sunt urmarite pe drum,
# merg cu viteza maxima intre semafoare si la semafor stau intr-o coada
# care nu ocupa loc si se goleste cu ritm fix. e mult mai rapid decat
# modelul micro, de aia il foloseste optimizarea

SATURATION_HEADWAY = 1.75  # secunde intre doua masini care pleaca din coada (ca la micro)
STOP_THRESHOLD = 6.0  # daca asteapta mai putin de atat doar a incetinit, nu se pune ca oprire


def departures(arrivals, light):
    # cand pleaca fiecare masina de la linia de oprire (arrivals e sortat)
    plecari = np.empty(len(arrivals))
    anterior = -np.inf
    for i in range(len(arrivals)):
        t = arrivals[i]
        # nu poate pleca mai repede decat la SATURATION_HEADWAY dupa cea din fata
        if anterior + SATURATION_HEADWAY > t:
            t = anterior + SATURATION_HEADWAY
        plecari[i] = light.next_green(t)
        anterior = plecari[i]
    return plecari


def drive_through(corridor, direction, entered):
    # trece masinile unui sens prin toate semafoarele
    # intoarce momentele de iesire si pt fiecare linie (linie, sosiri, plecari)
    lalinii = []
    pozitie = 0.0
    t = np.asarray(entered, dtype=float)
    for linie in corridor.stop_lines(direction):
        sosiri = t + (linie.distance - pozitie) / corridor.speed_limit
        plecari = departures(sosiri, linie.light)
        lalinii.append((linie, sosiri, plecari))
        pozitie = linie.distance
        t = plecari
    iesiri = t + (corridor.length - pozitie) / corridor.speed_limit
    return iesiri, lalinii


def mean_travel_time(corridor, arrivals):
    # doar media, fara tabele, ca sa fie rapid pt optimizare
    total = 0.0
    nrmasini = 0
    for directie in DIRECTIONS:
        iesiri, lalinii = drive_through(corridor, directie, arrivals[directie])
        total += (iesiri - arrivals[directie]).sum()
        nrmasini += len(iesiri)
    return total / nrmasini


def run_queue_model(corridor, arrivals, duration):
    # la fel ca run_micro, doar ca fara pozitiile masinilor
    drumuri = []
    cozi = []
    for directie in DIRECTIONS:
        intrari = np.asarray(arrivals[directie], dtype=float)
        iesiri, lalinii = drive_through(corridor, directie, intrari)

        opriri = np.zeros(len(intrari), dtype=int)
        for linie, sosiri, plecari in lalinii:
            opriri = opriri + (plecari - sosiri > STOP_THRESHOLD)

        drumuri.append(pd.DataFrame({
            "vehicle": np.arange(len(intrari)),
            "direction": directie,
            "entered_at": intrari,
            "exited_at": iesiri,
            "travel_time": iesiri - intrari,
            "stops": opriri,
        }))

        # cozile le calculez pana iese ultima masina, dar macar pe toata durata
        sfarsit = duration
        if len(iesiri) > 0 and iesiri.max() > duration:
            sfarsit = iesiri.max()
        secunde = np.arange(0, sfarsit)

        for linie, sosiri, plecari in lalinii:
            # coada = cate au ajuns la linie - cate au plecat de la ea
            auajuns = np.searchsorted(sosiri, secunde, side="right")
            auplecat = np.searchsorted(plecari, secunde, side="right")
            cozi.append(pd.DataFrame({
                "time": secunde,
                "direction": directie,
                "intersection": linie.intersection,
                "queue": auajuns - auplecat,
            }))

    tabeldrumuri = pd.concat(drumuri, ignore_index=True)
    tabelcozi = pd.concat(cozi, ignore_index=True)
    return SimResult(tabeldrumuri, tabelcozi)