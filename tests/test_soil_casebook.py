from datetime import datetime, timedelta, timezone
import pytest
from water_calendar.soil_casebook.contracts import (BORROW_DEPTH_DISCOUNT, LOCAL_SAMPLE_FLOOR, Neighbor,
                                                     RUNOFF_LIMIT, SoilRecord)
from water_calendar.soil_casebook.features import case_features, feature_distance, reading_features
from water_calendar.soil_casebook.neighbors import (advise, advise_from_pool, eligible, evaluate, nearest,
                                                    weighted_depth)


NOW = datetime(2026, 11, 29, tzinfo=timezone.utc)
ZONE = {'name': '北花境', 'soil': '壤土', 'crop': '茶花', 'maximum_mm': 9, 'region': '中区'}
READING = {'pct': 18, 'rain_mm': 1.2}


def item(key, before=18, depth=5, rain=1.2, runoff=.05, days=5, soil='壤土', crop='茶花',
         region='中区', posted_offset_min=0):
    finished = NOW - timedelta(days=days)
    # 默认到库时间为完结当时；offset 为正表示在完结之后（相对截止时点）才到库。
    posted = NOW + timedelta(minutes=posted_offset_min) if posted_offset_min else finished
    return SoilRecord(key, soil, crop, before, rain, depth, runoff, finished, region, posted)


# TRAP-35

def test_all_masked_cases_use_conservative_limit():
    history = [item('砂层', soil='砂土'), item('冲刷', runoff=.2), item('刚结束', days=0)]
    advisory = advise(history, ZONE, READING, NOW)
    assert advisory.analogs == ()
    assert advisory.supported_mm == 4.5
    assert advisory.safe_cap_mm == 4.5
    assert advisory.method == '保守深度上限'
    assert weighted_depth(()) == 0


def test_distance_uses_rain_soil_moisture_and_species():
    records = [item('空气干燥', rain=0), item('同湿异植', crop='桂花'), item('同种同湿')]
    got = nearest(records, ZONE, READING, NOW)
    assert [record.number for record in got] == ['同种同湿', '空气干燥', '同湿异植']
    assert got[0].weight == 1
    assert got[0].weight > got[1].weight > got[2].weight


def test_feature_pipeline_is_shared_between_training_and_inference():
    record = item('同口径')
    online = reading_features(READING, ZONE)
    trained = case_features(record)
    assert feature_distance(online, trained) == pytest.approx(0.0)
    # 同一份特征向量在两侧字段顺序一致，杜绝训练/在线口径漂移。
    assert online.as_tuple() == (18, 1.2, '茶花', '壤土', '中区')
    assert trained.as_tuple()[:2] == online.as_tuple()[:2]


def test_duplicate_record_admits_latest_visible_value():
    records = [item('A-09', depth=8, days=7), item('A-09', depth=4, days=1), item('A-09', depth=2, days=-1)]
    assert [row.applied_mm for row in eligible(records, NOW, '壤土')] == [4]


def test_analogs_cannot_raise_zone_safety_ceiling():
    advisory = advise([item('可比', depth=18)], ZONE, READING, NOW)
    assert advisory.supported_mm == 9
    assert advisory.safe_cap_mm == 9
    assert advisory.analogs[0].applied_mm == 18


def test_reverse_fixture_order_has_stable_ties():
    records = [item('落在后'), item('排在前'), item('C-03'), item('C-04'), item('C-05')]
    assert nearest(records, ZONE, READING, NOW) == nearest(records[::-1], ZONE, READING, NOW)


def test_weighted_depth_hand_calculation():
    rows = (Neighbor('A-09', 0, 4, 1), Neighbor('A-10', 1, 8, .5))
    assert weighted_depth(rows) == pytest.approx(16 / 3)


# TRAP：晚到样本不计入当班训练

def test_late_arrival_after_cutoff_is_excluded_not_trained():
    late = item('迟报', posted_offset_min=30)  # 当班截止后 30 分钟才到库
    on_time = item('准时', depth=6)
    admitted, excluded = evaluate([late, on_time], NOW, '壤土')
    assert {row.number for row in admitted} == {'准时'}
    assert excluded == [{'id': '迟报', 'region': '中区', 'reason': '晚到样本：当班截止后才到库'}]
    advisory = advise([late, on_time], ZONE, READING, NOW)
    assert [row.number for row in advisory.analogs] == ['准时']


def test_runoff_over_limit_is_never_a_safety_sample():
    flooded = item('积水', depth=12, runoff=RUNOFF_LIMIT + .05)
    safe = item('安全', depth=5)
    admitted, excluded = evaluate([flooded, safe], NOW, '壤土')
    assert {row.number for row in admitted} == {'安全'}
    assert excluded[0]['id'] == '积水' and '径流率' in excluded[0]['reason']
    advisory = advise([flooded, safe], ZONE, READING, NOW)
    assert all(row.number != '积水' for row in advisory.analogs)


def test_lookback_window_and_soil_mismatch_leave_explicit_reasons():
    ancient = item('超窗', days=121)
    other_soil = item('异土', soil='砂土')
    _, excluded = evaluate([ancient, other_soil], NOW, '壤土')
    reasons = {row['id']: row['reason'] for row in excluded}
    assert '回看窗' in reasons['超窗']
    assert reasons['异土'] == '土型不一致'


# TRAP：本区实测少时借用别区，且要打折、留痕

def test_sparse_local_zone_may_borrow_same_soil_neighbor_with_discount():
    pool = tuple(item(f'邻-{i}', depth=8, region='东区') for i in range(2))
    advisory = advise_from_pool(pool, ZONE, READING)
    assert advisory.borrowed is True
    assert advisory.method == '邻区完工实测借用'
    assert advisory.local_sample_count == 0
    assert all(row.borrowed and row.region == '东区' for row in advisory.analogs)
    assert advisory.safe_cap_mm == pytest.approx(min(9, 8 * BORROW_DEPTH_DISCOUNT))


def test_enough_local_samples_block_cross_region_borrowing():
    local = tuple(item(f'本-{i}', depth=5, region='中区') for i in range(LOCAL_SAMPLE_FLOOR))
    foreign = tuple(item(f'邻-{i}', depth=9, region='东区') for i in range(2))
    advisory = advise_from_pool((*local, *foreign), ZONE, READING)
    assert advisory.borrowed is False
    assert advisory.method == '本区完工实测拟合'
    assert {row.region for row in advisory.analogs} == {'中区'}


def test_foreign_soil_is_never_borrowed_even_when_local_is_empty():
    foreign = tuple(item(f'砂土-{i}', soil='砂土', region='东区') for i in range(3))
    advisory = advise_from_pool(foreign, ZONE, READING)
    assert advisory.borrowed is False
    assert advisory.method == '保守深度上限'
    assert advisory.analogs == ()


def test_borrowing_uses_tighter_distance_than_local_fit():
    # 含水率差距大的邻区样本在本地阈值(5)内可见，但跨区更严阈值(3)下不得借量。
    distant = tuple(item(f'远-{i}', before=4, depth=8, region='东区') for i in range(2))
    advisory = advise_from_pool(distant, ZONE, READING)
    assert advisory.method == '保守深度上限' and advisory.analogs == ()
    # 同样差距的本区样本仍可走本地拟合，证明这是跨区专属的更严门槛。
    local = tuple(item(f'本-{i}', before=4, depth=8, region='中区') for i in range(2))
    assert advise_from_pool(local, ZONE, READING).method == '本区完工实测拟合'
