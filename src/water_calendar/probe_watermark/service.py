from dataclasses import asdict
from datetime import datetime
from .watermark import combine, parse_gauge, parse_probe


def run(case, prior):
    ticket = prior['zone_ticket']
    cutoff = datetime.fromisoformat(ticket['as_of'])
    zones = {zone['name'] for zone in ticket['zones']}
    probes, gauges, invalid = [], [], []
    for key, parser, target in (('probes', parse_probe, probes), ('gauge', parse_gauge, gauges)):
        for index, row in enumerate(case.get(key, [])):
            try:
                target.append(parser(row))
            except (ValueError, KeyError, TypeError) as exc:
                invalid.append({'table': key, 'record': index, 'reason': str(exc)})
    observed = combine(probes, gauges, cutoff, zones)
    return {'observed': [asdict(item) for item in observed], 'invalid': invalid,
            'missing_zones': sorted(zones - {item.zone for item in observed})}
