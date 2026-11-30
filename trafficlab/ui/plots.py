"""Plotly figures used by the TrafficLab interface."""

import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from trafficlab.engine.corridor import DIRECTIONS
from trafficlab.ui.labels import DIRECTION_LABELS, METRIC_LABELS

COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
DIRECTION_COLORS = {"east": COLORS[0], "west": COLORS[1]}
GREEN_LIGHT = "#0ca30c"
RED_LIGHT = "#d03b3b"
LANE_Y = {"east": -1, "west": 1}
FRAME_MS = 100


def animation(positions, corridor, seconds=180):
    """Animate vehicle positions and signal states for each simulated second."""
    seconds = max(1, int(seconds))
    by_time = {time: frame for time, frame in positions.groupby("time")} if positions is not None else {}
    empty = positions.iloc[:0] if positions is not None else None
    frames = [
        go.Frame(
            data=_snapshot(by_time.get(time, empty), corridor, time),
            name=str(time),
        )
        for time in range(seconds)
    ]
    fig = go.Figure(data=frames[0].data, frames=frames)
    fig.update_layout(
        height=320,
        margin=dict(l=10, r=10, t=40, b=55),
        xaxis=dict(range=[0, corridor.length], title="poziție pe coridor (m)"),
        yaxis=dict(range=[-3, 3], visible=False),
        showlegend=False,
        updatemenus=[_play_buttons()],
        sliders=[_time_slider(seconds)],
    )
    return fig


def _snapshot(cars, corridor, time):
    """Build the traces for one animation frame."""
    traces = []
    for direction in DIRECTIONS:
        if cars is None or cars.empty:
            x = []
        else:
            x = cars.loc[cars.direction == direction, "x"]
        traces.append(
            go.Scatter(
                x=x,
                y=[LANE_Y[direction]] * len(x),
                mode="markers",
                marker=dict(symbol="square", size=8, color=DIRECTION_COLORS[direction]),
                name=DIRECTION_LABELS.get(direction, direction),
                hoverinfo="skip",
            )
        )

    green = [light.is_green(time) for light in corridor.lights]
    traces.append(
        go.Scatter(
            x=[light.position for light in corridor.lights],
            y=[0] * len(green),
            mode="markers",
            marker=dict(
                size=16,
                color=[GREEN_LIGHT if state else RED_LIGHT for state in green],
                symbol=["circle" if state else "x" for state in green],
            ),
            name="Semafoare",
            text=[
                f"Intersecția {number}: {'verde' if state else 'roșu'}"
                for number, state in enumerate(green, start=1)
            ],
            hovertemplate="%{text}<extra></extra>",
        )
    )
    return traces


def _play_buttons():
    play = dict(
        label="▶ Redă",
        method="animate",
        args=[None, dict(frame=dict(duration=FRAME_MS, redraw=False), fromcurrent=True)],
    )
    pause = dict(
        label="⏸ Pauză",
        method="animate",
        args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")],
    )
    return dict(type="buttons", direction="left", buttons=[play, pause], x=0, y=-0.2)


def _time_slider(seconds):
    steps = [
        dict(
            label=str(time),
            method="animate",
            args=[[str(time)], dict(frame=dict(duration=0, redraw=False), mode="immediate")],
        )
        for time in range(seconds)
    ]
    return dict(
        steps=steps,
        x=0.2,
        len=0.8,
        y=-0.2,
        currentvalue=dict(prefix="t = ", suffix=" s"),
    )


def time_space_diagram(positions, corridor, until=600):
    """Plot vehicle positions over time and the red phases of every signal."""
    shown = positions[positions.time < until] if positions is not None else None
    fig = go.Figure()
    if shown is not None:
        for direction in DIRECTIONS:
            cars = shown[shown.direction == direction]
            fig.add_scattergl(
                x=cars.time,
                y=cars.x,
                mode="markers",
                marker=dict(size=2, color=DIRECTION_COLORS[direction]),
                name=DIRECTION_LABELS.get(direction, direction),
                hoverinfo="skip",
            )

    red_time, red_position = [], []
    for light in corridor.lights:
        for start, end in _red_phases(light, until):
            red_time += [start, end, None]
            red_position += [light.position, light.position, None]
    fig.add_scatter(
        x=red_time,
        y=red_position,
        mode="lines",
        line=dict(color=RED_LIGHT, width=3),
        name="Fază roșie",
        hoverinfo="skip",
    )
    fig.update_layout(
        height=450,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_title="timp (s)",
        yaxis_title="poziție pe coridor (m)",
        legend=dict(orientation="h", y=1.1, itemsizing="constant"),
    )
    return fig


def _red_phases(light, until):
    """Return the visible (start, end) intervals during which a light is red."""
    red = light.cycle - light.green
    if red <= 0 or until <= 0:
        return []
    phases = []
    start = light.offset + light.green - light.cycle
    while start < until:
        end = start + red
        if end > 0:
            phases.append((max(start, 0), min(end, until)))
        start += light.cycle
    return phases


def queue_chart(queues):
    """Show queue length by time, intersection, and direction."""
    if queues is None or queues.empty:
        return _empty_chart("timp (s)", "vehicule în coadă")
    table = queues.copy()
    table["direction"] = table.direction.map(DIRECTION_LABELS).fillna(table.direction)
    table["intersection"] = table.intersection.astype(str)
    fig = px.line(
        table,
        x="time",
        y="queue",
        color="intersection",
        facet_row="direction" if table.direction.nunique() > 1 else None,
        line_shape="hv",
        color_discrete_sequence=COLORS,
        labels={
            "time": "timp (s)",
            "queue": "vehicule în coadă",
            "intersection": "intersecția",
            "direction": "sens",
        },
    )
    fig.for_each_annotation(lambda note: note.update(text=note.text.split("=")[-1]))
    fig.update_traces(line_width=1.5)
    fig.update_layout(height=450, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def travel_time_chart(by_minute):
    """Show average travel time for vehicles entering in each minute."""
    if by_minute is None or by_minute.empty:
        return _empty_chart("minutul intrării", "timp de parcurs (s)")
    table = by_minute.copy()
    if "direction" in table:
        table["direction"] = table.direction.map(DIRECTION_LABELS).fillna(table.direction)
    fig = px.line(
        table,
        x="minute",
        y="travel_time",
        color="direction" if "direction" in table else None,
        markers=True,
        color_discrete_sequence=COLORS,
        labels={
            "minute": "minutul intrării",
            "travel_time": "timp de parcurs (s)",
            "direction": "sens",
        },
    )
    fig.update_layout(height=350, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def comparison_chart(summary, metric="delay"):
    """Compare plans with optional confidence intervals."""
    if summary is None or summary.empty:
        return _empty_chart("strategie", METRIC_LABELS.get(metric, metric))
    name_column = "plan" if "plan" in summary else summary.columns[0]
    value_column = metric if metric in summary else summary.columns[1]
    ci_column = f"{metric}_ci"
    error = summary[ci_column] if ci_column in summary else None
    fig = go.Figure(
        go.Bar(
            x=summary[name_column],
            y=summary[value_column],
            error_y=dict(type="data", array=error) if error is not None else None,
            marker_color=COLORS[0],
        )
    )
    fig.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_title=None,
        yaxis_title=METRIC_LABELS.get(metric, metric),
    )
    return fig


def convergence_chart(histories):
    """Plot the best objective value after each optimization step."""
    fig = go.Figure()
    for color, (name, history) in zip(COLORS, histories.items()):
        fig.add_scatter(
            x=list(range(len(history))),
            y=history,
            mode="lines+markers",
            line=dict(color=color, width=2, shape="hv"),
            name=name,
        )
    fig.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_title="pas de optimizare",
        yaxis_title="întârziere medie (s)",
        legend=dict(orientation="h", y=1.15),
    )
    return fig


def profile_chart(profiles, start_hour, duration):
    """Plot daily traffic profiles and mark the simulated time window."""
    hours = np.linspace(0, 24, 289)
    fig = go.Figure()
    for direction in DIRECTIONS:
        if direction not in profiles:
            continue
        fig.add_scatter(
            x=hours,
            y=profiles[direction].rate(hours),
            mode="lines",
            line=dict(color=DIRECTION_COLORS[direction], width=2),
            name=DIRECTION_LABELS.get(direction, direction),
        )
    end_hour = min(24, start_hour + duration / 3600)
    if end_hour > start_hour:
        fig.add_vrect(
            x0=start_hour,
            x1=end_hour,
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
    """Compare theoretical validation values with measured model output."""
    fig = go.Figure()
    if table is not None and not table.empty:
        for column, label, color, mode in (
            ("theory", "Formula teoretică", COLORS[0], "lines"),
            ("micro", "Model microscopic", COLORS[1], "markers"),
            ("queue", "Model cu cozi", COLORS[2], "markers"),
        ):
            if column in table:
                fig.add_scatter(
                    x=table["flow"],
                    y=table[column],
                    mode=mode,
                    line=dict(color=color, width=2),
                    marker=dict(color=color, size=9),
                    name=label,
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
