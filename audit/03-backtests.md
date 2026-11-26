# 03 — Backtest, leakage & overfitting statistical audit

**Auditor:** backtest-auditor (task-3) · **Date:** 2026-11-11 · **Target:** `C:\Users\psand\Desktop\Sports RocketGT`
**Scope:** every backtest/validation/profitability claim in the six staged pipelines, the two live registries and the picks layer.
**Method:** independent recomputation from the prediction-level CSVs. No project summary number was reused as input. Originals read-only; all writes under `audit/`.
**Evidence:** `audit/recompute/backtest_metrics.csv` (one row per sport×family cohort), `audit/recompute/backtest_checks.json` (accounting, skill tests, power, multiplicity, live-model verification), scripts in `audit/recompute/`.

---

## 0. Executive answer

The **arithmetic is sound and the self-reporting is unusually honest**. Every headline number I could test reproduces from the row-level files: hit rates, ROI, day-clustered CIs, per-epoch returns, calibration gaps and Brier scores. All six pipelines, both registries and every summary document say **NOT SIGNED OFF**, and the ones that report a positive return attach the correct caveats.

What does **not** survive is the **inferential content** — and, for the program's only positive result, the **data itself**:

* **CBB's +6.42% (550 bets) is a data artifact, not model edge.** 41 of the 550 bets were placed on "1st-half totals" quoted at **120.0–173.0** for games whose halves actually score ≈68. All 41 won (+90.91% ROI). The contaminated field is `open_total` for `1st_half` in the source file (`Game Results/output/ncaab_totals.csv`: 65 of 46,392 half rows carry a full-game-like opening number, some as high as 589.0, while the same rows' closing half totals are correct). Excluding bets on impossible lines, CBB's 509 remaining bets return **−0.39%** (and **−3.04%** at a stricter line ≤ 80 cut): **the headline disappears, and the correct verdict for CBB is "contradicts."**
* **No cohort demonstrates forecasting skill over the de-vigged market.** In the two largest primary cohorts the model is *significantly worse* than the book at predicting outcomes (Brier DM t = +3.23, p = 0.001; t = +3.99, p = 0.000). The live registries say the same about themselves (NHL Brier 0.2518 vs 0.2490; NBA 0.2590 vs 0.2500), as does the NBA pilot (0.2602 vs a coin flip).
* **There is no cohort with the power to distinguish an edge from noise.** Maximum detectable effect at the largest staged cohort is ±5.3 pp; proving +2% at these odds needs ≈8,700 bets (i.i.d.) to ≈25,000 (day-clustered).
* **The one large-sample test in the program (NBA pilot, 5,028 bets) returns −4.8% [−7.4%, −2.1%]** — roughly the vig.

> **Pooled across every recorded bet cohort (7,195 bets): −193.4 units, −2.69% per unit. With the CBB artifact removed: 7,154 bets, −230.7 units, −3.23% per unit.** The positive tails were the small cohorts and one contaminated cohort; the largest cohorts are the most negative and the tightest.

---

## 1. Verdict table

CI = my day-cluster bootstrap (4,000 resamples, block = game date), 95%.

| Sport | Market / period | n bets | hit% (non-push) | ROI% | 95% CI (recomputed) | Epoch ROIs | Calibration (selected) | My verdict |
|---|---|---:|---:|---:|---|---|---|---|
| MLB | FG total, opening (primary) | **0** | — | — | — | — | n/a (no selected bets) | **Not tested.** Model weight = 0 (see §3.1); zero bets is arithmetic, not evidence |
| MLB | 1st-5 total, opening (primary) | **0** | — | — | — | — | n/a | Not tested |
| NHL | FG total, opening (primary) | 1,099 | 52.44 | **−0.075** | **[−5.40, +5.28]** | +7.02 / −1.90 / −2.29 | +3.60 pp (p=52.44 vs 56.03 claimed) | **Inconclusive** on ROI; **contradicts** market-edge claim (CLV −0.84%, t=−4.54) |
| NFL | Q1 total, opening (primary) | 302 | 51.37 | **+0.22** | **[−10.10, +10.41]** | −6.17 / +8.32 / +0.04 | +5.10 pp (claims 57.49%, hits 51.37%) | **Inconclusive** — nothing measurable |
| NFL | Q1 total, closing (secondary) | 135 | 49.63 | +2.21 | [−15.62, +20.33] | +8.28 / +11.39 / −3.64 | +2.94 pp | Inconclusive (n too small) |
| NFL | Q4 total, closing (secondary) | 10 | 60.00 | +19.02 | [−57.2, +77.8] | −100 / +56.3 / +13.0 | +0.81 pp | **No evidence** (n=10) |
| CBB | 1st-half total, opening (primary) | 550 | 55.70 | **+6.42** | **[−5.62, +20.50]** | +2.09 / **−17.16** / +12.10 | +1.10 pp | **CONTRADICTS — 41/550 bets are on impossible lines; ex-artifact −0.39% (§3.0)** |
| CBB | 1st-half total, opening, **plausible lines only** (line ≤ 100) | 509 | 52.02 | **−0.39** | **[−8.34, +7.66]** | 2.09 / −17.16 / +3.84 | +4.50 pp (56.52 vs 52.02) | **Contradicts the +6.42% claim** |
| CFB | 1st-half total, closing (**secondary exploratory**) | 5 | 60.00 | +24.00 | [−48.75, +107.50] | −100 / +105 / +38.3 | −7.80 pp | **No evidence** (n=5; p=0.47) |
| NBA | pilot, FG/1H/1Q totals (real prices) | 5,028 / 5,601 / 5,280 | 49.8 / 49.8 / 49.9 | **−4.8 / −4.7 / −4.3** | [−7.4,−2.1] / [−7.1,−2.2] / [−6.9,−1.7] | 1 of 3 positive (FG) | Brier 0.257–0.266 vs 0.250 coin-flip | **Contradicts** any edge claim |
| NBA | v2 MAIN (pre-registered rules) | **0** | — | — | — | — | — | **Inconclusive** (no bets qualified) |
| NBA | v2 `--noinj` comparison | 66 | 57.58 | +10.10 | [−12.26, +32.43] | 1 of 4 seasons with bets | Brier 0.24962 vs 0.24999 | **No evidence** (n=66, p(ROI≤0)=0.185) |

**Reading of the verdicts:** *supports* = the claim survives independent recomputation and is statistically distinguishable from zero. No claim in the program reaches that bar. *Inconclusive* = the number reproduces but the data cannot separate it from noise (this is the modal verdict). *Contradicts* = the direction or magnitude claimed is refuted by a better-powered statistic.

---

## 2. Reconstructed vs claimed

Every number below was recomputed from `backtest_predictions.csv`. **All project summary numbers reproduce.**

| Claim (source) | Claimed | Recomputed | Δ | Note |
|---|---|---:|---:|---:|---|
| NHL fg_open bets / hit / ROI | 1,099 / 52.44% / −0.08% | 1,099 / 52.435% / −0.0751% | 0.00 | exact |
| NHL fg_open day-cluster CI | [−5.27, +5.38] | [−5.40, +5.28] | 0.13 pp | bootstrap RNG only |
| NHL epochs | 7.02 / −1.90 / −2.29 | 7.018 / −1.896 / −2.287 | ~0 | exact by season id |
| NHL all-quote gap / Brier | 4.17 pp / 0.25076 | 4.1716 pp / 0.25076 | 0.00 | reproduction uses `q_over_conditional` (the pipeline's definition) |
| NFL q1_open bets / hit / ROI | 302 / 51.37% / +0.22% | 302 / 51.370% / +0.2215% | 0.00 | exact |
| NFL q1_open CI | [−10.25, +10.58] | [−10.10, +10.41] | 0.17 pp | RNG |
| CBB h1_open bets / W/L/P | 550 / 298/237/15 | 550 / 298/237/15 | 0 | exact; pushes confirmed from `actual_total == line` |
| CBB ROI / CI | +6.42% / [−6.29, +20.65] | +6.418% / [−5.62, +20.50] | 0.67 pp | RNG — arithmetic correct, **economically void: 41/550 bets are on impossible lines (§3.0)** |
| CBB ROI excluding impossible lines | (not claimed) | **−0.39%** on 509 bets | — | the +6.42% does not survive a line-plausibility screen |
| CBB epochs | 2.09 / −17.16 / +12.10 | 2.088 / −17.159 / +12.100 | 0.01 | exact |
| CFB 5 bets / ROI | 3–2 / +24% | 3–2 / +24.0% | 0 | 3 wins (+1.05,+1.05,+1.10), 2 losses |
| MLB bets | 0 | 0 | 0 | but see §3.1 — the model is degenerate |
| NBA pilot FG totals | 5,028 / −4.8% / [−7.4,−2.1] | not re-derivable from rows (no row-level file retained) | — | internally consistent with `out/backtest_report.json`; treated as reported |
| NBA/NHL registry metrics | as in JSON | re-read and re-checked for internal consistency | — | see §6 |

**Accounting checks — all pass** (`backtest_checks.json → accounting`):
- profit recomputed from `actual_total` vs `line` and the paid decimal differs from the stored `profit` by **≤ 6.7 × 10⁻¹⁶** in all four pipelines, with **0** sign mismatches → settlement logic is correct, including 52/10/15/0 pushes.
- `p_over + p_under + p_push = 1` to 3.3 × 10⁻¹⁶.
- **0** bets below decimal 1.80 in any sport (min observed 1.8000).
- Base rate: all 550 CBB bets are **unders**, all 1,099 NHL bets are **overs**, 437/447 NFL bets are **unders**, all 5 CFB bets are **unders**. (Relevant to §3.2.)

**Real discrepancies (not arithmetic):**

1. **PROJECT_STATE summarises the NFL as "302 Q1 bets".** The row-level file contains **447** qualified bets (`q1_open` 302, `q1_close` 135, `q4_close` 10). The NFL report shows all three; the state summary silently drops 145 bets, 2 of which are the only other positive-ROI cohorts. Immaterial to the conclusion but the number in `PROJECT_STATE` is incomplete.
2. **`evidence/evaluation_protocol.v1.json` does not exist** (the task brief lists it). The only protocol file is `calculator/config/evaluation_protocol.v1.json`, which describes a **different** design (20 bootstrap replicates, 0.08 reliability tolerance, 500 metric replicates, max 2 candidate fits) from what the staged runs actually did (192 draws, 4,000 bootstrap, 3 pp/5 pp tolerances). The runs' bars are **self-declared in code/report**, not pinned by a versioned protocol document. `staging/astra_math_protocol/mathematical_protocol.json` exists but is not the file the runs cite.
3. **MLB `MLB_RESULTS.md` lives at `staging/mlb_pipeline/MLB_RESULTS.md`, not in `out/`.** Cosmetic, but it is the only pipeline whose results file is not co-located with the run artifacts.

---

## 3. Validity findings, ranked

### S1 — The only positive result in the program (CBB +6.42%) is a data artifact

**Finding.** 41 of CBB's 550 qualifying bets were placed on "1st-half total" lines between **120.0 and 173.0**. A CBB first half scores ≈68 points; a half-total line above ~100 is physically impossible. All 41 bets were **unders** at a mean decimal of 1.9091, and all 41 won (actual H1 mean = 68.0 against a mean line of 142.9). They contribute **+90.91% ROI on their own**, and they carry the whole headline:

| CBB h1_open | n | hit% (non-push) | ROI | day-cluster 95% CI | p(ROI≤0) |
|---|---:|---:|---:|---|---:|
| As reported (all bets) | 550 | 55.70 | **+6.42%** | [−5.62%, +20.50%] | 0.207 |
| Excluding impossible lines (line > 100) | 509 | 52.02 | **−0.39%** | [−8.34%, +7.66%] | 0.534 |
| Stricter plausibility (line > 80 excluded) | 437 | 50.59 | **−3.04%** | [−11.57%, +5.71%] | 0.748 |
| — of which the 41 artifact bets | 41 | (41/41) | +90.91% | — | — |

Per season, the effect is entirely in the repaired season: `source44306` moves from **+33.94% (n=90, of which 41 are artifacts)** to **−13.73% (n=49)**, or **−16.41%** at the line ≤ 80 cut. (The lead's independent numbers — −0.388%, −3.044%, −16.41%, p=0.75 — match mine; the small CI/p difference in the lead's message corresponds to the line ≤ 80 subset. My line ≤ 100 CI is [−8.34, +7.66], p = 0.534.)

**Root cause — the source, not a rounding bug.** In `Game Results/output/ncaab_totals.csv`, the `1st_half` rows' `open_total` field is contaminated with full-game-like values while `close_total` on the same row is correct:

| event_id | date | period | open_total | close_total |
|---|---|---|---:|---:|
| 3933838 | 2020-01-27 | full_game | 129.5 | 132.5 |
| 3933838 | 2020-01-27 | **1st_half** | **128.0** | **62.5** |
| 3933862 | 2020-01-27 | full_game | 144.0 | 148.0 |
| 3933862 | 2020-01-27 | **1st_half** | **142.0** | **69.5** |
| 3756655 | 2019-03-28 | full_game | 126.5 | 125.0 |
| 3756655 | 2019-03-28 | **1st_half** | **589.0** | **57.5** |

Prevalence: **65 of 46,392** `1st_half` source rows have `open_total > 100`, and **39** have `close_total > 100`. The pipeline ingested **104** `h1` quote rows with line > 100 (65 open + 39 close, exactly matching the source), from **65 distinct events** between 2019-03-28 and 2025-02-19 (max line 589.0). **All 104 were marked `quote_eligible=True` and `model_quote_selected=True`.** The `h1_close` family produced no bets, so only the 65 open rows matter — of which 41 passed the EV gate and became bets.

**Why the gates could not catch it.** There is no plausibility gate anywhere in the pipeline: quotes are screened only for paired prices, pre-game timestamp, and a supported line lattice. The "conservative EV" gate then *selects* the artifact: with a line of 143 against a model mean of ~68, the under's claimed point EV averages **+14.8%** and conservative EV **+5.1%**, so the artifact bets are the *most* qualified bets in the cohort. A simple sanity rule — reject a half-total line outside, say, [40, 110] — or an EV cap (no bet above, e.g., +25% point EV) would have stopped all 41.

**Generalisation across the program (checked per sport/period).** The same class of defect exists elsewhere but does not reach a bet:

| Sport | period | anomaly | rows | qualified |
|---|---|---|---:|---:|
| CBB | h1 | line > 100 (impossible) | 104 (65 open / 39 close) | **41 (all bets)** |
| CBB | h2 | line > 100 (h2 not modelled) | 70 | 0 |
| CBB | fg | minimum line 15.5 in the model window (min 4.0 in raw quotes) | 3 (<40) | 0 |
| CBB | h1 | minimum line 6.5 (reverse artifact) | 3 (<40) | 0 |
| NHL | p1, p2, p3 | 5 rows each with line 58.5 (full-game-like) | 15 | 0 |
| MLB | f5 | max line in the model window 12.0 (a 44.0 row exists in raw quotes only) | 0 in model window | 0 |
| NFL, CFB | all periods | no line outside [0.35×, 2.5×] the period's realised median | 0 | 0 |

So **no other qualified cohort depends on an implausible period line** — the NHL/NFL/CFB/MLB results are not affected by this defect. But the defect also entered **training**: of the 104 contaminated rows, **24 sit in the training/development seasons** (`4662`: 1, `5892`: 22, `35279`: 1), so the CBB count model's dispersion estimate was fitted with a small number of impossible lines in the likelihood. The effect on the model is marginal (24/89,430 model rows) but it is a second-order contamination that should be repaired before any rerun.

**Verdict for CBB:** the claimed **+6.42% is contradicted**. On plausible lines the cohort returns −0.39% (CI [−8.34, +7.66]) and its realised edge over the de-vigged book falls from +5.84 pp to **+2.17 pp** — below the 4.7% hold it paid. This must be corrected in `PROJECT_STATE.json` and in the Trial-Build-Proposal checkpoint (2026-10-12), both of which describe CBB as the program's one positive retrospective result.

### S1 — No demonstrated forecasting skill over the de-vigged market (the load-bearing defect)

The models are not pure models: each family's probability is
`q_cal = σ(a + b · logit(q_market + w · (q_model − q_market)))`
with `(w, a, b)` fitted on the development season only. The weight `w` on the learned count model is the only channel by which the model can disagree with the book, and in most families **it is exactly zero** (optimiser hit the boundary):

| Sport | family | w | a | b |
|---|---|---:|---:|---:|
| MLB | all four families | **0.000** | −0.069…+0.035 | 0.90–1.11 |
| NHL | fg_open (the bet family) | 0.204 | 0.183 | 1.124 |
| NHL | p1_open / p2_open / fg_close / p2_close / p3_* | 0.29 / 0.27 / 0 / 0 / 0 | — | — |
| NFL | q1_open (the bet family) | 0.307 | −0.222 | 0.940 |
| NFL | q1_close / q4_close (bet families) | 0.041 / 0.419 | — | — |
| NFL | fg/h1/q2 open (zero-bet families) | **0.000** | — | — |
| CBB | h1_open (the bet family) | 0.194 | −0.030 | 0.974 |
| CFB | h1_close (the bet family) | 0.130 | −0.079 | 0.878 |

**Consequence 1 (MLB):** with `w = 0` the MLB "forecast" is an exact monotone transform of the market's own de-vigged price — `p_over/(1−p_push) = expit(−0.069 + 1.111·logit(q_market))` to machine precision on all 9,475 rows. It is a 2-parameter recalibration of the book, not a model. Zero bets follow mathematically (the transform is uniformly below the fair price), and the report's "calibration passed" is vacuous.

**Consequence 2 (skill test):** a model can be perfectly calibrated and contain zero information beyond the market. The correct test is a Brier/log-loss comparison against the de-vigged book, with a clustered Diebold–Mariano statistic. The pipeline never computes it. I did:

| Sport (all eligible non-push quotes) | family | n | Brier model | Brier book | Δ (model−book) | DM t (day-clustered) | p |
|---|---|---:|---:|---:|---:|---:|---:|
| NHL | **fg_open (primary, bet)** | 5,115 | 0.25076 | 0.24910 | **+0.00166** | **+3.23** | **0.001** |
| NHL | p3_open (primary) | 4,485 | 0.24257 | 0.23952 | +0.00305 | +3.99 | 0.000 |
| NHL | p3_close | 4,105 | 0.24186 | 0.23902 | +0.00285 | +3.46 | 0.001 |
| NFL | h1_close | 1,044 | 0.25214 | 0.24842 | +0.00373 | +3.27 | 0.001 |
| NFL | h1_open | 1,112 | 0.25304 | 0.24975 | +0.00329 | +2.55 | 0.011 |
| NFL | q2_open | 1,106 | 0.25109 | 0.25026 | +0.00083 | +2.66 | 0.008 |
| CBB | h1_open (primary, bet) | 22,417 | 0.24975 | 0.24997 | −0.00022 | −0.85 | 0.398 |
| CBB | h1_close | 21,114 | 0.24966 | 0.24999 | −0.00033 | −2.07 | 0.039 |
| CFB | h1_close (bet) | 4,023 | 0.25048 | 0.24993 | +0.00055 | +1.69 | 0.093 |
| MLB | fg_open | 9,088 | 0.24986 | 0.24991 | −0.00005 | −0.29 | 0.768 |

(Full 39-cohort table in `backtest_checks.json → skill_all_quotes`.) In aggregate the model is a **market clone that is slightly worse than the market**, significantly worse on the two largest primary cohorts (NHL fg_open and p3_open). Only CBB's h1 families show a (tiny) positive skill delta, and not at significance after clustering; that cohort's Brier/gap also contains the 65 contaminated open rows, whose effect on a 22,417-row statistic is negligible (65/22,417 = 0.3%).

The live registries state the same thing about their own models, without drawing the inference:

| Live model | Brier model | Brier book | MAE model | MAE book |
|---|---:|---:|---:|---:|
| `nhl-totals-20261013011617` | 0.25183 | **0.24901** | 1.8818 | **1.8750** |
| `nba-multi-20261013160327` (totals) | 0.25896 | **0.24996** | 15.01 | **14.51** |
| NBA pilot FG totals (`mystic_nba_pilot`) | **0.2602** | 0.25 (coin flip) | 14.72 | **14.23** (closing line) |

**Consequence 3:** every "edge" in the program is the *tail* of the model's disagreement with the market. With no skill, the tail is noise — and the probability that the best of ≥39 such tails looks like +6.4% is large (§5).

### S1 — The "conservative EV" gate is not a lower bound and is falsified by its own cohorts

`conservative_ev` = 5th percentile of EV across **192 parameter draws** (count-model + calibration covariance). It captures **parameter** uncertainty only — not model misspecification, not the market's own error, not selection. Realized result vs the gate's own 5th percentile, per cohort:

| Sport/family | n | mean cons. EV | realized ROI | below the 5th pct? |
|---|---:|---:|---:|:--:|
| NHL fg_open | 1,099 | +1.69% | **−0.08%** | **yes** |
| NFL q1_open | 302 | +2.63% | **+0.22%** | **yes** |
| NFL q1_close | 135 | +1.86% | +2.21% | no |
| NFL q4_close | 10 | +1.34% | +19.02% | no |
| CBB h1_open | 550 | +2.06% | +6.42% | no |
| CFB h1_close | 5 | +1.37% | +24.0% | no |

2 of 6 cohorts landed **below the claimed 5th percentile** (binomial p = 0.033 under the gate's own distribution). The gap between the claimed point EV and realised ROI is 6.2 pp (NHL), 10.1 pp (NFL q1_open) and 2.2 pp (CBB as reported). CBB's apparent success against the gate is itself the artifact: the 41 impossible-line bets carried the **highest** claimed EV in the cohort (mean point EV +14.8%, conservative EV +5.1%) — the gate selected the corruption. On plausible lines CBB's ROI falls to −0.39%, i.e. below its conservative EV like the others.

### S2 — Multiple-testing burden dwarfs every reported p-value

Recorded search space: **39 sport×family cohorts** with quotes modelled (MLB 4, NHL 8, NFL 12, CBB 4, CFB 11), each with **3 development candidates** (learned count / market benchmark / fitted blend), each with **192 parameter draws**; plus 4 tier definitions in each live registry; plus 5 sports. The proposal itself contemplates "up to one million logical configurations".

The pipeline's family correction is `0.025 / 2 / n_primary` **within one sport only**. Program-wide, applying the same lifetime α across 5 sports and the two evidence halves gives:

| Sport | primary families | α used in report | α if pooled across 5 sports |
|---|---:|---:|---:|
| MLB | 2 | 0.00625 | 0.00125 |
| NHL | 4 | 0.003125 | 0.000625 |
| NFL | 7 | 0.001786 | 0.000357 |
| CBB | 3 | 0.004167 | 0.000833 |
| CFB | 7 | 0.001786 | 0.000357 |

CBB's best test: `t = 0.935` day-clustered (one-sided **p = 0.176**), i.i.d. `p = 0.055`; CI [−5.6%, +20.5%] — and that is the contaminated cohort. On plausible lines the coefficient is negative (ROI −0.39%, p(ROI≤0) = 0.54). Against its program-wide α of 0.00083 it fails by ~200× either way.

**Probability the best result is chance.** Under a no-edge null with day-clustered SEs: among the 6 cohorts that produced bets, `P(at least one ≥ +6.42%) ≈ 0.44` (using the 3 largest cohorts) to **0.84** (all 6); across all 39 modelled families the family-wise probability is **≈ 1.0** (`backtest_checks.json → best_result_is_chance`, `multiplicity`). The observed "best result" is not even the right object of that calculation — it is an artifact. Fixing the data removes the need for the calculation: with CBB corrected, the largest genuine ROI in the program is **+1.24% (NFL, 447 bets)**.

### S2 — Power: no cohort can establish the stated +2% target

Per-bet profit SD is 0.93–0.98 units at these odds (decimal 1.90–2.06). With day-clustering inflation measured per cohort (CBB 1.71×, NFL q1 1.05×, NHL 0.97×):

| Cohort | n | day-cluster SE | min detectable ROI (95%) | n for +2% (iid) | n for +2% (clustered) | n for +5% |
|---|---:|---:|---:|---:|---:|---:|
| NHL fg_open | 1,099 | 2.72 pp | ±5.34 pp | 8,157 | 8,157 | 1,306 |
| NFL q1_open | 302 | 5.19 pp | ±10.18 pp | 7,629 | 7,629 | 1,221 |
| CBB h1_open (as reported) | 550 | 6.86 pp | **±13.45 pp** | 8,668 | **25,476** | 4,077 |
| CBB h1_open, plausible lines | 509 | 4.08 pp | ±8.00 pp | 8,668 | 8,668 | 1,387 |
| CFB h1_close | 5 | 37.7 pp | ±73.9 pp | 4,803 | 4,803 | 769 |

*Note:* the 41 identical, all-winning artifact bets inflated CBB's clustered SE (6.86 pp) relative to the clean cohort (4.08 pp). Correcting the data therefore *helps* precision — and still leaves the detectable effect at ±8 pp.

**What the data can establish:** that every cohort's ROI lies somewhere in a ±5 to ±74 pp band. **What they cannot establish:** that any cohort's true ROI is positive, let alone ≥ +2%. CBB's +6.42% is consistent (95%) with anything from −5.6% to +20.5%; at 550 bets the *expected* standard error alone is 6.8 pp. To prove +2% at 1.90 odds requires **≈8,700 bets (i.i.d.) / ≈25,000 (day-clustered)**; the entire program contains 7,195 recorded bets across all sports.

**Power to detect the claimed effect at the observed n:** 11% (NHL), 5.8% (NFL q1), 4.8% (CBB), 4.0% (NFL q1_close). A null result here is uninformative; a positive one is a lottery ticket.

### S2 — The temporal-consistency bar is failed by every betting cohort, and is structurally weak

The declared bar ("three predeclared epochs, ≥2 positive, none below −2%") is failed by NHL, NFL q1, CBB and CFB. Beyond that, the epochs are **unequal by construction**: the third epoch pools two source seasons and receives **65% (NHL), 76% (CBB), 57% (NFL q1), 60% (CFB)** of all bets. The bar therefore tests one dominant block and two small ones; CBB's epoch 1 has **17** bets, below the report's own `min_epoch_bets = 50`. A "3 epochs, 2 positive" rule over unequal blocks is easy to pass by chance and impossible to interpret as temporal consistency.

### S3 — Reruns against the same (spent) evaluation split

`holdout_policy` in `calculator/config/evaluation_protocol.v1.json`: *"Reserve sealed evaluation before observing any result. Interruption spends the split. No retuning or automatic rerun against this split."*

| Sport | Evidence | Substantive effect |
|---|---|---|
| NHL | failed build run `…061455Z` (TypeError in `build_games.py`) 12 min before the retained `…061607Z` | none — the failure is upstream of any model fit; no artifacts retained from it |
| NFL | failed reporting run `…064120Z` (`KeyError: 'wins'` in `write_results`) then `…064343Z` | **predictions, bets, games, quotes, features are byte-identical (SHA-256 prefix `898CC964DAA0B86B`, bets `291BE5F33199C906`)**; only `frozen_model.json` metadata and the report differ. The repair was to the report writer, not the model → **no outcome-dependent reselection**, but the split was re-run, contrary to the stated policy. The report honestly records `prior_completed_pipeline_evaluations: 1` |
| MLB | `MLB_RESULTS.md`: the pipeline failed at the All-Star break and "the cutoff was repaired to 2025-06-15" before completing | the repair is a date-cutoff fix, not outcome-dependent; earlier artifacts were not retained, so the "frozen before holdout" claim cannot be independently verified |

Verdict: **formal protocol deviation, no demonstrated bias.** The claim "frozen before holdout evaluation" is supported only by the project's own retention of final artifacts; there is no external timestamp chain.

### S3 — Split-boundary anomalies

* **CBB:** 5 heldout games (season id `38103`) are dated **2022-02-02 … 2022-03-23**, inside the development window (2021-11-09 … 2022-04-04). `CBB_RESULTS.md` says Nov-1–Jun-30 windows exclude the early-`38103` overlap; the 5 games persist in `games.csv` but **no quoted row and no bet predates 2022-11-07**, so the leakage surface is a split-hygiene defect, not material contamination.
* **CFB:** 53 games of unallocated season `86270` (2026-08-27…29) sit in `games.csv` and are excluded from the model window (11,211 = 11,264 − 53). Correctly disclosed.
* All other sports: development ends strictly before holdout starts; 0 heldout games precede the last development game.

### S3 — Leakage checks: passes, with one assumption that is doing real work

Positive evidence (independent of the project's `leakage_check.json`):
* **0 eligible quotes at or after scheduled start** in every pipeline (NHL 0/83,245; NFL 0/26,499; CBB 0/180,169; CFB 0/72,270). The filters are real: CBB excluded **90,789** rows explicitly labelled "live H2 excluded", NFL 4,820, CFB 20,636.
* **All 2,093 recorded bets are strictly pregame** (minimum lead: CFB 1 min, NFL 2 min, CBB 57 min, NHL 572 min).
* Perturbation tests: scrambling later results leaves current-row features unchanged (max Δ = 0.0) and moves later features, in all four pipelines.
* Calibration parameters are fitted on **development only** (`frozen_model.calibration.development_nonpush_rows` = 1,282 NHL / 276 NFL / 5,363 CBB / 1,412 CFB), never on heldout rows. The `backtest P(win)` is therefore **not** calibrated on the evaluation seasons.
* Outcome columns exist in `features.csv` (`actual_total`, `outcome_valid`, per-period totals) but the fitted probability's Brier vs coin-flip (≈0.25) and the exact reproduction of `p_over` from the formula confirm they are not model inputs.

The assumption doing real work: **result availability = game date + 2 days, 06:00 ET**. 115 NHL feature rows have `feature_available_assumed_utc` *after* the game's start, i.e. the causal rating update is only valid under a lag that is looser than reality (results are known sooner), so the assumption is conservative — but it is an assumption, and actual completion/correction/suspension timestamps are absent. `all_games_same_day_aggregated = True` prevents intra-day contamination. No evidence of post-game leakage was found.

### S3 — Live picks-layer governance (verified)

| Item | NBA | NHL |
|---|---|---|
| Model version in picks | `nba-multi-20261013160327` | `nhl-totals-20261013011617` |
| `MODEL_STATUS.json` | **UNPROVEN** | **LOSS** |
| `bet_status` on picks CSV rows | **"TEST ONLY - NOT FOR BETTING" on all 158** | **blank on all 259 rows** |
| `model_status` column | UNPROVEN (all 158) | LOSS (all 259) |
| `.md` banner | "PICK LOCK: 10/10 picks are TEST ONLY" | **no PICK LOCK banner** |
| Rows in CSV | 158 over 16 slates (2026-10-21…11-11) | 259 over 21 files (2026-10-18…11-11) |
| Send filter in CSV? | **No** — the CSVs are full candidate lists ("No odds floor/EV gate" per the .md) | **No** |
| Send filter in `latest_plays.json` | decimal ≥ 1.80, EV ≥ 1% → **3 of 10 pass** (min dec 1.9091, min EV 2.61%) | → **1 of 17 pass** (min dec 2.14, min EV 8.46%) |
| Decimal < 1.80 among picks | 0/158 | 0/259 |
| EV < 1% among picks | 0/158 (all `cal_hit_prob·decimal−1 ≥ 1%`) | 0/259 |

Two governance defects: (a) the **NHL pick artifacts carry no `bet_status` label at all** while their model is `LOSS` — the pick-lock policy ("Only status VALIDATED may produce bettable picks") is enforced in NBA artifacts and only documented via the `model_status` column in NHL; (b) `2026-10-20_nhl_rederived_vimatch.csv` duplicates that slate's 11 rows, so any naive aggregation of the picks directory double-counts a slate. Both are S3/S4.

Also note the live NBA edge magnitudes are implausible: the model's market-free probability is 0.66–0.68 against a 50/50 book price (gap 16–18 pp, `gap_pts` up to 8.8 points against a 18.6-point total sd). The registry labels this family UNPROVEN and the evidence file states "the model is overconfident exactly where it disagrees with the market" — correct, and the same mechanism that produced the −4.8% pilot.

### S4 — Cosmetic / documentation

* Mixed book provenance in the same cohort: MLB includes 16 Bovada, 8 `paid_28`, 6 BookMaker, 4 `paid_82` rows against 36,863 BetOnline; CFB has 8,927 `paid_82` and 3,820 `paid_44` rows (unmapped internal book ids) out of 39,721. "One book per cohort" is not true, and the `book` column mixes named and opaque ids.
* `PROJECT_STATE` cites the CBB result as "recorded other-book retrospective result, not a verified theScore Bet Arizona strike rate or consistent-profit claim" — correct and appropriately hedged.
* `MLB_RESULTS.md` says "No observed loss is claimed" and "profitability evidence is inconclusive" — accurate, but omits the decisive fact that the model weight is 0.

---

## 4. Market-edge reality

De-vigged fair probability per bet (`q_book`), model probability (`p_win_conditional`), realised strike, and the no-edge baseline (expected ROI if the true probability equalled the de-vigged market):

| Cohort | n | mean decimal | mean hold | model claim | book fair | realised hit | model − book | realised − book | realised ROI | no-edge baseline | excess |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NHL fg_open | 1,099 | 1.9053 | 3.36% | 56.03% | 50.85% | 52.44% | +5.18 pp | +1.58 pp | −0.08% | −3.28% | +3.20 pp |
| NFL q1_open | 302 | 1.9556 | 4.46% | 57.49% | 48.95% | 51.37% | +8.54 pp | +2.42 pp | +0.22% | −4.37% | +4.60 pp |
| NFL q1_close | 135 | 2.0633 | 4.41% | 52.82% | 46.53% | 49.63% | +6.29 pp | +3.10 pp | +2.21% | −4.12% | +6.33 pp |
| CBB h1_open **(as reported)** | 550 | 1.9146 | 4.73% | 56.80% | 49.87% | 55.70% | +6.94 pp | +5.84 pp | +6.42% | −4.53% | +10.95 pp |
| **CBB h1_open, plausible lines** | **509** | 1.9150 | 4.73% | 56.52% | 49.85% | **52.02%** | +6.67 pp | **+2.17 pp** | **−0.39%** | −4.53% | +4.14 pp |
| CFB h1_close | 5 | 2.0600 | 4.78% | 52.20% | 46.55% | 60.00% | +5.66 pp | +13.45 pp | +24.0% | −4.12% | +28.1 pp |

**Vig is the binding constraint.** At a 3.4–4.7% hold, break-even is 52.2–53.7% depending on price. Every cohort's *realised* edge over the fair price (1.6–3.1 pp, except CBB) is smaller than the vig it paid — which is why NHL and NFL print ≈0% despite beating the fair price.

**CLV — the only outcome-independent test.** For opening bets I matched the same event/period/side to the closing quote in the same file:

| Cohort | n matched | mean CLV (price) | t | p | interpretation |
|---|---:|---:|---:|---:|---|
| NHL fg_open | 805 | **−0.84%** | −4.54 | **6.4 × 10⁻⁶** | the close was **better** than the price paid, significantly |
| NFL q1_open | 302 | +0.07% | 0.27 | 0.78 | indistinguishable from zero |
| CBB h1_open | 496 | **+0.22%** | 2.31 | 0.021 | marginally positive, but far below the claimed 6.9 pp edge |
| CBB h1_open, plausible lines | 455 | +0.24% | 2.35 | 0.019 | same conclusion — CLV is real but tiny, and the ROI is negative |
| NFL q1_close / q4_close / CFB h1_close | — | n/a | — | — | secondary families bet at the close; no later price exists in the files |

NHL's **significantly negative CLV** is the strongest single piece of evidence in the program: on 805 bets with a real two-sided quote history, the market moved *against* the picks. A genuine edge produces positive CLV; the pipeline produces −0.84% ± 0.18%. CBB is the only cohort with positive CLV, and at +0.22% it is ~30× smaller than the model's claimed edge.

---

## 5. The reconstructed picture

| Cohort | n bets | ROI | Verdict |
|---|---:|---:|---|
| **NBA pilot (largest, best-powered)** | **5,028** | **−4.8%** | contradicts edge |
| NHL | 1,099 | −0.08% | inconclusive / CLV negative |
| CBB (as reported) | 550 | +6.42% | **contradicted — data artifact** |
| CBB (plausible lines) | 509 | −0.39% | inconclusive, point estimate negative |
| NFL (all three families) | 447 | +1.24% | inconclusive |
| NFL q1_open alone | 302 | +0.22% | inconclusive |
| CFB | 5 | +24% | no evidence |
| NBA v2 (comparison arm) | 66 | +10.1% | no evidence |
| MLB | 0 | — | not tested |
| **Pooled (as reported)** | **7,195** | **−2.69%** | ≈ −vig |
| **Pooled (CBB artifact removed)** | **7,154** | **−3.23%** | ≈ −vig |

The pattern — biggest sample most negative and tightest, positive results confined to small cohorts with CIs spanning 25–150 pp, and the one large positive result traceable to a contaminated field — is what a genuinely edge-free process looks like. The pooled estimate is dominated by the only cohort with enough power to say anything, and it says the program loses approximately the vig.

**No positive result in the six-sport program survives independent recomputation.** The Trial-Build-Proposal checkpoint's "CBB first-half opening selections returned +6.42% across 550 bets" must be retracted or restated as "−0.39% on 509 plausible-line bets".

---

## 6. What the data can honestly support

**Supported (recomputed and robust):**
1. The pipelines are **causally disciplined**: pregame-only quotes, exclusive live-line filters, causal features with perturbation evidence, development-only calibration, correct push/settlement arithmetic, and no decimal violation. This is genuinely above the norm for a retail research build.
2. The pipelines are **honest about their own failure**: every report says NOT SIGNED OFF, discloses the epoch failure, the CI crossing zero and the "other book, not theScore" caveat; the live models are labelled UNPROVEN/LOSS in `MODEL_STATUS.json`.
3. **No cohort demonstrates a positive edge.** All four betting cohorts' CIs include zero (and losses), and the temporal bar fails everywhere.
4. The **model is not better than the de-vigged market** at forecasting (Brier DM tests; live registries agree), and in the largest cohorts it is significantly worse.
5. The **market-edge claim is contradicted** where it can be tested independently: NHL CLV −0.84% (p = 6.4e-6).
6. The **+2% return target cannot be evaluated** with ≤1,099 bets; required n ≈ 8,700 (i.i.d.) to 25,000 (clustered).

**Not supported by the data:**
- **CBB's +6.42%** is not evidence of edge — 41 of the 550 bets are on impossible half-totals; on plausible lines the cohort returns **−0.39%** (95% CI [−8.34%, +7.66%]) and the claim must be classed as **contradicted**. The Trial-Build-Proposal checkpoint and `PROJECT_STATE.json` need correcting.
- The CFB "+24%" as a result of any kind: 5 bets, 3 wins, p = 0.47; the model's own expected total was 6.6 points *below* the line while realised totals were 2.4 points *above* it.
- Any claim that an "EV ≥ 1%" or "conservative EV ≥ 1%" filter identifies positive-expectation bets: realised return fell below the claimed 5th percentile in 2 of 6 cohorts, and the realised return is 2–10 pp below the claimed point EV everywhere but CBB.
- Any claim of overfitting-free model selection: 39 families × 3 candidates × 192 draws were searched with within-sport-only α control.

**Indeterminate:** whether the underlying count model contains real signal that the blend/threshold discards. The design makes the model's probability ≈ market price + 20–30% of the model's disagreement; at w = 0.2 with a slight slope amplification, the information content is small by construction. A purer model evaluated on Brier alone (no market in the forecast) would answer this, and it does not exist in the retained artifacts.

---

## 7. The single most damaging validity issue — and what would settle it

**Issue (two layers, in order of evidential weight):**

1. **The only positive result in the program is a data artifact.** CBB's +6.42% is produced by 41 bets on first-half totals of 120–173 points. Removing them turns the headline into **−0.39%** and the season that "proved" the edge from +33.94% to −13.73%. The pipeline has **no plausibility gate on the line**, so a source-level contamination (65/46,392 bad `1st_half open_total` values) flowed straight into `quote_eligible=True`, `model_quote_selected=True`, the EV gate (where it produced the *highest* EVs in the cohort) and finally the profit column — while 24 contaminated rows also entered the training/development likelihood. This is not a statistical quibble: the one number the program reports as positive is wrong, and the same missing check could silently corrupt any future cohort (NHL period lines at 58.5 and a CBB full-game line at 15.5 already sit in the quote files, unbet only by luck of the EV gate).
2. **Even with clean data, no cohort demonstrates forecasting skill over the de-vigged market.** On the two largest primary cohorts the model is significantly *worse* than the book at predicting outcomes (Brier DM t = +3.23 and +3.99), its picks have **significantly negative closing-line value** on the one cohort with a real open/close history (NHL, −0.84%, t = −4.54), and the largest sample in the program (NBA pilot, 5,028 bets) returns −4.8% [−7.4%, −2.1%]. The positive results are draws from a ≥39-cohort search with only within-sport α control.

**What would settle it:**

1. **A line/period plausibility gate as a hard precondition** (sport- and period-specific ranges, e.g. CBB half-total 40–110, NHL period total 0.5–5.5, MLB first-5 total 2–10), applied at ingestion and re-applied to every retained cohort; re-run CBB and republish the corrected number. This should be done before any modelling claim.
2. **A pre-registered, holdout-once Brier/CLV test per sport.** Freeze family, threshold and stake rule; evaluate ≥5,000 bets (≈2,500 games for totals); primary endpoint = CLV vs closing price with day-clustered SE; secondary = ROI and Brier delta vs the de-vigged book with a Diebold–Mariano statistic. Pass requires CLV > +2 pp with CI excluding 0, **and** Brier < book (DM p < 0.005, Bonferroni over the families tested), **and** ROI CI lower bound > 0.
3. **Use the data already present to raise power honestly.** The `quotes.csv` files hold ~180k CBB / ~72k CFB eligible quotes that were *modelled but not bet*; evaluating Brier and CLV over all of them multiplies the effective sample by ~40 and directly answers "does the model rank better than the book?" — no new data required.
4. **Prospective shadow ledger.** Log every pick with its decision-time and closing price and grade after 200–300 bets. This is the only design immune to back-fitting; the pieces (`decision_utc`, close quotes, picks CSVs) already exist.

Until (1) is fixed and (2) or (4) is done, the correct status of every cohort in this program is **inconclusive/no evidence**, the program's only positive claim should be withdrawn, and the correct operating behaviour is what `MODEL_STATUS.json` already enforces: **no bettable picks**.

---

## 8. Appendix — reproduction

### Scripts (all under `audit/recompute/`, read-only on originals)

| Script | Purpose |
|---|---|
| `probe.py`, `dump2.py`, `report_dump.py` | report/JSON structure extraction |
| `headers.py`, `schemas.py`, `explore1.py` | prediction/games/quotes/features schema and coverage |
| `leak_probe.py`, `leak_probe2.py` | decision-vs-start timing; eligible/post-start quote audit |
| `chronology.py` | split boundaries from `games.csv` vs report season maps |
| `mlb_degenerate.py`, `mlb_hypothesis.py`, `mlb_deep.py`, `calib_test.py` | MLB degeneracy and blend-weight reproduction |
| `recompute_backtest.py` | accounting + ROI/CI/epochs (first pass) |
| **`recompute_v2.py`** | **canonical metrics: hit, ROI, day-cluster bootstrap (4,000), epochs, calibration, Brier model vs book, DM tests, CLV → `backtest_metrics.csv`, `backtest_skill.json`** |
| `final_stats.py` | power, multiplicity, gate falsification, CLV significance |
| `verify_cbb_artifact.py`, `verify_cbb2.py`, `verify_cbb3.py`, `verify_cbb4.py` | CBB impossible-line artifact: prevalence, source rows, bet-level impact, exclusion re-runs, global period-line scan |
| `artifact_json.py` | writes the `data_artifact_cbb_h1` block into `backtest_checks.json` |
| `final_checks.py` | assembles `backtest_checks.json` |
| `picks_probe.py`, `picks_verify.py`, `picks_cols.py` | live picks/registry verification |

### Commands

```powershell
$py = 'C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe'
& $py 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\recompute_v2.py'
& $py 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\final_stats.py'
& $py 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\final_checks.py'
```

### `audit/recompute/backtest_metrics.csv` schema (8 rows: 6 cohorts with bets + 2 CBB artifact-excluded cohorts)

`sport, family, period, quote_kind, n_bets, n_nonpush, wins, losses, pushes, hit_rate, roi, profit_units, mean_decimal, day_ci_lo, day_ci_hi, day_cluster_se, iid_se, se_inflation, t_day_cluster, p_one_sided_day_cluster, mean_p_win_cond, mean_p_win_incl, mean_q_book_side, mean_edge_pp, hit_minus_book_pp, mean_point_ev, mean_cons_ev, roi_minus_point_ev_pp, roi_minus_cons_ev_pp, noedge_expected_roi, brier_model, brier_book, brier_delta_sel, dm_t_sel, dm_p_sel, clv_n, clv_mean_pct, clv_pos_share, close_q_side, line_move_toward_side, days, mean_hold_pct, epochs`

### Definitions used here (and why)

* **hit%** excludes pushes (`profit == 0`), matching the reports.
* **ROI per unit** = mean `profit`; cross-checked against `actual_total` vs `line` and the paid decimal (max deviation 6.7e-16).
* **Day-cluster bootstrap**: resample distinct `date` values with replacement 4,000×, recompute the bet-weighted mean profit; 2.5/97.5 percentiles. Clusters: 511 (NHL), 157 (CBB), 134 (NFL q1), 4 (CFB).
* **De-vig**: `q_over = (1/o) / ((1/o) + (1/u))`, `q_under = 1 − q_over` (this equals the push-conditional fair probability; push rows excluded from forecast calibration).
* **Model forecast** for all-quote calibration = `q_over_conditional`; for selected-bet calibration = `p_win_conditional` — the same definitions the pipelines use, which is why the reported calibration gaps reproduce exactly.
* **DM test**: mean squared-error differential (model − book), day-clustered SE (`k/(k−1)` correction), t with `k−1` df. Positive = model worse.

### Files read (read-only)

`staging/{mlb,nhl,nfl,cbb,cfb}_pipeline/**/{backtest_predictions.csv,backtest_report.json,frozen_model.json,leakage_check.json,games.csv,quotes.csv,features.csv,backtest_bets.csv,*_RESULTS.md,pipeline_failure.json}`; `staging/mystic_nba_{pilot,v2}/**`; `nba_daily/{MODEL_STATUS.json,registry/*.json,picks/*}`; `nhl_daily/{MODEL_STATUS.json,registry/*.json,picks/*}`; `PROJECT_STATE.json`; `Trial-Build-Proposal.txt`; `calculator/config/evaluation_protocol.v1.json`; `staging/astra_math_protocol/mathematical_protocol.json`.
