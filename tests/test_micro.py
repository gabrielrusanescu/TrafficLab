import numpy as np
import pytest

from trafficlab.engine.corridor import EAST, build_corridor
from trafficlab.engine.micro import CAR_LENGTH, Lane, safe_speed

DT = 0.5


def ruleaza(banda, secunde, start=0.0, verificare=None):
    nrpasi = int(secunde / DT)
    for pas in range(nrpasi):
        banda.step(start + pas * DT, DT)
        if verificare:
            verificare(banda)


def test_vitezacrestecudistanta():
    assert safe_speed(0) == 0
    assert safe_speed(-3) == 0
    assert 0 < safe_speed(10) < safe_speed(50)
    assert safe_speed(10, obstacle_speed=10) > safe_speed(10)


def test_masinasingurapeverdemergelalimita():
    coridor = build_corridor(intersections=4, spacing=300, cycle=60, green=60)
    banda = Lane(EAST, coridor, arrivals=[0.0])
    ruleaza(banda, 150)

    assert len(banda.trips) == 1
    drum = banda.trips[0]
    assert drum["travel_time"] == pytest.approx(coridor.free_flow_time(), abs=1)
    assert drum["stops"] == 0


def test_masinaoprestelarosu():
    coridor = build_corridor(intersections=4, spacing=300, cycle=60, green=0)
    banda = Lane(EAST, coridor, arrivals=[0.0])
    ruleaza(banda, 60)

    masina = banda.cars[0]
    assert masina.speed == pytest.approx(0, abs=0.01)
    assert 295 < masina.x <= 300
    assert masina.stops == 1
    assert banda.queue_lengths() == [1, 0, 0, 0]


def test_coadapleacacandsefaceverde():
    coridor = build_corridor(intersections=4, spacing=300, cycle=120, green=60)
    coridor = coridor.with_offsets([60, 0, 0, 0])
    banda = Lane(EAST, coridor, arrivals=[0, 2, 4, 6, 8])

    # primul minut e rosu la prima intersectie, al doilea e verde
    ruleaza(banda, 60)
    assert banda.queue_lengths()[0] == 5

    ruleaza(banda, 60, start=60)
    assert banda.queue_lengths()[0] == 0
    for masina in banda.cars:
        assert masina.x > 300


def test_masinilenusesuprapun():
    rng = np.random.default_rng(1)
    sosiri = np.sort(rng.uniform(0, 300, 150))
    coridor = build_corridor(intersections=5, spacing=250, cycle=60, green=25)
    banda = Lane(EAST, coridor, sosiri)

    def verificdistante(banda):
        pozitii = []
        for masina in banda.cars:
            pozitii.append(masina.x)
        # masinile sunt in ordine, prima e cea mai in fata
        for i in range(len(pozitii) - 1):
            assert pozitii[i] - pozitii[i + 1] >= CAR_LENGTH

    ruleaza(banda, 600, verificare=verificdistante)
    assert len(banda.trips) > 50