"""Romanian labels for values kept in English in the Python API."""

from trafficlab.engine.corridor import EAST, WEST

DIRECTION_LABELS = {EAST: "spre est", WEST: "spre vest"}

STRATEGY_LABELS = {
    "simultaneous": "Simultan",
    "alternating": "Alternant",
    "green_wave": "Undă verde",
    "green_wave_east": "Undă verde spre est",
    "green_wave_west": "Undă verde spre vest",
    "random": "Aleator",
    "Simultan": "Simultan",
    "Alternant": "Alternant",
    "Undă verde": "Undă verde",
    "Aleator": "Aleator",
}

MODEL_LABELS = {
    "micro": "Microscopic (urmărire vehicule)",
    "queue": "Cozi punctuale (rapid)",
}

OPTIMIZER_LABELS = {
    "coordinate": "Căutare pe coordonate",
    "evolution": "Evoluție diferențială",
    "Optimizat": "Optimizat",
}

METRIC_LABELS = {
    "travel_time": "Timp de parcurs (s)",
    "delay": "Întârziere (s)",
    "stops": "Opriri pe vehicul",
    "mean_queue": "Coadă medie (vehicule)",
    "max_queue": "Coadă maximă (vehicule)",
    "vehicles": "Vehicule",
}
