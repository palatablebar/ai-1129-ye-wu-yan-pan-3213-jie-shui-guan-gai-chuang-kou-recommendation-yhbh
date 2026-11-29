from datetime import datetime
from math import isfinite
from .contracts import Closure, Interval, MINIMUM_WINDOW_MINUTES, WaterLine


def interval(row):
    begin, end = (datetime.fromisoformat(row[key]) for key in ('opens_at', 'closes_at'))
    if begin.utcoffset() is None or end.utcoffset() is None or begin >= end:
        raise ValueError('禁灌表存在无效时段')
    return Interval(begin, end)


def intersect(first, second):
    start = max(first.opens_at, second.opens_at)
    stop = min(first.closes_at, second.closes_at)
    return Interval(start, stop) if start < stop else None


def subtract(window, closures):
    current = [window]
    for closure in sorted(closures):
        permitted = []
        for piece in current:
            blocked = intersect(piece, closure)
            if blocked is None:
                permitted.append(piece)
                continue
            if piece.opens_at < blocked.opens_at:
                permitted.append(Interval(piece.opens_at, blocked.opens_at))
            if blocked.closes_at < piece.closes_at:
                permitted.append(Interval(blocked.closes_at, piece.closes_at))
        current = permitted
    return tuple(piece for piece in current if piece.minutes >= MINIMUM_WINDOW_MINUTES)


def load_closure(row):
    return Closure(row['reason'], row.get('zone', '*'), interval(row))


def load_line(row):
    flow = float(row['liters_min'])
    walk = int(row['crew_walk_min'])
    if not isfinite(flow) or not 0 < flow <= 500 or not 0 <= walk <= 120:
        raise ValueError('阀门流率或步行时间超界')
    return WaterLine(row['zone'], row['outlet'], interval(row), flow, walk)


def gather(mains, bans, shift, zones, walk_limit):
    open_lines = []
    blocked = []
    for line in mains:
        if line.zone not in zones:
            continue
        available = intersect(line.interval, shift)
        relevant = [row for row in bans if row.zone in ('*', line.zone)]
        reasons = [row.name for row in relevant if available and intersect(available, row.interval)]
        if available is None or line.crew_walk_min > walk_limit:
            blocked.append({'outlet': line.outlet, 'reasons': ['无排班交集或值班员无法及时到场']})
            continue
        windows = subtract(available, [row.interval for row in relevant])
        if not windows:
            blocked.append({'outlet': line.outlet, 'reasons': reasons})
        open_lines.extend(WaterLine(line.zone, line.outlet, segment, line.liters_min,
                                    line.crew_walk_min) for segment in windows)
    return open_lines, blocked
