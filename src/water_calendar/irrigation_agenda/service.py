from dataclasses import asdict
from .schedule import alternatives, from_candidate, select


def display(job):
    row = asdict(job)
    row.update(starts_at=job.starts_at.isoformat(), ends_at=job.ends_at.isoformat(),
               score=round(job.benefit, 5))
    return row


def run(case, prior):
    budget_stage = prior['water_budget']
    candidates = [from_candidate(row) for row in budget_stage['candidates']]
    budget = prior['zone_ticket']['budget_liters']
    selected, outside_search = select(candidates, budget)
    if sum(job.liters for job in selected.jobs) != selected.used:
        raise RuntimeError('调度选定量与核算台账不符')
    chosen = [display(job) for job in selected.jobs]
    spare = alternatives(candidates, {job.id for job in selected.jobs})
    casebook = prior['soil_casebook']
    # 班次顺序核对：结果按预测上限降序呈现，与实际选中的作业一一对应。
    ranked = sorted(chosen, key=lambda row: (-row['safe_cap_liters'], -row['score'],
                                             row['starts_at'], row['id']))
    return {'results': ranked,
            'shift_order': [{'zone': row['zone'], 'outlet': row['outlet'],
                             'safe_cap_liters': row['safe_cap_liters'], 'liters': row['liters'],
                             'fit_method': row['fit_method'], 'borrowed': row['borrowed']}
                            for row in ranked],
            'alternatives': [display(item) for item in spare.values()],
            'budget_liters': budget, 'used_liters': selected.used, 'unused_liters': budget - selected.used,
            'missing_zones': prior['probe_watermark']['missing_zones'],
            'below_cycle': budget_stage['below_cycle'],
            'rejected_windows': budget_stage['rejected_windows'],
            'borrowed_zones': casebook['borrowed_zones'],
            'conservative_zones': casebook['conservative_zones'],
            'outside_search': outside_search,
            'search_candidates': len(candidates), 'status': '可执行' if chosen else '无可执行窗口'}
