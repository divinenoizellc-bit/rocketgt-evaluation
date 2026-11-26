"""Movement edge model and calibrated outcome model."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize

from . import config as C


def fit_movement(df: pd.DataFrame) -> dict:
    X = df[C.FEATURES].to_numpy(float)
    y = df["target"].to_numpy(float)
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd == 0] = 1.0
    A = np.c_[np.ones(len(X)), (X - mu) / sd]
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    return {"features": C.FEATURES, "mu": mu.tolist(), "sd": sd.tolist(), "coef": coef.tolist(),
            "n_train": int(len(df)), "resid_sd": float((y - A @ coef).std(ddof=1)),
            "target_sd": float(y.std(ddof=1))}


def predict_movement(model: dict, df: pd.DataFrame) -> np.ndarray:
    X = df[model["features"]].to_numpy(float)
    mu = np.array(model["mu"]); sd = np.array(model["sd"])
    A = np.c_[np.ones(len(X)), (X - mu) / sd]
    return A @ np.array(model["coef"])


def _platt(p: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    y = np.asarray(y, float)
    z = np.log(p / (1 - p))
    mask = np.isfinite(y)
    z, y = z[mask], y[mask]
    if len(np.unique(y)) < 2:
        return 1.0, 0.0

    def nll(ab):
        a, b = ab
        q = 1.0 / (1.0 + np.exp(-(a * z + b)))
        q = np.clip(q, 1e-9, 1 - 1e-9)
        return -np.mean(y * np.log(q) + (1 - y) * np.log(1 - q))

    r = minimize(nll, x0=np.array([1.0, 0.0]), method="L-BFGS-B")
    return float(r.x[0]), float(r.x[1])


def fit_outcome(df: pd.DataFrame) -> dict:
    """Fair-total normal model, then Platt calibration on the close line."""
    resid = (df["actual"] - df["fair"]).to_numpy(float)
    sigma = float(np.std(resid, ddof=1)) if len(resid) > 2 else 10.0
    if not np.isfinite(sigma) or sigma <= 0:
        sigma = 10.0
    p = stats.norm.cdf((df["fair"].to_numpy(float) - df["close_line"].to_numpy(float)) / sigma)
    y = df["y_over"].to_numpy(float)
    mask = np.isfinite(y)
    a, b = _platt(p[mask], y[mask])
    return {"sigma": sigma, "a": a, "b": b, "n_train": int(mask.sum())}


def predict_outcome(model: dict, df: pd.DataFrame) -> np.ndarray:
    p = stats.norm.cdf((df["fair"].to_numpy(float) - df["close_line"].to_numpy(float)) / model["sigma"])
    p = np.clip(p, 1e-6, 1 - 1e-6)
    z = np.log(p / (1 - p))
    return 1.0 / (1.0 + np.exp(-(model["a"] * z + model["b"])))


def production_models(df: pd.DataFrame) -> dict:
    return {"movement": fit_movement(df), "outcome": fit_outcome(df), "n": int(len(df)),
            "date_min": str(df["date"].min().date()), "date_max": str(df["date"].max().date())}
