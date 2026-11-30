from datetime import datetime, timedelta
from math import floor
from .contracts import Demand, FIVE_LITER_BATCH, Proposal, USEFUL_RAIN_FRACTION


def demand(zone, moisture, depth_limit, fit_method='完工实测拟合', borrowed=False):
    rain = moisture['rain_mm'] * USEFUL_RAIN_FRACTION
    field_deficit = max(0, (zone['target_pct'] - moisture['pct']) * zone['root_depth_mm'] / 100 - rain)
    depth = min(field_deficit / zone['efficiency'], depth_limit)
    nominal = floor(depth * zone['area_m2'])
    # 预测上限换算成升：1 毫米 × 1 平方米 = 1 升，按阀门刻度向下取整。
    cap_liters = floor(depth_limit * zone['area_m2'] / FIVE_LITER_BATCH) * FIVE_LITER_BATCH
    return Demand(zone['name'], field_deficit, rain, depth, nominal, moisture['confidence'],
                  depth_limit, cap_liters, fit_method, borrowed)


def window_capacity(current, budget, window):
    """时窗内按流量、配额和需求量可投的五升刻度水量，用于解释为何够不到最小循环量。"""
    return floor(min(current.requested_liters, budget,
                     window['available_minutes'] * window['liters_min']) / FIVE_LITER_BATCH
                 ) * FIVE_LITER_BATCH


def proposal(window, need, budget, minimum, cap):
    available = min(need.requested_liters, budget, window['available_minutes'] * window['liters_min'])
    tapered = min(available, cap)
    liters = floor(tapered / FIVE_LITER_BATCH) * FIVE_LITER_BATCH
    if liters < minimum:
        return None
    start = datetime.fromisoformat(window['opens_at'])
    close = start + timedelta(minutes=liters / window['liters_min'])
    close_limit = datetime.fromisoformat(window['closes_at'])
    if close > close_limit:
        raise ValueError('灌溉结束时间超过允许窗口')
    window_key = f"{window['zone']}/{window['outlet']}/{start:%m%d-%H%M}"
    return Proposal(window_key, f"{window['zone']} · {window['outlet']}", window['zone'], window['outlet'],
                    start, close, liters, need.deficit_mm, need.confidence, window['crew_walk_min'],
                    '截断至时窗流量和累积供水上限', need.safe_cap_mm, need.safe_cap_liters,
                    need.fit_method, need.borrowed)


def water_plan(ticket, observations, advisories, windows):
    reported = {reading['zone']: reading for reading in observations}
    advice = {rec['zone']: rec for rec in advisories}
    known = {}
    for zone in ticket['zones']:
        name = zone['name']
        if name not in reported or name not in advice:
            continue
        known[name] = demand(zone, reported[name], advice[name]['supported_mm'],
                             advice[name].get('method', '完工实测拟合'),
                             advice[name].get('borrowed', False))
    total = ticket['budget_liters']
    minimum = ticket['min_cycle_liters']
    if total < minimum:
        return known, [], sorted(known), []
    offers = []
    below_cycle = []
    rejections = []
    for row in windows:
        if row['zone'] not in known:
            continue
        current = known[row['zone']]
        # 保留 70% 的少水变体，以便与另一地块共享配额。
        target = current.requested_liters
        levels = sorted({target, floor(target * .70)}, reverse=True)
        options = [proposal(row, current, total, minimum, cap) for cap in levels]
        distinct = {offer.liters: offer for offer in options if offer is not None
                    and offer.ends_at > offer.starts_at}
        if not distinct:
            if row['zone'] not in below_cycle:
                below_cycle.append(row['zone'])
            rejections.append({
                'zone': row['zone'],
                'outlet': row['outlet'],
                'reason': '达不到单次最小水量，不占当班班次',
                'min_cycle_liters': minimum,
                'window_capacity_liters': window_capacity(current, total, row),
            })
        offers.extend(distinct.values())
    return known, offers, sorted(set(below_cycle)), rejections
