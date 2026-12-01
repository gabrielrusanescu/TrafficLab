from dataclasses import dataclass

import numpy as np
from scipy.optimize import differential_evolution

from trafficlab.analysis.demand import generate_demand
from trafficlab.analysis.strategies import STRATEGIES
from trafficlab.engine.queue_model import mean_travel_time

FIRST_TRAINING_SEED = 1000

@dataclass
class OptimizationResult:
    offsets: list
    delay: float
    history: list
    evaluations: int

def training_demands(profiles, start_hour, duration, samples=3):
    "We select scenarios where we make optimisations"
    """The seeds are far from the ones used when comparing plans, so the
        optimised plan is later judged on traffic it has not seen.
    """
    seed = FIRST_TRAINING_SEED
    demands = []
    for seed in range(FIRST_TRAINING_SEED, FIRST_TRAINING_SEED + samples):
        demands.append(generate_demand(profiles, start_hour, duration, seed))
    return demands

def mean_delay(corridor, offsets, demands):
    plan = corridor.with_offsets(offsets)
    travel_time = np.mean([mean_travel_time(plan, arrivals) for arrivals in demands])
    return float(travel_time - corridor.free_flow_time())

def best_strategy(corridor, demands):
    "Searching for the best delay to start from."
    strategies = {}
    for name, strategy in STRATEGIES.items():
        lights_gap = strategy(corridor)
        strategies[name] = (mean_delay(corridor, lights_gap, demands))

    ranking = sorted(strategies, key=strategies.get)
    best_strategy_found = ranking[0]
    return best_strategy_found

def coordinate_search(corridor, demands, step=2.0, max_rounds=10):
    """Our own optimiser: tune the lights one at a time.
    Starting from the corridor's current offsets, take each light in turn
    and try shifting it, together with all the lights after it, by every
    multiple of `step` seconds. Shifting the later lights along keeps what
    was already tuned between them. The best shift is kept if it lowers the
    delay, and the rounds go on until one brings no improvement.
    """
    shifts = np.arange(0, corridor.cycle, step)
    lights_gaps = list(corridor.offsets)
    best = mean_delay(corridor, lights_gaps, demands)
    history = [best]
    evaluations = 1

    for _ in range(max_rounds):
        improved = False
        for light in range(1,len(lights_gaps)):
            delays = {}
            for value in shifts:
                trial = list(lights_gaps)
                trial[light] = float(value)
                delays[float(value)] = mean_delay(corridor, trial, demands)
                evaluations += 1

            ranking = sorted(delays, key=delays.get)
            best_value = ranking[0]
            if delays[best_value] < best:
                best = delays[best_value]
                lights_gaps[light] = best_value
                improved = True

        history.append(best)
        if not improved:
            break

    return OptimizationResult(lights_gaps, best, history, evaluations)

def evolution_search(corridor, demands, generations=30, seed=0):
    """SciPy's differential evolution on the same objective, for comparison.
    The corridor's current offsets are put in the first population, so the
    result can't be worse than the starting point.
    """
    start = corridor.offsets
    history = [mean_delay(corridor, start, demands)]

    def objective(free_offsets):
        return mean_delay(corridor, [start[0], *free_offsets], demands)

    def remember_best(intermediate_result):
        history.append(float(intermediate_result.fun))

    limits = [(0, corridor.cycle)] * (len(start) - 1)
    found = differential_evolution(objective, limits, x0=start[1:], maxiter=generations,
        popsize=8, seed=seed, polish=False,callback=remember_best)

    offsets = [start[0], *(float(offset) for offset in found.x)]
    return OptimizationResult(offsets, float(found.fun), history, found.nfev)

def random_search(corridor, demands, trials=200, seed=0):
    "Loading brand new random lists, keeping the best one."
    rng = np.random.default_rng(seed)
    best_offsets = list(corridor.offsets)
    best = mean_delay(corridor, best_offsets, demands)
    history = [best]
    for _ in range(trials):
        free = rng.uniform(0, corridor.cycle, len(best_offsets) - 1)
        trial = [best_offsets[0], *free]
        delay = mean_delay(corridor, trial, demands)
        if delay < best:
            best = delay
            best_offsets = trial
        history.append(best)
    offsets = [float(offset) for offset in best_offsets]
    return OptimizationResult(offsets, best, history, trials + 1)


def hill_climb(corridor, demands, iterations=150, spread=6.0, seed=0):
    "Starting from the current plan and modifying it a little, keeping the change only if necessary."
    rng = np.random.default_rng(seed)
    offsets = list(corridor.offsets)
    best = mean_delay(corridor, offsets, demands)
    history = [best]
    for _ in range(iterations):
        light = int(rng.integers(1, len(offsets)))
        trial = list(offsets)
        trial[light] = float((trial[light] + rng.normal(0, spread)) % corridor.cycle)
        delay = mean_delay(corridor, trial, demands)
        if delay < best:
            best = delay
            offsets = trial
        history.append(best)
    return OptimizationResult(offsets, best, history, iterations + 1)


OPTIMIZERS = {
    "coordinate": coordinate_search,
    "evolution": evolution_search,
    "random": random_search,
    "hill_climb": hill_climb,
}