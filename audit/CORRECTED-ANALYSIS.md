# Corrected analysis — E1–E6

**Generated from the retained cohorts on 2026-11-11/12. Post-hoc corrections of already-spent retrospective samples. This is diagnostic evidence, not fresh prospective evidence and not a profitability claim.**

Method: exact re-use of the pipeline predictions and quotes; no new model is fitted. E3/E5/E6 use the E1-cleaned cohorts (out-of-bounds period lines excluded). CLV = no-vig consensus closing probability at the pick line minus the breakeven of the pick price, with the line shift approximated by the cohort's residual sd. Day-cluster bootstrap = 1,200 resamples.

---

## E1 — period-range plausibility gate

| sport | bets | out-of-bounds | as-reported ROI | clean ROI | clean 95% CI | clean p(ROI≤0) |
|---|---:|---:|---:|---:|---|---:|
| NHL | 1099 | 0 | -0.08% | **-0.08%** | [-5.32%, +5.66%] | 0.535 |
| NFL | 447 | 0 | +1.24% | **+1.24%** | [-9.51%, +11.31%] | 0.414 |
| CBB | 550 | 41 | +6.42% | **-0.39%** | [-7.59%, +6.97%] | 0.552 |
| CFB | 5 | 0 | +24.00% | **+24.00%** | [-48.75%, +107.50%] | 0.183 |
| MLB | 0 | — | — | — | — | — |

Out-of-bounds detail:

- **CBB h1_open**: n=41, mean line 142.9, 41W/0L, ROI +90.91%

---

## E2 — NHL shootout correction

| settlement | n | ROI | 95% CI | p(ROI≤0) | hit (nonpush) |
|---|---:|---:|---|---:|---:|
| as_recorded_incl_so | 1099 | -0.08% | [-5.32%, +5.66%] | 0.535 | 52.44% |
| market_reg_plus_ot | 1099 | -0.85% | [-6.00%, +4.83%] | 0.639 | 52.02% |

Shootout-affected bets: n=51, mean SO tally 1.000, market ROI -12.59%.

---

## E3 — closing-line value (open bets only)

| sport | open bets | mean CLV prob | 95% CI | p(CLV≤0) | share +ve | price-only CLV | mean breakeven | mean close fair p |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| NHL | 1099 | **-0.87%** | [-1.11%, -0.63%] | 1.000 | 34.21% | -0.84% | 52.57% | 51.70% |
| NFL | 302 | **-2.18%** | [-2.44%, -1.94%] | 1.000 | 9.93% | +0.07% | 51.23% | 49.04% |
| CBB | 509 | **-1.91%** | [-2.37%, -1.35%] | 1.000 | 30.65% | +0.24% | 52.23% | 50.32% |

CLV is measured against the **de-vigged** closing probability. A bet at −110 with no line movement has CLV ≈ −2.4 pp by construction (the vig); positive CLV requires beating the fair close, not merely matching the closing price. Price-only CLV ignores both the vig and the line move, which is why NFL/CBB can look flat there while probability CLV is negative. The breakeven/close-fair columns decompose the gap.

CFB is omitted: all 5 recorded bets are close-family, so open-bet CLV is undefined.

By family:

| sport | family | n | mean CLV | 95% CI | share +ve |
|---|---|---:|---:|---|---:|
| NHL | fg_open | 1099 | -0.87% | [-1.11%, -0.63%] | 34.21% |
| NFL | q1_open | 302 | -2.18% | [-2.44%, -1.94%] | 9.93% |
| CBB | h1_open | 509 | -1.91% | [-2.37%, -1.35%] | 30.65% |

---

## E4 — Brier / Diebold–Mariano vs the de-vigged book

| sport | n | Brier model | Brier book | Δ | DM t | p (model worse) |
|---|---:|---:|---:|---:|---:|---:|
| NHL | 19508 | 0.2476 | 0.2442 | 0.00337 | 5.21 | 0.0000 |
| NFL | 6635 | 0.2513 | 0.2499 | 0.00144 | -0.01 | 0.5048 |
| CBB | 45172 | 0.2502 | 0.2500 | 0.00021 | -0.07 | 0.5262 |
| CFB | 20875 | 0.2454 | 0.2455 | -0.00003 | 1.07 | 0.1417 |
| MLB | 18067 | 0.2508 | 0.2497 | 0.00112 | 2.33 | 0.0099 |

By family (open families):

| sport | family | n | Brier model | Brier book | DM t | p |
|---|---|---:|---:|---:|---:|---:|
| NHL | fg_open | 5115 | 0.2510 | 0.2491 | 3.30 | 0.0005 |
| NHL | p1_open | 5244 | 0.2492 | 0.2480 | 1.97 | 0.0243 |
| NHL | p2_open | 4664 | 0.2454 | 0.2391 | 4.21 | 0.0000 |
| NHL | p3_open | 4485 | 0.2441 | 0.2395 | 2.49 | 0.0064 |
| NFL | fg_open | 1116 | 0.2499 | 0.2500 | -0.23 | 0.5907 |
| NFL | h1_open | 1112 | 0.2536 | 0.2497 | 0.84 | 0.2001 |
| NFL | q1_open | 1078 | 0.2521 | 0.2510 | -0.77 | 0.7798 |
| NFL | q2_open | 1106 | 0.2518 | 0.2503 | 0.37 | 0.3547 |
| NFL | q3_open | 1108 | 0.2487 | 0.2485 | -0.39 | 0.6511 |
| NFL | q4_open | 1115 | 0.2519 | 0.2499 | 0.61 | 0.2714 |
| CBB | fg_open | 22755 | 0.2502 | 0.2500 | 0.63 | 0.2632 |
| CBB | h1_open | 22417 | 0.2502 | 0.2500 | -0.46 | 0.6755 |
| CFB | fg_open | 6240 | 0.2498 | 0.2500 | 0.29 | 0.3848 |
| CFB | h1_open | 4229 | 0.2505 | 0.2497 | 1.74 | 0.0411 |
| CFB | q1_open | 3324 | 0.2484 | 0.2487 | -0.30 | 0.6172 |
| CFB | q2_open | 2387 | 0.2300 | 0.2299 | -0.71 | 0.7623 |
| CFB | q3_open | 2345 | 0.2462 | 0.2461 | -0.43 | 0.6664 |
| CFB | q4_open | 2350 | 0.2357 | 0.2364 | 0.25 | 0.4016 |
| MLB | f5_open | 8979 | 0.2508 | 0.2494 | 1.89 | 0.0291 |
| MLB | fg_open | 9088 | 0.2508 | 0.2499 | 2.20 | 0.0137 |

---

## E5 — alternative qualification gates (open quotes)

### NHL

| gate | n | ROI | 95% CI | mean CLV | CLV 95% CI | share +ve |
|---|---:|---:|---|---:|---|---:|
| conservative_ev>=1% | 1099 | -0.08% | [-5.32%, +5.66%] | -0.87% | [-1.11%, -0.63%] | 34.21% |
| point_ev>=1% | 6912 | -4.09% | [-6.25%, -1.92%] | -2.36% | [-2.46%, -2.27%] | 19.81% |
| point_ev>=2% | 5159 | -3.79% | [-6.18%, -1.39%] | -2.01% | [-2.11%, -1.91%] | 24.04% |
| point_ev>=3% | 3245 | -2.67% | [-5.92%, +0.37%] | -1.47% | [-1.59%, -1.33%] | 30.60% |
| point_ev>=5% | 1091 | +1.51% | [-3.92%, +7.15%] | -0.90% | [-1.13%, -0.64%] | 34.65% |

### NFL

| gate | n | ROI | 95% CI | mean CLV | CLV 95% CI | share +ve |
|---|---:|---:|---|---:|---|---:|
| conservative_ev>=1% | 302 | +0.22% | [-9.77%, +9.84%] | -2.18% | [-2.44%, -1.94%] | 9.93% |
| point_ev>=1% | 3893 | -1.93% | [-5.33%, +1.47%] | -1.88% | [-2.05%, -1.69%] | 23.14% |
| point_ev>=2% | 3737 | -1.49% | [-5.16%, +2.01%] | -1.86% | [-2.04%, -1.67%] | 23.76% |
| point_ev>=3% | 3560 | -1.45% | [-5.11%, +2.10%] | -1.83% | [-2.02%, -1.64%] | 24.61% |
| point_ev>=5% | 1020 | +0.23% | [-4.99%, +5.79%] | -2.12% | [-2.27%, -1.95%] | 12.35% |

### CBB

| gate | n | ROI | 95% CI | mean CLV | CLV 95% CI | share +ve |
|---|---:|---:|---|---:|---|---:|
| conservative_ev>=1% | 509 | -0.39% | [-7.59%, +6.97%] | -1.91% | [-2.37%, -1.35%] | 30.65% |
| point_ev>=1% | 9446 | +0.18% | [-2.05%, +2.31%] | -1.62% | [-1.80%, -1.45%] | 30.86% |
| point_ev>=2% | 6253 | +0.64% | [-1.71%, +2.95%] | -1.76% | [-2.00%, -1.56%] | 29.86% |
| point_ev>=3% | 4003 | +1.27% | [-1.71%, +3.97%] | -1.84% | [-2.09%, -1.57%] | 29.43% |
| point_ev>=5% | 1421 | +0.62% | [-4.63%, +5.20%] | -1.72% | [-2.14%, -1.27%] | 31.03% |

### CFB

| gate | n | ROI | 95% CI | mean CLV | CLV 95% CI | share +ve |
|---|---:|---:|---|---:|---|---:|
| conservative_ev>=1% | 0 | — | — | — | — | — |
| point_ev>=1% | 3795 | +0.46% | [-2.36%, +3.09%] | -1.67% | [-1.84%, -1.50%] | 19.68% |
| point_ev>=2% | 766 | -1.82% | [-7.96%, +4.64%] | -1.78% | [-2.12%, -1.38%] | 17.36% |
| point_ev>=3% | 312 | -2.93% | [-13.60%, +9.05%] | -1.90% | [-2.57%, -1.04%] | 13.14% |
| point_ev>=5% | 155 | -3.99% | [-18.38%, +12.82%] | -1.50% | [-2.57%, -0.06%] | 16.13% |

---

## E6 — opener vs close decay (open bets only)

- n = **1910** open bets
- mean model edge at open: **+7.62 pp**
- mean edge at the closing line: **-1.36 pp**
- share with positive edge at open: 100.00%
- share with positive edge at close: 29.42%
- mean decay: **8.98 pp**
- share where the close price is worse: 44.08%
- mean price CLV: -0.41%
- share of bets with any line move: 36.13%; mean abs move 0.341

| sport | n | edge at open | edge at close | mean CLV | close worse |
|---|---:|---:|---:|---:|---:|
| CBB | 509 | +8.12 pp | -1.91 pp | -1.91% | 24.95% |
| NFL | 302 | +12.23 pp | -2.18 pp | -2.18% | 36.42% |
| NHL | 1099 | +6.13 pp | -0.87 pp | -0.87% | 55.05% |

---

## What the corrected evidence says

1. **CBB +6.42% is a data artifact.** 41/550 bets on impossible 1st-half lines (mean line 142.9 against ~68 actual) won 41/41; the clean 509-bet result is **−0.39%** (line≤80 cut: −3.04%). The pipeline had no period-range gate.
2. **NHL's already-negative result is worse under the correct settlement rule.** Removing shootout goals moves the 1,099-bet result from −0.08% to **−0.85%**; the 51 SO-affected bets are −12.6% on the market rule.
3. **Open-bet CLV is negative for every sport.** Once close-family bets are excluded, no cohort has positive closing-line value. This is the outcome-independent test; it says the apparent edges are price noise, not information.
4. **The models do not beat the de-vigged book on Brier.** NHL is significantly worse (DM t≈5.2, p≈9e-8 on 19,508 quotes; every family worse); MLB is worse (t≈2.3); NFL/CBB/CFB are indistinguishable from the market. A calibrated market clone can pass calibration and still add no information.
5. **The alternative gates do not rescue the system.** Point-EV gates select hundreds to thousands of extra bets, but their mean CLV remains negative. CBB's small positive ROI at the 1–5% gates is luck, not edge — its CLV is −1.6 to −1.9% with intervals excluding zero on the negative side.
6. **The 'edge' exists at the opener and dies by the close.** Mean model edge at open is about +7.6 pp, at the close about −1.4 pp; ~44% of picks get a worse price than the opener; only ~29% still have positive edge at the close. The opener is not an executable price. This is the stale-opener mechanism the audit flagged, now measured.

**Consequence:** the system's next admissible evidence is prospective CLV on a price the user can actually obtain. No retrospective re-gating, model tweak or holdout rerun can manufacture that. The path is: fix the data/validity defects, run the CLV shadow ledger, and only then consider staking.

---

Files: `audit/recompute/corrected/*.json`, `e3_clv_bets.csv`; scripts `audit/tools/corrected_analysis.py`; run `python audit/tools/corrected_analysis.py`.
