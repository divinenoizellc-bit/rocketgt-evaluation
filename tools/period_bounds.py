"""Shared period-range plausibility bounds for Sports RocketGT.

The audit found 221 open / 351 close quote rows outside hard bounds and no
screen anywhere in the pipelines. These bounds are deliberately wide enough to
admit every legitimate line seen in the retained data; they exist to reject
full-game numbers that leaked into a period column.

Usage:
    from period_bounds import in_bounds, BOUNDS
    in_bounds("cbb", "h1", 142.0)  # False
"""
from __future__ import annotations

BOUNDS: dict[str, dict[str, tuple[float, float]]] = {
    "nba": {
        "fg": (120.0, 300.0), "h1": (70.0, 150.0), "h2": (70.0, 160.0),
        "q1": (20.0, 90.0), "q2": (20.0, 90.0), "q3": (20.0, 90.0), "q4": (20.0, 90.0),
    },
    "nhl": {
        "fg": (3.5, 12.0), "p1": (0.5, 10.0), "p2": (0.5, 10.0), "p3": (0.5, 10.0),
    },
    "nfl": {
        "fg": (20.0, 80.0), "h1": (10.0, 45.0), "h2": (10.0, 55.0),
        "q1": (3.0, 30.0), "q2": (3.0, 30.0), "q3": (3.0, 30.0), "q4": (3.0, 30.0),
    },
    "ncaab": {
        "fg": (80.0, 220.0), "h1": (35.0, 100.0), "h2": (40.0, 115.0),
    },
    "ncaaf": {
        "fg": (15.0, 100.0), "h1": (10.0, 60.0), "h2": (10.0, 60.0),
        "q1": (3.0, 30.0), "q2": (3.0, 30.0), "q3": (3.0, 30.0), "q4": (3.0, 30.0),
    },
    "mlb": {
        "fg": (1.0, 25.0), "f5": (1.0, 15.0), "inning_1": (0.0, 5.0),
    },
}

ALIASES = {"cbb": "ncaab", "cfb": "ncaaf", "ncaab": "ncaab", "ncaaf": "ncaaf"}


def _sport(sport: str) -> str:
    return ALIASES.get(sport.lower(), sport.lower())


def bounds_for(sport: str, period: str):
    return BOUNDS.get(_sport(sport), {}).get(period)


def in_bounds(sport: str, period: str, line: float) -> bool:
    """True when the line is plausible for that sport/period (unknown period -> True)."""
    try:
        line = float(line)
    except (TypeError, ValueError):
        return False
    b = bounds_for(sport, period)
    if b is None:
        return True
    return b[0] <= line <= b[1]
