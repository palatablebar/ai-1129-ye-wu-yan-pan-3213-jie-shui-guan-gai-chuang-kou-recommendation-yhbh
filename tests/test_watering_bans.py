from datetime import datetime, timedelta, timezone
import pytest
from water_calendar.watering_bans.contracts import Closure, Interval, WaterLine
from water_calendar.watering_bans.intervals import gather, intersect, load_line, subtract


DAY = datetime(2026, 11, 29, tzinfo=timezone.utc)


def span(first, last):
    return Interval(DAY + timedelta(minutes=first), DAY + timedelta(minutes=last))


# TRAP-23

def test_touching_endpoints_do_not_close_adjacent_slot():
    assert intersect(span(0, 20), span(20, 45)) is None
    assert subtract(span(20, 45), [span(0, 20)]) == (span(20, 45),)


def test_nested_closures_leave_disjoint_open_windows():
    masks = [span(10, 15), span(5, 25), span(35, 70)]
    assert subtract(span(0, 55), masks) == (span(0, 5), span(25, 35))
    assert subtract(span(0, 55), masks[::-1]) == (span(0, 5), span(25, 35))


def test_short_open_slivers_never_reach_water_budget():
    assert subtract(span(0, 12), [span(3, 9)]) == ()


def test_zone_mask_does_not_close_neighboring_line():
    lines = [WaterLine('北', 'N1', span(0, 30), 12, 4), WaterLine('南', 'S1', span(0, 30), 12, 4)]
    admitted, blocked = gather(lines, [Closure('活动', '北', span(0, 30))], span(0, 30), {'北', '南'}, 6)
    assert [line.outlet for line in admitted] == ['S1']
    assert blocked == [{'outlet': 'N1', 'reasons': ['活动']}]


def test_global_ban_and_crew_limit_are_both_enforced():
    lines = [WaterLine('北', 'N1', span(0, 30), 12, 3), WaterLine('北', 'N2', span(0, 30), 12, 9)]
    admitted, blocked = gather(lines, [Closure('市政急停', '*', span(0, 10))], span(0, 30), {'北'}, 5)
    assert [line.interval for line in admitted] == [span(10, 30)]
    assert {job['outlet'] for job in blocked} == {'N2'}


def test_invalid_flow_is_not_an_unbounded_window():
    with pytest.raises(ValueError, match='超界'):
        load_line({'zone': '北', 'outlet': 'N1', 'liters_min': float('inf'), 'crew_walk_min': 2})
