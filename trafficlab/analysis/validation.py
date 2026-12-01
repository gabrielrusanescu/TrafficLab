import numpy as np
import pandas as pd
import sympy as sp

from trafficlab.analysis.demand import uniform_arrivals
from trafficlab.analysis.metrics import summarize
from trafficlab.engine import MODELS
from trafficlab.engine.corridor import EAST, WEST, build_corridor
from trafficlab.engine.queue_model import SATURATION_HEADWAY

# q = arrival rate and s = rate at which a queue empties (cars/second),
# r = red time, C = cycle, t = time since the light turned red
q, s, r, C, t = sp.symbols("q s r C t", positive=True)

def uniform_delay_formula():
    red_queue = q * t
    green_queue = q * t - s * (t - r)
    cleared_at = sp.solve(green_queue, t)[0]
    total_wait = sp.integrate(red_queue, (t, 0, r))
    total_wait = total_wait + sp.integrate(green_queue, (t, r, cleared_at))
    return sp.simplify(total_wait / (q * C))

def capacity(cycle, green, headway=SATURATION_HEADWAY):
    return 3600 / headway * green / cycle

def predicted_delay(flow, cycle, green, headway=SATURATION_HEADWAY):
    formula = sp.lambdify((q, s, r, C), uniform_delay_formula())
    flow = np.asarray(flow, dtype=float)
    delay = formula(flow / 3600, 1 / headway, cycle - green, cycle)
    return np.where(flow < capacity(cycle, green, headway), delay, np.nan)

def compare_with_theory(cycle=60.0, green=30.0, points=6, duration=3600):
    corridor = build_corridor(intersections=1, spacing=500, cycle=cycle, green=green)
    flows = capacity(cycle, green) * np.linspace(0.15, 0.9, points)
    rows = []
    for flow in flows:
        arrivals = {EAST: uniform_arrivals(flow, duration), WEST: np.array([])}
        row = {"flow": flow, "theory": float(predicted_delay(flow, cycle, green))}
        for name, simulate in MODELS.items():
            result = simulate(corridor, arrivals, duration)
            row[name] = summarize(result, corridor)["delay"]
        rows.append(row)
    return pd.DataFrame(rows)