import numpy as np

def simultaneous(street):
    return [0.0] * len(street.lights)

def alternating(street):
    rezultat = []
    for i in range(len(street.lights)):
        x = street.cycle/2 * (i%2)
        rezultat.append(x)
    return rezultat

def green_wave(street):
    rezultat = []
    for position in range(len(street.lights)):
        x = position / street.speed_limit % street.cycle
        rezultat.append(x)
    return rezultat

def random_offsets(street):
    rand = np.random.default_rng(0)
    return list(rand.choice(0, street.cycle, len(street.lights)))

STRATEGIES = {
    "Simultan": simultaneous,
    "Alternant": alternating,
    "Undă verde": green_wave,
    "Aleator": random_offsets,
}