import pandas as pd

from trafficlab.analysis.demand import default_profiles
from trafficlab.engine.corridor import build_corridor
from trafficlab.ui import plots


def sample_positions():
    return pd.DataFrame(
        [
            (0, "east", 0, 0.0, 0.0),
            (1, "east", 0, 5.0, 5.0),
            (0, "west", 0, 1500.0, 0.0),
            (1, "west", 0, 1495.0, 5.0),
        ],
        columns=["time", "direction", "vehicle", "x", "speed"],
    )


def test_animation_has_play_pause_and_one_frame_per_second():
    corridor = build_corridor(intersections=4)
    fig = plots.animation(sample_positions(), corridor, seconds=40)

    assert len(fig.frames) == 40
    assert len(fig.frames[0].data) == 3
    buttons = fig.layout.updatemenus[0].buttons
    assert [button.label for button in buttons] == ["▶ Redă", "⏸ Pauză"]
    assert list(fig.frames[0].data[2].x) == [300, 600, 900, 1200]


def test_animation_reflects_signal_states():
    corridor = build_corridor(intersections=4, cycle=60, green=30)
    fig = plots.animation(sample_positions(), corridor, seconds=40)

    assert set(fig.frames[0].data[2].marker.color) == {plots.GREEN_LIGHT}
    assert set(fig.frames[35].data[2].marker.color) == {plots.RED_LIGHT}


def test_time_space_diagram_includes_vehicle_and_red_phase_traces():
    corridor = build_corridor(intersections=4, cycle=60, green=30)
    fig = plots.time_space_diagram(sample_positions(), corridor, until=100)

    assert [trace.name for trace in fig.data] == ["spre est", "spre vest", "Fază roșie"]
    assert max(fig.data[0].x) < 100
    assert len(fig.data[2].x) > 0


def test_red_phases_respect_offset_and_clip_to_window():
    corridor = build_corridor(intersections=1, cycle=60, green=25).with_offsets([10])

    assert plots._red_phases(corridor.lights[0], until=120) == [
        (0, 10),
        (35, 70),
        (95, 120),
    ]


def test_queue_chart_has_a_line_for_each_direction_and_intersection():
    queues = pd.DataFrame(
        [
            (time, direction, intersection, queue)
            for direction in ("east", "west")
            for intersection in range(1, 3)
            for time, queue in ((0, 0), (1, intersection))
        ],
        columns=["time", "direction", "intersection", "queue"],
    )

    fig = plots.queue_chart(queues)

    assert len(fig.data) == 4
    assert {trace.name for trace in fig.data} == {"1", "2"}


def test_travel_time_chart_labels_directions_in_romanian():
    by_minute = pd.DataFrame(
        [(0, "east", 100), (0, "west", 110)],
        columns=["minute", "direction", "travel_time"],
    )

    fig = plots.travel_time_chart(by_minute)

    assert {trace.name for trace in fig.data} == {"spre est", "spre vest"}


def test_comparison_chart_displays_confidence_intervals():
    summary = pd.DataFrame(
        {"plan": ["Simultan", "Alternant"], "delay": [30.0, 22.0], "delay_ci": [2.0, 1.5]}
    )

    fig = plots.comparison_chart(summary, "delay")

    assert list(fig.data[0].x) == ["Simultan", "Alternant"]
    assert list(fig.data[0].error_y.array) == [2.0, 1.5]


def test_convergence_chart_has_one_trace_per_optimizer():
    fig = plots.convergence_chart({"coord.:": [40, 35, 33], "evoluție": [41, 37]})

    assert [trace.name for trace in fig.data] == ["coord.:", "evoluție"]
    assert list(fig.data[1].x) == [0, 1]


def test_profile_chart_marks_the_scenario_window():
    fig = plots.profile_chart(default_profiles(), start_hour=8, duration=1800)

    assert [trace.name for trace in fig.data] == ["spre est", "spre vest"]
    assert (fig.layout.shapes[0].x0, fig.layout.shapes[0].x1) == (8, 8.5)


def test_validation_chart_has_theory_and_model_traces():
    table = pd.DataFrame(
        {"flow": [200, 400], "theory": [8.0, 9.0], "micro": [8.2, 9.3], "queue": [7.9, 9.1]}
    )

    fig = plots.validation_chart(table)

    assert [trace.name for trace in fig.data] == [
        "Formula teoretică",
        "Model microscopic",
        "Model cu cozi",
    ]
