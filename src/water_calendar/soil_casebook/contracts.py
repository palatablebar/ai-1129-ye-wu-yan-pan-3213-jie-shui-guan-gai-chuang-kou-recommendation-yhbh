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
    region: str = '本区'
    posted_at: datetime | None = None


@dataclass(frozen=True)
class Neighbor:
    number: str
    distance: float
    applied_mm: float
    weight: float
    region: str = '本区'
    borrowed: bool = False


@dataclass(frozen=True)
class Advisory:
    zone: str
    supported_mm: float
    analogs: tuple[Neighbor, ...]
    method: str
    safe_cap_mm: float = 0.0
    local_sample_count: int = 0
    borrowed: bool = False
    basis: str = ''


# 径流率超过该比例的投水量不能当作安全样本。
RUNOFF_LIMIT = .12
RAIN_WEIGHT = .35
# 只召回 120 天内已完结且在当班前已到库的案例。
LOOKBACK_DAYS = 120
# 距离阈值与最大近邻数。
DISTANCE_LIMIT = 5.0
MAX_NEIGHBORS = 4
# 本区安全样本达到该数量即不借用别区；不足才允许同土型跨区。
LOCAL_SAMPLE_FLOOR = 3
# 跨区剂量只按该折扣计入安全上限：照搬别区剂量容易积水。
BORROW_DEPTH_DISCOUNT = .85
# 跨区近邻距离更严格，避免勉强匹配推高剂量。
BORROW_DISTANCE_LIMIT = 3.0
# 没有任何可比案例时的保守系数（防积水上限的一半）。
CONSERVATIVE_FRACTION = .5
# 拟合安全上限时，近邻加权值之上保留的口径名，供页面核对。
METHOD_LOCAL = '本区完工实测拟合'
METHOD_BORROW = '邻区完工实测借用'
METHOD_CONSERVATIVE = '保守深度上限'
