from datetime import datetime, timedelta
from math import floor
from .contracts import Demand, FIVE_LITER_BATCH, Proposal, USEFUL_RAIN_FRACTION


def demand(zone, moisture, depth_limit):
    rain = moisture['rain_mm'] * USEFUL_RAIN_FRACTION
    field_deficit = max(0, (zone['target_pct'] - moisture['pct']) * zone['root_depth_mm'] / 100 - rain)
    depth = min(field_deficit / zone['efficiency'], depth_limit)
    nominal = floor(depth * zone['area_m2'])
    return Demand(zone['name'], field_deficit, rain, depth, nominal, moisture['confidence'])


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
                    '截断至时窗流量和累积供水上限')


def water_plan(ticket, observations, advisories, windows):
    reported = {reading['zone']: reading for reading in observations}
    advice = {rec['zone']: rec for rec in advisories}
    known = {}
    for zone in ticket['zones']:
        name = zone['name']
        if name not in reported or name not in advice:
            continue
        known[name] = demand(zone, reported[name], advice[name]['supported_mm'])
    total = ticket['budget_liters']
    minimum = ticket['min_cycle_liters']
    if total < minimum:
        return known, [], sorted(known)
    offers = []
    below_cycle = []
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
            below_cycle.append(row['zone'])
        offers.extend(distinct.values())
    return known, offers, sorted(set(below_cycle))
