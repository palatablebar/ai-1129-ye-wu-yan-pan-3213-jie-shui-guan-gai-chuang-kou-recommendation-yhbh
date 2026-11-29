from datetime import datetime, timedelta, timezone
import pytest
from water_calendar.probe_watermark.contracts import Gauge, Probe
from water_calendar.probe_watermark.watermark import combine, measured_rain, parse_probe, visible_probes


NOW = datetime(2026, 11, 29, 5, tzinfo=timezone.utc)


def probe(name, minutes, arrival, pct, quality='ok'):
    return Probe('北花境', name, NOW + timedelta(minutes=minutes), NOW + timedelta(minutes=arrival), pct, quality)


# TRAP-42

def test_future_arrival_cannot_change_history():
    baseline = [probe('P1', -55, -45, 19), probe('P2', -40, -32, 21)]
    delayed = probe('P2', -10, 15, 40)
    observed = combine(baseline, [], NOW, ['北花境'])
    assert observed == combine([delayed, *baseline], [], NOW, ['北花境'])
    assert observed[0].pct == 20


def test_duplicate_samples_do_not_increase_probe_count():
    rows = [probe('P1', -60, -59, 18), probe('P1', -20, -19, 20), probe('P2', -181, -180, 30)]
    actual = visible_probes(rows, NOW)
    assert actual['北花境'] == [20]


def test_gauge_corrections_visible_only_after_publication():
    good = Gauge('北花境', 'R1', NOW - timedelta(hours=2), NOW, .8)
    future = Gauge('北花境', 'R1', good.ended_at, NOW + timedelta(seconds=1), 10)
    assert measured_rain([future, good], NOW)['北花境'] == .8
    assert measured_rain([future, good], future.posted_at)['北花境'] == 10


def test_outlying_probe_does_not_dominate_median():
    rows = [probe('P1', -40, -39, 19), probe('P2', -39, -38, 20), probe('P3', -38, -37, 80)]
    sample = combine(rows, [], NOW, ['北花境'])[0]
    assert sample.pct == 20 and sample.spread_pct == 1
    assert .8 < sample.confidence < .9


def test_invalid_percent_isolated_from_measurement_import():
    with pytest.raises(ValueError, match='无效'):
        parse_probe({'zone': '北花境', 'probe': 'P1', 'pct': 101,
                     'measured_at': NOW.isoformat(), 'arrived_at': NOW.isoformat()})


def test_untrusted_sensor_is_not_a_zero_water_sample():
    assert combine([probe('P1', -1, 0, 0, 'broken')], [], NOW, ['北花境']) == []
