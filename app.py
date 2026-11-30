"""TrafficLab Streamlit application. Run with ``streamlit run app.py``."""

import streamlit as st

from trafficlab.ui import tabs
from trafficlab.ui.sidebar import read_scenario

st.set_page_config(page_title="TrafficLab", page_icon="🚦", layout="wide")
st.title("TrafficLab")
st.caption("Simulator de trafic pe un coridor urban, cu coordonarea semafoarelor")

scenario = read_scenario()
simulation, comparison, optimization, demand = st.tabs(
    ["Simulare", "Comparație strategii", "Optimizare", "Cerere și validare"]
)

with simulation:
    tabs.simulation_tab(scenario)
with comparison:
    tabs.comparison_tab(scenario)
with optimization:
    tabs.optimization_tab(scenario)
with demand:
    tabs.demand_tab(scenario)
