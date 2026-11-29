from collections import defaultdict
from datetime import datetime, timedelta
from .contracts import Job, MAX_SEARCH_JOBS, State


def from_candidate(row):
    attributes = {**row}
    for key in ('starts_at', 'ends_at'):
        attributes[key] = datetime.fromisoformat(attributes[key])
    return Job(**attributes)


def compatible(previous, current):
    if previous is None:
        return True
    transfer = 0 if previous.outlet == current.outlet else current.crew_walk_min
    return previous.ends_at + timedelta(minutes=transfer) <= current.starts_at


def tie_key(state):
    return -state.score, state.used, tuple(job.id for job in state.jobs)


def prune(states):
    best = {}
    for occupied, mark in states:
        last = mark.jobs[-1].id if mark.jobs else ''
        key = (occupied, last, mark.used)
        previous = best.get(key)
        if previous is None or tie_key(mark) < tie_key(previous):
            best[key] = mark
    return tuple((key[0], mark) for key, mark in best.items())


def select(candidates, budget):
    feasible = [job for job in candidates if 0 < job.liters <= budget and job.benefit > 0]
    ordered = sorted(feasible, key=lambda j: (-j.benefit, j.starts_at, j.id))[:MAX_SEARCH_JOBS]
    ordered.sort(key=lambda j: (j.starts_at, j.ends_at, j.id))
    states = ((frozenset(), State(0.0, 0, ())),)
    for job in ordered:
        extension = []
        for used_zones, state in states:
            if job.zone in used_zones or state.used + job.liters > budget:
                continue
            previous = state.jobs[-1] if state.jobs else None
            if compatible(previous, job):
                extension.append((used_zones | {job.zone}, State(
                    state.score + job.benefit, state.used + job.liters, (*state.jobs, job))))
        states = prune((*states, *extension))
    best = min((state for _, state in states), key=tie_key)
    return best, len(feasible) - len(ordered)


def alternatives(candidates, committed):
    choices = defaultdict(list)
    for item in candidates:
        if item.id not in committed:
            choices[item.zone].append(item)
    return {zone: sorted(rows, key=lambda j: (-j.benefit, j.starts_at, j.id))[0]
            for zone, rows in sorted(choices.items())}
