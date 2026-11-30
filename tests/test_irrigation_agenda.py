from datetime import datetime, timedelta, timezone
from water_calendar.irrigation_agenda.contracts import Job
from water_calendar.irrigation_agenda.schedule import alternatives, cap_rank, compatible, select


START = datetime(2026, 11, 29, 6, tzinfo=timezone.utc)


def option(zone, first, last, liters, deficit=8, walk=0, weight=1, cap=None):
    return Job(f'{zone}-{first}-{liters}', zone, zone, zone + '阀', START + timedelta(minutes=first),
               START + timedelta(minutes=last), liters, deficit, weight, walk, '测试输入',
               safe_cap_mm=float(liters), safe_cap_liters=liters if cap is None else cap)


# TRAP-53

def test_unavailable_batch_addition_does_not_change_plan():
    jobs = [option('北', 0, 20, 75), option('南', 20, 40, 60)]
    expected = select(jobs, 150)[0]
    assert select([*jobs, option('西', 20, 50, 185)], 150)[0] == expected


def test_combination_can_beat_top_single_job():
    jobs = [option('北', 0, 30, 100), option('南', 0, 15, 60), option('西', 15, 30, 60)]
    chosen, withheld = select(jobs, 125)
    assert [job.zone for job in chosen.jobs] == ['南', '西']
    assert chosen.used == 120 and withheld == 0


def test_walk_time_blocks_just_touching_windows():
    first = option('北', 0, 15, 60)
    second = option('南', 15, 30, 50, walk=1)
    assert not compatible(first, second)
    assert compatible(first, option('南', 16, 30, 50, walk=1))


def test_do_not_irrigate_same_zone_with_two_variants():
    jobs = [option('北', 0, 15, 60), option('北', 16, 30, 41), option('南', 30, 50, 35)]
    selected, _ = select(jobs, 200)
    assert [job.id for job in selected.jobs] == ['北-0-60', '南-30-35']
    assert alternatives(jobs, {job.id for job in selected.jobs})['北'].liters == 41


def test_reversed_proposals_choose_same_tie_by_identifiers():
    jobs = [option('北', 0, 15, 60), option('南', 0, 15, 60)]
    assert select(jobs, 60) == select(jobs[::-1], 60)


def test_empty_and_zero_quota_give_balanced_ledger():
    blank, _ = select([], 0)
    assert not blank.jobs and blank.score == blank.used == 0
    blocked, _ = select([option('北', 0, 20, 50)], 0)
    assert blocked == blank


def test_predicted_cap_reorders_search_ahead_of_raw_benefit():
    # 两地块时间互不冲突；上限高的西地块先进入搜索截断，即使其收益略低。
    west = option('西', 0, 10, 40, deficit=2, cap=300)
    east = option('东', 12, 22, 40, deficit=12, cap=120)
    assert cap_rank(west) < cap_rank(east)
    chosen, _ = select([east, west], 200)
    assert [job.zone for job in chosen.jobs] == ['西', '东']
    assert chosen.jobs[0].safe_cap_liters == 300


def test_search_truncation_keeps_highest_cap_jobs():
    # 共用同一时段的候选用配额互相排挤，模拟真实阀门窗口；超 28 个时上限最低的被截在搜索外。
    jobs = [option(f'区{i:02d}', 0, 30, 30, cap=100 - i) for i in range(30)]
    _, withheld = select(jobs, 1000)
    assert withheld == 30 - 28
