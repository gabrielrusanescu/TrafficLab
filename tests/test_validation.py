import numpy as np
import pandas as pd
import pytest
import sympy as sp

from trafficlab.analysis.validation import (
    C,
    capacity,
    compare_with_theory,
    predicted_delay,
    q,
    r,
    relative_error,
    s,
    uniform_delay_formula,
    worst_case_error,
)


def test_formula_matches_the_textbook_one():
    # the uniform delay term of Webster's formula
    textbook = r**2 / (2 * C * (1 - q / s))
    assert sp.simplify(uniform_delay_formula() - textbook) == 0


def test_capacity():
    assert capacity(cycle=60, green=30, headway=2) == 900


def test_capacity_is_proportional_to_the_green_time():
    assert capacity(60, 15, headway=2) == 450
    assert capacity(60, 60, headway=2) == 1800


def test_predicted_delay_with_almost_no_traffic():
    # an empty road still has red lights: r^2 / 2C = 30^2 / 120
    assert predicted_delay(1, cycle=60, green=30) == pytest.approx(7.5, abs=0.01)


def test_predicted_delay_with_known_values():
    # q = 0.125, s = 0.5: 30^2 / (2 * 60 * (1 - 0.25)) = 10
    assert predicted_delay(450, cycle=60, green=30, headway=2) == pytest.approx(10)


def test_predicted_delay_is_undefined_above_capacity():
    delays = predicted_delay([300, 2000], cycle=60, green=30)
    assert delays[0] > 7.5
    assert np.isnan(delays[1])


def test_predicted_delay_is_undefined_exactly_at_capacity():
    assert np.isnan(predicted_delay(900, cycle=60, green=30, headway=2))


def test_predicted_delay_grows_with_the_flow():
    delays = predicted_delay([100, 300, 500, 800], cycle=60, green=30, headway=2)
    assert not np.isnan(delays).any()
    assert np.all(np.diff(delays) > 0)


def test_predicted_delay_grows_with_the_red_time():
    short_red = predicted_delay(100, cycle=60, green=40, headway=2)
    long_red = predicted_delay(100, cycle=60, green=20, headway=2)
    assert long_red > short_red


def test_relative_error():
    table = pd.DataFrame({"flow": [1, 2], "theory": [10.0, 20.0], "queue": [11.0, 18.0]})
    assert list(relative_error(table, "queue")) == pytest.approx([0.1, 0.1])


def test_worst_case_error():
    table = pd.DataFrame(
        {"flow": [1, 2], "theory": [10.0, 20.0], "queue": [11.0, 18.0], "micro": [10.0, 24.0]}
    )
    assert worst_case_error(table) == pytest.approx({"queue": 0.1, "micro": 0.2})


def test_worst_case_error_ignores_flow_and_theory():
    table = pd.DataFrame({"flow": [1], "theory": [10.0], "queue": [10.0]})
    assert set(worst_case_error(table)) == {"queue"}


def test_compare_with_theory_has_one_row_per_point():
    table = compare_with_theory(cycle=60, green=30, points=3, duration=600)
    assert len(table) == 3
    assert {"flow", "theory", "queue", "micro"} <= set(table.columns)
    assert table.theory.notna().all()


def test_both_models_agree_with_the_theory():
    table = compare_with_theory(cycle=60, green=30, points=4, duration=1800)

    assert table.flow.is_monotonic_increasing
    assert np.allclose(table["queue"], table.theory, rtol=0.15)
    assert np.allclose(table["micro"], table.theory, rtol=0.15)
    assert max(worst_case_error(table).values()) < 0.15