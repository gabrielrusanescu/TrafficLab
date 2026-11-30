from dataclasses import dataclass, replace

from trafficlab.engine.signals import TrafficLight

EAST = "east"
WEST = "west"
DIRECTIONS = (EAST, WEST)


@dataclass
class StopLine:
    intersection: int
    distance: float
    light: TrafficLight


@dataclass
class Corridor:
    """drum pe 2 sensuri cu mai multe intersectii"""

    lights: list
    length: float
    speed_limit: float

    @property
    def cycle(self):
        return self.lights[0].cycle

    @property
    def offsets(self):
        return [light.offset for light in self.lights]

    def with_offsets(self, offsets):
        """copie a coridorului cu alte offsets"""
        lights = [
            replace(light, offset=offset % light.cycle)
            for light, offset in zip(self.lights, offsets)
        ]
        return replace(self, lights=lights)

    def stop_lines(self, direction):
        """Stop lines in the order a driver going in direction meets them."""
        lines = [
            StopLine(number, light.position, light)
            for number, light in enumerate(self.lights, start=1)
        ]
        if direction == EAST:
            return lines
        return [
            StopLine(line.intersection, self.length - line.distance, line.light)
            for line in reversed(lines)
        ]

    def free_flow_time(self):
        return self.length / self.speed_limit


def build_corridor(intersections=5, spacing=300.0, cycle=60.0, green=30.0, speed_kmh=50.0):
    """Evenly spaced intersections that share the same cycle and green time."""
    lights = [
        TrafficLight(position=spacing * (i + 1), cycle=cycle, green=green)
        for i in range(intersections)
    ]
    length = spacing * (intersections + 1)
    return Corridor(lights, length, speed_limit=speed_kmh / 3.6)
