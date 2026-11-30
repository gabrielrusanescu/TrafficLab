from dataclasses import dataclass

import pandas as pd

TRIP_COLUMNS = ["vehicle", "direction", "entered_at", "exited_at", "travel_time", "stops"]
QUEUE_COLUMNS = ["time", "direction", "intersection", "queue"]
POSITION_COLUMNS = ["time", "direction", "vehicle", "x", "speed"]


@dataclass
class SimResult:
    """Output of a simulation run, in the same shape for both models."""

    trips: pd.DataFrame
#1 rand / masina care si-a terminat calatoria

    queues: pd.DataFrame
#lungimea queue fiecare secunda, per stopline

    positions: pd.DataFrame = None
#pozitia fiecarei masini (micro)
