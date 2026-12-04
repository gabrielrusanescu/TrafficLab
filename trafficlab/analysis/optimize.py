from dataclasses import dataclass

import numpy as np
from scipy.optimize import differential_evolution

from trafficlab.analysis.demand import generate_demand
from trafficlab.analysis.strategies import STRATEGIES
from trafficlab.engine.queue_model import mean_travel_time

# seed-uri departe de cele de la comparatia planurilor, ca planul optimizat
# sa fie testat pe trafic pe care nu l-a mai vazut
FIRST_TRAINING_SEED = 1000

@dataclass
class OptimizationResult:
    offsets: list
    delay: float
    history: list
    evaluations: int

def training_demands(profiles, start_hour, duration, samples=3):
    cereri = []
    for seed in range(FIRST_TRAINING_SEED, FIRST_TRAINING_SEED + samples):
        cereri.append(generate_demand(profiles, start_hour, duration, seed))
    return cereri

def mean_delay(corridor, offsets, demands):
    plan = corridor.with_offsets(offsets)
    timpi = []
    for sosiri in demands:
        timpi.append(mean_travel_time(plan, sosiri))
    timpmediu = np.mean(timpi)
    return float(timpmediu - corridor.free_flow_time())

def best_strategy(corridor, demands):
    # strategia cu intarzierea cea mai mica, de la care pornim
    celmaibun = None
    intarziere_min = None
    for nume, strategie in STRATEGIES.items():
        intarziere = mean_delay(corridor, strategie(corridor), demands)
        if intarziere_min is None or intarziere < intarziere_min:
            intarziere_min = intarziere
            celmaibun = nume
    return celmaibun

def coordinate_search(corridor, demands, step=2.0, max_rounds=10):
    # optimizatorul nostru: luam semafoarele pe rand (fara primul) si incercam
    # sa le decalam, impreuna cu toate semafoarele de dupa ele, cu fiecare
    # multiplu de `step` secunde. Asa nu stricam ce am reglat deja intre ele.
    # ne oprim cand o runda intreaga nu mai aduce nicio imbunatatire
    valori = np.arange(step, corridor.cycle, step)
    offsets = list(corridor.offsets)
    best = mean_delay(corridor, offsets, demands)
    istoric = [best]
    evaluari = 1

    for runda in range(max_rounds):
        imbunatatit = False
        for semafor in range(1, len(offsets)):
            incercare_buna = None
            intarziere_buna = None
            for v in valori:
                incercare = list(offsets)
                for j in range(semafor, len(offsets)):
                    incercare[j] = offsets[j] + float(v)
                intarziere = mean_delay(corridor, incercare, demands)
                evaluari += 1
                if intarziere_buna is None or intarziere < intarziere_buna:
                    intarziere_buna = intarziere
                    incercare_buna = incercare

            if intarziere_buna < best:
                best = intarziere_buna
                offsets = incercare_buna
                imbunatatit = True

        istoric.append(best)
        if not imbunatatit:
            break

    rezultat = []
    for x in offsets:
        rezultat.append(float(x % corridor.cycle))
    return OptimizationResult(rezultat, best, istoric, evaluari)

def evolution_search(corridor, demands, generations=30, seed=0):
    # differential evolution din scipy, ca sa avem cu ce compara.
    # pun offset-urile de start in populatie, deci nu poate iesi mai rau
    start = corridor.offsets
    istoric = [mean_delay(corridor, start, demands)]

    def functieobiectiv(offsetliber):
        return mean_delay(corridor, [start[0]] + list(offsetliber), demands)

    def salveazabest(intermediate_result):
        istoric.append(float(intermediate_result.fun))

    limite = [(0, corridor.cycle)] * (len(start) - 1)
    gasit = differential_evolution(functieobiectiv, limite, x0=start[1:], maxiter=generations,
        popsize=8, seed=seed, polish=False, callback=salveazabest)

    offsets = [start[0]]
    for x in gasit.x:
        offsets.append(float(x))
    return OptimizationResult(offsets, float(gasit.fun), istoric, gasit.nfev)

def random_search(corridor, demands, trials=200, seed=0):
    # generam offset-uri complet aleatoare si il tinem pe cel mai bun
    rng = np.random.default_rng(seed)
    bestoffsets = list(corridor.offsets)
    best = mean_delay(corridor, bestoffsets, demands)
    istoric = [best]
    for i in range(trials):
        liber = rng.uniform(0, corridor.cycle, len(bestoffsets) - 1)
        incercare = [bestoffsets[0]] + list(liber)
        intarziere = mean_delay(corridor, incercare, demands)
        if intarziere < best:
            best = intarziere
            bestoffsets = incercare
        istoric.append(best)

    offsets = []
    for x in bestoffsets:
        offsets.append(float(x))
    return OptimizationResult(offsets, best, istoric, trials + 1)


def hill_climb(corridor, demands, iterations=150, spread=6.0, seed=0):
    # mutam putin un semafor la intamplare si pastram schimbarea doar daca e mai bine
    rng = np.random.default_rng(seed)
    offsets = list(corridor.offsets)
    best = mean_delay(corridor, offsets, demands)
    istoric = [best]
    for i in range(iterations):
        semafor = int(rng.integers(1, len(offsets)))
        incercare = list(offsets)
        incercare[semafor] = float((incercare[semafor] + rng.normal(0, spread)) % corridor.cycle)
        intarziere = mean_delay(corridor, incercare, demands)
        if intarziere < best:
            best = intarziere
            offsets = incercare
        istoric.append(best)
    return OptimizationResult(offsets, best, istoric, iterations + 1)


OPTIMIZERS = {
    "coordinate": coordinate_search,
    "evolution": evolution_search,
    "random": random_search,
    "hill_climb": hill_climb,
}