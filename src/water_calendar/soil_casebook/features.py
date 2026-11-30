"""训练与在线推理共用的特征口径。

历史案例拟合（训练）和当班探针读数（在线）必须走同一套特征构造，
否则距离权重在两端含义不同，拟合出的安全投水量不可回放。
任何口径调整只能改本模块，禁止在 neighbors 里另写一份。
"""
from dataclasses import dataclass

from .contracts import RAIN_WEIGHT

# 植被不一致时附加的距离惩罚，与历史口径保持一致。
CROP_PENALTY = 1.25
# 含水率每 4 个百分点折算一个距离单位。
MOISTURE_SCALE = 4.0


@dataclass(frozen=True)
class FeatureVector:
    moisture_pct: float
    rain_mm: float
    crop: str
    soil: str
    region: str

    def as_tuple(self):
        return (self.moisture_pct, self.rain_mm, self.crop, self.soil, self.region)


def case_features(record) -> FeatureVector:
    """已完结案例（训练侧）的特征向量。"""
    return FeatureVector(record.before_pct, record.rain_mm, record.crop, record.soil, record.region)


def reading_features(reading: dict, zone: dict) -> FeatureVector:
    """当班探针读数（在线侧）的特征向量，字段与案例侧逐一对齐。"""
    return FeatureVector(float(reading['pct']), float(reading['rain_mm']),
                         zone['crop'], zone['soil'], zone.get('region', '本区'))


def feature_distance(left: FeatureVector, right: FeatureVector) -> float:
    """两个特征向量之间的加权距离；土型不同不应到达这里（调用方先掩码）。"""
    dryness = abs(left.moisture_pct - right.moisture_pct) / MOISTURE_SCALE
    weather = abs(left.rain_mm - right.rain_mm) * RAIN_WEIGHT
    plant = 0.0 if left.crop == right.crop else CROP_PENALTY
    return dryness + weather + plant
