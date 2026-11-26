"""Corrected analysis suite for the Sports RocketGT audit (E1-E6).

Read-only on the project. Produces audit/recompute/corrected/*.json|csv.

E1  period-range plausibility gate: as-reported vs ex-out-of-bounds bets
E2  NHL shootout correction: market settlement = regulation + overtime
E3  CLV-first evaluation of every recorded bet (open vs consensus close)
E4  Brier / Diebold-Mariano skill test vs the de-vigged book, all quotes
E5  Alternative qualification gates on the same quotes (post-hoc, spent)
E6  Opener-vs-close decay and the share of apparent edge that survives
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute" / "corrected"
OUT.mkdir(parents=True, exist_ok=True)

SPORTS = {
    "NHL": {
        "dir": ROOT / "staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z",
        "quotes": "quotes.csv", "games": "games.csv",
        "bounds": {"fg": (3.5, 12.0), "p1": (0.5, 10.0), "p2": (0.5, 10.0), "p3": (0.5, 10.0)},
        "sd": {"fg_open": 2.34, "fg_close": 2.34, "p1_open": 1.35, "p2_open": 1.35, "p3_open": 1.35,
               "p1_close": 1.35, "p2_close": 1.35, "p3_close": 1.35},
    },
    "NFL": {
        "dir": ROOT / "staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z",
        "quotes": "quotes.csv", "games": "games.csv",
        "bounds": {"fg": (20, 80), "h1": (10, 45), "h2": (10, 55),
                   "q1": (3, 30), "q2": (3, 30), "q3": (3, 30), "q4": (3, 30)},
        "sd": {"fg_open": 13.5, "fg_close": 13.5, "h1_open": 10.0, "h2_open": 10.5,
               "q1_open": 7.0, "q2_open": 7.0, "q3_open": 7.0, "q4_open": 7.0,
               "h1_close": 10.0, "q1_close": 7.0, "q4_close": 7.0},
    },
    "CBB": {
        "dir": ROOT / "staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z",
        "quotes": "quotes.csv", "games": "games.csv",
        "bounds": {"fg": (80, 220), "h1": (35, 100), "h2": (40, 115)},
        "sd": {"fg_open": 13.0, "h1_open": 10.5, "fg_close": 13.0, "h1_close": 10.5},
    },
    "CFB": {
        "dir": ROOT / "staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z",
        "quotes": "quotes.csv", "games": "games.csv",
        "bounds": {"fg": (15, 100), "h1": (10, 60), "h2": (10, 60),
                   "q1": (3, 30), "q2": (3, 30), "q3": (3, 30), "q4": (3, 30)},
        "sd": {"fg_open": 14.0, "h1_open": 10.5, "q1_open": 7.0, "q2_open": 7.0,
               "q3_open": 7.0, "q4_open": 7.0, "fg_close": 14.0, "h1_close": 10.5},
    },
    "MLB": {
        "dir": ROOT / "staging/mlb_pipeline/out",
        "quotes": None, "games": None,
        "bounds": {"fg": (1, 25), "f5": (1, 15)},
        "sd": {"fg_open": 4.5, "f5_open": 3.0},
    },
}


def load(sport: str):
    cfg = SPORTS[sport]
    d = cfg["dir"]
    preds = pd.read_csv(d / "backtest_predictions.csv", low_memory=False)
    bets = pd.read_csv(d / "backtest_bets.csv", low_memory=False)
    quotes = pd.read_csv(d / cfg["quotes"], low_memory=False) if cfg["quotes"] and (d / cfg["quotes"]).exists() else pd.DataFrame()
    games = pd.read_csv(d / cfg["games"], low_memory=False) if cfg["games"] and (d / cfg["games"]).exists() else pd.DataFrame()
    for frame in (preds, bets, quotes, games):
        if "date" in frame:
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    return preds, bets, quotes, games


def _devig(o, u):
    o = np.asarray(o, float); u = np.asarray(u, float)
    ia, ib = 1.0 / o, 1.0 / u
    return ia / (ia + ib)


def _side_sign(side):
    return np.where(np.asarray(side) == "over", 1.0, -1.0)


def pnl_from(df: pd.DataFrame, actual: np.ndarray, line: np.ndarray, side, decimal) -> pd.DataFrame:
    res = np.sign((np.asarray(actual, float) - np.asarray(line, float)) * _side_sign(side))
    dec = np.asarray(decimal, float)
    pnl = np.where(res > 0, dec - 1.0, np.where(res < 0, -1.0, 0.0))
    return pd.DataFrame({"result": res, "pnl": pnl})


def cluster_stats(values, dates, B: int = 1200, seed: int = 20261111) -> dict:
    frame = pd.DataFrame({"v": np.asarray(values, float), "d": np.asarray(dates)}).dropna()
    if frame.empty:
        return {"n": 0, "mean": None, "ci": [None, None], "p_le_0": None, "days": 0}
    g = frame.groupby("d")["v"].agg(["sum", "count"])
    sums = g["sum"].to_numpy(); counts = g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    k = len(sums)
    idx = rng.integers(0, k, (B, k))
    means = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    return {
        "n": int(len(frame)),
        "mean": float(frame.v.mean()),
        "ci": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
        "p_le_0": float((means <= 0).mean()),
        "days": int(k),
    }


def close_table(quotes: pd.DataFrame) -> pd.DataFrame:
    """Consensus close per event/period: modal line, median prices across books on that line."""
    if quotes.empty:
        return pd.DataFrame(columns=["event_id", "period", "close_line", "close_over_dec", "close_under_dec"])
    c = quotes[quotes.quote_kind == "close"].dropna(subset=["line", "over_decimal", "under_decimal"])
    rows = []
    for (eid, per), g in c.groupby(["event_id", "period"], sort=False):
        line = g.line.mode().iloc[0]
        g2 = g[g.line == line]
        rows.append((eid, per, float(line), float(g2.over_decimal.median()), float(g2.under_decimal.median())))
    return pd.DataFrame(rows, columns=["event_id", "period", "close_line", "close_over_dec", "close_under_dec"])


_CLOSE_CACHE: dict[str, pd.DataFrame] = {}


def closes_for(sport: str, quotes: pd.DataFrame) -> pd.DataFrame:
    if sport not in _CLOSE_CACHE:
        _CLOSE_CACHE[sport] = close_table(quotes)
    return _CLOSE_CACHE[sport]


def add_clv(df: pd.DataFrame, close: pd.DataFrame, sd_map: dict) -> pd.DataFrame:
    """Add close line, no-vig close probability shifted to the pick line, and CLV columns."""
    m = df.merge(close, on=["event_id", "period"], how="left")
    sd = m["family"].map(sd_map) if "family" in m else pd.Series(np.nan, index=m.index)
    sd = sd.fillna(10.0).clip(lower=0.3)
    ok = m[["close_over_dec", "close_under_dec", "line"]].notna().all(axis=1)
    p_close_over = _devig(m["close_over_dec"], m["close_under_dec"])
    p_close_over = np.clip(p_close_over, 1e-6, 1 - 1e-6)
    shift = (m["close_line"] - m["line"]) / sd
    z = stats.norm.ppf(p_close_over)
    p_over_pick = stats.norm.cdf(z + shift)
    side = m["side"].astype(str)
    p_pick = np.where(side == "over", p_over_pick, 1.0 - p_over_pick)
    m["close_line_used"] = m["close_line"]
    m["p_close_at_pick"] = np.where(ok, p_pick, np.nan)
    m["breakeven"] = 1.0 / m["decimal"].astype(float)
    m["clv_prob"] = m["p_close_at_pick"] - m["breakeven"]
    m["clv_pts"] = np.where(side == "over", m["close_line"] - m["line"], m["line"] - m["close_line"])
    close_side = np.where(side == "over", m["close_over_dec"], m["close_under_dec"])
    m["clv_price_pct"] = m["decimal"].astype(float) / close_side - 1.0
    return m


def e1_period_gate(results: dict):
    detail = {}
    for sport, cfg in SPORTS.items():
        preds, bets, quotes, games = load(sport)
        if bets.empty:
            detail[sport] = {"bets": 0, "note": "no bets"}
            continue
        bounds = cfg["bounds"]
        lo = bets["period"].map(lambda p: bounds.get(p, (-1e9, 1e9))[0])
        hi = bets["period"].map(lambda p: bounds.get(p, (-1e9, 1e9))[1])
        oob = (bets["line"] < lo) | (bets["line"] > hi)
        clean = bets[~oob]
        rows = []
        for label, frame in (("as_reported", bets), ("clean", clean)):
            if frame.empty:
                rows.append({"cut": label, "n": 0})
                continue
            p = pnl_from(frame, frame.actual_total, frame.line, frame.side, frame.decimal)
            st = cluster_stats(p.pnl, pd.to_datetime(frame.start_utc).dt.date)
            rows.append({"cut": label, "n": int(len(frame)), "roi": float(p.pnl.mean()),
                         "hit_nonpush": float((p.result[p.result != 0] > 0).mean()) if (p.result != 0).any() else None,
                         "ci": st["ci"], "p_le_0": st["p_le_0"], "days": st["days"]})
        oob_rows = []
        if not oob.sum() == 0:
            for fam, g in bets[oob].groupby("family"):
                oob_rows.append({"family": fam, "n": int(len(g)), "mean_line": float(g.line.mean()),
                                 "roi": float(g.profit.mean()), "wins": int((g.profit > 0).sum()),
                                 "losses": int((g.profit < 0).sum())})
        quote_oob = {}
        if not quotes.empty:
            for per, g in quotes.groupby("period"):
                b = bounds.get(per)
                if not b:
                    continue
                quote_oob[per] = {"rows": int(len(g)),
                                  "oob": int(((g.line < b[0]) | (g.line > b[1])).sum()),
                                  "min": float(g.line.min()), "max": float(g.line.max())}
        detail[sport] = {"bets": int(len(bets)), "oob_bets": int(oob.sum()), "rows": rows,
                         "oob_detail": oob_rows, "quote_oob": quote_oob}
        print(f"[E1] {sport}: bets={len(bets)} oob={int(oob.sum())} clean_roi={rows[-1].get('roi')}")
    results["e1_period_gate"] = detail


def e2_nhl_shootout(results: dict):
    preds, bets, quotes, games = load("NHL")
    if bets.empty or games.empty:
        results["e2_nhl_shootout"] = {"note": "missing data"}
        return
    g = games[["event_id", "h_shootout", "a_shootout"]].copy()
    g["so"] = g["h_shootout"].fillna(0) + g["a_shootout"].fillna(0)
    b = bets.merge(g, on="event_id", how="left")
    b["so"] = b["so"].fillna(0)
    b["actual_market"] = b["actual_total"] - b["so"]
    out = {}
    for label, actual in (("as_recorded_incl_so", b.actual_total), ("market_reg_plus_ot", b.actual_market)):
        p = pnl_from(b, actual, b.line, b.side, b.decimal)
        st = cluster_stats(p.pnl, pd.to_datetime(b.start_utc).dt.date)
        out[label] = {"n": int(len(b)), "roi": float(p.pnl.mean()), "ci": st["ci"],
                      "p_le_0": st["p_le_0"],
                      "hit_nonpush": float((p.result[p.result != 0] > 0).mean()),
                      "wins": int((p.result > 0).sum()), "losses": int((p.result < 0).sum()),
                      "pushes": int((p.result == 0).sum())}
    so_bets = b[b.so > 0]
    p = pnl_from(so_bets, so_bets.actual_market, so_bets.line, so_bets.side, so_bets.decimal)
    out["so_affected_bets"] = {"n": int(len(so_bets)), "mean_so": float(so_bets.so.mean()),
                               "roi_market": float(p.pnl.mean()),
                               "wins": int((p.result > 0).sum()), "losses": int((p.result < 0).sum()),
                               "pushes": int((p.result == 0).sum())}
    out["lines"] = {str(k): {"n": int(len(v)), "roi_market": float(
        pnl_from(v, v.actual_market, v.line, v.side, v.decimal).pnl.mean())} for k, v in b.groupby("line")}
    results["e2_nhl_shootout"] = out
    print(f"[E2] NHL as-recorded {out['as_recorded_incl_so']['roi']:.4f} -> market {out['market_reg_plus_ot']['roi']:.4f}")


def e3_clv(results: dict):
    detail = {}
    all_rows = []
    for sport, cfg in SPORTS.items():
        preds, bets, quotes, games = load(sport)
        raw_bets = len(bets)
        if not bets.empty:
            bets = apply_bounds(sport, bets, cfg)
        if bets.empty or quotes.empty:
            detail[sport] = {"bets": int(len(bets)), "bets_raw": int(raw_bets), "note": "no close quotes or no bets"}
            continue
        close = closes_for(sport, quotes)
        m = add_clv(bets, close, cfg["sd"])
        res = pnl_from(m, m.actual_total, m.line, m.side, m.decimal)
        m["result"] = res.result.to_numpy(); m["pnl"] = res.pnl.to_numpy()
        m["sport"] = sport
        m["clv_valid"] = m["quote_kind"].eq("open")
        mo = m[m["clv_valid"]].copy()
        all_rows.append(m[["sport", "family", "quote_kind", "event_id", "period", "date", "start_utc", "side", "line",
                           "decimal", "close_line_used", "clv_pts", "clv_prob", "clv_price_pct",
                           "result", "pnl", "clv_valid"]])
        if mo.empty:
            detail[sport] = {"bets": int(len(m)), "open_bets_used": 0,
                             "close_family_bets_excluded": int((~m["clv_valid"]).sum()),
                             "note": "no open bets; close-family only, CLV not meaningful"}
            print(f"[E3] {sport}: no open bets (close-family only)")
            continue
        fam = {}
        for f, g in mo.groupby("family"):
            st = cluster_stats(g.clv_prob, pd.to_datetime(g.start_utc).dt.date)
            st_pts = cluster_stats(g.clv_pts, pd.to_datetime(g.start_utc).dt.date)
            fam[f] = {"n": int(len(g)), "mean_clv_prob": float(st["mean"]) if st["mean"] is not None else None,
                      "ci_prob": st["ci"], "p_le_0_prob": st["p_le_0"],
                      "mean_clv_pts": float(st_pts["mean"]) if st_pts["mean"] is not None else None,
                      "ci_pts": st_pts["ci"],
                      "share_prob_positive": float((g.clv_prob > 0).mean()),
                      "mean_clv_price_pct": float(g.clv_price_pct.mean()),
                      "mean_line_move": float(g.clv_pts.mean())}
        st = cluster_stats(mo.clv_prob, pd.to_datetime(mo.start_utc).dt.date)
        detail[sport] = {"bets": int(len(m)), "open_bets_used": int(len(mo)),
                         "close_family_bets_excluded": int((~m["clv_valid"]).sum()),
                         "mean_clv_prob": float(st["mean"]),
                         "ci_prob": st["ci"], "p_le_0_prob": st["p_le_0"],
                         "share_prob_positive": float((mo.clv_prob > 0).mean()),
                         "mean_clv_pts": float(mo.clv_pts.mean()),
                         "mean_clv_price_pct": float(mo.clv_price_pct.mean()),
                         "families": fam}
        print(f"[E3] {sport}: open_n={len(mo)} mean clv_prob={st['mean']:.4f} CI={st['ci']}")
    if all_rows:
        pd.concat(all_rows, ignore_index=True).to_csv(OUT / "e3_clv_bets.csv", index=False)
    results["e3_clv"] = detail


def e4_skill(results: dict):
    detail = {}
    for sport, cfg in SPORTS.items():
        preds, bets, quotes, games = load(sport)
        p = preds[preds.family.astype(str).str.endswith("_open")].copy()
        p = p.dropna(subset=["p_over", "over_decimal", "under_decimal", "actual_total", "line"])
        p = p[p.actual_total != p.line]
        if p.empty:
            detail[sport] = {"note": "no rows"}
            continue
        y = (p.actual_total > p.line).astype(float).to_numpy()
        pm = np.clip(p.p_over.to_numpy(float), 1e-6, 1 - 1e-6)
        pb = np.clip(_devig(p.over_decimal, p.under_decimal), 1e-6, 1 - 1e-6)
        bm = (pm - y) ** 2
        bb = (pb - y) ** 2
        diff = bm - bb
        tmp = pd.DataFrame({"d": diff, "date": pd.to_datetime(p.date).dt.date})
        daily = tmp.groupby("date")["d"].mean()
        k = len(daily)
        t = float(daily.mean() / (daily.std(ddof=1) / math.sqrt(k))) if k > 1 else float("nan")
        pval = float(1 - stats.norm.cdf(t)) if math.isfinite(t) else None
        fam = {}
        for f, g in p.groupby("family"):
            yy = (g.actual_total > g.line).astype(float).to_numpy()
            m1 = (np.clip(g.p_over.to_numpy(float), 1e-6, 1 - 1e-6) - yy) ** 2
            b1 = (np.clip(_devig(g.over_decimal, g.under_decimal), 1e-6, 1 - 1e-6) - yy) ** 2
            d1 = pd.DataFrame({"d": m1 - b1, "date": pd.to_datetime(g.date).dt.date}).groupby("date")["d"].mean()
            kk = len(d1)
            tt = float(d1.mean() / (d1.std(ddof=1) / math.sqrt(kk))) if kk > 1 else float("nan")
            fam[f] = {"n": int(len(g)), "brier_model": float(m1.mean()), "brier_book": float(b1.mean()),
                      "delta": float((m1 - b1).mean()), "dm_t": tt,
                      "p_one_sided": float(1 - stats.norm.cdf(tt)) if math.isfinite(tt) else None}
        detail[sport] = {"n": int(len(p)), "brier_model": float(bm.mean()), "brier_book": float(bb.mean()),
                         "delta": float(diff.mean()), "dm_t": t, "p_one_sided": pval, "families": fam}
        print(f"[E4] {sport}: n={len(p)} Brier {bm.mean():.4f} vs {bb.mean():.4f} t={t:.2f}")
    results["e4_skill"] = detail


def e5_gate(results: dict):
    detail = {"note": "post-hoc re-gating of the same spent quotes; not fresh evidence"}
    for sport, cfg in SPORTS.items():
        preds, bets, quotes, games = load(sport)
        if quotes.empty:
            detail[sport] = {"note": "no close quotes"}
            continue
        p = preds.dropna(subset=["point_ev_over", "point_ev_under", "actual_total", "line"]).copy()
        p = p[p["quote_kind"].eq("open")].copy()
        p = apply_bounds(sport, p, cfg)
        p["side"] = np.where(p.point_ev_over >= p.point_ev_under, "over", "under")
        p["ev"] = np.where(p.side == "over", p.point_ev_over, p.point_ev_under)
        p["decimal"] = np.where(p.side == "over", p.over_decimal, p.under_decimal)
        p["cons_ev"] = np.where(p.side == "over", p.conservative_ev_over, p.conservative_ev_under)
        p = p[p.decimal >= 1.80]
        p = p.dropna(subset=["decimal"])
        close = closes_for(sport, quotes)
        p = add_clv(p, close, cfg["sd"])
        res = pnl_from(p, p.actual_total, p.line, p.side, p.decimal)
        p["result"] = res.result; p["pnl"] = res.pnl
        gates = {
            "conservative_ev>=1%": p.cons_ev >= 0.01,
            "point_ev>=1%": p.ev >= 0.01,
            "point_ev>=2%": p.ev >= 0.02,
            "point_ev>=3%": p.ev >= 0.03,
            "point_ev>=5%": p.ev >= 0.05,
        }
        g_out = {}
        for name, mask in gates.items():
            x = p[mask]
            if x.empty:
                g_out[name] = {"n": 0}
                continue
            st = cluster_stats(x.pnl, pd.to_datetime(x.start_utc).dt.date)
            clv = cluster_stats(x.clv_prob, pd.to_datetime(x.start_utc).dt.date)
            g_out[name] = {"n": int(len(x)), "roi": float(x.pnl.mean()), "roi_ci": st["ci"],
                           "hit_nonpush": float((x.result[x.result != 0] > 0).mean()),
                           "clv_mean": float(clv["mean"]), "clv_ci": clv["ci"],
                           "share_clv_positive": float((x.clv_prob > 0).mean()),
                           "mean_decimal": float(x.decimal.mean())}
        detail[sport] = {"rows": int(len(p)), "gates": g_out}
        print(f"[E5] {sport}: rows={len(p)} " + " ".join(
            f"{k}={v.get('n')}" for k, v in g_out.items()))
    results["e5_gate"] = detail


def e6_opener(results: dict):
    detail = {}
    all_bets = []
    for sport, cfg in SPORTS.items():
        preds, bets, quotes, games = load(sport)
        if not bets.empty:
            bets = apply_bounds(sport, bets, cfg)
        if bets.empty or quotes.empty:
            continue
        close = closes_for(sport, quotes)
        m = add_clv(bets, close, cfg["sd"])
        m["sport"] = sport
        all_bets.append(m)
    if not all_bets:
        results["e6_opener"] = {"note": "no bets"}
        return
    b = pd.concat(all_bets, ignore_index=True)
    b = b[b["quote_kind"].eq("open")].copy()
    b["edge_at_open"] = b["point_ev"]
    b["edge_at_close"] = b["clv_prob"]
    detail["bets"] = {
        "n": int(len(b)),
        "quote_kind": "open only",
        "mean_edge_at_open": float(b.edge_at_open.mean()),
        "mean_edge_at_close": float(b.edge_at_close.mean()),
        "share_edge_positive_at_open": float((b.edge_at_open > 0).mean()),
        "share_edge_positive_at_close": float((b.edge_at_close > 0).mean()),
        "mean_decay_pp": float((b.edge_at_open - b.edge_at_close).mean() * 100),
        "share_close_worse_price": float((b.clv_price_pct < 0).mean()),
        "mean_clv_price_pct": float(b.clv_price_pct.mean()),
        "mean_abs_line_move": float(b.clv_pts.abs().mean()),
        "share_line_moved": float((b.clv_pts.abs() > 0).mean()),
    }
    detail["by_sport"] = {s: {"n": int(len(g)),
                              "mean_edge_open": float(g.edge_at_open.mean()),
                              "mean_edge_close": float(g.edge_at_close.mean()),
                              "mean_clv_prob": float(g.clv_prob.mean()),
                              "share_close_worse_price": float((g.clv_price_pct < 0).mean())}
                          for s, g in b.groupby("sport")}
    results["e6_opener"] = detail
    print("[E6]", json.dumps(detail["bets"], indent=1))


def _save(key, val):
    (OUT / f"{key}.json").write_text(json.dumps(val, indent=1, default=str), encoding="utf-8")
    print(f"wrote {key}.json", flush=True)


def apply_bounds(sport: str, frame: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Drop rows whose line is implausible for the sport/period (E1 gate)."""
    bounds = cfg["bounds"]
    lo = frame["period"].map(lambda p: bounds.get(p, (-1e18, 1e18))[0])
    hi = frame["period"].map(lambda p: bounds.get(p, (-1e18, 1e18))[1])
    return frame[(frame["line"] >= lo) & (frame["line"] <= hi)].copy()


def main(phases: set[str] | None = None):
    phases = phases or {"e1", "e2", "e3", "e4", "e5", "e6"}
    results = {"generated_utc": pd.Timestamp.now("UTC").isoformat(), "note":
               "Post-hoc correction of spent retrospective cohorts. Not fresh evidence.",
               "phases_run": sorted(phases)}
    if "e1" in phases:
        e1_period_gate(results); _save("e1_period_gate", results["e1_period_gate"])
    if "e2" in phases:
        e2_nhl_shootout(results); _save("e2_nhl_shootout", results["e2_nhl_shootout"])
    if "e3" in phases:
        e3_clv(results); _save("e3_clv", results["e3_clv"])
    if "e4" in phases:
        e4_skill(results); _save("e4_skill", results["e4_skill"])
    if "e5" in phases:
        e5_gate(results); _save("e5_gate", results["e5_gate"])
    if "e6" in phases:
        e6_opener(results); _save("e6_opener", results["e6_opener"])
    # Merge any phase already on disk so a partial rerun does not lose the rest.
    for key in ("e1_period_gate", "e2_nhl_shootout", "e3_clv", "e4_skill", "e5_gate", "e6_opener"):
        p = OUT / f"{key}.json"
        if key not in results and p.exists():
            results[key] = json.loads(p.read_text(encoding="utf-8"))
    (OUT / "summary.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    import sys
    main({a.lower().lstrip("-") for a in sys.argv[1:]} or None)
