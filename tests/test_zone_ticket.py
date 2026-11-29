import pytest
from water_calendar.zone_ticket.ticket import load_shift, number, select_zones, timestamp, words
from water_calendar.zone_ticket.service import run


def factory():
    return {'opens_at': '2026-11-29T06:00:00+08:00', 'closes_at': '2026-11-29T09:00:00+08:00',
            'as_of': '2026-11-29T05:00:00+08:00', 'budget_liters': 400, 'min_cycle_liters': 20,
            'max_crew_walk_min': 10, 'zones': [
                {'name': '北花境', 'area_m2': 20, 'target_pct': 38, 'root_depth_mm': 100,
                 'crop': '茶花', 'soil': '壤土', 'efficiency': .8, 'maximum_mm': 8},
                {'name': '南草地', 'area_m2': 30, 'target_pct': 30, 'root_depth_mm': 130,
                 'crop': '黑麦草', 'soil': '砂土', 'efficiency': .7, 'maximum_mm': 8}]}


def test_alias_and_fullwidth_punctuation():
    assert words(' 花坛，草坪 ') == {'花境', '草地'}
    shift = load_shift(factory())
    assert [zone.name for zone in select_zones(shift, '草坪')] == ['南草地']


def test_query_does_not_ignore_unknown_zone():
    report = run(factory() | {'query': '运动场'}, {})
    assert report['zones'] == []
    assert set(report['unrequested_zones']) == {'北花境', '南草地'}


def test_no_nonfinite_physical_quantities():
    for value in (float('nan'), float('inf'), True, -1):
        with pytest.raises(ValueError):
            number(value, '地块面积', .1, 50000)


def test_local_time_requires_offset():
    with pytest.raises(ValueError, match='时区'):
        timestamp('2026-11-29T06:00:00')
    assert timestamp('2026-11-28T22:00:00+00:00') == timestamp('2026-11-29T06:00:00+08:00')


def test_duplicate_zone_blocks_water_double_count():
    case = factory()
    case['zones'].append(case['zones'][0])
    with pytest.raises(ValueError, match='重复'):
        load_shift(case)


def test_job_cutoff_later_than_window_rejected():
    case = factory() | {'as_of': '2026-11-29T07:00:00+08:00'}
    with pytest.raises(ValueError, match='之前'):
        load_shift(case)
