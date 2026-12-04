import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from trafficlab.engine.corridor import DIRECTIONS
from trafficlab.ui.labels import DIRECTION_LABELS, METRIC_LABELS

COLORS = ["royalblue", "darkorange", "mediumseagreen", "goldenrod", "hotpink", "green"]
DIRECTION_COLORS = {"east": "royalblue", "west": "darkorange"}
GREEN_LIGHT = "limegreen"
RED_LIGHT = "crimson"
LANE_Y = {"east": -1, "west": 1}
FRAME_MS = 100


def numedirectie(directie):
    # daca nu am traducere pt directie o las asa cum e
    if directie in DIRECTION_LABELS:
        return DIRECTION_LABELS[directie]
    return directie


def numemetrica(metrica):
    if metrica in METRIC_LABELS:
        return METRIC_LABELS[metrica]
    return metrica


def animation(positions, corridor, seconds=180):
    seconds = int(seconds)
    if seconds < 1:
        seconds = 1

    # impart pozitiile pe secunde, ca sa iau usor ce e la fiecare moment
    petimp = {}
    gol = None
    if positions is not None:
        for timp, bucata in positions.groupby("time"):
            petimp[timp] = bucata
        gol = positions.iloc[:0]

    cadre = []
    for timp in range(seconds):
        if timp in petimp:
            masini = petimp[timp]
        else:
            masini = gol
        trasee = _snapshot(masini, corridor, timp)
        cadru = go.Frame(data=trasee, name=str(timp))
        cadre.append(cadru)

    fig = go.Figure(data=cadre[0].data, frames=cadre)

    margini = dict(l=10, r=10, t=40, b=55)
    axax = dict(range=[0, corridor.length], title="poziție pe coridor (m)")
    axay = dict(range=[-3, 3], visible=False)
    butoane = _play_buttons()
    slider = _time_slider(seconds)

    fig.update_layout(
        height=320,
        margin=margini,
        xaxis=axax,
        yaxis=axay,
        showlegend=False,
        updatemenus=[butoane],
        sliders=[slider],
    )
    return fig


def _snapshot(cars, corridor, time):
    trasee = []

    # masinile, cate un trace pt fiecare sens
    for directie in DIRECTIONS:
        if cars is None:
            x = []
        elif cars.empty:
            x = []
        else:
            x = cars.loc[cars.direction == directie, "x"]

        y = []
        for i in range(len(x)):
            y.append(LANE_Y[directie])

        marker = dict(symbol="square", size=8, color=DIRECTION_COLORS[directie])
        trace = go.Scatter(
            x=x,
            y=y,
            mode="markers",
            marker=marker,
            name=numedirectie(directie),
            hoverinfo="skip",
        )
        trasee.append(trace)

    # semafoarele
    pozitii = []
    ysemafoare = []
    culori = []
    simboluri = []
    texte = []
    nr = 1
    for semafor in corridor.lights:
        pozitii.append(semafor.position)
        ysemafoare.append(0)
        if semafor.is_green(time):
            culori.append(GREEN_LIGHT)
            simboluri.append("circle")
            texte.append("Intersecția " + str(nr) + ": verde")
        else:
            culori.append(RED_LIGHT)
            simboluri.append("x")
            texte.append("Intersecția " + str(nr) + ": roșu")
        nr += 1

    marker = dict(size=16, color=culori, symbol=simboluri)
    trace = go.Scatter(
        x=pozitii,
        y=ysemafoare,
        mode="markers",
        marker=marker,
        name="Semafoare",
        text=texte,
        hovertemplate="%{text}<extra></extra>",
    )
    trasee.append(trace)
    return trasee


def _play_buttons():
    setariplay = dict(frame=dict(duration=FRAME_MS, redraw=False), fromcurrent=True)
    play = dict(
        label="▶ Redă",
        method="animate",
        args=[None, setariplay],
    )

    setaripauza = dict(frame=dict(duration=0, redraw=False), mode="immediate")
    pauza = dict(
        label="⏸ Pauză",
        method="animate",
        args=[[None], setaripauza],
    )

    meniu = dict(type="buttons", direction="left", buttons=[play, pauza], x=0, y=-0.2)
    return meniu


def _time_slider(seconds):
    pasi = []
    for timp in range(seconds):
        setari = dict(frame=dict(duration=0, redraw=False), mode="immediate")
        pas = dict(
            label=str(timp),
            method="animate",
            args=[[str(timp)], setari],
        )
        pasi.append(pas)

    slider = dict(
        steps=pasi,
        x=0.2,
        len=0.8,
        y=-0.2,
        currentvalue=dict(prefix="t = ", suffix=" s"),
    )
    return slider


def time_space_diagram(positions, corridor, until=600):
    fig = go.Figure()

    if positions is not None:
        aratate = positions[positions.time < until]
        for directie in DIRECTIONS:
            masini = aratate[aratate.direction == directie]
            fig.add_scattergl(
                x=masini.time,
                y=masini.x,
                mode="markers",
                marker=dict(size=2, color=DIRECTION_COLORS[directie]),
                name=numedirectie(directie),
                hoverinfo="skip",
            )

    # toate fazele rosii intr-un singur trace, despartite prin None
    timprosu = []
    pozitierosu = []
    for semafor in corridor.lights:
        faze = _red_phases(semafor, until)
        for faza in faze:
            start = faza[0]
            end = faza[1]
            timprosu.append(start)
            timprosu.append(end)
            timprosu.append(None)
            pozitierosu.append(semafor.position)
            pozitierosu.append(semafor.position)
            pozitierosu.append(None)

    fig.add_scatter(
        x=timprosu,
        y=pozitierosu,
        mode="lines",
        line=dict(color=RED_LIGHT, width=3),
        name="Fază roșie",
        hoverinfo="skip",
    )

    legenda = dict(orientation="h", y=1.1, itemsizing="constant")
    fig.update_layout(
        height=450,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_title="timp (s)",
        yaxis_title="poziție pe coridor (m)",
        legend=legenda,
    )
    return fig


def _red_phases(light, until):
    rosu = light.cycle - light.green
    if rosu <= 0:
        return []
    if until <= 0:
        return []

    faze = []
    # pornesc cu un ciclu mai devreme ca sa prind si rosul care a inceput inainte de 0
    start = light.offset + light.green - light.cycle
    while start < until:
        end = start + rosu
        if end > 0:
            inceput = start
            if inceput < 0:
                inceput = 0
            sfarsit = end
            if sfarsit > until:
                sfarsit = until
            faze.append((inceput, sfarsit))
        start = start + light.cycle
    return faze


def schimbanumeannotare(nota):
    # din "direction=spre est" las doar "spre est"
    bucati = nota.text.split("=")
    nota.update(text=bucati[-1])


def queue_chart(queues):
    if queues is None:
        return _empty_chart("timp (s)", "vehicule în coadă")
    if queues.empty:
        return _empty_chart("timp (s)", "vehicule în coadă")

    tabel = queues.copy()
    tradus = tabel.direction.map(DIRECTION_LABELS)
    tabel["direction"] = tradus.fillna(tabel.direction)
    tabel["intersection"] = tabel.intersection.astype(str)

    # daca am ambele sensuri fac cate un grafic pt fiecare, unul sub altul
    if tabel.direction.nunique() > 1:
        randuri = "direction"
    else:
        randuri = None

    etichete = {
        "time": "timp (s)",
        "queue": "vehicule în coadă",
        "intersection": "intersecția",
        "direction": "sens",
    }

    fig = px.line(
        tabel,
        x="time",
        y="queue",
        color="intersection",
        facet_row=randuri,
        line_shape="hv",
        color_discrete_sequence=COLORS,
        labels=etichete,
    )
    fig.for_each_annotation(schimbanumeannotare)
    fig.update_traces(line_width=1.5)
    fig.update_layout(height=450, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def travel_time_chart(by_minute):
    if by_minute is None:
        return _empty_chart("minutul intrării", "timp de parcurs (s)")
    if by_minute.empty:
        return _empty_chart("minutul intrării", "timp de parcurs (s)")

    tabel = by_minute.copy()
    if "direction" in tabel:
        tradus = tabel.direction.map(DIRECTION_LABELS)
        tabel["direction"] = tradus.fillna(tabel.direction)
        culoare = "direction"
    else:
        culoare = None

    etichete = {
        "minute": "minutul intrării",
        "travel_time": "timp de parcurs (s)",
        "direction": "sens",
    }

    fig = px.line(
        tabel,
        x="minute",
        y="travel_time",
        color=culoare,
        markers=True,
        color_discrete_sequence=COLORS,
        labels=etichete,
    )
    fig.update_layout(height=350, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def comparison_chart(summary, metric="delay"):
    if summary is None:
        return _empty_chart("strategie", numemetrica(metric))
    if summary.empty:
        return _empty_chart("strategie", numemetrica(metric))

    # daca nu am coloanele cu numele asteptat iau primele doua coloane
    if "plan" in summary:
        coloananume = "plan"
    else:
        coloananume = summary.columns[0]

    if metric in summary:
        coloanavaloare = metric
    else:
        coloanavaloare = summary.columns[1]

    # intervalele de incredere sunt optionale
    coloanaci = metric + "_ci"
    if coloanaci in summary:
        eroare = dict(type="data", array=summary[coloanaci])
    else:
        eroare = None

    bara = go.Bar(
        x=summary[coloananume],
        y=summary[coloanavaloare],
        error_y=eroare,
        marker_color=COLORS[0],
    )
    fig = go.Figure(bara)
    fig.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_title=None,
        yaxis_title=numemetrica(metric),
    )
    return fig


def convergence_chart(histories):
    fig = go.Figure()
    i = 0
    for nume in histories:
        # am doar 6 culori, mai mult de atat nu desenez
        if i >= len(COLORS):
            break
        istoric = histories[nume]
        culoare = COLORS[i]

        pasi = []
        for pas in range(len(istoric)):
            pasi.append(pas)

        fig.add_scatter(
            x=pasi,
            y=istoric,
            mode="lines+markers",
            line=dict(color=culoare, width=2, shape="hv"),
            name=nume,
        )
        i += 1

    fig.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_title="pas de optimizare",
        yaxis_title="întârziere medie (s)",
        legend=dict(orientation="h", y=1.15),
    )
    return fig


def profile_chart(profiles, start_hour, duration):
    # 289 de puncte = din 5 in 5 minute pe 24 de ore
    ore = np.linspace(0, 24, 289)
    fig = go.Figure()

    for directie in DIRECTIONS:
        if directie not in profiles:
            continue
        debit = profiles[directie].rate(ore)
        fig.add_scatter(
            x=ore,
            y=debit,
            mode="lines",
            line=dict(color=DIRECTION_COLORS[directie], width=2),
            name=numedirectie(directie),
        )

    # zona gri = intervalul pe care il simulam (duration e in secunde)
    orafinal = start_hour + duration / 3600
    if orafinal > 24:
        orafinal = 24
    if orafinal > start_hour:
        fig.add_vrect(
            x0=start_hour,
            x1=orafinal,
            fillcolor="gray",
            opacity=0.2,
            line_width=0,
            annotation_text="fereastra simulată",
            annotation_position="top left",
        )

    fig.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis=dict(title="ora din zi", dtick=2, range=[0, 24]),
        yaxis=dict(title="vehicule / oră", rangemode="tozero"),
        legend=dict(orientation="h", y=1.15),
    )
    return fig


def validation_chart(table):
    fig = go.Figure()

    if table is not None and not table.empty:
        coloane = ["theory", "micro", "queue"]
        nume = ["Formula teoretica", "Model microscopic", "Model cu cozi"]
        culori = [COLORS[0], COLORS[1], COLORS[2]]
        # teoria e linie, modelele sunt puncte
        moduri = ["lines", "markers", "markers"]

        for i in range(len(coloane)):
            if coloane[i] not in table:
                continue
            fig.add_scatter(
                x=table["flow"],
                y=table[coloane[i]],
                mode=moduri[i],
                line=dict(color=culori[i], width=2),
                marker=dict(color=culori[i], size=9),
                name=nume[i],
            )

    fig.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_title="debit (vehicule / oră)",
        yaxis=dict(title="întârziere medie (s)", rangemode="tozero"),
        legend=dict(orientation="h", y=1.15),
    )
    return fig


def _empty_chart(x_title, y_title):
    fig = go.Figure()
    fig.update_layout(xaxis_title=x_title, yaxis_title=y_title)
    return fig