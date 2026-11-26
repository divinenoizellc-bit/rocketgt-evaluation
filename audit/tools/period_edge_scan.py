"""Period-market bias scan (H1/P1/Q1/F5) with walk-forward season checks.

Discovery only: reports which sport/period/season cells show a persistent
actual-vs-open-line bias, then simulates betting that side at the opener and
measures CLV vs the closing consensus. No test-season fitting.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute" / "edge_hunt"
OUT.mkdir(parents=True, exist_ok=True)
SRC = ROOT / "Game Results" / "output"
sys.path.insert(0, str(ROOT / "tools"))
from period_bounds import in_bounds  # noqa: E402

SPORT_NAME = {"nba": "NBA", "nhl": "NHL", "nfl": "NFL", "ncaab": "CBB", "ncaaf": "CFB", "mlb": "MLB"}
SD = {"NBA": 10.0, "NHL": 1.6, "NFL": 7.0, "CBB": 10.0, "CFB": 10.0, "MLB": 3.0}
PERIODS = {"1st_half": "h1", "2nd_half": "h2", "p1": "p1", "p2": "p2", "p3": "p3",
           "q1": "q1", "q2": "q2", "q3": "q3", "q4": "q4", "inning_5": "f5"}


def american_to_decimal(a):
    a = pd.to_numeric(a, errors="coerce")
    return np.where(a > 0, 1 + a / 100.0, np.where(a < 0, 1 + 100.0 / a.abs(), np.nan))


def load():
    frames = []
    for f in sorted(SRC.glob("*_totals.csv")):
        d = pd.read_csv(f, low_memory=False,
                        usecols=["sport", "date_et", "event_id", "period", "book", "open_total",
                                 "open_over_price", "open_under_price", "close_total",
                                 "close_over_price", "close_under_price", "total_score", "season_id"])
        d = d[d["period"].astype(str).isin(PERIODS)].copy()
        d["period_c"] = d["period"].astype(str).map(PERIODS)
        d["sport_name"] = d["sport"].astype(str).str.lower().map(SPORT_NAME)
        d["date"] = pd.to_datetime(d["date_et"], errors="coerce")
        d["open_dec_o"] = american_to_decimal(d["open_over_price"])
        d["open_dec_u"] = american_to_decimal(d["open_under_price"])
        d["close_dec_o"] = american_to_decimal(d["close_over_price"])
        d["close_dec_u"] = american_to_decimal(d["close_under_price"])
        d["actual"] = pd.to_numeric(d["total_score"], errors="coerce")
        frames.append(d)
    d = pd.concat(frames, ignore_index=True).dropna(subset=["date", "actual", "open_total", "close_total",
                                                           "open_dec_o", "open_dec_u", "close_dec_o", "close_dec_u"])
    d = d.sort_values("date").drop_duplicates(["event_id", "period", "book"], keep="first")
    # plausible-line screen
    mask = [in_bounds(s.lower(), p, l) for s, p, l in zip(d["sport_name"], d["period_c"], d["open_total"])]
    d = d[np.array(mask, bool)]
    return d


def consensus(d):
    g = d.groupby(["event_id", "period_c"]).agg(
        date=("date", "first"), sport=("sport_name", "first"), season=("season_id", "first"),
        open_line=("open_total", "median"), close_line=("close_total", "median"),
        open_over=("open_dec_o", "median"), open_under=("open_dec_u", "median"),
        close_over=("close_dec_o", "median"), close_under=("close_dec_u", "median"),
        actual=("actual", "first"), n_books=("book", "nunique"),
    ).reset_index()
    return g


def clv(side, dec, close_line, open_line, close_over, close_under, sd):
    ia, ib = 1 / close_over, 1 / close_under
    po = ia / (ia + ib)
    po = min(max(po, 1e-6), 1 - 1e-6)
    p = stats.norm.cdf(stats.norm.ppf(po) + (close_line - open_line) / sd)
    return (p if side == "over" else 1 - p) - 1 / dec


def cluster_ci(v, dates, B=1000, seed=20261112):
    f = pd.DataFrame({"v": np.asarray(v, float), "d": np.asarray(dates)}).dropna()
    if f.empty:
        return {"n": 0, "mean": None, "ci": [None, None]}
    a = f.groupby("d")["v"].agg(["sum", "count"])
    s, c = a["sum"].to_numpy(), a["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(s), (B, len(s)))
    m = s[idx].sum(axis=1) / c[idx].sum(axis=1)
    return {"n": int(len(f)), "mean": float(f.v.mean()),
            "ci": [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]}


def scan(g):
    out = {}
    for (sport, period), sg in g.groupby(["sport", "period_c"]):
        seasons = sorted(sg["season"].astype(str).unique(), key=lambda s: sg[sg["season"].astype(str) == s].date.min())
        rows = {}
        for s in seasons:
            x = sg[sg["season"].astype(str) == s]
            if len(x) < 50:
                continue
            resid = x["actual"] - x["open_line"]
            t = float(resid.mean() / (resid.std(ddof=1) / np.sqrt(len(resid))))
            rows[s] = {"n": int(len(x)), "mean_resid": float(resid.mean()), "t": t,
                       "p_two": float(2 * (1 - stats.norm.cdf(abs(t))))}
        if len(rows) < 3:
            continue
        # walk-forward side: choose from prior seasons only
        parts = []
        for i, s in enumerate(seasons):
            if i < 2 or s not in rows:
                continue
            prior = [rows[p]["mean_resid"] for p in seasons[:i] if p in rows]
            if len(prior) < 2:
                continue
            side = "over" if float(np.mean(prior)) > 0 else "under"
            x = sg[sg["season"].astype(str) == s].copy()
            x["side"] = side
            x["dec"] = np.where(side == "over", x.open_over, x.open_under)
            x = x[x.dec >= 1.80]
            if x.empty:
                continue
            sign = 1 if side == "over" else -1
            res = np.sign((x.actual - x.open_line) * sign)
            x["pnl"] = np.where(res > 0, x.dec - 1, np.where(res < 0, -1.0, 0.0))
            x["clv"] = [clv(side, dec, cl, ol, co, cu, SD[sport]) for dec, cl, ol, co, cu in
                        zip(x.dec, x.close_line, x.open_line, x.close_over, x.close_under)]
            parts.append(x)
        if not parts:
            continue
        o = pd.concat(parts, ignore_index=True)
        st = cluster_ci(o.pnl, o.date.dt.date); cv = cluster_ci(o.clv, o.date.dt.date)
        by_season = {str(s): {"n": int(len(x)), "roi": float(x.pnl.mean()), "clv": float(x.clv.mean()),
                              "side": str(x.side.iloc[0])}
                     for s, x in o.groupby("season")}
        vals = [v["mean_resid"] for v in rows.values()]
        out[f"{sport}/{period}"] = {
            "seasons": rows, "same_sign_seasons": int(max(sum(v > 0 for v in vals), sum(v < 0 for v in vals))),
            "n_seasons": len(vals), "mean_resid": float(np.mean(vals)),
            "oos_n": int(len(o)), "oos_roi": st["mean"], "oos_roi_ci": st["ci"],
            "oos_clv": cv["mean"], "oos_clv_ci": cv["ci"],
            "share_clv_positive": float((o.clv > 0).mean()), "by_season": by_season,
        }
    return out


def main():
    d = load(); g = consensus(d)
    print("period events", len(g), "by sport", g.sport.value_counts().to_dict(), flush=True)
    res = scan(g)
    (OUT / "period_summary.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    rows = []
    for k, v in res.items():
        rows.append((k, v["n_seasons"], v["same_sign_seasons"], round(v["mean_resid"], 3),
                     round(v["oos_clv"] * 100, 2), [round(x * 100, 2) for x in v["oos_clv_ci"]],
                     round(v["oos_roi"] * 100, 2), "wf", v["oos_n"]))
    for r in sorted(rows, key=lambda z: -(z[4] or -99))[:30]:
        print(r, flush=True)
    print("wrote", OUT / "period_summary.json", flush=True)


if __name__ == "__main__":
    main()
