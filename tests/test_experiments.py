import numpy as np
import pandas as pd
import pytest
from scipy import stats

from trafficlab.analysis.demand import default_profiles
from trafficlab.analysis.experiments import (
    METRICS,
    compare_plans,
    confidence_interval,
    paired_difference,
    replicate,
    sensitivity_to_cycle,
    summarize_runs,
)
from trafficlab.analysis.strategies import apply_strategy
from trafficlab.engine.corridor import build_corridor


def test_confidence_interval_matches_scipy():
    values = [1, 2, 3, 4, 5]
    mean, half_width = confidence_interval(values)
    low, high = stats.t.interval(0.95, df=4, loc=3, scale=stats.sem(values))
    assert mean == 3
    assert half_width == pytest.approx((high - low) / 2)


def test_confidence_interval_shrinks_with_more_data():
    sample = [1, 2, 3, 4, 5]
    _, few = confidence_interval(sample)
    _, many = confidence_interval(sample * 100)
    assert many < few


def test_confidence_interval_is_wider_at_a_higher_level():
    _, narrow = confidence_interval([1, 2, 3, 4, 5], level=0.90)
    _, wide = confidence_interval([1, 2, 3, 4, 5], level=0.99)
    assert wide > narrow


@pytest.mark.parametrize("values", [[7.0], np.array([7.0])])
def test_confidence_interval_of_one_value_is_unknown(values):
    mean, half_width = confidence_interval(values)
    assert mean == 7
    assert np.isnan(half_width)


@pytest.fixture(scope="module")
def runs():
    corridor = build_corridor(intersections=4, spacing=300)
    plans = {
        "wave": apply_strategy("green_wave_east", corridor),
        "random": apply_strategy("random", corridor),
    }
    return compare_plans(plans, default_profiles(), 8, 600, runs=4, model="queue")


def test_replicate_gives_one_row_per_seed():
    corridor = build_corridor(intersections=4)
    table = replicate(corridor, default_profiles(), 8, 300, runs=3, model="queue")
    assert table.seed.tolist() == [0, 1, 2]
    assert table.delay.nunique() == 3


def test_replicate_has_every_metric():
    corridor = build_corridor(intersections=4)
    table = replicate(corridor, default_profiles(), 8, 120, runs=2, model="queue")
    assert set(METRICS) <= set(table.columns)


def test_replicate_is_reproducible():
    corridor = build_corridor(intersections=4)
    first = replicate(corridor, default_profiles(), 8, 120, runs=2, model="queue")
    again = replicate(corridor, default_profiles(), 8, 120, runs=2, model="queue")
    pd.testing.assert_frame_equal(first, again)


def test_compare_plans_uses_the_same_seeds_for_every_plan(runs):
    seeds = runs.groupby("plan", sort=False).seed.apply(list)
    assert len(runs) == 8
    assert seeds["wave"] == seeds["random"] == [0, 1, 2, 3]
    vehicles = runs.pivot(index="seed", columns="plan", values="vehicles")
    assert vehicles["wave"].equals(vehicles["random"])


def test_compare_plans_keeps_the_plan_order(runs):
    assert runs.plan.unique().tolist() == ["wave", "random"]
    assert runs.columns[:2].tolist() == ["plan", "seed"]


def test_summarize_runs(runs):
    summary = summarize_runs(runs).set_index("plan")
    means = runs.groupby("plan").delay.mean()
    assert summary.index.tolist() == ["wave", "random"]
    assert (summary.runs == 4).all()
    assert (summary.delay_ci > 0).all()
    assert summary.delay.to_dict() == pytest.approx(means.to_dict())


def test_paired_difference(runs):
    difference, half_width, p_value = paired_difference(runs, "wave", "random")
    table = runs.pivot(index="seed", columns="plan", values="delay")
    expected = stats.ttest_rel(table["wave"], table["random"])
    assert difference == pytest.approx((table["wave"] - table["random"]).mean())
    assert p_value == pytest.approx(expected.pvalue)
    assert half_width > 0


def test_paired_difference_changes_sign_when_swapped(runs):
    forward, _, p_forward = paired_difference(runs, "wave", "random")
    backward, _, p_backward = paired_difference(runs, "random", "wave")
    assert forward == pytest.approx(-backward)
    assert p_forward == pytest.approx(p_backward)


def test_paired_difference_of_a_plan_with_itself_is_zero(runs):
    difference, half_width, _ = paired_difference(runs, "wave", "wave")
    assert difference == 0
    assert half_width == 0


def test_progress_is_reported():
    corridor = build_corridor(intersections=4)
    seen = []
    plans = {"a": corridor, "b": corridor}
    compare_plans(plans, default_profiles(), 8, 120, runs=1, model="queue", progress=seen.append)
    assert seen == [0.5, 1.0]


def test_sensitivity_to_cycle():
    summary = sensitivity_to_cycle([40, 60], 4, 300, default_profiles(), 8, 300, runs=2)
    assert summary.plan.tolist() == ["cycle_40", "cycle_60"]
    assert (summary.runs == 2).all()