from datetime import datetime
import pytest
from water_calendar.water_budget.allocation import demand, proposal, water_plan


ZONE = {'name': '北花境', 'target_pct': 30, 'root_depth_mm': 100, 'efficiency': .8, 'area_m2': 40}
READING = {'zone': '北花境', 'pct': 20, 'rain_mm': 2, 'confidence': .9}
WINDOW = {'zone': '北花境', 'outlet': 'N2', 'available_minutes': 30, 'liters_min': 10,
          'opens_at': '2026-11-29T06:30:00+08:00', 'closes_at': '2026-11-29T07:00:00+08:00',
          'crew_walk_min': 5}


def test_water_depth_liter_equivalence_with_rain_and_efficiency():
    got = demand(ZONE, READING, 12)
    assert got.effective_rain_mm == 1.3
    assert got.deficit_mm == pytest.approx(8.7)
    assert got.requested_liters == 434


def test_wet_ground_creates_no_water_demand():
    got = demand(ZONE, READING | {'pct': 32}, 12)
    assert got.requested_liters == 0
    assert got.deficit_mm == 0


def test_round_down_to_valve_ticks_without_overspending():
    got = proposal(WINDOW, demand(ZONE, READING, 8), 193, 20, 300)
    assert got.liters == 190
    elapsed = got.ends_at - datetime.fromisoformat(WINDOW['opens_at'])
    assert elapsed.total_seconds() == 19 * 60


def test_cycle_minimum_is_hard_cutover():
    assert proposal(WINDOW, demand(ZONE, READING, 8), 19, 20, 300) is None
    assert proposal(WINDOW, demand(ZONE, READING, 8), 20, 20, 300).liters == 20


def test_crew_window_reduces_liters_before_rounding():
    got = proposal(WINDOW | {'available_minutes': 12}, demand(ZONE, READING, 8), 350, 20, 300)
    assert got.liters == 120


def test_missing_probe_yields_no_tentative_plan():
    card = {'zones': [ZONE], 'budget_liters': 350, 'min_cycle_liters': 20}
    known, offers, below = water_plan(card, [], [{'zone': '北花境', 'supported_mm': 8}], [WINDOW])
    assert (known, offers, below) == ({}, [], [])
