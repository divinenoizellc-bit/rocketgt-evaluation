"""Score a live input CSV with a fitted per-sport production model.

Input CSV must contain the feature columns: gap, open_line, rest_h, rest_a,
b2b_h, b2b_a, month, hold, disp, n_books, open_over, open_under.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd

from . import config as C
from . import models as M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", required=True, choices=list(C.SPORTS))
    ap.add_argument("--period", default=None)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    period = args.period or C.SPORTS[args.sport]["primary"]
    res = json.loads((C.OUT / f"{args.sport}_{period}.json").read_text(encoding="utf-8"))
    mm = res["production"]["movement"]
    df = pd.read_csv(args.csv)
    missing = [c for c in mm["features"] if c not in df.columns]
    if missing:
        raise SystemExit(f"missing feature columns: {missing}")
    df["pred_move"] = M.predict_movement(mm, df)
    sd = C.sigma_for(args.sport, period)
    df["side"] = np.where(df.pred_move >= C.THRESHOLD_SD * sd, "over",
                          np.where(df.pred_move <= -C.THRESHOLD_SD * sd, "under", "no_play"))
    df["breakeven"] = 1.0 / df["open_over"].where(df.side == "over", df["open_under"])
    df["p_close_proxy"] = np.clip(0.5 + df.pred_move / (2.0 * sd), 0.01, 0.99)
    df["clv_proxy"] = df["p_close_proxy"].where(df.side == "over", 1 - df["p_close_proxy"]) - df["breakeven"]
    cols = [c for c in ["event_id", "game", "side", "open_line", "open_over", "open_under",
                        "pred_move", "clv_proxy"] if c in df.columns]
    out = df[df.side != "no_play"][cols]
    print(out.to_string(index=False))
    if args.out:
        out.to_csv(args.out, index=False)
        print("wrote", args.out)


if __name__ == "__main__":
    main()
