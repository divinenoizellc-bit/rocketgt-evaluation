"""CLV ledger for the Sports RocketGT daily packages.

Reads pick_grades + picks from the shipped srgt DBs and reports closing-line
value, PnL and calibration by tier/model/close source. Read-only.

    python tools/clv_ledger.py --sport all
    python tools/clv_ledger.py --sport nhl --out reports/clv
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
DBS = {
    "nba": ROOT / "nba_daily" / "data" / "srgt_nba.db",
    "nhl": ROOT / "nhl_daily" / "data" / "srgt_nhl.db",
}


def _read(db: Path, sql: str):
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        import pandas as pd
        return pd.read_sql(sql, c)
    finally:
        c.close()


def _bootstrap(values, days, B=4000, seed=20261111):
    values = np.asarray(values, float)
    days = np.asarray(days)
    ok = ~np.isnan(values)
    values, days = values[ok], days[ok]
    if len(values) == 0:
        return {"n": 0, "mean": None, "ci": [None, None], "p_le_0": None, "days": 0}
    groups = [values[days == d] for d in sorted(set(days))]
    rng = np.random.default_rng(seed)
    means = np.empty(B)
    k = len(groups)
    for b in range(B):
        idx = rng.integers(0, k, k)
        means[b] = np.concatenate([groups[i] for i in idx]).mean()
    return {
        "n": int(len(values)),
        "mean": float(values.mean()),
        "ci": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
        "p_le_0": float((means <= 0).mean()),
        "days": int(k),
    }


def ledger(sport: str) -> dict:
    db = DBS[sport]
    if not db.exists():
        return {"sport": sport, "status": "missing_db", "path": str(db)}
    grades = _read(db, "select * from pick_grades")
    picks = _read(db, "select * from picks")
    if grades.empty:
        return {"sport": sport, "status": "no_grades", "n": 0}
    m = grades.merge(
        picks[["event_id", "market", "model_version", "tier", "pick_price", "pick_line",
               "pick_model_prob", "pick_book_prob", "cal_hit_prob", "game_date_et"]],
        on=["event_id", "market", "model_version"], how="left", suffixes=("", "_pick"),
    )
    m["day"] = m["game_date_et"].fillna(m["graded_utc"].astype(str).str[:10])
    m["result"] = m["result"].astype(float)
    m["pnl"] = m["pnl"].astype(float)
    nz = m[m["result"] != 0]
    overall = {
        "n": int(len(m)),
        "nonpush": int(len(nz)),
        "wins": int((m["result"] > 0).sum()),
        "losses": int((m["result"] < 0).sum()),
        "pushes": int((m["result"] == 0).sum()),
        "hit_nonpush": float((nz["result"] > 0).mean()) if len(nz) else None,
        "roi": float(m["pnl"].mean()),
        "pnl_units": float(m["pnl"].sum()),
        "mean_clv_pts": float(m["clv_pts"].mean()) if m["clv_pts"].notna().any() else None,
        "mean_clv_prob": float(m["clv_prob"].mean()) if m["clv_prob"].notna().any() else None,
        "share_clv_prob_positive": float((m["clv_prob"] > 0).mean()) if m["clv_prob"].notna().any() else None,
        "share_clv_pts_positive": float((m["clv_pts"] > 0).mean()) if m["clv_pts"].notna().any() else None,
        "clv_prob": _bootstrap(m["clv_prob"].to_numpy(), m["day"].to_numpy()),
        "pnl_ci": _bootstrap(m["pnl"].to_numpy(), m["day"].to_numpy()),
        "close_sources": m["close_src"].value_counts(dropna=False).to_dict(),
    }
    by = {}
    for dim in ("tier", "close_src", "model_version"):
        if dim not in m:
            continue
        out = {}
        for key, g in m.groupby(dim, dropna=False):
            nz = g[g["result"] != 0]
            out[str(key)] = {
                "n": int(len(g)),
                "roi": float(g["pnl"].mean()),
                "hit_nonpush": float((nz["result"] > 0).mean()) if len(nz) else None,
                "mean_clv_prob": float(g["clv_prob"].mean()) if g["clv_prob"].notna().any() else None,
                "mean_clv_pts": float(g["clv_pts"].mean()) if g["clv_pts"].notna().any() else None,
            }
        by[dim] = out
    status = "insufficient_n" if overall["n"] < 50 else (
        "negative_clv" if (overall["mean_clv_prob"] or 0) < 0 else
        "positive_clv" if (overall["mean_clv_prob"] or 0) > 0 else "flat"
    )
    return {"sport": sport, "generated_utc": datetime.now(timezone.utc).isoformat(),
            "status": status, "overall": overall, "by": by}


def render_md(results: dict) -> str:
    lines = ["# CLV ledger", "", f"Generated: {datetime.now(timezone.utc).isoformat()}", ""]
    for sport, r in results.items():
        o = r.get("overall")
        if not o:
            lines += [f"## {sport.upper()} — {r.get('status')}", ""]
            continue
        clv = o["clv_prob"]
        lines += [
            f"## {sport.upper()} — **{r['status']}**",
            "",
            f"- graded: **{o['n']}** ({o['wins']}W / {o['losses']}L / {o['pushes']}P); "
            f"hit (nonpush) {o['hit_nonpush']:.2%}; ROI {o['roi']:+.2%} ({o['pnl_units']:+.2f} u)",
            f"- CLV prob: mean **{o['mean_clv_prob']:+.2%}** "
            f"(day-cluster 95% CI [{clv['ci'][0]:+.2%}, {clv['ci'][1]:+.2%}], "
            f"p(≤0)={clv['p_le_0']:.3f}, days={clv['days']})",
            f"- CLV pts: mean {o['mean_clv_pts']:+.3f}; share +ve: "
            f"prob {o['share_clv_prob_positive']:.1%} / pts {o['share_clv_pts_positive']:.1%}",
            f"- close sources: {o['close_sources']}",
            "",
            "| tier | n | ROI | hit | mean CLV prob | mean CLV pts |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for tier, v in r["by"].get("tier", {}).items():
            lines.append(f"| {tier} | {v['n']} | {v['roi']:+.2%} | "
                         f"{(v['hit_nonpush'] or 0):.2%} | {v['mean_clv_prob']:+.2%} | {v['mean_clv_pts']:+.3f} |")
        lines.append("")
    lines += ["**Reading:** CLV is the primary KPI. A model can be ROI-positive on a "
              "small sample and still have negative CLV (luck); the reverse is the "
              "useful signal. n<50 is insufficient for any conclusion.", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", default="all", choices=["nba", "nhl", "all"])
    ap.add_argument("--out", default=str(ROOT / "reports" / "clv"))
    args = ap.parse_args()
    sports = ["nba", "nhl"] if args.sport == "all" else [args.sport]
    results = {s: ledger(s) for s in sports}
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (outdir / f"clv_{stamp}.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
    md = render_md(results)
    (outdir / f"clv_{stamp}.md").write_text(md, encoding="utf-8")
    print(md)
    print("wrote", outdir / f"clv_{stamp}.{'{json,md}'}")


if __name__ == "__main__":
    main()
