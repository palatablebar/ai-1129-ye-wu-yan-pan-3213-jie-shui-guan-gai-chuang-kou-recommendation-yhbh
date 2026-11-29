from dataclasses import asdict
from datetime import datetime
from .neighbors import advise, load_record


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
    comparisons = [advise(records, zone, readings[zone['name']], cutoff) for zone in ticket['zones']
                   if zone['name'] in readings]
    return {'recommendations': [asdict(item) for item in comparisons], 'bad_records': bad_records}
