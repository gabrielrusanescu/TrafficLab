"""Romanian labels for values kept in English in the Python API."""

from trafficlab.engine.corridor import EAST, WEST

DIRECTION_LABELS = {EAST: "spre est", WEST: "spre vest"}

STRATEGY_LABELS = {
    "simultaneous": "Simultan",
    "alternating": "Alternant",
    "green_wave": "Unda verde",
    "green_wave_east": "Unda verde spre est",
    "green_wave_west": "Unda verde spre vest",
    "random": "Aleator",
    "Simultan": "Simultan",
    "Alternant": "Alternant",
    "Undă verde": "Unda verde",
    "Aleator": "Aleator",
}

MODEL_LABELS = {
    "micro": "Microscopic (urmarire vehicule)",
    "queue": "Cozi punctuale (rapid)",
}

OPTIMIZER_LABELS = {
    "coordinate": "Cautare pe coordonate",
    "evolution": "Evolutie diferentiala",
    "Optimizat": "Optimizat",
}

METRIC_LABELS = {
    "travel_time": "Timp de parcurs (s)",
    "delay": "Intarziere (s)",
    "stops": "Opriri pe vehicul",
    "mean_queue": "Coada medie (vehicule)",
    "max_queue": "Coada maxima (vehicule)",
    "vehicles": "Vehicule",
}
