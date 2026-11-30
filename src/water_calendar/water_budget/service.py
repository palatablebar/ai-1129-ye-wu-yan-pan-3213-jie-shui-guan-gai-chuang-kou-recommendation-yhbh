from dataclasses import asdict
from .allocation import water_plan


def prepare(proposal):
    serialized = asdict(proposal)
    serialized.update(id=f'{proposal.id}/{proposal.liters}', starts_at=proposal.starts_at.isoformat(),
                      ends_at=proposal.ends_at.isoformat())
    return serialized


def run(case, prior):
    ticket = prior['zone_ticket']
    probes = prior['probe_watermark']['observed']
    advisories = prior['soil_casebook']['recommendations']
    windows = prior['watering_bans']['windows']
    demands, candidates, below, rejections = water_plan(ticket, probes, advisories, windows)
    return {'demands': [asdict(demands[key]) for key in sorted(demands)],
            'below_cycle': below,
            'rejected_windows': rejections,
            'candidates': [prepare(candidate) for candidate in candidates]}
