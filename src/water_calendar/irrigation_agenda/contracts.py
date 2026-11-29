from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Job:
    id: str
    title: str
    zone: str
    outlet: str
    starts_at: datetime
    ends_at: datetime
    liters: int
    soil_deficit_mm: float
    weight: float
    crew_walk_min: int
    reason: str

    @property
    def benefit(self):
        return self.liters * (self.soil_deficit_mm ** .65) * self.weight


@dataclass(frozen=True)
class State:
    score: float
    used: int
    jobs: tuple[Job, ...]


MAX_SEARCH_JOBS = 28
