"""Read-only DB maths audit for the live daily layer. Writes audit/recompute/db_checks.json."""
import json, sqlite3
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute"
OUT.mkdir(parents=True, exist_ok=True)

def q(con, sql, params=()):
    return pd.read_sql(sql, con, params=params)

def dec(a):
    a = np.asarray(a, float)
    return np.where(a > 0, 1 + a / 100.0, 1 + 100.0 / np.abs(a))

def audit(sport, db, picks_csv_glob):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    out = {"sport": sport}
    runs = q(con, "select step,status,count(*) n from prod_runs group by step,status")
    out["runs"] = runs.to_dict("records")
    picks = q(con, "select * from picks")
    grades = q(con, "select * from pick_grades")
    out["n_picks"] = int(len(picks))
    out["n_grades"] = int(len(grades))
    g = picks.merge(grades[["event_id", "market", "model_version", "actual", "result", "pnl",
                            "close_nv_prob", "clv_pts", "clv_prob"]],
                    on=["event_id", "market", "model_version"], how="inner")
    out["n_graded_join"] = int(len(g))
    if len(g):
        g["dec"] = dec(g.pick_price)
        g["ev_point"] = g.cal_hit_prob * g.dec - 1
        g["hit"] = (g.result > 0).astype(float)
        g["push"] = (g.result == 0).astype(float)
        g["integer_line"] = np.isclose(g.book_line, np.round(g.book_line))
        nz = g[g.result != 0]
        out["graded"] = dict(
            n=int(len(g)), n_nonpush=int(len(nz)), pushes=int(g.push.sum()),
            push_rate=float(g.push.mean()),
            integer_line_rows=int(g.integer_line.sum()),
            integer_line_pushes=int(g.loc[g.integer_line, "push"].sum()),
            hit_nonpush=float(nz.hit.mean()) if len(nz) else None,
            mean_cal_hit_prob=float(nz.cal_hit_prob.mean()) if len(nz) else None,
            mean_cal_minus_hit_pp=float(100 * (nz.cal_hit_prob.mean() - nz.hit.mean())) if len(nz) else None,
            brier=float(np.mean((nz.cal_hit_prob - nz.hit) ** 2)) if len(nz) else None,
            roi_all=float(g.pnl.mean()),
            profit_units=float(g.pnl.sum()),
            mean_dec=float(g.dec.mean()),
            n_ev_pass=int((g.ev_point >= .01).sum()),
            ev_pass_roi=float(g.loc[g.ev_point >= .01, "pnl"].mean()) if (g.ev_point >= .01).any() else None,
            ev_pass_n=float((g.ev_point >= .01).sum()),
            ev_fail_roi=float(g.loc[g.ev_point < .01, "pnl"].mean()),
            by_tier={str(k): dict(n=int(len(v)), hit=float((v.result > 0).sum()) / max(1, int((v.result != 0).sum())),
                                  roi=float(v.pnl.mean()), mean_cal=float(v.cal_hit_prob.mean()),
                                  mean_ev=float(v.ev_point.mean()))
                     for k, v in g.groupby("tier")},
            clv_mean_pts=float(g.clv_pts.mean()), clv_mean_prob=float(g.clv_prob.mean()),
            cal_by_tier={str(k): float(v.cal_hit_prob.mean()) for k, v in nz.groupby("tier")},
        )
        # calibration deciles of cal_hit_prob
        if len(nz) >= 40:
            nz = nz.copy()
            nz["bin"] = pd.qcut(nz.cal_hit_prob, min(5, max(2, len(nz) // 20)), duplicates="drop")
            out["graded"]["calibration_bins"] = [
                dict(bin=str(k), n=int(len(v)), cal=float(v.cal_hit_prob.mean()), hit=float(v.hit.mean()),
                     book=float(v.pick_book_prob.mean()) if v.pick_book_prob.notna().any() else None)
                for k, v in nz.groupby("bin", observed=True)]
        # EV point vs realised: mean ev_point, mean pnl
        out["graded"]["mean_ev_point"] = float(g.ev_point.mean())
    # integer lines in picks overall
    if len(picks):
        out["picks_integer_lines"] = int(np.isclose(picks.book_line, np.round(picks.book_line)).sum())
        out["picks_line_min"] = float(picks.book_line.min()); out["picks_line_max"] = float(picks.book_line.max())
        out["picks_by_tier"] = picks.tier.value_counts().to_dict()
    con.close()
    return out

def nhl_odds_check():
    con = sqlite3.connect(f"file:{ROOT/'nhl_daily/data/srgt_nhl.db'}?mode=ro", uri=True)
    o = q(con, "select * from odds_history")
    out = dict(n=len(o), markets=o.market.value_counts().to_dict(), open_close=o.open_close.value_counts().to_dict(),
               dups=int(o.duplicated(['event_id', 'market', 'open_close']).sum()),
               dup_groups=int((o.groupby(['event_id', 'market', 'open_close']).size() > 1).sum()),
               tz=o.tz.value_counts().to_dict(),
               timestamp_sample=o.timestamp.head(3).astype(str).tolist(),
               line_integer=int(np.isclose(o.line.dropna(), np.round(o.line.dropna())).sum()),
               overround=float(np.mean([1 / dec(a) + 1 / dec(b) for a, b in zip(o.price_over.dropna(), o.price_under.dropna())])))
    con.close()
    return out

def nhl_scores_check():
    con = sqlite3.connect(f"file:{ROOT/'nhl_daily/data/srgt_nhl.db'}?mode=ro", uri=True)
    games = q(con, "select * from games")
    ps = q(con, "select * from prod_scores")
    pj = games.periods_json.dropna().head(6).tolist()
    # structural check of period arrays: count games whose period count > 3
    counts = games.periods_json.fillna("").map(lambda s: len(json.loads(s)) if s.strip() else 0)
    out = dict(n_games=len(games), n_prod_scores=len(ps), period_counts=counts.value_counts().to_dict(),
               sample_periods=[str(x)[:300] for x in pj],
               prod_scores_sample=ps.head(3).to_dict("records"))
    # join overlap on date/home/away for 2025-26
    games["date"] = pd.to_datetime(games.date).dt.date
    ps["game_date_et"] = pd.to_datetime(ps.game_date_et, errors="coerce").dt.date
    j = games.merge(ps, left_on=["date", "home", "away"], right_on=["game_date_et", "home", "away"], how="inner")
    j["b_total"] = j.home_score_x + j.away_score_x
    j["e_total"] = j.home_score_y + j.away_score_y
    j["d_total"] = j.e_total - j.b_total
    out["overlap"] = dict(n=int(len(j)), d_total_counts=j.d_total.value_counts().to_dict(),
                          n_diff=int((j.d_total != 0).sum()))
    if len(j):
        out["overlap"]["diffs"] = j.loc[j.d_total != 0, ["date", "home", "away", "home_score_x", "away_score_x",
                                                         "home_score_y", "away_score_y"]].head(20).to_dict("records")
    con.close()
    return out

def main():
    out = {
        "nba": audit("nba", ROOT / "nba_daily/data/srgt_nba.db", ROOT / "nba_daily/picks/*_nba.csv"),
        "nhl": audit("nhl", ROOT / "nhl_daily/data/srgt_nhl.db", ROOT / "nhl_daily/picks/*_nhl.csv"),
        "nhl_odds": nhl_odds_check(),
        "nhl_scores": nhl_scores_check(),
    }
    (OUT / "db_checks.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))

if __name__ == "__main__":
    main()
