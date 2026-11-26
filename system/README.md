# Sports RocketGT — unified six-sport system

One package that runs the same evidence pipeline for **NBA, NHL, NFL, MLB, CBB and CFB**:

```
raw totals history → plausibility gate → NHL shootout settlement → consensus
→ causal pre-open ratings/features → movement model + calibrated outcome model
→ season-by-season walk-forward → CLV / ROI / Brier / DM / edge status
```

## Commands

```powershell
$py = 'C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe'
cd 'C:\Users\psand\Desktop\Sports RocketGT'

# all six sports, primary market in each
& $py -m system.run --sport all --period primary

# one sport, all its supported periods
& $py -m system.run --sport NHL --period all

# smoke run (last four seasons, NHL)
& $py -m system.tests.smoke

# regenerate the report from the last summary
& $py -m system.run --report-only
```

Outputs:

- `system/results/{SPORT}_{period}.json` — OOS metrics, thresholds, outcome model,
  edge status, production model.
- `system/results/summary.json` — all groups.
- `system/REPORT.md` — per-sport evidence and edge status.

## Modules

| file | responsibility |
|---|---|
| `config.py` | sports, periods, sigmas, feature list, thresholds |
| `data.py` | load `Game Results/output/all_totals.csv`, bounds gate, shootout correction, consensus |
| `ratings.py` | causal EWMA team ratings, fair total, gap/rest/b2b features |
| `models.py` | OLS movement model; fair-total normal outcome model + Platt calibration |
| `backtest.py` | walk-forward, CLV, ROI, Brier/DM, edge status, production fit |
| `report.py` | `REPORT.md` |
| `predict.py` | score a live CSV with a fitted production model |
| `tests/smoke.py` | real end-to-end NHL smoke run |

## Method notes

- **Causality:** a game on date D uses only team ratings from games dated before D;
  the close is the target, never a feature; the test season is never used in fitting.
- **Plausibility gate:** `tools/period_bounds.py` rejects full-game numbers in period
  columns (the CBB 1st-half artifact).
- **NHL settlement:** the shootout tally is removed from the full-game actual, matching
  the market rule.
- **Movement model:** predicts `close − open`; the edge is the side of the predicted
  move, not the game total.
- **Outcome model:** fair total → normal over probability, then Platt calibration on the
  training seasons; evaluated with Brier/Diebold–Mariano against the de-vigged book.
- **Edge status:** `candidate` only if the primary threshold has n ≥ 100, the day-clustered
  CLV interval excludes zero, and ≥60% of seasons are CLV-positive. `no_edge` otherwise;
  `insufficient` when n < 100.
- **Thresholds:** the primary threshold is `0.107 × sigma` (the 0.25-goal NHL point),
  with 0.05 / 0.08 / 0.13 sensitivity rows.

## Limits

- Historical prices are BMR/BetOnline consensus, **not theScore Bet Arizona**. Live use
  requires the executable price and prospective CLV logging.
- The system is a measurement and candidate-discovery system. A `candidate` is a CLV
  signal, not proof of profit; ROI intervals may still cross zero.
- Automated live inputs exist for NBA/NHL (`lines.sqlite`, `pregame_nba.sqlite`);
  for other sports use `system/predict.py --csv` with the feature template or the
  existing daily package.
- The NHL candidate is documented in `audit/EDGE-HUNT.md` and must pass the 300-pick
  prospective test in `audit/PROSPECTIVE-PLAN.md` before staking.
