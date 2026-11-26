"""Walk-forward backtests, CLV, Brier/Diebold-Mariano and edge status."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from . import config as C
from . import models as M


def clv_prob(side, dec, close_line, open_line, close_over, close_under, sd):
    ia, ib = 1.0 / close_over, 1.0 / close_under
    p_over = ia / (ia + ib)
    p_over = min(max(p_over, 1e-6), 1 - 1e-6)
    p = stats.norm.cdf(stats.norm.ppf(p_over) + (close_line - open_line) / sd)
    return (p if side == "over" else 1 - p) - 1.0 / dec


def cluster_ci(values, dates, B=1200, seed=20261112):
    f = pd.DataFrame({"v": np.asarray(values, float), "d": np.asarray(dates)}).dropna()
    if f.empty:
        return {"n": 0, "mean": None, "ci": [None, None], "p_le_0": None}
    a = f.groupby("d")["v"].agg(["sum", "count"])
    s, c = a["sum"].to_numpy(), a["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(s), (B, len(s)))
    m = s[idx].sum(axis=1) / c[idx].sum(axis=1)
    return {"n": int(len(f)), "mean": float(f.v.mean()),
            "ci": [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))],
            "p_le_0": float((m <= 0).mean())}


def eval_picks(df: pd.DataFrame, threshold: float, sd: float) -> dict:
    x = df[df["pred_move"].abs() >= threshold].copy()
    x["side"] = np.where(x["pred_move"] > 0, "over", "under")
    x["dec"] = np.where(x["side"] == "over", x["open_over"], x["open_under"])
    x = x[x["dec"] >= C.MIN_DECIMAL]
    if x.empty:
        return {"n": 0}
    sign = np.where(x["side"] == "over", 1, -1)
    res = np.sign((x["actual"] - x["open_line"]) * sign)
    x["pnl"] = np.where(res > 0, x["dec"] - 1, np.where(res < 0, -1.0, 0.0))
    x["clv"] = [clv_prob(s, dec, cl, ol, co, cu, sd)
                for s, dec, cl, ol, co, cu in zip(x["side"], x["dec"], x["close_line"], x["open_line"],
                                                  x["close_over"], x["close_under"])]
    st = cluster_ci(x["pnl"], x["date"].dt.date)
    cv = cluster_ci(x["clv"], x["date"].dt.date)
    by_season = {}
    for s, g in x.groupby("season"):
        by_season[str(s)] = {"n": int(len(g)), "roi": float(g["pnl"].mean()),
                             "clv": float(g["clv"].mean()),
                             "share_positive": float((g["clv"] > 0).mean())}
    return {
        "n": int(len(x)), "roi": st["mean"], "roi_ci": st["ci"], "p_roi_le_0": st["p_le_0"],
        "clv": cv["mean"], "clv_ci": cv["ci"], "p_clv_le_0": cv["p_le_0"],
        "hit": float((x["pnl"] > 0).sum() / max(1, (x["pnl"] != 0).sum())),
        "share_clv_positive": float((x["clv"] > 0).mean()),
        "mean_dec": float(x["dec"].mean()),
        "sides": {"over": int((x["side"] == "over").sum()), "under": int((x["side"] == "under").sum())},
        "by_season": by_season,
    }


def eval_outcome(df: pd.DataFrame) -> dict:
    x = df[np.isfinite(df["y_over"])].copy()
    if x.empty:
        return {"n": 0}
    p_model = x["p_model"].to_numpy(float); p_book = x["p_book_close"].to_numpy(float)
    y = x["y_over"].to_numpy(float)
    bm = float(np.mean((p_model - y) ** 2)); bb = float(np.mean((p_book - y) ** 2))
    diff = (p_model - y) ** 2 - (p_book - y) ** 2
    daily = pd.DataFrame({"d": x["date"].dt.date, "v": diff}).groupby("d")["v"].mean()
    if len(daily) > 2 and daily.std(ddof=1) > 0:
        t = float(daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily))))
        p = float(2 * (1 - stats.norm.cdf(abs(t))))
    else:
        t, p = None, None
    bins = []
    if len(x) >= 50:
        q = pd.qcut(p_model, 10, duplicates="drop")
        for name, g in x.groupby(q, observed=True):
            bins.append({"bin": str(name), "n": int(len(g)), "pred": float(g["p_model"].mean()),
                         "obs": float(g["y_over"].mean())})
    return {"n": int(len(x)), "brier_model": bm, "brier_book": bb, "delta": bm - bb,
            "dm_t": t, "p_two": p, "calibration": bins}


def walk_forward(sg: pd.DataFrame, sport: str, period: str) -> pd.DataFrame:
    seasons = sorted(sg["season"].astype(str).unique(),
                     key=lambda s: sg[sg["season"].astype(str) == s]["date"].min())
    parts = []
    for i, s in enumerate(seasons):
        if i < 2:
            continue
        tr = sg[sg["season"].astype(str).isin(seasons[:i])]
        te = sg[sg["season"].astype(str) == s].copy()
        if len(tr) < 200 or len(te) < 20:
            continue
        mm = M.fit_movement(tr)
        om = M.fit_outcome(tr)
        te["pred_move"] = M.predict_movement(mm, te)
        te["p_model"] = M.predict_outcome(om, te)
        parts.append(te)
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts, ignore_index=True)


def edge_status(primary: dict, n_seasons: int) -> dict:
    if not primary or primary.get("n", 0) < C.MIN_N:
        return {"status": "insufficient", "reason": f"primary n < {C.MIN_N}"}
    ci = primary.get("clv_ci") or [None, None]
    if ci[0] is not None and ci[0] > 0 and primary.get("clv", 0) > 0:
        pos = sum(1 for v in primary.get("by_season", {}).values() if v.get("clv", 0) > 0)
        share = pos / max(1, len(primary.get("by_season", {})))
        if share >= 0.6:
            return {"status": "candidate", "reason": f"CLV CI excludes 0; {pos}/{len(primary['by_season'])} seasons positive"}
        return {"status": "no_edge", "reason": f"positive CLV but only {pos}/{len(primary['by_season'])} seasons"}
    return {"status": "no_edge", "reason": "primary CLV interval includes 0"}


def run_group(sg: pd.DataFrame, sport: str, period: str) -> dict:
    sd = C.sigma_for(sport, period)
    oos = walk_forward(sg, sport, period)
    if oos.empty:
        return {"sport": sport, "period": period, "n_oos": 0, "edge": {"status": "insufficient",
                                                                      "reason": "no walk-forward seasons"}}
    oos.to_csv(C.OUT / f"{sport}_{period}_oos.csv", index=False)
    thresholds = {}
    for k in C.THRESHOLDS_SD:
        thresholds[f"{k:g}"] = eval_picks(oos, k * sd, sd)
    primary_key = f"{C.THRESHOLD_SD:g}"
    primary = thresholds.get(primary_key, {})
    out = eval_outcome(oos)
    prod = M.production_models(sg)
    res = {
        "sport": sport, "period": period, "sigma": sd, "n_oos": int(len(oos)),
        "seasons": sorted(oos["season"].astype(str).unique().tolist()),
        "threshold_sd": C.THRESHOLD_SD, "primary_threshold": C.THRESHOLD_SD * sd,
        "thresholds": thresholds, "primary": primary,
        "outcome": out, "edge": edge_status(primary, len(oos["season"].unique())),
        "production": prod,
        "mean_target": float(oos["target"].mean()),
        "sign_accuracy": float((np.sign(oos.loc[oos["target"].abs() > 1e-9, "pred_move"])
                                == np.sign(oos.loc[oos["target"].abs() > 1e-9, "target"])).mean()),
    }
    return res


def run(sports=None, period_mode="primary", quick=False) -> dict:
    sports = sports or list(C.SPORTS)
    raw = None
    all_g = None
    from . import data as D
    from . import ratings as R
    d = D.load(sports=sports)
    g = D.consensus(d)
    wanted = set()
    for sport in sports:
        wanted.update(C.periods_for(sport, period_mode))
    g = g[g["period_key"].isin(wanted)].copy()
    g = R.build_features(g)
    if quick:
        g = D.quick_filter(g, n_seasons=4)
    summary_path = C.OUT / "summary.json"
    if len(sports) < len(C.SPORTS) and summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        summary["generated_utc"] = pd.Timestamp.now("UTC").isoformat()
        summary["last_sport_run"] = sports
        summary.setdefault("results", {})
    else:
        summary = {"generated_utc": pd.Timestamp.now("UTC").isoformat(), "sport": sports,
                   "period_mode": period_mode, "quick": quick, "results": {}}
    for sport in sports:
        for period in C.periods_for(sport, period_mode):
            sg = g[(g["sport"] == sport) & (g["period_key"] == period)]
            if len(sg) < 200:
                summary["results"][f"{sport}/{period}"] = {"sport": sport, "period": period,
                                                           "n_oos": 0, "edge": {"status": "insufficient",
                                                                               "reason": "too few games"}}
                continue
            res = run_group(sg, sport, period)
            summary["results"][f"{sport}/{period}"] = res
            (C.OUT / f"{sport}_{period}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
            print(f"[{sport}/{period}] n_oos={res.get('n_oos')} "
                  f"primary n={res.get('primary', {}).get('n')} "
                  f"CLV={res.get('primary', {}).get('clv')} "
                  f"edge={res.get('edge', {}).get('status')}", flush=True)
    (C.OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    return summary
