"""Microscopic model: every car is followed individually"""

import math
from collections import deque
from dataclasses import dataclass

CAR_LENGTH = 4.5 #metri
MIN_GAP = 2.0  #metri intre masini oprite
MAX_ACCEL = 2.0  #m/s^2
BRAKE = 3.0  #m/s^2
REACTION_TIME = 1.8 #secunde
STOPPED_SPEED = 0.5  #m/s


@dataclass
class Vehicle:
    id: int
    entered_at: float
    x: float = 0.0  #metri mersi de la intrat pe banda
    speed: float = 0.0
    stops: int = 0
    next_line: int = 0


def safe_speed(gap, obstacle_speed=0.0):
    """Fastest speed that still lets a driver stop behind an obstacle.

    Gipps' rule: the driver reacts after REACTION_TIME, then brakes at BRAKE,
    and the obstacle gap metres ahead may brake just as hard.
    """
    if gap <= 0:
        return 0.0
    lag = BRAKE * REACTION_TIME
    return math.sqrt(lag**2 + 2*BRAKE*gap + obstacle_speed**2) - lag


class Lane:
    """One direction of the corridor.

    Cars are kept in driving order: cars[0] is the one closest to the exit.
    """

    def __init__(self, direction, corridor, arrivals):
        self.direction = direction
        self.length = corridor.length
        self.speed_limit = corridor.speed_limit
        self.stop_lines = corridor.stop_lines(direction)
        self.waiting_to_enter = deque(arrivals)
        self.cars = []
        self.trips = []
        self.cars_created = 0

    def is_empty(self):
        return not self.cars and not self.waiting_to_enter

    def step(self, t, dt):
        leader = None
        for car in self.cars:
            speed = min(car.speed + MAX_ACCEL * dt, self.speed_limit)
            if leader is not None:
                gap = leader.x - CAR_LENGTH - MIN_GAP - car.x
                speed = min(speed, safe_speed(gap, leader.speed))
            speed = min(speed, self._red_light_limit(car, t, dt))

            if speed <= STOPPED_SPEED < car.speed:
                car.stops += 1
            car.speed = speed
            car.x += speed * dt
            leader = car

        self._remove_exited(t + dt)
        self._let_cars_in(t + dt)

    def _red_light_limit(self, car, t, dt):
        """Speed allowed by the next light, infinite if it doesn't hold the car."""
        lines = self.stop_lines
        while car.next_line < len(lines) and car.x > lines[car.next_line].distance:
            car.next_line += 1
        if car.next_line == len(lines):
            return math.inf

        line = lines[car.next_line]
        if line.light.is_green(t):
            return math.inf

        limit = safe_speed(line.distance - car.x)
        if limit < car.speed - BRAKE * dt:
            # too close to stop without slamming the brakes, so the driver
            # goes through
	    # for example, on a yellow, forcing
            return math.inf
        return limit

    def _remove_exited(self, t):
        while self.cars and self.cars[0].x >= self.length:
            car = self.cars.pop(0)
            exited_at = t - (car.x - self.length) / car.speed
            self.trips.append(
                {
                    "vehicle": car.id,
                    "direction": self.direction,
                    "entered_at": car.entered_at,
                    "exited_at": exited_at,
                    "travel_time": exited_at - car.entered_at,
                    "stops": car.stops,
                }
            )

    def _let_cars_in(self, t):
        while self.waiting_to_enter and self.waiting_to_enter[0] <= t:
            speed = self.speed_limit
            if self.cars:
                last = self.cars[-1]
                room = last.x - CAR_LENGTH - MIN_GAP
                if room <= 0:
                    break
                speed = min(speed, safe_speed(room, last.speed))
            # the trip starts when the car wanted to enter, so time spent
            # waiting outside a full road is counted as delay too
            arrived = self.waiting_to_enter.popleft()
            self.cars.append(Vehicle(self.cars_created, arrived, speed=speed))
            self.cars_created += 1

    def queue_lengths(self):
        """How many stopped cars wait before each stop line."""
        queues = [0] * len(self.stop_lines)
        for car in self.cars:
            if car.speed <= STOPPED_SPEED and car.next_line < len(queues):
                queues[car.next_line] += 1
        return queues
