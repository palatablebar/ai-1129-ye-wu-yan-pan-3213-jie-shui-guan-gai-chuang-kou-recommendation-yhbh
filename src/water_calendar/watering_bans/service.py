from .intervals import gather, interval, load_closure, load_line


def serialize(line):
    return {'zone': line.zone, 'outlet': line.outlet, 'liters_min': line.liters_min,
            'crew_walk_min': line.crew_walk_min, 'opens_at': line.interval.opens_at.isoformat(),
            'closes_at': line.interval.closes_at.isoformat(), 'available_minutes': line.interval.minutes}


def run(case, prior):
    ticket = prior['zone_ticket']
    shift = interval(ticket)
    names = {zone['name'] for zone in ticket['zones']}
    lines = [load_line(row) for row in case.get('water_lines', [])]
    closures = [load_closure(row) for row in case.get('closures', [])]
    admitted, blocked = gather(lines, closures, shift, names, ticket['max_crew_walk_min'])
    admitted.sort(key=lambda line: (line.interval.opens_at, line.zone, line.outlet))
    return {'windows': [serialize(line) for line in admitted], 'blocked': blocked,
            'closure_count': len(closures)}
