import numpy as np
import pytest

from trafficlab.analysis.demand import (
    DailyProfile,
    default_profiles,
    generate_arrivals,
    generate_demand,
    uniform_arrivals,
)
from trafficlab.engine.corridor import EAST,WEST

def test_profile_peaks_at_rush_hours():
    profile=DailyProfile(base=200,morning_peak=500,evening_peak=300)
    assert profile.rate(8.0)==pytest.approx(700,abs=1)
    assert profile.rate(17.5)==pytest.approx(500,abs=1)
    assert profile.rate(3.0)==pytest.approx(200,abs=5)

def test_rate_accepts_arrays():
    hours=np.linspace(0,24,49)
    profile=DailyProfile()
    rates=profile.rate(hours)
    assert rates.shape==hours.shape
    assert rates.min()>=profile.base

def test_mornings_are_busier_eastbound_and_evenings_westbound():
    profiles=default_profiles()
    assert profiles[EAST].rate(8)>profiles[WEST].rate(8)
    assert profiles[WEST].rate(17.5)>profiles[EAST].rate(17.5)

def test_number_of_arrivals_matches_the_profile():
    profile=DailyProfile(base=600,morning_peak=0,evening_peak=0)
    rng=np.random.default_rng(0)
    arrivals=generate_arrivals(profile,start_hour=12,duration=3600,rng=rng)

    assert 520<len(arrivals)<680
    assert (np.diff(arrivals)>=0).all()
    assert arrivals.min()>=0 and arrivals.max()<3600

def test_same_seed_gives_the_same_demand():
    profiles=default_profiles()
    first=generate_demand(profiles,start_hour=8,duration=600,seed=3)
    again=generate_demand(profiles,start_hour=8,duration=600,seed=3)
    other=generate_demand(profiles,start_hour=8,duration=600,seed=4)

    assert np.array_equal(first[EAST],again[EAST])
    assert not np.array_equal(first[EAST],other[EAST])

def test_uniform_arrivals_are_evenly_spaced():
    arrivals=uniform_arrivals(flow=720,duration=60)
    assert np.allclose(np.diff(arrivals),5)
    assert len(arrivals)==12
