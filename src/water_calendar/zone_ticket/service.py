from dataclasses import asdict
from .ticket import load_shift, select_zones


def run(case, prior):
    shift = load_shift(case)
    selected = select_zones(shift, case.get('query', ''))
    included = {zone.name for zone in selected}
    return {
        'zones': [asdict(zone) for zone in selected],
        'opens_at': shift.opened.isoformat(),
        'closes_at': shift.closed.isoformat(),
        'as_of': shift.as_of.isoformat(),
        'budget_liters': shift.budget_liters,
        'min_cycle_liters': shift.min_cycle_liters,
        'max_crew_walk_min': shift.max_crew_walk_min,
        'unrequested_zones': [zone.name for zone in shift.zones if zone.name not in included],
    }
