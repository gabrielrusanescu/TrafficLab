import pandas as pd

from trafficlab.analysis.demand import default_profiles
from trafficlab.engine.corridor import build_corridor
from trafficlab.ui import plots


def pozitiiexemplu():
    randuri = [
        (0, "east", 0, 0.0, 0.0),
        (1, "east", 0, 5.0, 5.0),
        (0, "west", 0, 1500.0, 0.0),
        (1, "west", 0, 1495.0, 5.0),
    ]
    return pd.DataFrame(randuri, columns=["time", "direction", "vehicle", "x", "speed"])


def numetrasee(fig):
    nume = []
    for trace in fig.data:
        nume.append(trace.name)
    return nume


def test_animatiecuplaypausesiuncadrupesecunda():
    coridor = build_corridor(intersections=4)
    fig = plots.animation(pozitiiexemplu(), coridor, seconds=40)

    assert len(fig.frames) == 40
    assert len(fig.frames[0].data) == 3

    butoane = []
    for buton in fig.layout.updatemenus[0].buttons:
        butoane.append(buton.label)
    assert butoane == ["▶ Redă", "⏸ Pauză"]
    # al treilea trace sunt semafoarele
    assert list(fig.frames[0].data[2].x) == [300, 600, 900, 1200]


def test_animatiearatastaresemafoarelor():
    coridor = build_corridor(intersections=4, cycle=60, green=30)
    fig = plots.animation(pozitiiexemplu(), coridor, seconds=40)

    culoristart = set(fig.frames[0].data[2].marker.color)
    culori35 = set(fig.frames[35].data[2].marker.color)
    assert culoristart == {plots.GREEN_LIGHT}
    assert culori35 == {plots.RED_LIGHT}


def test_diagramatimpspatiu():
    coridor = build_corridor(intersections=4, cycle=60, green=30)
    fig = plots.time_space_diagram(pozitiiexemplu(), coridor, until=100)

    assert numetrasee(fig) == ["spre est", "spre vest", "Faza rosie"]
    assert max(fig.data[0].x) < 100
    assert len(fig.data[2].x) > 0


def test_fazerosiicuoffsetsitaiatelafereastra():
    coridor = build_corridor(intersections=1, cycle=60, green=25)
    coridor = coridor.with_offsets([10])

    faze = plots._red_phases(coridor.lights[0], until=120)
    assert faze == [(0, 10), (35, 70), (95, 120)]


def test_graficcozi():
    randuri = []
    for directie in ("east", "west"):
        for intersectie in range(1, 3):
            randuri.append((0, directie, intersectie, 0))
            randuri.append((1, directie, intersectie, intersectie))
    cozi = pd.DataFrame(randuri, columns=["time", "direction", "intersection", "queue"])

    fig = plots.queue_chart(cozi)

    # cate o linie pt fiecare directie si intersectie, numele e doar nr intersectiei
    assert len(fig.data) == 4
    assert set(numetrasee(fig)) == {"1", "2"}


def test_graficdurataparcursinromana():
    peminut = pd.DataFrame(
        [(0, "east", 100), (0, "west", 110)],
        columns=["minute", "direction", "travel_time"],
    )

    fig = plots.travel_time_chart(peminut)

    assert set(numetrasee(fig)) == {"spre est", "spre vest"}


def test_graficcomparatiecuintervale():
    rezumat = pd.DataFrame({
        "plan": ["Simultan", "Alternant"],
        "delay": [30.0, 22.0],
        "delay_ci": [2.0, 1.5],
    })

    fig = plots.comparison_chart(rezumat, "delay")

    assert list(fig.data[0].x) == ["Simultan", "Alternant"]
    assert list(fig.data[0].error_y.array) == [2.0, 1.5]


def test_graficconvergentaunulpeoptimizator():
    istoric = {"coord.:": [40, 35, 33], "evoluție": [41, 37]}
    fig = plots.convergence_chart(istoric)

    assert numetrasee(fig) == ["coord.:", "evoluție"]
    assert list(fig.data[1].x) == [0, 1]


def test_graficprofilmarcheazafereastra():
    fig = plots.profile_chart(default_profiles(), start_hour=8, duration=1800)

    assert numetrasee(fig) == ["spre est", "spre vest"]
    forma = fig.layout.shapes[0]
    # 1800 s = jumatate de ora, deci de la 8 la 8.5
    assert forma.x0 == 8
    assert forma.x1 == 8.5


def test_graficvalidare():
    tabel = pd.DataFrame({
        "flow": [200, 400],
        "theory": [8.0, 9.0],
        "micro": [8.2, 9.3],
        "queue": [7.9, 9.1],
    })

    fig = plots.validation_chart(tabel)

    assert numetrasee(fig) == ["Formula teoretica", "Model microscopic", "Model cu cozi"]