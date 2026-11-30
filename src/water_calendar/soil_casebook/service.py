from dataclasses import asdict
from datetime import datetime

from .neighbors import advise_from_pool, evaluate, load_record


def run(case, prior):
    ticket = prior['zone_ticket']
    recent = prior['probe_watermark']
    readings = {item['zone']: item for item in recent['observed']}
    records = []
    bad_records = []
    for item in case.get('history', []):
        try:
            records.append(load_record(item))
        except (ValueError, KeyError, TypeError):
            bad_records.append(item.get('id', '缺失'))
    cutoff = datetime.fromisoformat(ticket['as_of'])
    comparisons, excluded = [], []
    for zone in ticket['zones']:
        name = zone['name']
        if name not in readings:
            continue
        # 按地块土型分别做准入评估：跨土型的排除原因只能记在对应地块账上。
        admitted, zone_excluded = evaluate(records, cutoff, zone['soil'])
        for row in zone_excluded:
            excluded.append({'zone': name, **row})
        comparisons.append(advise_from_pool(admitted, zone, readings[name]))
    # 同一地块内按 (编号, 原因) 去重，保留稳定顺序以便回放。
    seen, deduped = set(), []
    for row in excluded:
        marker = (row['zone'], row['id'], row['reason'])
        if marker not in seen:
            seen.add(marker)
            deduped.append(row)
    deduped.sort(key=lambda row: (row['zone'], row['id'], row['reason']))
    return {'recommendations': [asdict(item) for item in comparisons],
            'excluded_samples': deduped,
            'borrowed_zones': [item.zone for item in comparisons if item.borrowed],
            'conservative_zones': [item.zone for item in comparisons
                                   if item.method == '保守深度上限'],
            'bad_records': bad_records}
