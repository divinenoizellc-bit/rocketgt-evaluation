# Candidate edge evidence — 2026-11-12

The unified system produced **two CLV candidates** and **no proven ROI edge**. This file
records the candidate evidence, the failed sports, and the exact prospective test.

## Candidate 1 — NHL full-game totals, opening-line movement

**Rule:** at the opener, bet **over** when the predicted close−open move ≥ +0.25 goals,
**under** when ≤ −0.25; take the opener price. Model: OLS on `gap = fair − open`,
`open_line`, rest/back-to-back, month, hold, dispersion, book count.

| metric | unified system (all_totals consensus) | independent edge hunt (per-sport BMR files) |
|---|---:|---:|
| OOS games | 9,132 | 9,134 |
| primary picks | 116 | 316 |
| mean CLV | **+3.87%** | **+2.96%** |
| CLV 95% CI | [+2.61%, +5.05%] | [+2.29%, +3.62%] |
| ROI | +0.29% [−14.65%, +15.93%] | +5.17% [−4.31%, +15.81%] |
| hit | 53.1% | 55.8% |
| positive CLV seasons | 5/7 | 7/7 |
| sides | 83 over / 33 under | 207 over / 109 under |
| placebo (same games, random side) | — | −1.44% [−2.16%, −0.73%] |
| opposite side | — | −5.83% (model beats it 82%) |

Threshold sensitivity in the unified system:

| threshold | picks | CLV | ROI |
|---|---:|---:|---:|
| 0.05σ (0.117) | 2,067 | +0.80% | +3.22% |
| 0.08σ (0.187) | 497 | +2.35% | +6.47% |
| **0.107σ (0.250)** | **116** | **+3.87%** | **+0.29%** |
| 0.13σ (0.304) | 31 | +5.25% | +5.12% |

The two implementations use different opening-line files (combined `all_totals.csv`
vs per-sport BMR files) and different thresholds, so the pick counts differ. The sign,
the CLV-positive direction, and the all-season robustness agree. The **primary reference**
is [`audit/EDGE-HUNT.md`](<C:\Users\psand\Desktop\Sports RocketGT\audit\EDGE-HUNT.md>)
(316 picks, +2.96% CLV, positive 7/7); the unified system confirms it on its own data.

**Verdict:** CLV candidate; ROI not proven; the historical prices are BetOnline/Bovada,
not theScore. Prospective 300 picks at the actual theScore opener is the only next test.

## Candidate 2 — CBB full-game totals, opening-line movement

**Rule:** same construction, primary threshold **1.284 points** (0.107 × 12-point sigma).

| metric | value |
|---|---:|
| OOS games | 37,593 |
| primary picks | **971** |
| mean CLV | **+1.35%** |
| CLV 95% CI | [+0.64%, +2.06%] |
| ROI | +2.96% [−2.90%, +8.71%] |
| hit | 53.9% |
| positive CLV seasons | 5/7 |
| sides | 86 over / **885 under** |
| same-games random-side placebo | −2.38% [−3.01%, −1.74%] |
| opposite side | −6.10% (model beats it 64%) |
| always-under at the opener, all CBB games | CLV −2.38%, ROI −5.61% |

By season (n, ROI, CLV):

| season | n | ROI | CLV |
|---|---:|---:|---:|
| 5892 | 104 | +6.4% | +3.04% |
| 25541 | 419 | +4.0% | −0.44% |
| 35279 | 19 | +10.8% | −0.21% |
| 38103 | 77 | +5.4% | +2.84% |
| 38305 | 127 | −1.4% | +3.73% |
| 44306 | 80 | −10.3% | +1.88% |
| 64621 | 145 | +6.4% | +2.34% |

**Caveats that matter:**

- **91% of picks are unders.** The model's fair total averages **4.27 points below** the
  opening line on the selected games; the close moves down about 1 point. The edge is a
  conditional **opening-total overpricing/unders** signal, not a balanced two-sided model.
- **Always-under loses** (CLV −2.38%); the selection of the largest negative gaps is doing
  the work, and that selection is a **tail** (2.6% of games).
- The ROI interval crosses zero; this is a CLV candidate, not a proven money-maker.
- Historical prices are BetOnline/Bovada consensus; theScore is unverified.

**Verdict:** second CLV candidate; more picks but a directional/unders concentration and a
large fair-vs-open gap make it less clean than NHL. Test it prospectively on the same
300-pick protocol; do not stake on the retrospective result.

## Watchlist — NFL full-game totals

At the system's primary threshold (0.107σ = 1.44 points) there are only **97 picks**,
CLV **+2.17%** [+0.70%, +3.76%], ROI −6.67%: **insufficient** by the pre-registered n≥100
bar. At the secondary 0.08σ (1.08 points) threshold: **280 picks**, CLV **+1.09%**
[+0.25%, +2.05%], ROI −2.85%. The NFL has only six OOS seasons and 1,960 games; treat it
as a watchlist, not a candidate.

## No edge — NBA, CFB, MLB

| sport | OOS games | primary picks | CLV | status |
|---|---:|---:|---:|---|
| NBA | 8,909 | 895 | −2.34% [−2.95%, −1.77%] | no_edge |
| CFB | 9,711 | 122 | −2.42% [−3.01%, +0.39%] | no_edge |
| MLB | 15,352 | 7 | +2.35% [−2.77%, +8.07%] | insufficient |

The outcome model is also not better than the de-vigged book in these sports (Brier/DM in
the per-sport JSON: NBA/CFB/MLB positive delta; CBB delta +0.00009 with DM t −1.19; NHL
delta +0.00054, DM t 2.04 in the system run). The movement candidates are CLV-only.

## What to do next

1. **NHL:** 300 picks at |pred| ≥ 0.25 goals, actual theScore opener, log CLV, kill if
   mean CLV ≤ 0. This is the primary test.
2. **CBB:** 300 picks at |pred| ≥ 1.284 points, same protocol; record the under share and
   stop if the opener stops moving or the under concentration exceeds 95% with no CLV.
3. **NFL:** do not test yet; the n<100 primary result is not a candidate.
4. **No staking** until the prospective CLV bar clears; the 0/5 staking preconditions from
   the audit remain.

## Evidence files

- `system/results/NHL_fg.json`, `NHL_fg_oos.csv`
- `system/results/NCAAB_fg.json`, `NCAAB_fg_oos.csv`
- `system/results/NFL_fg.json`, `NFL_fg_oos.csv`
- `system/results/{NBA,NCAAF,MLB}_fg.json`
- `audit/EDGE-HUNT.md` — independent NHL hunt, placebo/opposite tests, full caveats
- `audit/PROSPECTIVE-PLAN.md` — pre-registration and kill rules
