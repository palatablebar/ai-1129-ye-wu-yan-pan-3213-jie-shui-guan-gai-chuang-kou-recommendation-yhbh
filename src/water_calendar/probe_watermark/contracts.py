from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Probe:
    zone: str
    probe: str
    measured_at: datetime
    arrived_at: datetime
    pct: float
    quality: str


@dataclass(frozen=True)
class Gauge:
    zone: str
    observation: str
    ended_at: datetime
    posted_at: datetime
    mm: float


@dataclass(frozen=True)
class Moisture:
    zone: str
    pct: float
    rain_mm: float
    spread_pct: float
    probes: int
    confidence: float


STALE_MINUTES = 180
RAIN_LOOKBACK_HOURS = 6
