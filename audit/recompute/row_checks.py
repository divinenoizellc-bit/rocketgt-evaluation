import json, glob
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import joblib

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute"

def dec(a):
    a = np.asarray(a, float)
    return np.where(a > 0, 1 + a / 100.0, 1 + 100.0 / np.abs(a))

def devig(da, db):
    ia, ib = 1 / da, 1 / db
    return ia / (ia + ib)

def p_over(mu, line, sd):
    line = float(line); mu = float(mu)
    integ = np.isclose(line, np.round(line))
    po = 1 - stats.norm.cdf(line + 0.5 * integ, mu, sd)
    pu = stats.norm.cdf(line - 0.5 * integ, mu, sd)
    return po / (po + pu), po, pu

nba_art = joblib.load(ROOT / "nba_daily/registry/nba-multi-20261013160327.joblib")
nba_meta = json.loads((ROOT / "nba_daily/registry/nba-multi-20261013160327.json").read_text())
nhl_art = joblib.load(ROOT / "nhl_daily/registry/nhl-totals-20261013011617.joblib")

rows_out = {"nba": [], "nhl": []}
for sport, art, meta, sd, iso, cuts, path in [
    ("nba", nba_art, nba_meta, nba_meta["sd"]["total"], nba_art["cal"]["totals"]["iso"], nba_art["cal"]["totals"]["cuts"], ROOT / "nba_daily/picks/2026-11-11_nba.csv"),
    ("nhl", nhl_art, None, float(nhl_art["model"]["sd"]), nhl_art["iso"], nhl_art["cuts"], ROOT / "nhl_daily/picks/2026-11-11_nhl.csv")]:
    d = pd.read_csv(path)
    for _, r in d.head(8).iterrows():
        line = float(r.book_line); mu = float(r.model_score)
        po, pu, pp = p_over(mu, line, sd)
        cal = float(iso.predict(np.array([abs(mu - line)]))[0])
        decv = float(dec(r.pick_price))
        ev = cal * decv - 1
        rows_out[sport].append(dict(
            event_id=str(r.event_id), game=f"{r.away} @ {r.home}", line=line, price=float(r.pick_price),
            decimal_stored=round(float(r.pick_price), 2), decimal_recomputed=round(decv, 6),
            book_prob_stored=round(float(r.book_prob_over), 4),
            book_prob_recomputed=round(float(devig(dec(r.price_over), dec(r.price_under))), 4),
            p_model_stored=round(float(r.model_prob_over), 4), p_model_recomputed=round(float(po), 4),
            cal_stored=round(float(r.cal_hit_prob), 4), cal_recomputed=round(cal, 4),
            ev_from_stored=round(float(r.cal_hit_prob) * decv - 1, 4), ev_recomputed=round(ev, 4),
            breakeven_stored=round(float(r.breakeven_prob), 4), breakeven_recomputed=round(1 / decv, 4),
            tier_stored=str(r.tier),
            tier_recomputed=("top10" if abs(mu - line) >= cuts[0] else "top25" if abs(mu - line) >= cuts[1] else "top50" if abs(mu - line) >= cuts[2] else "rest"),
            p_push_normal_approx=round(float(1 - po - pu), 4)))
(OUT / "row_checks.json").write_text(json.dumps(rows_out, indent=1))
for sport, rows in rows_out.items():
    print("====", sport)
    for r in rows:
        print(r["game"], "| line", r["line"], "price", r["price"], "| dec", r["decimal_recomputed"],
              "| book", r["book_prob_recomputed"], "| pmodel", r["p_model_recomputed"], "| stored", r["p_model_stored"],
              "| cal", r["cal_recomputed"], "| stored", r["cal_stored"], "| EV", r["ev_recomputed"],
              "| BE", r["breakeven_recomputed"], "| tier", r["tier_recomputed"], "| push", r["p_push_normal_approx"])
