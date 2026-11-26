# Sports RocketGT — Audit Report Set

**Audit date:** 2026-11-11 · **Folder:** `C:\Users\psand\Desktop\Sports RocketGT`
**Bottom line:** a carefully engineered, unusually honest betting research system with **no demonstrated ROI edge**, a **data artifact as its only positive backtest headline**, and a measurement design too weak to tell the difference on its own. The follow-up hunt found **two CLV candidates** (NHL, CBB) that still need prospective validation; no model is production-acceptable and `MODEL_STATUS.json`'s "no bettable picks" posture is correct.

## Start here

| Order | File | What it answers |
|---|---|---|
| 1 | [`Sports-RocketGT-FULL-AUDIT.md`](<Sports-RocketGT-FULL-AUDIT.md>) | **Master synthesis.** Verdict, system inventory, formula verdict, backtest verdict, market math, per-sport enhancements, non-overfitting backtest plan, roadmap, falsifiers. |
| 2 | [`01-data.md`](<01-data.md>) | Every data asset with row counts, coverage, integrity findings (CBB period contamination, 221/351 out-of-bounds rows, live-odds thinness), source matrix, ranked gaps. |
| 3 | [`02-math.md`](<02-math.md>) | 21-defect register (M-01…M-21) with file:line, the formula reference card across all three layers, claims-vs-code contradictions. |
| 4 | [`03-backtests.md`](<03-backtests.md>) | Independent recomputation of every backtest: per-sport verdicts, the CBB artifact, Brier/DM skill tests, power, multiplicity, leakage/overfitting, CLV, live-model governance. |
| 5 | [`04-enhancements.md`](<04-enhancements.md>) | Market reality (price math, 1.80 trap, sample sizes, Kelly), per-sport upgrade plans, anti-overfitting protocol, 30/60/90 roadmap, honest success probability. |
| 6 | [`CAPABILITIES-2026-11-11.md`](<CAPABILITIES-2026-11-11.md>) | Installed capability stack (sportsdata MCP, SQL tools, data-analytics skills, project skill), verification, limits, immediate uses. |
| 7 | [`CORRECTED-ANALYSIS.md`](<CORRECTED-ANALYSIS.md>) | Post-audit E1–E6 recomputation: period gate, shootout correction, open-bet CLV, Brier/DM, alternative gates, opener decay. |
| 8 | [`STATUS-2026-11-12.md`](<STATUS-2026-11-12.md>) | Current state, what is built, what is missing, next executable action. |
| 9 | [`PROSPECTIVE-PLAN.md`](<PROSPECTIVE-PLAN.md>) | Pre-registration template and the only admissible next evidence (prospective CLV). |
| 10 | [`EDGE-HUNT.md`](<EDGE-HUNT.md>) | The edge search: the surviving NHL opening-line candidate, its evidence, stress tests and limits; everything else failed. |
| 11 | [`../system/REPORT.md`](<../system/REPORT.md>) | Unified six-sport system: per-sport walk-forward CLV/Brier/ROI and edge status. |
| 12 | [`../system/COMPLETION.md`](<../system/COMPLETION.md>) | Completion report: criteria, results, two CLV candidates, limits, next prospective test. |
| 13 | [`../system/CANDIDATES.md`](<../system/CANDIDATES.md>) | Detailed NHL and CBB candidate evidence, placebo/opposite tests, threshold sensitivity, caveats. |
| — | [`../tools/`](<../tools/>) | Operational `clv_ledger.py`, `price_guard.py`, `period_bounds.py` (reports under `../reports/`). |

## Evidence

All scripts and machine-readable outputs are in [`recompute/`](<recompute/>). Key files:

- `backtest_metrics.csv` — one row per sport × family cohort (bets, hit, ROI, CI, epochs, calibration, CLV).
- `backtest_checks.json` — accounting, Diebold–Mariano skill tests, power, multiplicity, live-model verification, artifact block.
- `backtest_skill.json` — all-quote Brier/DM comparisons.
- `formula_checks.json`, `row_checks.json`, `live_checks.json`, `db_checks.json` — math and live-artifact reproductions.
- `edge_math.json` — price/hold/break-even, required sample sizes, Kelly/drawdown Monte Carlo.
- `data_inventory.json` — filesystem, databases, coverage, cohort, and source roll-up.
- `market_math.json` — break-even and EV-threshold tables.

Reproduction commands are in Appendix B of the master report.

## The five findings that matter

1. **CBB +6.42% is a data artifact.** 41/550 bets on impossible 1st-half lines (120–173); 41/41 won. Ex-artifact: 509 bets, **−0.39%** (stricter cut −3.04%). The source defect is systemic: 221 open / 351 close rows out of bounds across all sports.
2. **No model beats the de-vigged market.** NHL Brier worse at DM t=+3.23 (p=0.001) and t=+3.99 (p=0.000); live registries agree; MLB's model weight is exactly 0 (market clone); the NBA pilot loses −4.8% on 5,028 bets.
3. **The EV gate is not conservative.** Predicted point EV overstates realised ROI by 6–10 pp; the 5th-percentile-of-192-draws gate is inoperative (33/39 families produced 0 bets).
4. **NHL target/grading includes shootout goals.** Correcting it moves the NHL result from −0.08% to **−0.85%**; live grades are wrong for SO games.
5. **The system is underpowered and mis-measured.** 7,195 total bets; +2% ROI needs ≈8,700–25,000; CLV needs 196–1,230. Live pick governance is inconsistent (NBA TEST ONLY, NHL blank), the send filter is print-only, and the app campaign has never run.

## What to do first

1. Period-range plausibility gate + re-audit all cohorts.
2. Fix the NHL shootout target/grade.
3. Replace the conservative-EV gate with calibrated p + explicit σ_p haircut; report σ_p and MDE.
4. Make CLV the primary KPI; complete `CLV_SD` for all sports/periods.
5. Stale-opener guard + dual-price logging (opener / at-decision / close).
6. Register a prospective shadow ledger and a pre-registration template before any model work.

**Do not stake money on the current system.** 0 of 5 preconditions for staking are met.
