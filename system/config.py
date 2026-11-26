"""Unified six-sport configuration for the Sports RocketGT system."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
DATA = ROOT / "Game Results" / "output" / "all_totals.csv"
OUT = ROOT / "system" / "results"
CACHE = ROOT / "system" / "cache"
OUT.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

SPORT_KEYS = {"NBA": "nba", "NHL": "nhl", "NFL": "nfl", "NCAAB": "ncaab", "NCAAF": "ncaaf", "MLB": "mlb"}
SPORT_SHORT = {"NBA": "NBA", "NHL": "NHL", "NFL": "NFL", "NCAAB": "CBB", "NCAAF": "CFB", "MLB": "MLB"}

PERIOD_MAP = {
    "full_game": "fg", "1st_half": "h1", "2nd_half": "h2",
    "p1": "p1", "p2": "p2", "p3": "p3",
    "q1": "q1", "q2": "q2", "q3": "q3", "q4": "q4",
    "inning_5": "f5",
}

# (period, sigma used for the CLV probability shift and the threshold scale)
SPORTS = {
    "NBA": {"primary": "fg", "periods": [("fg", 18.6), ("h1", 10.0)]},
    "NHL": {"primary": "fg", "periods": [("fg", 2.34), ("p1", 1.60), ("p2", 1.70), ("p3", 1.70)]},
    "NFL": {"primary": "fg", "periods": [("fg", 13.5), ("h1", 7.0), ("q1", 3.5)]},
    "NCAAB": {"primary": "fg", "periods": [("fg", 12.0), ("h1", 10.0)]},
    "NCAAF": {"primary": "fg", "periods": [("fg", 14.0), ("h1", 10.0), ("q1", 7.0)]},
    "MLB": {"primary": "fg", "periods": [("fg", 4.5), ("f5", 3.0)]},
}

FEATURES = ["gap", "open_line", "rest_h", "rest_a", "b2b_h", "b2b_a", "month", "hold", "disp", "n_books"]
THRESHOLD_SD = 0.107  # 0.25 goals / 2.34 NHL sigma; the validated conviction point
THRESHOLDS_SD = [0.05, 0.08, 0.107, 0.13]
MIN_DECIMAL = 1.80
MIN_N = 100
ALPHA = 0.05
CARRY = 0.995


def periods_for(sport: str, mode: str = "primary"):
    rows = SPORTS[sport]["periods"]
    if mode == "primary":
        return [SPORTS[sport]["primary"]]
    return [p for p, _ in rows]


def sigma_for(sport: str, period: str) -> float:
    for p, sd in SPORTS[sport]["periods"]:
        if p == period:
            return sd
    return 10.0
