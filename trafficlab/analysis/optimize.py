from dataclasses import dataclass

import numpy as np
from scipy.optimize import differential_evolution

from trafficlab.analysis.demand import generate_demand
from trafficlab.analysis.strategies import STRATEGIES
from trafficlab.engine.queue_model import mean_travel_time

FIRST_TRAINING_SEED = 1000

class OptimizationResult:
    offsets: list
    delay: float
    history: list
    evaluations: int

def training_demands(profiles, start_hour, duration, samples=3):
    seeds = range(FIRST_TRAINING_SEED, FIRST_TRAINING_SEED + samples)
    return [generate_demand(profiles, start_hour, duration, seed) for seed in seeds]

def mean_delay(corridor, offsets, demands):
    plan = corridor.with_offsets(offsets)
    travel_time = np.mean([mean_travel_time(plan, arrivals) for arrivals in demands])
    return float(travel_time - corridor.free_flow_time())

def best_strategy(corridor, demands):
    def delay(name):
        return mean_delay(corridor, STRATEGIES[name](corridor), demands)

    return min(STRATEGIES, key=delay)

def coordinate_search(corridor, demands, step=2.0, max_rounds=10):
    shifts = np.arange(step, corridor.cycle, step)
    offsets = list(corridor.offsets)
    best = mean_delay(corridor, offsets, demands)
    history = [best]
    evaluations = 1

    for _ in range(max_rounds):
        improved = False
        for light in range(1, len(offsets)):
            trials = [
                offsets[:light] + [offset + shift for offset in offsets[light:]]
                for shift in shifts
            ]
            delays = [mean_delay(corridor, trial, demands) for trial in trials]
            evaluations += len(trials)
            if min(delays) < best:
                best = min(delays)
                offsets = trials[int(np.argmin(delays))]
                improved = True
        history.append(best)
        if not improved:
            break

    offsets = [float(offset % corridor.cycle) for offset in offsets]
    return OptimizationResult(offsets, best, history, evaluations)

def evolution_search(corridor, demands, generations=30, seed=0):
    start = corridor.offsets
    history = [mean_delay(corridor, start, demands)]

    def objective(free_offsets):
        return mean_delay(corridor, [start[0], *free_offsets], demands)

    def remember_best(intermediate_result):
        history.append(float(intermediate_result.fun))

    bounds = [(0, corridor.cycle)] * (len(start) - 1)
    found = differential_evolution(
        objective,
        bounds,
        x0=start[1:],
        maxiter=generations,
        popsize=8,
        seed=seed,
        polish=False,
        callback=remember_best,
    )
    offsets = [start[0], *(float(offset) for offset in found.x)]
    return OptimizationResult(offsets, float(found.fun), history, found.nfev)

OPTIMIZERS = {
    "coordinate": coordinate_search,
    "evolution": evolution_search,
}