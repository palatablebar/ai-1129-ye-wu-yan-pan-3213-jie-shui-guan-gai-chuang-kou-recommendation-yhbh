from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Demand:
    zone: str
    deficit_mm: float
    effective_rain_mm: float
    supply_mm: float
    requested_liters: int
    confidence: float
    safe_cap_mm: float
    safe_cap_liters: int
    fit_method: str
    borrowed: bool


@dataclass(frozen=True)
class Proposal:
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
    safe_cap_mm: float
    safe_cap_liters: int
    fit_method: str
    borrowed: bool


USEFUL_RAIN_FRACTION = .65
FIVE_LITER_BATCH = 5
