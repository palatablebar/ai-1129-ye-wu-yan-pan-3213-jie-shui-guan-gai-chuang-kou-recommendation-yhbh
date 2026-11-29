from collections import defaultdict
from datetime import datetime, timedelta
from statistics import median
from .contracts import Gauge, Moisture, Probe, RAIN_LOOKBACK_HOURS, STALE_MINUTES


def parse_probe(raw):
    measured = datetime.fromisoformat(raw['measured_at'])
    arrival = datetime.fromisoformat(raw['arrived_at'])
    pct = float(raw['pct'])
    if measured.utcoffset() is None or arrival.utcoffset() is None:
        raise ValueError('探针时标缺少时区')
    if not 0 <= pct <= 100 or measured > arrival:
        raise ValueError('探针读数或时序无效')
    return Probe(raw['zone'], raw['probe'], measured, arrival, pct, raw.get('quality', 'ok'))


def parse_gauge(raw):
    ended, posted = (datetime.fromisoformat(raw[key]) for key in ('ended_at', 'posted_at'))
    depth = float(raw['mm'])
    if min(ended.utcoffset() is not None, posted.utcoffset() is not None) is False:
        raise ValueError('雨量时标缺少时区')
    if ended > posted or not 0 <= depth <= 300:
        raise ValueError('雨量深度或时序无效')
    return Gauge(raw['zone'], raw['observation'], ended, posted, depth)


def visible_probes(rows, cutoff):
    attached = defaultdict(list)
    identifiers = {}
    age_floor = cutoff - timedelta(minutes=STALE_MINUTES)
    for row in sorted(rows, key=lambda p: (p.measured_at, p.arrived_at, p.pct, p.quality)):
        if row.arrived_at <= cutoff and age_floor <= row.measured_at and row.quality == 'ok':
            identifiers[row.zone, row.probe] = row
    for row in identifiers.values():
        attached[row.zone].append(row.pct)
    return attached


def measured_rain(rows, cutoff):
    admissions = {}
    for row in sorted(rows, key=lambda g: (g.posted_at, g.mm)):
        if row.posted_at <= cutoff and row.ended_at > cutoff - timedelta(hours=RAIN_LOOKBACK_HOURS):
            admissions[row.zone, row.observation] = row
    grouped = defaultdict(float)
    for proof in admissions.values():
        grouped[proof.zone] += proof.mm
    return grouped


def combine(probes, gauges, cutoff, zones):
    groups = visible_probes(probes, cutoff)
    rain = measured_rain(gauges, cutoff)
    results = []
    for zone in sorted(set(zones) & groups.keys()):
        readings = groups[zone]
        middle = median(readings)
        spread = median(abs(value - middle) for value in readings)
        trust = min(len(readings) / 2, 1) / (1 + spread / 5)
        results.append(Moisture(zone, middle, rain[zone], spread, len(readings), trust))
    return results
