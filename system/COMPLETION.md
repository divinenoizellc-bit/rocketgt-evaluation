# Sports RocketGT — completion report

**Date:** 2026-11-12 · **Status:** six-sport system built and run; **two CLV candidates**
(NHL, CBB), no proven ROI edge; prospective test is the only remaining evidence.

## Goal criteria

| # | Criterion | Status | Evidence |
|---:|---|---|---|
| 1 | Unified, reproducible six-sport system | **Met** | `system/` package; `python -m system.run --sport all --period primary` ran all six; data gate, NHL shootout, causal features, movement + calibrated outcome model, walk-forward CLV/Brier/ROI |
| 2 | Per-sport OOS evidence + edge status | **Met** | `system/REPORT.md` table: 2 candidates, 2 no_edge, 2 insufficient; `system/results/*.json` |
| 3 | At least one validated edge candidate + 300-pick plan + predictor | **Met** | NHL (audit 316 picks +2.96% CLV, 7/7 seasons; system 116 picks +3.87%, 5/7) and CBB (971 picks +1.35%, 5/7); `audit/PROSPECTIVE-PLAN.md`; `system/predict.py` tested on NHL/CBB OOS rows |
| 4 | Operational CLV ledger, price guard, period bounds | **Met** | `tools/clv_ledger.py` wrote `reports/clv/clv_20261112T144407Z.*`; `tools/price_guard.py` flagged a real line move (221.5→222.5, PRICE_WORSE); `tools/period_bounds.py` rejects CBB h1 142.0, accepts 68.0 and NHL fg 6.5 |
| 5 | All scripts compile; full run passes; final completion report | **Met** | 11/11 `system` files compile; smoke test OK; all-six run exit 0; this report |

## Per-sport results (walk-forward, primary full-game)

| sport | OOS games | primary picks | CLV | CLV 95% CI | ROI | edge status |
|---|---:|---:|---:|---|---:|---|
| NBA | 8,909 | 895 | **−2.34%** | [−2.95%, −1.77%] | −4.39% | no_edge |
| NHL | 9,132 | 116 | **+3.87%** | [+2.61%, +5.05%] | +0.29% | **candidate** |
| NFL | 1,960 | 97 | +2.17% | [+0.70%, +3.76%] | −6.67% | insufficient |
| CBB | 37,593 | 971 | **+1.35%** | [+0.64%, +2.06%] | +2.96% | **candidate** |
| CFB | 9,711 | 122 | −2.42% | [−3.01%, +0.39%] | −0.74% | no_edge |
| MLB | 15,352 | 7 | +2.35% | [−2.77%, +8.07%] | +8.53% | insufficient |

The **NHL** result is confirmed by the independent edge hunt on per-sport BMR files:
316 picks, **+2.96% CLV** [2.29, 3.62], positive in **7/7** seasons, same-games random-side
placebo −1.44%, opposite side −5.83%. The system's pick count differs because it uses the
combined `all_totals.csv` consensus and a 0.107σ threshold; both runs agree on the sign.

The **CBB** result is a new candidate: 971 picks, +1.35% CLV, +2.96% ROI, 5/7 seasons
positive, same-games random-side placebo −2.38%, opposite side −6.10%. Caveat: **885 of
971 picks are unders**, and the fair total averages 4.27 points below the open on the
selected games; it is a directional opening-total signal, not a balanced model.

The outcome model is **not better than the de-vigged book**: NHL Brier delta +0.00054
(DM t 2.04), CBB +0.00009 (t −1.19), NBA/CFB/MLB positive deltas. The candidates are
movement/CLV edges, not outcome-prediction edges.

## What is built

```
system/
  config.py     six sports, periods, sigma, features, thresholds
  data.py       all_totals load, plausibility gate, NHL shootout, consensus
  ratings.py    causal EWMA team ratings, fair total, gap/rest/b2b
  models.py     OLS movement model; normal outcome model + Platt calibration
  backtest.py   walk-forward, CLV, ROI, Brier/DM, edge status, production fit
  report.py     REPORT.md
  run.py        CLI: all sports / one sport / all periods / quick
  predict.py    live CSV scoring with a fitted production model
  tests/smoke.py
  REPORT.md     per-sport results
  CANDIDATES.md deep candidate evidence and caveats
```

## Operational verification

- **CLV ledger:** `reports/clv/clv_20261112T144407Z.{json,md}`; reads the live
  `pick_grades`/`picks` DBs; NBA tiers reported (rest n=102, top10 n=17, top25 n=35,
  top50 n=30) with CLV and ROI.
- **Price guard:** `reports/price_guard/` latest run; the Toronto @ Philadelphia future
  test was flagged **LINE_MOVED, PRICE_WORSE** (221.5 → 222.5), exactly the intended
  behavior; an earlier unchanged-line test returned **OK, EV +5.9%**.
- **Period bounds:** CBB h1 142.0 rejected; CBB h1 68.0, NHL fg 6.5, MLB f5 4.5 accepted.

## Honest limitations

- The historical prices are **BMR/BetOnline/Bovada consensus**, not theScore Bet Arizona.
  The candidates must be tested at the actual executable theScore opener.
- **No proven ROI edge.** NHL system ROI +0.29% [−14.65%, +15.93%]; CBB +2.96%
  [−2.90%, +8.71%]. CLV is the leading evidence; ROI intervals cross zero.
- **CBB is 91% unders** with a large fair-vs-open gap; it may be a book-specific opener
  bias or a ratings-level bias. Treat it as a second, less-clean candidate.
- **NFL** is 3 picks short of the n≥100 bar at the primary threshold; it is a watchlist,
  not a candidate. **MLB** has only 7 primary picks; **NBA/CFB** are no_edge.
- The system's outcome model is not better than the market; it is included for
  completeness and calibration, not as an edge.
- Live automated inputs exist for NBA/NHL; other sports use the CSV predictor or the
  existing daily packages. No new feed or theScore API was added.

## Next action (prospective)

1. **NHL:** 300 picks at |pred| ≥ 0.25 goals at the actual theScore opener; log CLV;
   kill if mean CLV ≤ 0. Primary reference: `audit/EDGE-HUNT.md`.
2. **CBB:** 300 picks at |pred| ≥ 1.284 points; same protocol; monitor the under share
   and stop if the opener stops moving or the under share exceeds 95% without CLV.
3. **NFL:** do not promote until the primary sample clears 100 picks with positive CLV
   seasons. **MLB/NBA/CFB:** no current candidate.
4. **No staking** until the prospective CLV bar clears; the audit's 0/5 staking
   preconditions remain.

## Evidence map

- `system/REPORT.md` — per-sport OOS table and edge status
- `system/CANDIDATES.md` — candidate detail, placebo, threshold sensitivity, caveats
- `system/results/*.json`, `*_oos.csv` — per-sport evidence and OOS rows
- `audit/EDGE-HUNT.md` — independent NHL hunt
- `audit/PROSPECTIVE-PLAN.md` — pre-registration and kill rules
- `audit/Sports-RocketGT-FULL-AUDIT.md`, `audit/CORRECTED-ANALYSIS.md` — system audit
- `tools/clv_ledger.py`, `tools/price_guard.py`, `tools/period_bounds.py`
- `reports/clv/`, `reports/price_guard/` — dated operational outputs
