import numpy as np
import pandas as pd
from scipy import stats

from trafficlab.analysis.demand import generate_demand
from trafficlab.analysis.metrics import summarize
from trafficlab.engine import MODELS
from trafficlab.engine.corridor import build_corridor

METRICS = ["travel_time", "delay", "stops", "mean_queue", "max_queue"]

def confidence_interval(values, level=0.95):
    "Mean of the values + half-width of the interval."
    values = np.asarray(values, dtype=float)
    mean = values.mean()

    if(len(values) < 2):
        return mean, np.nan

    probability = (1 + level) / 2
    df=len(values) - 1
    aux_var = stats.t.ppf(probability, df)
    std = values.std(ddof=1)
    sem = std / np.sqrt(len(values))
    error = aux_var * sem

    return mean, error

def run_once(corridor, profiles, start_hour, duration, seed, simulate):
    "Generate a table row with trip summary."
    arrivals = generate_demand(profiles, start_hour, duration, seed)
    result = simulate(corridor, arrivals, duration)
    return {"seed": seed, **summarize(result, corridor)}

def replicate(corridor, profiles, start_hour, duration, runs=10, model="micro"):
    "Create a table with simulation results."
    simulate = MODELS[model]
    rows = [
        run_once(corridor, profiles, start_hour, duration, seed, simulate)
        for seed in range(runs)
    ]
    return pd.DataFrame(rows)

def compare_plans(plans, profiles, start_hour, duration, runs=10, model="micro", progress=None):
    "Generate a table with multiple plans of lights."
    tables = []
    for done, (name, corridor) in enumerate(plans.items(), start=1):
        table = replicate(corridor, profiles, start_hour, duration, runs, model)
        table.insert(0, "plan", name)
        tables.append(table)
        if progress:
            progress(done / len(plans))
    return pd.concat(tables, ignore_index=True)

def summarize_runs(runs):
    "Mean and confidence half-width of every metric, one row per plan."
    rows = []
    for plan in runs.plan.unique():
        group = runs[runs.plan == plan]
        row = {"plan": plan, "runs": len(group)}
        for metric in METRICS:
            mean, half_width = confidence_interval(group[metric])
            row[metric] = mean
            row[metric + "_ci"] = half_width
        rows.append(row)
    return pd.DataFrame(rows)

def paired_difference(runs, plan, baseline, metric="delay"):
    "How much does a plan changes a metric comparing to another one."
    table = runs.pivot(index="seed", columns="plan", values=metric)
    difference = table[plan] - table[baseline]
    mean, half_width = confidence_interval(difference)
    p_value = stats.ttest_rel(table[plan], table[baseline]).pvalue
    return mean, half_width, p_value

def sensitivity_to_cycle(cycles, intersections, spacing, profiles, start_hour, duration, runs=5):
    "Performance's dependencies for the cycle duration."
    plans = {}
    for cycle in cycles:
        corridor = build_corridor(intersections=intersections, spacing=spacing, cycle=cycle, green=cycle / 2)
        plans[f"cycle_{cycle:g}"] = corridor
    table = compare_plans(plans, profiles, start_hour, duration, runs, model="queue")
    return summarize_runs(table)