# Sports RocketGT — unified six-sport system report

Generated 2026-11-12T23:01:34.400478+00:00 · mode `primary`

## What this system does

One command loads the retained six-sport totals history, applies the period-range
plausibility gate and the NHL shootout settlement rule, builds causal pre-open team
ratings, fits a **movement model** (close − open) and a **calibrated outcome model**
(fair total → over probability), then runs a season-by-season walk-forward backtest.
For each sport/period it reports CLV, ROI, Brier/Diebold–Mariano and an explicit edge
status. No test-season information is used in fitting.

## Per-sport results

| sport / period | OOS games | primary picks | CLV | CLV 95% CI | ROI | edge status |
|---|---:|---:|---:|---|---:|---|
| NBA/fg | 8909 | 895 | -2.34% | [-2.95%, -1.77%] | -4.39% | **no_edge** |
| NHL/fg | 9132 | 116 | +3.87% | [+2.61%, +5.05%] | +0.29% | **candidate** |
| NFL/fg | 1960 | 97 | +2.17% | [+0.70%, +3.76%] | -6.67% | **insufficient** |
| NCAAB/fg | 37593 | 971 | +1.35% | [+0.64%, +2.06%] | +2.96% | **candidate** |
| NCAAF/fg | 9711 | 122 | -2.42% | [-3.01%, +0.39%] | -0.74% | **no_edge** |
| MLB/fg | 15352 | 7 | +2.35% | [-2.77%, +8.07%] | +8.53% | **insufficient** |

## Edge status

### Candidate: NHL/fg

- Primary threshold: |predicted close−open| ≥ **0.250** (sigma 2.34).
- Picks: **116**; mean CLV **+3.87%** [+2.61%, +5.05%]; p(CLV≤0) = 0.0.
- ROI +0.29% [-14.65%, +15.93%], hit 53.1%, sides {'over': 83, 'under': 33}.
- Positive CLV seasons: 5/7.
- Edge reason: CLV CI excludes 0; 5/7 seasons positive.

### Candidate: NCAAB/fg

- Primary threshold: |predicted close−open| ≥ **1.284** (sigma 12.00).
- Picks: **971**; mean CLV **+1.35%** [+0.64%, +2.06%]; p(CLV≤0) = 0.0008333333333333334.
- ROI +2.96% [-2.90%, +8.71%], hit 53.9%, sides {'over': 86, 'under': 885}.
- Positive CLV seasons: 5/7.
- Edge reason: CLV CI excludes 0; 5/7 seasons positive.

- **NBA/fg: no_edge** — primary CLV interval includes 0.
- **NFL/fg: insufficient** — primary n < 100.
- **NCAAF/fg: no_edge** — primary CLV interval includes 0.
- **MLB/fg: insufficient** — primary n < 100.

## What the evidence means

- **A candidate is a CLV signal, not a proven money-maker.** The primary bar is a
  positive, day-clustered CLV interval with positive seasons; ROI is reported and may
  still cross zero at the available sample size.
- **No edge** means the tested movement/outcome construction did not survive out-of-time.
  It does not mean no possible edge exists in untested markets or with information not in
  this data (injuries, goalies, weather, lineups).
- **The historical prices are BMR/BetOnline consensus**, not theScore Bet Arizona.
  Any live use must log the executable theScore price and re-check CLV prospectively.

## Reproduce

```powershell
$py = 'C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe'
cd 'C:\Users\psand\Desktop\Sports RocketGT'
& $py -m system.run --sport all --period primary
& $py -m system.run --sport NHL --period all --quick
```

## Files

- `system/config.py`, `data.py`, `ratings.py`, `models.py`, `backtest.py`, `run.py`, `predict.py`
- `system/results/*.json` — per-sport OOS metrics and production models
- `system/REPORT.md` — this report
- `audit/EDGE-HUNT.md` — the independent edge hunt and the validated NHL candidate
- `tools/clv_ledger.py`, `tools/price_guard.py`, `tools/period_bounds.py` — operational measurement