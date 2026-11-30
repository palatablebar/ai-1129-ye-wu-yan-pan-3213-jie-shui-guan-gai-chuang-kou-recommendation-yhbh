from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Zone:
    name: str
    area_m2: float
    target_pct: float
    root_depth_mm: float
    crop: str
    soil: str
    efficiency: float
    maximum_mm: float
    region: str = '本区'


@dataclass(frozen=True)
class Shift:
    opened: datetime
    closed: datetime
    as_of: datetime
    zones: tuple[Zone, ...]
    budget_liters: float
    min_cycle_liters: float
    max_crew_walk_min: int


PARCEL_ALIASES = {
    '花坛': '花境',
    '草坪': '草地',
    '苗床': '苗圃',
}
