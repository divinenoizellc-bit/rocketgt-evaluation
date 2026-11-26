"""Edge hunt on the retained totals history (walk-forward, pre-open features only).

H1  Opening totals are biased predictors of the closing line: a model using only
    pre-open information predicts close-open movement; bet the opener in that direction.
H2  Cross-book stale openers: a book whose open line is far from the cross-book
    consensus is offering a stale number; bet the favorable side there.
H3  Simple opening-line bias: mean (actual - open line) by sport/season.

No test-season data is used in fitting. Outputs: audit/recompute/edge_hunt/*.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute" / "edge_hunt"
OUT.mkdir(parents=True, exist_ok=True)
SRC = ROOT / "Game Results" / "output"

SPORT_NAME = {"nba": "NBA", "nhl": "NHL", "nfl": "NFL", "ncaab": "CBB", "ncaaf": "CFB", "mlb": "MLB"}
SD = {"NBA": 18.6, "NHL": 2.34, "NFL": 13.5, "CBB": 12.0, "CFB": 14.0, "MLB": 4.5}
ALPHA = 0.05


def american_to_decimal(a):
    a = pd.to_numeric(a, errors="coerce")
    return np.where(a > 0, 1 + a / 100.0, np.where(a < 0, 1 + 100.0 / a.abs(), np.nan))


def load_rows():
    frames = []
    for f in sorted(SRC.glob("*_totals.csv")):
        d = pd.read_csv(
            f, low_memory=False,
            usecols=["sport", "date_et", "event_id", "period", "book", "open_total", "open_over_price",
                     "open_under_price", "close_total", "close_over_price", "close_under_price",
                     "home_team", "away_team", "away_score", "home_score", "total_score", "season_id"],
        )
        d = d[d["period"].astype(str).eq("full_game")].copy()
        d = d[d["total_score"].notna() & d["open_total"].notna() & d["close_total"].notna()]
        d["sport_name"] = d["sport"].astype(str).str.lower().map(SPORT_NAME)
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d["date"] = pd.to_datetime(d["date_et"], errors="coerce")
    d = d.dropna(subset=["date", "home_team", "away_team"])
    d["event_id"] = d["event_id"].astype(str)
    d["open_dec_o"] = american_to_decimal(d["open_over_price"])
    d["open_dec_u"] = american_to_decimal(d["open_under_price"])
    d["close_dec_o"] = american_to_decimal(d["close_over_price"])
    d["close_dec_u"] = american_to_decimal(d["close_under_price"])
    d["actual"] = pd.to_numeric(d["total_score"], errors="coerce")
    # NHL: market totals exclude the shootout tally.
    if (d["sport_name"] == "NHL").any():
        so = pd.read_csv(SRC / "nhl_totals.csv", low_memory=False,
                         usecols=["event_id", "period", "total_score"])
        so = so[so["period"].astype(str).eq("shootout")].groupby("event_id")["total_score"].sum()
        mask = d["sport_name"].eq("NHL")
        d.loc[mask, "actual"] = d.loc[mask, "actual"] - d.loc[mask, "event_id"].map(so).fillna(0)
    d = d.dropna(subset=["open_dec_o", "open_dec_u", "close_dec_o", "close_dec_u"])
    d = d.sort_values("date").drop_duplicates(["event_id", "book"], keep="first")
    return d


def consensus(d):
    g = d.groupby("event_id").agg(
        date=("date", "first"), sport=("sport_name", "first"), season=("season_id", "first"),
        home=("home_team", "first"), away=("away_team", "first"), actual=("actual", "first"),
        hs=("home_score", "first"), as_=("away_score", "first"),
        open_line=("open_total", "median"), close_line=("close_total", "median"),
        open_over=("open_dec_o", "median"), open_under=("open_dec_u", "median"),
        close_over=("close_dec_o", "median"), close_under=("close_dec_u", "median"),
        disp=("open_total", "std"), n_books=("book", "nunique"),
    ).reset_index()
    g["disp"] = g["disp"].fillna(0)
    g["hold"] = 1.0 / g["open_over"] + 1.0 / g["open_under"] - 1.0
    g = g.dropna(subset=["open_line", "close_line", "open_over", "open_under", "close_over", "close_under",
                         "actual", "hs", "as_"])
    return g.sort_values(["sport", "date", "event_id"]).reset_index(drop=True)


def add_ratings(sg):
    """Causal EWMA team ratings; a game on date D uses only games dated < D."""
    teams, league, last, rows = {}, None, {}, []
    for date, day in sg.groupby("date", sort=False):
        for r in day.itertuples():
            sh, sa = teams.get(r.home), teams.get(r.away)
            if sh is None or sa is None or league is None:
                continue
            fair = (sh["f"] + sa["a"] + sa["f"] + sh["a"]) / 2.0
            rh = (date - last.get(r.home, date)).days
            ra = (date - last.get(r.away, date)).days
            rows.append({"event_id": r.event_id, "fair": fair, "gap": fair - r.open_line,
                         "rest_h": rh, "rest_a": ra,
                         "b2b_h": 1 if rh <= 1 else 0, "b2b_a": 1 if ra <= 1 else 0,
                         "month": date.month})
        for r in day.itertuples():
            hs, az = float(r.hs), float(r.as_)
            total = hs + az
            lg = total / 2.0 if league is None else 0.995 * league + 0.005 * (total / 2.0)
            league = lg
            for team, scored, allowed in ((r.home, hs, az), (r.away, az, hs)):
                s = teams.setdefault(team, {"f": lg, "a": lg, "n": 0})
                w = max(ALPHA, 1.0 / (s["n"] + 2))
                s["f"] += w * (scored - s["f"])
                s["a"] += w * (allowed - s["a"])
                s["n"] += 1
                last[team] = date
    return pd.DataFrame(rows)


def cluster_ci(values, dates, B=1200, seed=20261112):
    frame = pd.DataFrame({"v": np.asarray(values, float), "d": np.asarray(dates)}).dropna()
    if frame.empty:
        return {"n": 0, "mean": None, "ci": [None, None], "p_le_0": None}
    agg = frame.groupby("d")["v"].agg(["sum", "count"])
    s, c = agg["sum"].to_numpy(), agg["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(s), (B, len(s)))
    means = s[idx].sum(axis=1) / c[idx].sum(axis=1)
    return {"n": int(len(frame)), "mean": float(frame.v.mean()),
            "ci": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
            "p_le_0": float((means <= 0).mean())}


def clv_prob(side, pick_dec, close_line, pick_line, close_over, close_under, sd):
    ia, ib = 1.0 / close_over, 1.0 / close_under
    p_over = ia / (ia + ib)
    p_over = min(max(p_over, 1e-6), 1 - 1e-6)
    p = stats.norm.cdf(stats.norm.ppf(p_over) + (close_line - pick_line) / sd)
    return (p if side == "over" else 1 - p) - 1.0 / pick_dec


def fit_predict(Xtr, ytr, Xte):
    mu = Xtr.mean(axis=0); sd = Xtr.std(axis=0)
    sd[sd == 0] = 1.0
    A = np.c_[np.ones(len(Xtr)), (Xtr - mu) / sd]
    B = np.c_[np.ones(len(Xte)), (Xte - mu) / sd]
    coef, *_ = np.linalg.lstsq(A, ytr, rcond=None)
    return B @ coef, coef


def eval_strategy(df, pred, threshold=0.25):
    d = df.copy(); d["pred"] = pred
    d = d[(d["pred"].abs() >= threshold) & (d["open_over"] >= 1.80)]
    d["side"] = np.where(d["pred"] > 0, "over", "under")
    d["pick_dec"] = np.where(d["side"] == "over", d["open_over"], d["open_under"])
    d = d[d["pick_dec"] >= 1.80]
    if d.empty:
        return {"n": 0}
    sign = np.where(d["side"] == "over", 1, -1)
    res = np.sign((d["actual"] - d["open_line"]) * sign)
    d["pnl"] = np.where(res > 0, d["pick_dec"] - 1, np.where(res < 0, -1.0, 0.0))
    d["clv"] = [clv_prob(s, dec, cl, pl, co, cu, SD[sport])
                for s, dec, cl, pl, co, cu, sport in
                zip(d["side"], d["pick_dec"], d["close_line"], d["open_line"],
                    d["close_over"], d["close_under"], d["sport"])]
    out = {}
    for s, g in d.groupby("season"):
        out[str(s)] = {"n": int(len(g)),
                       "roi": cluster_ci(g["pnl"], g["date"].dt.date)["mean"],
                       "clv": cluster_ci(g["clv"], g["date"].dt.date)["mean"]}
    st = cluster_ci(d["pnl"], d["date"].dt.date); cv = cluster_ci(d["clv"], d["date"].dt.date)
    return {"n": int(len(d)), "roi": st["mean"], "roi_ci": st["ci"], "clv": cv["mean"], "clv_ci": cv["ci"],
            "p_roi_le_0": st["p_le_0"], "p_clv_le_0": cv["p_le_0"],
            "hit": float((d["pnl"] > 0).sum() / max(1, (d["pnl"] != 0).sum())),
            "share_clv_positive": float((d["clv"] > 0).mean()), "by_season": out}


def movement_hunt(g):
    out = {}
    for sport, sg in g.groupby("sport"):
        sg = sg.merge(add_ratings(sg), on="event_id", how="inner")
        sg["target"] = sg["close_line"] - sg["open_line"]
        seasons = sorted(sg["season"].astype(str).unique(),
                         key=lambda s: sg[sg["season"].astype(str) == s].date.min())
        pieces = []
        for i, s in enumerate(seasons):
            if i < 2:
                continue
            tr = sg[sg["season"].astype(str).isin(seasons[:i])]
            te = sg[sg["season"].astype(str) == s].copy()
            if len(tr) < 200 or len(te) < 30:
                continue
            feats = ["gap", "open_line", "rest_h", "rest_a", "b2b_h", "b2b_a", "month", "hold", "disp", "n_books"]
            te["pred"], coef = fit_predict(tr[feats].to_numpy(float), tr["target"].to_numpy(float),
                                           te[feats].to_numpy(float))
            pieces.append(te)
        if not pieces:
            out[sport] = {"note": "not enough seasons"}
            continue
        oos = pd.concat(pieces, ignore_index=True)
        oos.to_csv(OUT / f"oos_{sport}.csv", index=False)
        moved = oos[oos["target"].abs() > 1e-9]
        out[sport] = {
            "n_oos": int(len(oos)),
            "sign_accuracy": float((np.sign(moved["pred"]) == np.sign(moved["target"])).mean()) if len(moved) else None,
            "mae_model": float((oos["pred"] - oos["target"]).abs().mean()),
            "mae_naive": float(oos["target"].abs().mean()),
            "mean_target": float(oos["target"].mean()),
            "strategy_t0.25": eval_strategy(oos, oos["pred"].to_numpy(), 0.25),
            "strategy_t0.50": eval_strategy(oos, oos["pred"].to_numpy(), 0.50),
            "strategy_t0.75": eval_strategy(oos, oos["pred"].to_numpy(), 0.75),
            "gap_rule_t0.50": eval_strategy(oos, oos["gap"].to_numpy(), 0.50),
            "gap_rule_t1.00": eval_strategy(oos, oos["gap"].to_numpy(), 1.00),
            "coef": {k: float(v) for k, v in zip(feats, coef[1:])},
        }
        print(f"[H1] {sport}: oos={len(oos)} sign_acc={out[sport]['sign_accuracy']:.3f} "
              f"t.25 n={out[sport]['strategy_t0.25'].get('n')} clv={out[sport]['strategy_t0.25'].get('clv')}")
    return out


def stale_hunt(d):
    med = d.groupby("event_id")["open_total"].median().rename("median_line")
    x = d.merge(med, on="event_id", how="left")
    x["dev"] = x["open_total"] - x["median_line"]
    x = x[x["dev"].abs() >= 1.0].copy()
    x["side"] = np.where(x["dev"] > 0, "under", "over")
    x["pick_dec"] = np.where(x["side"] == "over", x["open_dec_o"], x["open_dec_u"])
    x = x[x["pick_dec"] >= 1.80]
    sign = np.where(x["side"] == "over", 1, -1)
    res = np.sign((x["actual"] - x["open_total"]) * sign)
    x["pnl"] = np.where(res > 0, x["pick_dec"] - 1, np.where(res < 0, -1.0, 0.0))
    close = d.groupby("event_id").agg(close_line=("close_total", "median"),
                                      close_over=("close_dec_o", "median"),
                                      close_under=("close_dec_u", "median")).reset_index()
    x = x.merge(close, on="event_id", how="left", suffixes=("", "_c"))
    x["clv"] = [clv_prob(s, dec, cl, pl, co, cu, SD[sport])
                for s, dec, cl, pl, co, cu, sport in
                zip(x["side"], x["pick_dec"], x["close_line"], x["open_total"],
                    x["close_over"], x["close_under"], x["sport_name"])]
    out = {}
    for (sport, book), g in x.groupby(["sport_name", "book"]):
        if len(g) < 100:
            continue
        st = cluster_ci(g["pnl"], g["date"].dt.date); cv = cluster_ci(g["clv"], g["date"].dt.date)
        out[f"{sport}/{book}"] = {"n": int(len(g)), "roi": st["mean"], "roi_ci": st["ci"],
                                  "clv": cv["mean"], "clv_ci": cv["ci"], "mean_dev": float(g["dev"].mean())}
    return out, x


def bias_hunt(g):
    out = {}
    for sport, sg in g.groupby("sport"):
        rows = {}
        for season, s in sg.groupby(sg["season"].astype(str)):
            resid = (s["actual"] - s["open_line"]).dropna()
            if len(resid) < 30:
                continue
            t = float(resid.mean() / (resid.std(ddof=1) / math.sqrt(len(resid))))
            rows[season] = {"n": int(len(resid)), "mean_resid": float(resid.mean()), "t": t,
                            "p_two": float(2 * (1 - stats.norm.cdf(abs(t))))}
        out[sport] = rows
    return out


def main():
    d = load_rows()
    g = consensus(d)
    print("events", len(g), "by sport", g.sport.value_counts().to_dict(), flush=True)
    res = {"generated_utc": pd.Timestamp.now("UTC").isoformat(),
           "method": "walk-forward by season; features available at the open only",
           "events": int(len(g))}
    res["H1_movement"] = movement_hunt(g)
    res["H2_stale"], stale_rows = stale_hunt(d)
    stale_rows.to_csv(OUT / "stale_rows.csv", index=False)
    res["H3_open_bias"] = bias_hunt(g)
    (OUT / "summary.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str)[:5000], flush=True)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
