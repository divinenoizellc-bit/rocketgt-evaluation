"""Causal pre-open team ratings and the fair-total features."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def add_ratings(g: pd.DataFrame) -> pd.DataFrame:
    """Causal EWMA team ratings by sport/period; a game on date D sees only games < D."""
    out = []
    for (sport, period), sg in g.groupby(["sport", "period_key"], sort=False):
        sg = sg.sort_values(["date", "event_id"]).copy()
        teams, last, league, rows = {}, {}, None, []
        for date, day in sg.groupby("date", sort=False):
            for r in day.itertuples():
                sh, sa = teams.get(r.home), teams.get(r.away)
                if sh is None or sa is None or league is None:
                    continue
                fair = (sh["f"] + sa["a"] + sa["f"] + sh["a"]) / 2.0
                rh = (date - last.get(r.home, date)).days
                ra = (date - last.get(r.away, date)).days
                rows.append({
                    "event_id": r.event_id, "period_key": r.period_key,
                    "fair": fair, "gap": fair - r.open_line,
                    "rest_h": rh, "rest_a": ra,
                    "b2b_h": 1 if rh <= 1 else 0, "b2b_a": 1 if ra <= 1 else 0,
                    "month": date.month,
                })
            for r in day.itertuples():
                hs, az = float(r.hs), float(r.as_)
                total = hs + az
                lg = total / 2.0 if league is None else C.CARRY * league + (1 - C.CARRY) * (total / 2.0)
                league = lg
                for team, scored, allowed in ((r.home, hs, az), (r.away, az, hs)):
                    s = teams.setdefault(team, {"f": lg, "a": lg, "n": 0})
                    w = max(C.ALPHA, 1.0 / (s["n"] + 2))
                    s["f"] += w * (scored - s["f"])
                    s["a"] += w * (allowed - s["a"])
                    s["n"] += 1
                    last[team] = date
        if rows:
            out.append(pd.DataFrame(rows))
    if not out:
        return pd.DataFrame(columns=["event_id", "period_key", "fair", "gap", "rest_h", "rest_a",
                                     "b2b_h", "b2b_a", "month"])
    return pd.concat(out, ignore_index=True)


def build_features(g: pd.DataFrame) -> pd.DataFrame:
    r = add_ratings(g)
    d = g.merge(r, on=["event_id", "period_key"], how="inner")
    d["target"] = d["close_line"] - d["open_line"]
    d["y_over"] = np.where(d["actual"] > d["close_line"], 1.0,
                           np.where(d["actual"] < d["close_line"], 0.0, np.nan))
    for c in C.FEATURES:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=C.FEATURES + ["target", "actual", "p_book_close"]).reset_index(drop=True)
    return d
