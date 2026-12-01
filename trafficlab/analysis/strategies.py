import numpy as np

def simultaneous(street):
    "All traffic lights turn green at the same time."
    return [0.0] * len(street.lights)

def alternating(street):
    "After a half of the cycle half of traffic lights turn green, another half red."
    result = []
    for i in range(len(street.lights)):
        x = street.cycle/2 * (i%2)
        result.append(x)
    return result

def green_wave(street):
    "Each light turns green when a car arrivers there."
    result = []
    for position in range(len(street.lights)):
        x = position / street.speed_limit % street.cycle
        result.append(x)
    return result

def green_wave_compromise(corridor):
    "Middle offset between west and east green wave."
    east = np.array(green_wave_east(corridor))
    west = np.array(green_wave_west(corridor))
    scale = 2 * np.pi / corridor.cycle
    x = np.cos(east * scale) + np.cos(west * scale)
    y = np.sin(east * scale) + np.sin(west * scale)
    return list(np.arctan2(y, x) / scale % corridor.cycle)

def random_offsets(street):
    rand = np.random.default_rng(0)
    return list(rand.choice(0, street.cycle, len(street.lights)))

def paired_alternating(corridor):
    "Lights work in pairs: two at phase 0, next two at half of the cycle."
    half = corridor.cycle / 2
    return [half * ((i // 2) % 2) for i in range(len(corridor.lights))]

STRATEGIES = {
    "simultaneous": simultaneous,
    "alternating": alternating,
    "paired_alternating": paired_alternating,
    "green_wave_east": green_wave_east,
    "green_wave_west": green_wave_west,
    "green_wave_compromise": green_wave_compromise,
    "random": random_offsets,
}