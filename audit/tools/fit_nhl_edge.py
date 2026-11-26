"""Fit the production NHL opening-line movement model on all retained data."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
OUT = ROOT / "audit" / "recompute" / "edge_hunt"
sys.path.insert(0, str(ROOT / "audit" / "tools"))
import edge_hunt as E  # noqa: E402

FEATS = ["gap", "open_line", "rest_h", "rest_a", "b2b_h", "b2b_a", "month", "hold", "disp", "n_books"]


def main():
    d = E.load_rows()
    g = E.consensus(d)
    sg = g[g["sport"] == "NHL"].copy()
    sg = sg.merge(E.add_ratings(sg), on="event_id", how="inner")
    sg["target"] = sg["close_line"] - sg["open_line"]
    X = sg[FEATS].to_numpy(float)
    y = sg["target"].to_numpy(float)
    mu = X.mean(axis=0); sd = X.std(axis=0); sd[sd == 0] = 1.0
    A = np.c_[np.ones(len(X)), (X - mu) / sd]
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ coef
    model = {
        "purpose": "NHL full-game totals opening-line movement (predict close-open). Bet at the opener in the predicted direction when |pred| >= 0.25.",
        "features": FEATS,
        "mu": mu.tolist(), "sd": sd.tolist(), "coef": coef.tolist(),
        "intercept": float(coef[0]),
        "n_train": int(len(sg)),
        "date_min": str(sg.date.min().date()), "date_max": str(sg.date.max().date()),
        "target_sd": float(y.std(ddof=1)), "resid_sd": float(resid.std(ddof=1)),
        "threshold": 0.25,
        "note": "Retrospective fit on BMR/consensus opening totals. Live theScore prices are unverified; use the prospective plan.",
    }
    (OUT / "nhl_production_model.json").write_text(json.dumps(model, indent=1), encoding="utf-8")
    print(json.dumps({k: model[k] for k in ("n_train", "date_min", "date_max", "target_sd", "resid_sd", "intercept")}, indent=1))
    print("coef", dict(zip(["intercept"] + FEATS, [round(float(c), 5) for c in coef])))
    # in-sample sanity
    pred = A @ coef
    print("in-sample MAE", float(np.abs(pred - y).mean()), "naive", float(np.abs(y).mean()))


if __name__ == "__main__":
    main()
