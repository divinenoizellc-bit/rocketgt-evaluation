"""Predict NHL full-game total opening-line movement and output opening-side picks.

The model is fitted on retained BMR/consensus opening totals (see fit_nhl_edge.py).
At the opener, supply: open line, ratings fair total, rest/back-to-back, month,
hold and dispersion. The script prints the predicted close move and the side when
|move| >= threshold. It does not bet.

    python audit/tools/nhl_edge_predict.py --demo
    python audit/tools/nhl_edge_predict.py --csv rows.csv
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
MODEL = ROOT / "audit" / "recompute" / "edge_hunt" / "nhl_production_model.json"
OOS = ROOT / "audit" / "recompute" / "edge_hunt" / "oos_NHL.csv"
THRESHOLD = 0.25
SD = 2.34


def predict(df: pd.DataFrame, model: dict) -> pd.DataFrame:
    feats = model["features"]
    X = df[feats].to_numpy(float)
    mu = np.array(model["mu"]); sd = np.array(model["sd"])
    A = np.c_[np.ones(len(X)), (X - mu) / sd]
    df = df.copy()
    df["pred_move"] = A @ np.array(model["coef"])
    df["side"] = np.where(df.pred_move >= THRESHOLD, "over",
                          np.where(df.pred_move <= -THRESHOLD, "under", "no_play"))
    # Rough probability of the predicted close line at the open line (open fair ~50%).
    df["p_close_at_open"] = stats.norm.cdf(df.pred_move / SD)
    df["breakeven"] = 1.0 / df["open_over"].where(df.side == "over", df["open_under"])
    df["clv_proxy"] = df["p_close_at_open"].where(df.side == "over", 1 - df["p_close_at_open"]) - df["breakeven"]
    return df


def demo(model):
    o = pd.read_csv(OOS)
    o["open_over"] = o["open_over"]; o["open_under"] = o["open_under"]
    p = predict(o, model)
    x = p[p.side != "no_play"].copy()
    actual = np.sign(x.close_line - x.open_line)
    sign = np.where(x.side == "over", 1, -1)
    acc = float((np.sign(x.pred_move) == actual).mean())
    print(f"demo: {len(x)} picks / {len(p)} rows; sign accuracy vs actual close move {acc:.3f}")
    print(x[["event_id", "side", "open_line", "close_line", "pred_move", "clv_proxy"]].head(10).to_string(index=False))
    print("mean predicted move", float(x.pred_move.mean()), "mean clv proxy", float(x.clv_proxy.mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=None)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    model = json.loads(MODEL.read_text(encoding="utf-8"))
    if args.demo:
        demo(model); return
    if not args.csv:
        raise SystemExit("pass --demo or --csv rows.csv")
    df = pd.read_csv(args.csv)
    p = predict(df, model)
    cols = ["event_id", "game", "side", "open_line", "open_over", "open_under", "pred_move", "clv_proxy"]
    cols = [c for c in cols if c in p.columns]
    print(p[p.side != "no_play"][cols].to_string(index=False))
    print("\nno_play rows:", int((p.side == "no_play").sum()), "of", len(p))


if __name__ == "__main__":
    main()
