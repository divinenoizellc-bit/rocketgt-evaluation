# Prospective plan and pre-registration template

The retrospective evidence is spent. The next admissible evidence is prospective,
on a price the user can actually obtain. This is the template to freeze **before**
the first pick of a new test.

## Fixed rules (do not change after looking)

- **Primary endpoint:** mean CLV vs the closing price, day-clustered, one-sided 5%.
  Minimum detectable / target: **+2 pp**. Secondary: Brier vs de-vigged book
  (clustered Diebold–Mariano), ROI with day-clustered CI, calibration 3 pp / 5 pp.
- **Sample:** 300 picks per family before any stop/continue decision; 196 bets
  detect +1 pp CLV, 1,230 distinguish 55% from 50% beat-close. Report the MDE.
- **Price path:** the price actually obtained (manual theScore entry), plus the
  ESPN/DraftKings benchmark at decision time and the close. The opener is not
  executable; a pick at an opener price that is no longer available is invalid.
- **Selection:** one pre-registered family, one model version, one side per event.
- **Multiplicity:** pre-register all families; Holm over them; report family alpha.
- **Spend-once:** opening the prospective sample ends retrospective tuning. No
  re-entry with a "repaired" model without new information.
- **Kill rule:** 300 picks with mean CLV ≤ 0 → kill the family. Do not scale stakes
  before a positive, clustered CLV interval.
- **Staking:** none until the CLV bar clears; then ≤¼ Kelly, 2% cap, 20% drawdown
  stop. Full Kelly at a plausible +2.5 pp edge had a −62.8% median max drawdown.

## Pre-registration (fill before the first pick)

| Field | Value |
|---|---|
| Family (sport / market / period) | e.g. NHL full-game totals, open only |
| Model version + artifact hash | |
| Feature cutoff (point-in-time) | |
| Price source and decision time | |
| Opening rule (first sighting / source-reported) | |
| Side rule (sign of gap, tier) | |
| Qualification threshold | |
| Primary endpoint | mean CLV, +2 pp, day-clustered 5% |
| Secondary endpoints | Brier/DM, ROI CI, calibration |
| Sample target / MDE | |
| Multiplicity family | |
| Kill/stop rule | 300 picks, CLV ≤ 0 |
| Reviewer / date | |

## Daily workflow

1. **Before any pick:** `tools/price_guard.py --sport nba|nhl` — if the status is
   not OK (or the price is not the executable theScore price), do not bet.
2. **Log the pick** in the app/manual ledger with the exact price and time.
3. **After the slate:** `tools/clv_ledger.py --sport all` — read the CLV, not the
   ROI. A positive ROI with negative CLV is luck.
4. **Weekly:** check the sample count and the clustered CLV interval. Do not peek
   at the evaluation result before the pre-registered sample is complete.
5. **At 300 picks:** continue only if mean CLV > 0 with the clustered interval
   excluding zero; otherwise kill the family.

## First families to test (in order)

1. **NHL full-game totals, opening-line movement (the 2026-11-12 candidate).**
   Rule: at the opener, predict the close-open move with
   `audit/recompute/edge_hunt/nhl_production_model.json`; bet over when the
   predicted move ≥ +0.25 goals, under when ≤ −0.25; take the opener price. The
   independent walk-forward evidence is CLV **+2.96%** [2.29, 3.62] on 316 picks,
   positive in all 7 seasons, with a same-games random-side placebo at −1.44%.
   The unified system confirms the sign on its own data: **116 picks, CLV +3.87%**
   [2.61, 5.05], 5/7 seasons positive; the pick count differs by opening-line file
   and threshold. Prospective bar: 300 picks, mean CLV > 0 with the clustered
   interval excluding zero; kill otherwise. Record the actual theScore opener and
   the ESPN/DraftKings benchmark.
2. **CBB full-game totals, opening-line movement (second candidate).**
   Rule: same construction with the system's threshold **1.284 points** (0.107 ×
   12-point sigma). Retrospective: **971 picks, CLV +1.35%** [0.64, 2.06], ROI
   +2.96% [−2.90, +8.71], 5/7 seasons positive; same-games random-side placebo
   −2.38%; opposite side −6.10%. Caveat: **885 of 971 picks are unders** and the fair
   total averages 4.27 points below the open on the selected games, so this is a
   directional opening-total signal, not a balanced model. Prospective bar: 300
   picks, mean CLV > 0, and the under share must not drift above 95% without CLV;
   kill otherwise.
3. **NHL full-game totals, gap rule** — bet toward the ratings fair total when
   |fair − open| ≥ 0.5. Broader (1,607 picks) with CLV +0.82% [0.58, 1.06] and ROI
   +5.19% [0.61, 9.61], but over-biased and weak in the last three seasons. Use as a
   fallback/volume test, not the primary.
4. **NFL full-game totals** — watchlist only. At the primary threshold the system has
   **97 picks** (n < 100), CLV +2.17% [0.70, 3.76], ROI −6.67%; at 0.08σ there are 280
   picks, CLV +1.09% [0.25, 2.05], ROI −2.85%. Do not promote until the primary
   sample clears 100 picks with positive CLV seasons.
5. **NBA full-game totals, open only** — the largest live sample and the availability
   feed is on disk. The system says **no_edge** (895 picks, CLV −2.34%); only a
   prospective test of a different live construction could change that.
6. **CBB 1st-half totals** — only after a period-range gate and population/venue
   identity resolution; the historical headline is an artifact.

Do not add a family because a retrospective slice looks good. The family list is
fixed here, before the first prospective pick.

## Required evidence to close this phase

- A dated pre-registration file matching the table above.
- A dated ledger with every pick, price, decision time, close and CLV.
- A clustered CLV report (`reports/clv/`) with the sample count and MDE.
- A written sign-off or kill decision against the pre-registered bar.
