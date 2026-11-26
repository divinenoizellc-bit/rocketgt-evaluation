"""Verify live-layer math against the shipped registry artifacts and pick files.
Read-only. Writes audit/recompute/live_checks.json.
"""
import json, glob, math, os, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import joblib

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute"
OUT.mkdir(parents=True, exist_ok=True)

def load_nba():
    art = joblib.load(ROOT / "nba_daily/registry/nba-multi-20261013160327.joblib")
    meta = json.loads((ROOT / "nba_daily/registry/nba-multi-20261013160327.json").read_text())
    return art, meta

def load_nhl():
    art = joblib.load(ROOT / "nhl_daily/registry/nhl-totals-20261013011617.joblib")
    meta = json.loads((ROOT / "nhl_daily/registry/nhl-totals-20261013011617.json").read_text())
    return art, meta

def dec(a):
    a = np.asarray(a, float)
    return np.where(a > 0, 1 + a / 100.0, 1 + 100.0 / np.abs(a))

def implied(dec):
    return 1.0 / np.asarray(dec, float)

def devig(da, db):
    ia, ib = implied(da), implied(db)
    return ia / (ia + ib)

def p_over_norm(mu, line, sd):
    line = np.asarray(line, float); mu = np.asarray(mu, float)
    integ = np.isclose(line, np.round(line))
    po = 1 - stats.norm.cdf(line + 0.5 * integ, mu, sd)
    pu = stats.norm.cdf(line - 0.5 * integ, mu, sd)
    return po / (po + pu), po, pu, (line + 0.5 * integ)

def push_mass(mu, line, sd):
    line = np.asarray(line, float); mu = np.asarray(mu, float)
    integ = np.isclose(line, np.round(line))
    # normal mass in (line-0.5, line+0.5) when integer, else 0
    up = stats.norm.cdf(line + 0.5 * integ, mu, sd)
    lo = stats.norm.cdf(line - 0.5 * integ, mu, sd)
    return np.where(integ, up - lo, 0.0)

def iso_summary(iso):
    y = np.asarray(getattr(iso, "y_thresholds_", []), float)
    x = np.asarray(getattr(iso, "X_thresholds_", []), float)
    grid = np.linspace(0, 60, 30001)
    p = iso.predict(grid)
    return dict(x_thresholds=[round(v, 4) for v in x[:40].tolist()],
                n_thresholds=int(len(x)),
                y_at_thresholds=[round(v, 5) for v in y[:40].tolist()],
                predict_min=float(p.min()), predict_max=float(p.max()),
                monotone=bool(np.all(np.diff(p) >= -1e-12)),
                x_min=float(grid.min()), x_max=float(grid.max()),
                predictions_at_0=float(iso.predict(np.array([0.0]))[0]),
                predictions_at_1=float(iso.predict(np.array([1.0]))[0]),
                predictions_at_5=float(iso.predict(np.array([5.0]))[0]))

def ev_audit(rows, sd_map, model_score_col, line_col, price_col, cal_col, sport, market):
    d = rows.copy()
    dec_price = dec(d[price_col].values)
    ev_point = d[cal_col].values * dec_price - 1.0
    # normal push mass at the model number
    pp = np.array([push_mass(m, l, sd_map) for m, l in zip(d[model_score_col].values, d[line_col].values)])
    # conditional cal -> unconditional win prob (the correct un-conditioning when cal excludes pushes)
    p_win_uncond = d[cal_col].values * (1 - pp)
    p_loss_uncond = (1 - d[cal_col].values) * (1 - pp)
    ev_uncond = p_win_uncond * (dec_price - 1) - p_loss_uncond
    intline = np.isclose(d[line_col].values, np.round(d[line_col].values))
    res = dict(market=market, sport=sport, n=len(d), n_integer=float(intline.sum()),
               integer_share=float(intline.mean()) if len(d) else None,
               mean_push_estimate_int=float(pp[intline].mean()) if intline.any() else None,
               n_ev_ge_1pct_point=float((ev_point >= .01).sum()),
               n_ev_ge_1pct_uncond=float((ev_uncond[intline].sum() if intline.any() else 0) +
                                          (ev_point[~intline] >= .01).sum()),
               mean_ev_point_int=float(ev_point[intline].mean()) if intline.any() else None,
               mean_ev_uncond_int=float(ev_uncond[intline].mean()) if intline.any() else None,
               max_abs_ev_diff_int=float(np.abs(ev_point[intline] - ev_uncond[intline]).max()) if intline.any() else None,
               n_sign_flip=float(((ev_point >= .01) & (ev_uncond < .01) & intline).sum()) if intline.any() else 0.0)
    return res, dict(ev_point=ev_point, ev_uncond=ev_uncond, push=pp, integer=intline, dec=dec_price)

def verify_rows(rows, p_model_col, model_score_col, line_col, cal, iso, cuts, sd, book_prob_col,
                price_over_col, price_under_col, breakeven_col, market_idx):
    # p_model repro
    pm_formula, po, pu, thr = p_over_norm(rows[model_score_col].values, rows[line_col].values, sd)
    cal_re = iso.predict(np.abs(rows[model_score_col].values - rows[line_col].values))
    tier_re = np.select([np.abs(rows[model_score_col].values - rows[line_col].values) >= cuts[0],
                         np.abs(rows[model_score_col].values - rows[line_col].values) >= cuts[1],
                         np.abs(rows[model_score_col].values - rows[line_col].values) >= cuts[2]],
                        ["top10", "top25", "top50"], "rest")
    book_re = devig(dec(rows[price_over_col].values), dec(rows[price_under_col].values))
    be_re = float(dec(rows[breakeven_col].values[0])) if False else 1.0 / dec(rows["pick_price"].values)
    return dict(
        n=len(rows),
        max_abs_p_model_diff=float(np.max(np.abs(pm_formula - rows[p_model_col].values))),
        max_abs_cal_diff=float(np.max(np.abs(cal_re - rows["cal_hit_prob"].values))),
        tier_match=float((tier_re.astype(str) == rows["tier"].astype(str)).mean()),
        max_abs_book_prob_diff=float(np.max(np.abs(book_re - rows[book_prob_col].values))),
        max_abs_breakeven_diff=float(np.max(np.abs(be_re - rows["breakeven_prob"].values))),
        p_model_values=[float(v) for v in pm_formula[:5]],
        cal_values=[float(v) for v in cal_re[:5]],
    )

def main():
    out = {}
    # ---------------- NBA ----------------
    nba_art, nba_meta = load_nba()
    nba_files = sorted(glob.glob(str(ROOT / "nba_daily/picks/*_nba.csv")))
    nba = pd.concat([pd.read_csv(f, dtype={"event_id": str, "an_eid": str}) for f in nba_files], ignore_index=True)
    nba["file"] = np.repeat([Path(f).name for f in nba_files], [len(pd.read_csv(f)) for f in nba_files])
    sd_total = nba_meta["sd"]["total"]
    iso_nba = nba_art["cal"]["totals"]["iso"]
    cuts_nba = nba_art["cal"]["totals"]["cuts"]
    latest_nba = nba[nba.file == "2026-11-11_nba.csv"].copy()
    nba_ev, _ = ev_audit(nba, sd_total, "model_score", "book_line", "pick_price", "cal_hit_prob", "nba", "totals")
    out["nba"] = dict(
        artifact_keys=sorted(nba_art.keys()),
        registry=dict(version=nba_meta["version"], n_train=nba_meta["n_train"], sd=nba_meta["sd"],
                      hca=nba_meta["hca"], blend_w=nba_meta.get("blend_w"),
                      cuts=nba_meta["cuts"], test_seasons=nba_meta["markets"]["totals"]["test_seasons"]),
        iso=iso_summary(iso_nba),
        verify_latest=verify_rows(latest_nba, "model_prob_over", "model_score", "book_line", None, iso_nba,
                                  cuts_nba, sd_total, "book_prob_over", "price_over", "price_under", "breakeven_prob", None),
        all_picks=nba_ev,
        gap_abs_max=float(np.abs(nba.model_score - nba.book_line).max()),
        gap_abs_p95=float(np.quantile(np.abs(nba.model_score - nba.book_line), .95)),
        n_gap_gt_18=int((np.abs(nba.model_score - nba.book_line) > 18).sum()),
        n_files=len(nba_files), n_rows=int(len(nba)),
        sides=nba.side.value_counts().to_dict(),
        date_min=str(nba.game_date_et.min()), date_max=str(nba.game_date_et.max()),
    )
    # ---------------- NHL ----------------
    nhl_art, nhl_meta = load_nhl()
    # placeholder so nhl_ev is defined below
    nhl_files = sorted(glob.glob(str(ROOT / "nhl_daily/picks/*_nhl.csv")))
    nhl = pd.concat([pd.read_csv(f, dtype={"event_id": str, "an_eid": str}) for f in nhl_files], ignore_index=True)
    nhl["file"] = np.repeat([Path(f).name for f in nhl_files], [len(pd.read_csv(f)) for f in nhl_files])
    sd_nhl = float(nhl_art["model"]["sd"])
    iso_nhl = nhl_art["iso"]
    cuts_nhl = nhl_art["cuts"]
    latest_nhl = nhl[nhl.file == "2026-11-11_nhl.csv"].copy()
    nhl_ev, _ = ev_audit(nhl, sd_nhl, "model_score", "book_line", "pick_price", "cal_hit_prob", "nhl", "totals")
    out["nhl"] = dict(
        artifact_keys=sorted(nhl_art.keys()),
        model=dict(w=float(nhl_art["model"]["w"]), sd=sd_nhl, feats=list(nhl_art["model"]["feats"])),
        registry=dict(version=nhl_meta["version"], n_train=nhl_meta["n_train"], sd=nhl_meta["sd"],
                      blend_w=nhl_meta["blend_w"], cuts=nhl_meta["tier_cuts_abs_gap"], test_seasons=nhl_meta["test_seasons"]),
        iso=iso_summary(iso_nhl),
        verify_latest=verify_rows(latest_nhl, "model_prob_over", "model_score", "book_line", None, iso_nhl,
                                  cuts_nhl, sd_nhl, "book_prob_over", "price_over", "price_under", "breakeven_prob", None),
        all_picks=nhl_ev,
        gap_abs_max=float(np.abs(nhl.model_score - nhl.book_line).max()),
        gap_abs_p95=float(np.quantile(np.abs(nhl.model_score - nhl.book_line), .95)),
        n_gap_gt_5=int((np.abs(nhl.model_score - nhl.book_line) > 5).sum()),
        n_files=len(nhl_files), n_rows=int(len(nhl)),
        sides=nhl.side.value_counts().to_dict(),
        date_min=str(nhl.game_date_et.min()), date_max=str(nhl.game_date_et.max()),
    )
    # ---------------- latest_plays.json cross-check ----------------
    for sport, path in (("nba", ROOT / "nba_daily/picks/latest_plays.json"), ("nhl", ROOT / "nhl_daily/picks/latest_plays.json")):
        j = json.loads(path.read_text())
        plays = j.get("plays", [])
        rows = []
        for p in plays:
            decv = p["decimal"] if "decimal" in p else None
            cal = p["cal_hit_prob"]; ev = p["ev"]
            rows.append(dict(event_id=p["event_id"], line=p["line"], price=p["price"], decimal=decv, cal=cal,
                             ev=ev, ev_formula=cal * decv - 1 if decv else None,
                             diff=abs(ev - (cal * decv - 1)) if decv else None))
        out["latest_plays_" + sport] = dict(
            n=len(plays), send_filter=j.get("send_filter"), n_pass=j.get("n_pass"),
            max_abs_ev_formula_diff=max([r["diff"] for r in rows if r["diff"] is not None], default=None),
            integer_lines=sum(1 for p in plays if float(p["line"]) == round(float(p["line"]))),
            sample=rows[:5])
    (OUT / "live_checks.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:12000])

if __name__ == "__main__":
    main()

