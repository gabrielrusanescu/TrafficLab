from dataclasses import dataclass


@dataclass
class TrafficLight:
    """Traffic light with a fixed cycle.

    The main road gets green for green seconds, then red until the cycle
    ends. offset shifts the start of the green, which is what the
    coordination strategies play with.
    """

    position: float
    cycle: float
    green: float
    offset: float = 0.0

    def time_in_cycle(self, t):
        return (t - self.offset) % self.cycle

    def is_green(self, t):
        return self.time_in_cycle(t) < self.green

    def next_green(self, t):
        """Cel mai devreme moment la care / dupa t cand e verde"""
        if self.is_green(t):
            return t
        return t + self.cycle - self.time_in_cycle(t)
