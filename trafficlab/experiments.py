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