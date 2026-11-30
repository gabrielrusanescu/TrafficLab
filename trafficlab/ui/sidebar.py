"""Sidebar controls and the scenario they describe."""

import datetime
from dataclasses import dataclass

import streamlit as st

from trafficlab.analysis.demand import default_profiles, generate_demand
from trafficlab.engine.corridor import Corridor, build_corridor


@dataclass(frozen=True)
class Scenario:
    """All inputs shared by the pages of the application."""

    corridor: Corridor
    profiles: dict
    start_hour: float
    duration: int
    seed: int

    def demand(self, seed=None):
        """Generate reproducible arrivals for this scenario."""
        return generate_demand(
            self.profiles,
            self.start_hour,
            self.duration,
            self.seed if seed is None else seed,
        )


def read_scenario():
    """Draw the sidebar controls and return the selected scenario."""
    side = st.sidebar
    side.header("Coridor")
    intersections = side.slider("Număr de intersecții", 4, 6, 5)
    spacing = side.slider("Distanța dintre intersecții (m)", 200, 600, 300, step=50)
    speed = side.slider("Limita de viteză (km/h)", 30, 70, 50, step=5)

    side.header("Semafoare")
    cycle = side.slider("Durata ciclului (s)", 40, 120, 60, step=5)
    green_share = side.slider("Verde pe coridor (% din ciclu)", 30, 70, 50, step=5)

    side.header("Cerere de trafic")
    start = side.time_input("Ora de început", datetime.time(8, 0), step=1800)
    minutes = side.slider("Durata simulată (minute)", 5, 60, 10, step=5)
    demand_level = side.slider("Nivelul cererii (1 = normal)", 0.5, 1.5, 1.0, step=0.1)
    seed = side.number_input("Seed", min_value=0, max_value=2**31 - 1, value=0, step=1)

    corridor = build_corridor(
        intersections=intersections,
        spacing=spacing,
        cycle=cycle,
        green=cycle * green_share / 100,
        speed_kmh=speed,
    )
    return Scenario(
        corridor=corridor,
        profiles=default_profiles(demand_level),
        start_hour=start.hour + start.minute / 60,
        duration=minutes * 60,
        seed=int(seed),
    )
