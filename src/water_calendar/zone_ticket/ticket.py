from datetime import datetime
from math import isfinite
from unicodedata import normalize
from .contracts import PARCEL_ALIASES, Shift, Zone


def timestamp(text: str) -> datetime:
    value = datetime.fromisoformat(text)
    if value.utcoffset() is None:
        raise ValueError('调度时间缺少时区')
    return value


def number(value, label, lower, upper):
    if isinstance(value, bool):
        raise ValueError(f'{label}必须为数值')
    result = float(value)
    if not isfinite(result) or not lower <= result <= upper:
        raise ValueError(f'{label}必须在 {lower} 到 {upper} 之间')
    return result


def words(text):
    clean = normalize('NFKC', text).strip().casefold()
    clean = clean.replace('、', ' ').replace('，', ' ').replace(',', ' ')
    return frozenset(PARCEL_ALIASES.get(word, word) for word in clean.split())


def parse_zone(raw):
    region = str(raw.get('region', '本区')).strip() or '本区'
    return Zone(
        name=raw['name'].strip(),
        area_m2=number(raw['area_m2'], '地块面积', .1, 50000),
        target_pct=number(raw['target_pct'], '目标含水率', 1, 85),
        root_depth_mm=number(raw['root_depth_mm'], '有效根深', 20, 2000),
        crop=raw['crop'].strip(),
        soil=raw['soil'].strip(),
        efficiency=number(raw['efficiency'], '滴灌效率', .1, 1),
        maximum_mm=number(raw['maximum_mm'], '单轮最大补水', .1, 100),
        region=region,
    )


def load_shift(case):
    begin, end, as_of = (timestamp(case[key]) for key in ('opens_at', 'closes_at', 'as_of'))
    if not as_of <= begin < end:
        raise ValueError('水量计算必须在排班窗口之前')
    if (end - begin).total_seconds() > 86400:
        raise ValueError('单张工单跨度不得超过一天')
    zones = tuple(parse_zone(record) for record in case['zones'])
    names = [zone.name for zone in zones]
    if not all(names) or len(set(names)) != len(names):
        raise ValueError('存在空白或重复地块名')
    budget = number(case['budget_liters'], '用水配额', 0, 1000000)
    minimum = number(case['min_cycle_liters'], '最小循环量', 1, 5000)
    max_walk = int(number(case['max_crew_walk_min'], '最大步行时间', 0, 120))
    return Shift(begin, end, as_of, zones, budget, minimum, max_walk)


def select_zones(shift, query):
    wanted = words(query)
    if not wanted or wanted & {'全部', '园区', '节水'}:
        return shift.zones
    return tuple(zone for zone in shift.zones if any(
        term in zone.name or term == zone.crop or term == zone.soil for term in wanted
    ))
