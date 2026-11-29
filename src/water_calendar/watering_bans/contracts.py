from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, order=True)
class Interval:
    opens_at: datetime
    closes_at: datetime

    @property
    def minutes(self):
        return (self.closes_at - self.opens_at).total_seconds() / 60


@dataclass(frozen=True)
class Closure:
    name: str
    zone: str
    interval: Interval


@dataclass(frozen=True)
class WaterLine:
    zone: str
    outlet: str
    interval: Interval
    liters_min: float
    crew_walk_min: int


MINIMUM_WINDOW_MINUTES = 5
