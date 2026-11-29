from dataclasses import asdict
from .schedule import alternatives, from_candidate, select


def display(job):
    row = asdict(job)
    row.update(starts_at=job.starts_at.isoformat(), ends_at=job.ends_at.isoformat(),
               score=round(job.benefit, 5))
    return row


def run(case, prior):
    candidates = [from_candidate(row) for row in prior['water_budget']['candidates']]
    budget = prior['zone_ticket']['budget_liters']
    selected, outside_search = select(candidates, budget)
    if sum(job.liters for job in selected.jobs) != selected.used:
        raise RuntimeError('调度选定量与核算台账不符')
    chosen = [display(job) for job in selected.jobs]
    spare = alternatives(candidates, {job.id for job in selected.jobs})
    return {'results': chosen, 'alternatives': [display(item) for item in spare.values()],
            'budget_liters': budget, 'used_liters': selected.used, 'unused_liters': budget - selected.used,
            'missing_zones': prior['probe_watermark']['missing_zones'], 'outside_search': outside_search,
            'search_candidates': len(candidates), 'status': '可执行' if chosen else '无可执行窗口'}
