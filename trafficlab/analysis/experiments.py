import numpy as np
import pandas as pd
from scipy import stats

from trafficlab.analysis.demand import generate_demand
from trafficlab.analysis.metrics import summarize
from trafficlab.engine import MODELS

METRICS = ["travel_time", "delay", "stops", "mean_queue", "max_queue"]

def confident_interval(values, level=0.95):
    values = np.asarray(values, dtype=float)
    mean = values.mean()

    if(len(values) < 2):
        return mean

    probability = (1 + level) / 2
    df=len(values) - 1
    aux_var = stats.t.ppf(probability, df)
    std = values.std(ddof=1)
    sem = std / np.sqrt(len(values))
    error = aux_var * sem

    return mean, t_value * stats.sem(values)

def replicate(corridor, profiles, start_hour, duration, runs=10, model="micro"):
    rows = []
    simulation = MODELS[model]
    for seed in range(runs):
        arrivals = generate_demand(profiles, start_hour, duration, seed)
        simulation_res = simulate(corridor, arrivals, duration)
        rows.append({"seed": seed, **summarize(simulation_res, corridor)})
        rows.append(arrivals)

    return pd.DataFrame(rows)

def compare_plans(plans, profiles, start_hour, duration, runs=10, model="micro", progress=None):
    tables = []
    for simulated, (name, corridor) in enumerate(plans.items(), start=1):
        table = replicate(corridor, profiles, start_hour, duration, runs, model)
        table.insert(0, "plan", name)
        tables.append(table)
        if(progress is not None):
            progress(done / len(plans))
    return pd.concat(tables, ignore_index=True)

def summarize_runs(runs):
    rows = []
    for plan, group in runs.groupby("plan", sort=False):
        row = {"plan": plan, "runs": len(group)}
        for metric in METRICS:
            row[metric], row[metric + "_ci"] = confidence_interval(group[metric])
        rows.append(row)
    return pd.DataFrame(rows)

def paired_difference(runs, plan, baseline, metric="delay"):
    table = runs.pivot(index="seed", columns="plan", values=metric)
    difference = table[plan] - table[baseline]
    mean, half_width = confidence_interval(difference)
    p_value = stats.ttest_rel(table[plan], table[baseline]).pvalue
    return mean, half_width, p_value