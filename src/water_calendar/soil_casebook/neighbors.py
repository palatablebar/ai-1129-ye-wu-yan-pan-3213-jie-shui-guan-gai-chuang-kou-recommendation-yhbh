from datetime import datetime, timedelta
from math import exp, fsum, isfinite
from .contracts import Advisory, Neighbor, RAIN_WEIGHT, RUNOFF_LIMIT, SoilRecord


def load_record(item):
    instant = datetime.fromisoformat(item['finished_at'])
    fields = [float(item[key]) for key in ('before_pct', 'rain_mm', 'applied_mm', 'runoff')]
    if instant.utcoffset() is None or not all(isfinite(value) and value >= 0 for value in fields):
        raise ValueError('土壤案例读数无效')
    if fields[0] > 100 or fields[-1] > 1:
        raise ValueError('土壤案例比例越界')
    return SoilRecord(item['id'], item['soil'], item['crop'], *fields, instant)


def eligible(records, cutoff, soil):
    left = cutoff - timedelta(days=120)
    by_id = {}
    for record in records:
        if record.soil == soil and left <= record.finished_at < cutoff and record.runoff <= RUNOFF_LIMIT:
            old = by_id.get(record.number)
            if old is None or (old.finished_at, old.runoff, old.applied_mm) < (
                record.finished_at, record.runoff, record.applied_mm
            ):
                by_id[record.number] = record
    return by_id.values()


def nearest(records, zone, reading, cutoff):
    pairs = []
    for record in eligible(records, cutoff, zone['soil']):
        dryness = abs(reading['pct'] - record.before_pct) / 4
        weather = abs(reading['rain_mm'] - record.rain_mm) * RAIN_WEIGHT
        plant = 0 if record.crop == zone['crop'] else 1.25
        distance = dryness + weather + plant
        if distance <= 5:
            pairs.append((distance, record))
    pairs.sort(key=lambda pair: (pair[0], pair[1].number))
    return tuple(Neighbor(record.number, distance, record.applied_mm, exp(-distance))
                 for distance, record in pairs[:4])


def weighted_depth(rows):
    usable = [row for row in rows if isfinite(row.weight) and row.weight > 0 and
              isfinite(row.applied_mm) and row.applied_mm >= 0]
    weight = fsum(row.weight for row in usable)
    if weight <= 0:
        return 0.0
    return fsum(row.weight * row.applied_mm for row in usable) / weight


def advise(records, zone, reading, cutoff):
    neighbors = nearest(records, zone, reading, cutoff)
    if neighbors:
        limit = min(zone['maximum_mm'], weighted_depth(neighbors))
        return Advisory(zone['name'], limit, neighbors, '已完结案例加权')
    # 缺少可比案例时将实际申请限制在防积水上限的一半。
    return Advisory(zone['name'], zone['maximum_mm'] / 2, (), '保守深度上限')
