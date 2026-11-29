from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SoilRecord:
    number: str
    soil: str
    crop: str
    before_pct: float
    rain_mm: float
    applied_mm: float
    runoff: float
    finished_at: datetime


@dataclass(frozen=True)
class Neighbor:
    number: str
    distance: float
    applied_mm: float
    weight: float


@dataclass(frozen=True)
class Advisory:
    zone: str
    supported_mm: float
    analogs: tuple[Neighbor, ...]
    method: str


RUNOFF_LIMIT = .12
RAIN_WEIGHT = .35
