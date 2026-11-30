from datetime import datetime, timedelta
from math import exp, fsum, isfinite

from .contracts import (Advisory, BORROW_DEPTH_DISCOUNT, BORROW_DISTANCE_LIMIT, CONSERVATIVE_FRACTION,
                        DISTANCE_LIMIT, LOCAL_SAMPLE_FLOOR, MAX_NEIGHBORS, METHOD_BORROW,
                        METHOD_CONSERVATIVE, METHOD_LOCAL, Neighbor, RUNOFF_LIMIT, LOOKBACK_DAYS, SoilRecord)
from .features import case_features, feature_distance, reading_features


def load_record(item):
    instant = datetime.fromisoformat(item['finished_at'])
    posted = datetime.fromisoformat(item['posted_at']) if item.get('posted_at') else instant
    fields = [float(item[key]) for key in ('before_pct', 'rain_mm', 'applied_mm', 'runoff')]
    if instant.utcoffset() is None or posted.utcoffset() is None:
        raise ValueError('土壤案例时标缺少时区')
    if posted < instant:
        raise ValueError('案例到库时间早于完工时间')
    if not all(isfinite(value) and value >= 0 for value in fields):
        raise ValueError('土壤案例读数无效')
    if fields[0] > 100 or fields[-1] > 1:
        raise ValueError('土壤案例比例越界')
    region = str(item.get('region', '本区')).strip() or '本区'
    return SoilRecord(item['id'], item['soil'], item['crop'], *fields, instant, region, posted)


def exclusion_reason(record, cutoff, left, soil):
    """逐条登记样本不能进入当班训练的原因，顺序固定以便回放。"""
    if not left <= record.finished_at < cutoff:
        return '超出120天回看窗或尚未完结'
    if (record.posted_at or record.finished_at) > cutoff:
        return '晚到样本：当班截止后才到库'
    if record.soil != soil:
        return '土型不一致'
    if record.runoff > RUNOFF_LIMIT:
        return f'径流率 {record.runoff:.0%} 超过安全阈值'
    return None


def evaluate(records, cutoff, soil):
    """返回 (可训练样本, 排除证据)。同编号只留截止时点可见的最新一条。"""
    left = cutoff - timedelta(days=LOOKBACK_DAYS)
    admitted, excluded, latest = [], [], {}
    for record in records:
        reason = exclusion_reason(record, cutoff, left, soil)
        if reason is not None:
            excluded.append({'id': record.number, 'region': record.region, 'reason': reason})
            continue
        old = latest.get(record.number)
        if old is None or (old.finished_at, old.runoff, old.applied_mm) < (
            record.finished_at, record.runoff, record.applied_mm
        ):
            latest[record.number] = record
    admitted = tuple(latest.values())
    return admitted, excluded


def eligible(records, cutoff, soil, region=None):
    admitted, _ = evaluate(records, cutoff, soil)
    if region is not None:
        admitted = tuple(record for record in admitted if record.region == region)
    return admitted


def nearest_from(pool, zone, reading, distance_limit, borrowed):
    """对已准入样本按统一特征口径计算近邻，训练侧与在线侧共用此距离。"""
    online = reading_features(reading, zone)
    pairs = []
    for record in pool:
        features = case_features(record)
        if features.soil != online.soil:
            continue
        distance = feature_distance(features, online)
        if distance <= distance_limit:
            pairs.append((distance, record))
    pairs.sort(key=lambda pair: (pair[0], pair[1].number))
    return tuple(Neighbor(record.number, distance, record.applied_mm, exp(-distance),
                          record.region, borrowed)
                 for distance, record in pairs[:MAX_NEIGHBORS])


def nearest(records, zone, reading, cutoff):
    pool = eligible(records, cutoff, zone['soil'], zone.get('region'))
    return nearest_from(pool, zone, reading, DISTANCE_LIMIT, False)


def weighted_depth(rows):
    usable = [row for row in rows if isfinite(row.weight) and row.weight > 0 and
              isfinite(row.applied_mm) and row.applied_mm >= 0]
    weight = fsum(row.weight for row in usable)
    if weight <= 0:
        return 0.0
    return fsum(row.weight * row.applied_mm for row in usable) / weight


def fit_cap(zone, neighbors, borrowed):
    weighted = weighted_depth(neighbors)
    if borrowed:
        # 别区剂量打折后再作为本区安全上限，避免照搬导致积水。
        weighted *= BORROW_DEPTH_DISCOUNT
    return min(zone['maximum_mm'], weighted), weighted


def basis_text(method, neighbors, weighted, cap, borrowed):
    if method == METHOD_CONSERVATIVE:
        return f'无任何可比完工实测，按防积水上限的 {CONSERVATIVE_FRACTION:.0%} 取 {cap:.2f} 毫米'
    source = '邻区借用' if borrowed else '本区实测'
    discount = f'，跨区折扣 {BORROW_DEPTH_DISCOUNT:.0%}' if borrowed else ''
    return (f'{source} {len(neighbors)} 条完工样本，加权投水 {weighted:.2f} 毫米{discount}，'
            f'拟合安全上限 {cap:.2f} 毫米')


def advise_from_pool(admitted, zone, reading):
    region = zone.get('region', '本区')
    local_pool = tuple(record for record in admitted if record.region == region)
    local = nearest_from(local_pool, zone, reading, DISTANCE_LIMIT, False)
    if local:
        cap, weighted = fit_cap(zone, local, False)
        return Advisory(zone['name'], cap, local, METHOD_LOCAL, cap, len(local_pool), False,
                        basis_text(METHOD_LOCAL, local, weighted, cap, False))
    # 本区实测样本不足时，才评估同土型邻区可否借量。
    if len(local_pool) < LOCAL_SAMPLE_FLOOR:
        cross_pool = tuple(record for record in admitted if record.region != region)
        cross = nearest_from(cross_pool, zone, reading, BORROW_DISTANCE_LIMIT, True)
        if cross:
            cap, weighted = fit_cap(zone, cross, True)
            return Advisory(zone['name'], cap, cross, METHOD_BORROW, cap, len(local_pool), True,
                            basis_text(METHOD_BORROW, cross, weighted, cap, True))
    cap = zone['maximum_mm'] * CONSERVATIVE_FRACTION
    return Advisory(zone['name'], cap, (), METHOD_CONSERVATIVE, cap, len(local_pool), False,
                    basis_text(METHOD_CONSERVATIVE, (), 0.0, cap, False))


def advise(records, zone, reading, cutoff):
    admitted, _ = evaluate(records, cutoff, zone['soil'])
    return advise_from_pool(admitted, zone, reading)
