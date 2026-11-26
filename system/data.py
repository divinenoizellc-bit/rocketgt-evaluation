"""Data loading, cleaning, plausibility gates and consensus construction."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from period_bounds import in_bounds  # noqa: E402

from . import config as C

USECOLS = [
    "sport", "date_et", "event_id", "period", "book",
    "open_total", "open_over_price", "open_under_price",
    "close_total", "close_over_price", "close_under_price",
    "away_team", "home_team", "away_score", "home_score", "total_score", "season_id",
]


def _american(a):
    a = pd.to_numeric(a, errors="coerce")
    return np.where(a > 0, 1 + a / 100.0, np.where(a < 0, 1 + 100.0 / a.abs(), np.nan))


def load(sports=None, period_map=None) -> pd.DataFrame:
    """Load and clean the retained all-sports totals rows.

    Applies the E1 plausibility gate, the NHL shootout settlement correction,
    deduplicates event/period/book and converts prices to decimal.
    """
    sports = sports or list(C.SPORTS)
    period_map = period_map or C.PERIOD_MAP
    d = pd.read_csv(C.DATA, usecols=USECOLS, low_memory=False)
    d = d[d["sport"].isin(sports)].copy()
    d["date"] = pd.to_datetime(d["date_et"], errors="coerce")
    d["period_key"] = d["period"].astype(str).map(period_map)
    d = d.dropna(subset=["date", "period_key", "total_score"])
    d["actual"] = pd.to_numeric(d["total_score"], errors="coerce")
    # NHL market settlement excludes the shootout tally.
    so = d[(d["sport"] == "NHL") & (d["period"] == "shootout")].groupby("event_id")["total_score"].sum()
    if len(so):
        mask = (d["sport"] == "NHL") & d["period_key"].eq("fg")
        d.loc[mask, "actual"] = d.loc[mask, "actual"] - d.loc[mask, "event_id"].map(so).fillna(0)
    d = d.dropna(subset=["open_total", "close_total", "actual"])
    d["open_dec_o"] = _american(d["open_over_price"])
    d["open_dec_u"] = _american(d["open_under_price"])
    d["close_dec_o"] = _american(d["close_over_price"])
    d["close_dec_u"] = _american(d["close_under_price"])
    # Plausibility gate: map period key to the bounds key (f5 stays f5).
    ok = [in_bounds(C.SPORT_KEYS.get(s, s.lower()), p, float(l))
          for s, p, l in zip(d["sport"], d["period_key"], d["open_total"])]
    d = d[np.array(ok, bool)]
    d = d.dropna(subset=["open_dec_o", "open_dec_u", "close_dec_o", "close_dec_u"])
    d = d.sort_values("date").drop_duplicates(["event_id", "period_key", "book"], keep="first")
    return d


def consensus(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby(["event_id", "period_key"], as_index=False).agg(
        date=("date", "first"), sport=("sport", "first"), season=("season_id", "first"),
        home=("home_team", "first"), away=("away_team", "first"),
        actual=("actual", "first"), hs=("home_score", "first"), as_=("away_score", "first"),
        open_line=("open_total", "median"), close_line=("close_total", "median"),
        open_over=("open_dec_o", "median"), open_under=("open_dec_u", "median"),
        close_over=("close_dec_o", "median"), close_under=("close_dec_u", "median"),
        disp=("open_total", "std"), n_books=("book", "nunique"),
    )
    g["disp"] = g["disp"].fillna(0.0)
    g["n_books"] = g["n_books"].fillna(1)
    g["hold"] = 1.0 / g["open_over"] + 1.0 / g["open_under"] - 1.0
    g["p_book_close"] = (1.0 / g["close_over"]) / (1.0 / g["close_over"] + 1.0 / g["close_under"])
    g = g.dropna(subset=["open_line", "close_line", "open_over", "open_under", "close_over", "close_under",
                         "actual", "hs", "as_", "p_book_close"])
    return g.sort_values(["sport", "period_key", "date", "event_id"]).reset_index(drop=True)


def quick_filter(g: pd.DataFrame, n_seasons: int = 4) -> pd.DataFrame:
    """Keep the most recent n seasons per sport/period for smoke runs."""
    out = []
    for (_, _), sg in g.groupby(["sport", "period_key"]):
        seasons = sorted(sg["season"].astype(str).unique(),
                         key=lambda s: sg[sg["season"].astype(str) == s]["date"].min())
        out.append(sg[sg["season"].astype(str).isin(seasons[-n_seasons:])])
    return pd.concat(out, ignore_index=True) if out else g
