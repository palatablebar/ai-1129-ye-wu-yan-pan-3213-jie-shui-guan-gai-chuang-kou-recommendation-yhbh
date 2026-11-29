from datetime import datetime, timedelta, timezone
import pytest
from water_calendar.soil_casebook.contracts import Neighbor, SoilRecord
from water_calendar.soil_casebook.neighbors import advise, eligible, nearest, weighted_depth


NOW = datetime(2026, 11, 29, tzinfo=timezone.utc)
ZONE = {'name': '北花境', 'soil': '壤土', 'crop': '茶花', 'maximum_mm': 9}
READING = {'pct': 18, 'rain_mm': 1.2}


def item(key, before=18, depth=5, rain=1.2, runoff=.05, days=5, soil='壤土', crop='茶花'):
    return SoilRecord(key, soil, crop, before, rain, depth, runoff, NOW - timedelta(days=days))


# TRAP-35

def test_all_masked_cases_use_conservative_limit():
    history = [item('砂层', soil='砂土'), item('冲刷', runoff=.2), item('刚结束', days=0)]
    advisory = advise(history, ZONE, READING, NOW)
    assert advisory.analogs == ()
    assert advisory.supported_mm == 4.5
    assert weighted_depth(()) == 0


def test_distance_uses_rain_soil_moisture_and_species():
    records = [item('空气干燥', rain=0), item('同湿异植', crop='桂花'), item('同种同湿')]
    got = nearest(records, ZONE, READING, NOW)
    assert [record.number for record in got] == ['同种同湿', '空气干燥', '同湿异植']
    assert got[0].weight == 1
    assert got[0].weight > got[1].weight > got[2].weight


def test_duplicate_record_admits_latest_visible_value():
    records = [item('A-09', depth=8, days=7), item('A-09', depth=4, days=1), item('A-09', depth=2, days=-1)]
    assert [row.applied_mm for row in eligible(records, NOW, '壤土')] == [4]


def test_analogs_cannot_raise_zone_safety_ceiling():
    advisory = advise([item('可比', depth=18)], ZONE, READING, NOW)
    assert advisory.supported_mm == 9
    assert advisory.analogs[0].applied_mm == 18


def test_reverse_fixture_order_has_stable_ties():
    records = [item('落在后'), item('排在前'), item('C-03'), item('C-04'), item('C-05')]
    assert nearest(records, ZONE, READING, NOW) == nearest(records[::-1], ZONE, READING, NOW)


def test_weighted_depth_hand_calculation():
    rows = (Neighbor('A-09', 0, 4, 1), Neighbor('A-10', 1, 8, .5))
    assert weighted_depth(rows) == pytest.approx(16 / 3)
