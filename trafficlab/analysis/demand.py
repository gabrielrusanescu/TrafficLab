"""Traffic demand: how many cars want to enter the corridor, and when."""

from dataclasses import dataclass,replace

import numpy as np

from trafficlab.engine.corridor import EAST,WEST

@dataclass
class DailyProfile:
    """Demand over a day in vehicles/hour: a base level plus two rush hours."""

    base:float=250.0
    morning_peak:float=400.0
    evening_peak:float=400.0
    morning_hour:float=8.0
    evening_hour:float=17.5
    peak_width:float=1.5#ore

    def rate(self,hour):
        """Vehicles/hour at a given hour of the day (also works on arrays)."""
        hour=np.asarray(hour)%24
        morning=self.morning_peak*_bell(hour,self.morning_hour,self.peak_width)
        evening=self.evening_peak*_bell(hour,self.evening_hour,self.peak_width)
        return self.base+morning+evening

    def scaled(self,factor):
        return replace(
            self,
            base=self.base*factor,
            morning_peak=self.morning_peak*factor,
            evening_peak=self.evening_peak*factor,
        )

def _bell(x,centre,width):
    return np.exp(-0.5*((x-centre)/width)**2)

def default_profiles(scale=1.0):
    """In the morning most people drive east (to work), in the evening back."""
    east=DailyProfile(morning_peak=500,evening_peak=200).scaled(scale)
    west=DailyProfile(morning_peak=200,evening_peak=500).scaled(scale)
    return {EAST:east,WEST:west}

def generate_arrivals(profile,start_hour,duration,rng):
    """Random arrival times, in seconds counted from `start_hour`.

    Poisson arrivals whose rate follows the profile: the number of cars in
    each minute is drawn from a Poisson distribution, then the cars are
    spread uniformly inside that minute.
    """
    minutes=np.arange(0,duration,60.0)
    current_hours=start_hour+minutes/3600
    rates=profile.rate(current_hours)
    cars_per_minute=rng.poisson(rates/60)
    base_times=np.repeat(minutes,cars_per_minute)
    offsets=rng.uniform(0,60,cars_per_minute.sum())
    times=base_times+offsets
    in_window=times[times<duration]
    return np.sort(in_window)

def generate_demand(profiles,start_hour,duration,seed=0):
    """Arrivals for every direction, reproducible for a given seed."""
    rng=np.random.default_rng(seed)
    out={}
    for direction,profile in profiles.items():
        out[direction]=generate_arrivals(profile,start_hour,duration,rng)
    return out

def uniform_arrivals(flow,duration):
    """Evenly spaced arrivals for a constant flow in vehicles/hour."""
    step=3600/flow
    return np.arange(0,duration,step)
