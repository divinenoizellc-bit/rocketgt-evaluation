# 04 — Enhancement architecture & market-edge plan per sport

**Auditor:** edge-architect · **Date:** 2026-11-11 · **Scope:** 6 sports (NBA, MLB, NHL, NFL, CBB, CFB), pregame spreads & totals + supported periods, theScore Bet Arizona, decimal ≥ 1.80, no moneyline, no live, no auto-placement, no bankroll module.
**Write scope:** this file + `audit/recompute/`. All originals read-only.
**Recomputation scripts:** `audit/recompute/edge_math.py` → `audit/recompute/edge_math.json` (all arithmetic below is reproducible there).

**Evidence labels used throughout**
- **[F]** = factual, verified in this folder (file path or recomputed number given).
- **[P]** = projection / prior belief from outside evidence, explicitly not proven here.
- **[X]** = explicitly unknown; no evidence in the folder either way.

---

## 0. Executive summary (read this if nothing else)

1. **The system is a good measurement instrument attached to a model that has not yet shown it beats a closing line.** Three independent lines of evidence: (a) every model's Brier score is *worse than the de-vigged book's* where both are computable — NBA totals 0.2590 vs 0.2500, NBA spreads 0.2690 vs 0.2502, NBA h2h 0.2283 vs 0.2144 [F: `nba_daily/registry/nba-multi-20261013160327.json`]; (b) mean-absolute-error against the closing line is worse than the line itself in all four markets measured in the NBA pilot — 14.7 vs 14.2 points (FG total), 9.8 vs 9.3 (1H), 6.57 vs 6.39 (Q1), 10.8 vs 10.4 (spread) [F: `staging/mystic_nba_pilot/NBA_RESULTS.md`]; (c) of **39 family–market tests in the five non-NBA research pipelines, 33 produced zero qualifying bets** [F: five `*_RESULTS.md` tabulations]; of the 6 that fired, one (CBB 1H) has a day-cluster interval that includes losses and one epoch at −17.16%, two are n ≤ 10, and the NBA pilot's four markets fired in volume and lost on all four (CIs entirely below zero).
2. **The qualification gate is structurally self-defeating, and that is quantifiable.** At decimal 1.80, a 1% EV bar needs a true win probability of 56.11% vs a 55.56% break-even. Using the *5th percentile* of 192 parameter draws as the EV input (as `calculator/sportsrocket/qualification.py` `MIN_EV_BUFFER=0.01` and every research pipeline do) means the gate fires only when the *point* EV exceeds **1% + 1.645·d·σ_p**: at σ_p = 1pp and d = 1.80 that is **+3.96% point EV**; at σ_p = 1.5pp it is **+5.44%** [F: `edge_math.json → conservative_gate`]. Efficient markets almost never offer that, so the gate returns nothing; when it does fire, it selects the extreme tail where the model is most likely wrong (the NBA top-10 tier fires at |gap| ≥ **8.74 total points**, where the model's own probability is over-confident by 11–13pp) [F: registry `cuts.totals`, `NBA_RESULTS.md` §4].
3. **Proving +2% ROI is not feasible on retail timescales; proving +CLV is.** At d = 1.80, unit-PnL variance is p(1−p)d² = 0.800 (sd 0.894). For 80% power, one-sided α = 0.05: **n ≈ 12,366 bets** for a +2% edge; **n ≈ 12,000–20,956** once the folder's own day-cluster design effect (1.69, inferred from CBB) is applied [F]. Detecting a 55% beat-the-close rate needs **n ≈ 1,230**; detecting a 1pp mean CLV with 5pp per-bet sd needs **n ≈ 196** [F: `edge_math.json → n_clv`, `n_roi`]. That is a **10–100× statistical efficiency gain**, and it is the single most important architectural fact in this report.
4. **The CBB "+6.42%" headline is a price artifact.** Recomputed: 298 wins − 237 losses over 550 bets at the reported mean decimal 1.9146 = +35.54 units = **+6.46%** [F]. At a price of **1.8000** (the floor and a realistic theScore AZ number) the same 298 wins produce **+0.26%** [F]. The entire published edge lives in the difference between 1.80 and 1.91, i.e. in price shopping the system does not do, on a sample whose 95% interval is [−6.29%, +20.65%].
5. **No bankroll, no staking, no limits model, no automated placement exists.** Full Kelly on the strongest plausible edge here (+2.5pp at 1.9146) is 4.75% of bankroll; Monte Carlo over 550 bets gives **median max drawdown −62.8%** and **33.3% probability of a >50% drawdown**; quarter-Kelly gives −19.7% median DD and 0% P(>50%) [F: `edge_math.json → kelly`]. The system currently stakes nothing, so this is unmanaged risk that will be discovered only after money is at risk.
6. **Honest probability-of-success for sustained retail profitability at this book, in this architecture: 5–12%** [P]. It rises to roughly **20–30%** *only if* the project is re-architected around (i) CLV as the primary KPI, (ii) point-in-time line/price capture at the book it actually bets at, and (iii) 2–3 seasons of prospective logging *before* staking money. Falsifiers in §F.

---

# A. "What do we have" — capability map

## A.1 Three systems, not one

The folder contains three generations of the same idea, with different levels of rigor. Confusing them is the most common way to overstate capability.

| Layer | Path | What it is | State |
|---|---|---|---|
| **1. Retained-history ledger + calculator** | `calculator/sportsrocket/`, `calculator/data/history.sqlite3` (57.2 GB) [F] | Append-only observation store with provenance (`observations`, `raw_receipts`, `observation_receipts`, `append_decisions`, `history_events`); reconcile → features → train → acceptance → artifacts (`reconcile.py`, `features.py`, `training.py`, `calibration.py`, `evaluation.py`, `qualification.py`, `parlays.py`, `settlement.py`); CLI `sportsrocket {import,status,update,backfill,reconcile,train,acceptance,accept-model,promote,models}` | Implemented; **no model promoted**; `PROJECT_STATE.json` 158 tasks, 3 blockers [F] |
| **2. Per-sport research pipelines** | `staging/{nba_pilot,mlb_pipeline,nhl_pipeline,nfl_pipeline,cbb_pipeline,cfb_pipeline}`, `staging/mystic_{nba,mlb}_v2` | Frozen chronological pipeline + sealed holdout + written sign-off for each of six sports; NB count models, 7 causal features, 192 parameter draws, day-cluster bootstrap, exact push mass | Complete runs, **all six NOT SIGNED OFF** [F] |
| **3. Daily production packages** | `nba_daily/`, `nhl_daily/` (`srgtprod`, LightGBM + EWMA rating blend, isotonic gap→tier calibration, ESPN/DraftKings ingest, VegasInsider + Action Network openers, pick lock, health) | Live since 2026-10-17/10-21. NBA 121 graded picks, NHL 184 graded picks; both models are `UNPROVEN`/`LOSS` in `MODEL_STATUS.json`, so nothing is `BETTABLE` | Running daily, correctly **not** bettable [F] |

**Capability the system genuinely has today [F]:**
- Ingestion + provenance for BMR multi-season games/odds, nflverse, MoneyPuck, Retrosheet, CFBD/CBBD, ESPN/DraftKings quotes, VegasInsider openers, Action Network public-betting splits.
- Point-in-time feature computation with an automated leakage assertion (`features.py` raises `LeakageError` if a feature game is not strictly before the price timestamp; `staging/*/leakage_check.py` scrambles future results and proves invariance — NBA pilot max change 0.0).
- Frozen candidate selection, sealed evaluation, spent-holdout ledger (`calculator/artifacts/spent_evaluations/`, documented in `calculator/operations/README.md` §62).
- Settlement algebra with exact integer push mass, half-point push = 0, OT/period separation, and rule citations per sport (`staging/*/RESULTS.md`, `evidence/the_score_bet_arizona_profile.json`).
- **CLV measurement already implemented** (`nhl_daily/srgtprod/grade.py:closes()`, `openers.py:clv()`) — close from Action Network consensus last snapshot, fallback ESPN/DK; outputs `close_line, close_price, close_nv_prob, clv_pts, clv_prob` in `pick_grades`. This is the most valuable asset in the folder and it is currently **only populated for NBA/NHL**.

## A.2 End-to-end flow today, and exactly where it breaks

```
raw sources → observations(history.sqlite3) → reconcile → canonical games
      → point-in-time features → frozen model → p(win) → de-vig book prob
      → conservative EV ≥1% AND decimal ≥1.80 → pick → (print/app only)
      → grade → CLV record
```
Breakpoints, each verified:

| # | Break | Evidence | Consequence |
|---|---|---|---|
| B1 | **No priced historical spreads.** "Totals CSV has no spread handicap or team-side prices… `ml` is not a spread price" | `evidence/market_period_synthesis.json` [F] | Spread *handicaps* exist for NBA only (SBR, 2007-08→Jan 2023) with **no prices at all** — the pilot backtested them at an assumed 1.909 [F: `NBA_RESULTS.md` §4]. NBA via owned Odds-API snapshots 2021-25 (`multi.py:market_frames`) is the only priced spread source, and it is **not** in `nba_daily/data/srgt_nba.db` (no `odds_history` table) [F]. Other five sports: neither lines nor prices |
| B2 | **Second-half markets open after the game starts** — NBA 10,748/10,824; NFL 2,225/2,238; CBB 43,919/44,408; CFB 8,585/8,623 | `market_period_synthesis.json` [F] | H2 families are pregame-unavailable; treat as out of scope |
| B3 | **Bet price is an opener, not a bettable price.** `predict.py` replaces the DK quote with the "true opener" and bets at it (`line_source`), and `README` admits "This is not a true opener (the line may have moved before it was first seen)" | `nhl_daily/srgtprod/predict.py:37-41`, `nba_daily/README.md` [F] | Reported EV/ROI is measured at a price the user cannot obtain; this is the primary mechanism that can manufacture the observed "edge" |
| B4 | **Conservative-EV gate suppresses exposure to zero** (see §B.2) | 33 of 39 family–market tests zero bets [F] | Either no output (most sports) or tail-only output (NBA top-10) |
| B5 | **Calibrator trained on abs(gap) cannot create information, only remap it** — `IsotonicRegression(y_min=0.3,y_max=0.95).fit(abs(gap), hit)` | `multi.py:_iso` [F] | Tiers are monotone re-labels of one number; the "tier edge" is the *shape* of that one curve |
| B6 | **No injuries/goalies/pitchers/weather/park/officials in any live model.** `features.py` FEATS = `exp, rf_h, ra_h, rf_a, ra_a, lgm, n_h, n_a, rest_h, rest_a, month, dss` | `nhl_daily/srgtprod/features.py:6` [F] | The models are 12 numbers of rating + rest; every high-information pregame input is missing |
| B7 | **Market-agreement layer keyed on spread moves only** — `out.loc[sp,"agree"]` where `sp = market=="spreads"` | `nhl_daily/srgtprod/agreement.py:76` [F] | Both daily packages are totals-only → the split/line-move signal is fetched but **never applied** |
| B8 | **No bankroll/staking/limits model.** `qualification.py` returns a boolean; `parlays.py` computes joint pricing | entire folder [F] | Unbounded, unmanaged risk if anything is ever bet |
| B9 | **TeamRankings stats are 2026 snapshots** — "Annual/final-season, last1, last3 snapshots loaded 2026 cannot represent earlier same-season pregame inputs" | `market_period_synthesis.json:109` [F] | `Database/sports_stats.db` 3,296,283 stat values are unusable as historical as-of features (leakage); only prior-season priors are safe |

## A.3 Per-sport capability table

| | NBA | MLB | NHL | NFL | CBB | CFB |
|---|---|---|---|---|---|---|
| Clean games, research pipeline [F] | 24,434 (2007-08→2025-26) | 20,270 (2018–2026) | 11,238 | 2,240 | 46,371 | 11,264 |
| Games in retained history [F] | 10,920 | 20,281 | 11,250 | 2,240 | 46,392 | 11,264 |
| Priced **opening** pairs, FG [F] | 10,915 | 20,262 | 11,248 | 2,240 | 45,993 | 11,114 |
| Periods with priced opens [F] | 1H 10,904; Q1–Q4 ≈10.87k | F5 20,227; I1 2,768 | P1 11,231; P2 11,197; P3 11,196 | H1 2,239; Q1 2,240; Q2–Q4 ≈2.23k | 1H 45,712 | 1H 8,540; Q1 6,382; Q2 3,721; Q3 3,717; Q4 3,689 |
| Spreads with prices | partial (Odds-API 2021-25) | **none** | **none** | **none** | **none** | **none** |
| Production model | `nba-multi` LightGBM + EWMA blend | none | `nhl-totals` LightGBM + EWMA | none | none | none |
| Research model | ratings→Normal; NB blend; v2 injuries | NB + logistic blend + F5 gate | NB count | NB count | NB count | NB count |
| Best published result | top10 +8.84% ROI, n=691 (p=9.9e-5); all −3.00% n=5,213; **live 121 bets −0.66%** | **0 bets** (4/4 families) | fg_open 1,099 bets **−0.08%**, CI [−5.27,+5.38] | q1_open 302 bets **+0.22%**, CI [−10.25,+10.58] | h1_open 550 bets **+6.42%**, CI [−6.29,+20.65] | **0 bets** (all 14 families; 5 in h1_close) |
| Model vs book Brier | 0.2590 vs 0.2500 | 0.2499 (book n/a) | 0.2508 | 0.2498 | 0.2499 | 0.2497 |
| MAE model vs line | 15.01 vs 14.51 (total) | n/a | n/a | n/a | n/a | n/a |
| Status [F] | UNPROVEN | not signed off | LOSS | not signed off | not signed off | not signed off |

Sources: `staging/*/*_RESULTS.md`, `nba_daily/registry/*.json`, `nba_daily/health.json`, `nhl_daily/health.json`, `evidence/input_coverage_summary.json`, `evidence/market_period_synthesis.json`.

## A.4 Feature inventory — computed vs available-but-unused vs absent

| Driver | Sport(s) | Status | Location if present |
|---|---|---|---|
| Shrunk EWMA offence/defence ratings | all | **computed** | `srgtprod/features.py:rating_snapshots` (per-team weight `max(α, 1/(n+2))`, 0.6 season carry; α comes from `config.SPORTS[sport].alpha` — NBA pilot used 0.03/game) |
| League scoring level, rest days, season day-count, month | all | **computed** | `features.py:add_derived`, FEATS |
| Possessions/pace | NBA, CBB | absent in prod; play-by-play present for NFL/CFB only | — |
| Injuries / availability | NBA | **available 2021-22→2025-26, 328,169 rows, 4,391 report timestamps, 93–95% pre-open coverage, ≥80% gate PASS** | `staging/mystic_nba_v2/nba/**`; raw PDF cache 4,856 docs; parser proof in `staging/mystic_nba_v2/RESULTS.md` |
| Injuries | MLB/NHL/NFL/CBB/CFB | absent (no source retained) | — |
| Starting pitcher + FIP/K-BB + form | MLB | **available and used in v2** (4,725 pitcher-season files, 88,775 appearance rows) | `staging/mystic_mlb_v2/data/starters.csv`, `pitcher_games.csv`, `starter_form_f5.csv` |
| Goalie / shots / xG | NHL | **raw present, not admitted** (MoneyPuck 10 zips + 3 csv) | `resources/raw/moneypuck/`; leakage note: unversioned retrospective xG is not a verified contemporaneous feature (`model_method_synthesis.json`) |
| Play-by-play, EPA, pace, weather | NFL | **raw present** (nflverse pbp 2018–2026 + `games.csv`) | `resources/raw/nflverse/` |
| Lineups, park, inning-level events | MLB | **raw present** (Retrosheet 2018–2025 eve/post) | `resources/raw/retrosheet/` (16 zips) |
| College play-by-play / ratings / rosters | CBB, CFB | **raw present** (CBBD 254.7 MB, CFBD 1,358.2 MB) | `resources/raw/keyed/cbbd`, `keyed/cfbd` |
| Officials | all | absent | `staging/nba_injury_extraction` captures report headers only |
| Weather (MLB park wind, NFL) | MLB, NFL | **partially staged, not joined**: HRRR GRIB availability inspected and rejected; Ford Center geometry research only | `staging/hrrr_grib_availability`, `staging/weather_ford_center_*` |
| Line movement + public splits | NHL (fetched), NBA (partial) | **fetched, used only for spread `agree`** | `nhl_daily/data/lines.sqlite` (`openers`, `line_snapshots`), `scrapers/{vi,an}.py` |
| Prior-season team stats (as-of) | all | present but **snapshot-dated → leakage** | `Database/sports_stats.db` |

---

# B. "What would we need to overpower this system" — market reality

## B.1 Price math and the 1.80 trap

Break-even probability p* = 1/d. Two-way hold = 1/d_a + 1/d_b − 1 (equivalently vig v = 100(1 − pq/(p+q)) for the risk-free two-outcome case) [F recomputed; concept: [Vigorish](https://en.wikipedia.org/wiki/Vigorish), [Pinnacle margin calculator](https://www.pinnacle.com/en/betting-resources/betting-tools/margin-calculator)].

| Price | Decimal | Break-even |
|---|---|---|
| +110 | 2.100 | 47.62% |
| +100 | 2.000 | 50.00% |
| −105 | 1.952 | 51.22% |
| **−110** | **1.909** | **52.38%** |
| −115 | 1.870 | 53.49% |
| −120 | 1.833 | 54.55% |
| **−125** | **1.800** | **55.56%** |
| −130 | 1.769 | 56.52% |
| −135 | 1.741 | 57.45% |

| Price pair | Overround | Hold |
|---|---|---|
| −110 / −110 | 104.77% | **4.77%** |
| 1.80 / 2.00 | 105.56% | 5.56% |
| **1.80 / 1.80** | 111.11% | **11.11%** |
| 1.91 / 1.91 | 104.71% | 4.71% |

**The "≥ 1.80" filter is not a neutral floor — it is the worst price the book will show you on a two-way market.** At 1.80/1.80 the hold is 11.1%, the highest number in this table. Every dollar is staked at ≥ 55.56% break-even, and the *mean* selected price in the folder's own backtests was 1.9146 (CBB 1H), 1.9556 (NFL Q1 open), 2.0633 (NFL Q1 close), 1.9802 (NFL Q4 close) [F: `staging/*/RESULTS.md`]. Two consequences the plan must respect:
- Required true probability for EV ≥ 1%: **56.11% at 1.80**, 52.91% at 1.909, 52.75% at 1.9146 [F: `edge_math.json → p_req`].
- **Price dispersion dominates modest edge.** A 5.8% mean-price shortfall (1.9146 → 1.80) destroys the entire CBB headline: +6.46% → +0.26% [F]. Therefore *price acquisition at the book you actually bet at* is worth more than most model work here.

## B.2 Why a 1% EV filter at 1.80 requires probability error well under 1.5pp

EV = p·d − 1, so dEV/dp = d. **At d = 1.80, 1pp of probability error = 1.80pp of EV** — nearly twice the entire filter threshold [F].

- A 1% EV bar corresponds to **0.556pp** of probability above break-even at 1.80 [F].
- For a filter with a 5% one-sided false-positive rate, you need **d·σ_p·1.645 ≤ 0.01**, i.e. **σ_p ≤ 0.338pp at 1.80** (0.318pp at 1.909) [F].
- In football/basketball point terms, 0.338pp of probability on an NBA total with residual sd 18.6 points is a **systematic error of ~0.19 points** in the mean. That is the real bar — not per-game accuracy (irreducible sd dominates and is irrelevant), but *unbiasedness* to two-tenths of a point.
- **The folder's conservative gate makes this far worse.** Using the 5th percentile of parameter draws as the EV input means the gate fires only when point EV ≥ 0.01 + 1.645·d·σ_p:

| σ_p | Required *point* EV at 1.80 | at 1.909 |
|---|---|---|
| 0.25pp | 1.74% | 1.79% |
| 0.50pp | 2.48% | 2.57% |
| **1.00pp** | **3.96%** | **4.14%** |
| 1.50pp | 5.44% | 5.71% |

[F: `edge_math.json → conservative_gate`]

This is the mechanistic explanation for the folder's own results: MLB 4/4 families zero bets with point-EV calibration gaps of only 0.51–1.06pp and Brier 0.2496–0.2499 (*i.e.* the model is already essentially at coin-flip accuracy and is then asked to prove a 4% edge after an uncertainty haircut) [F: `staging/mlb_pipeline/MLB_RESULTS.md`]. The gate is not "conservative"; it is **inoperative**, and its only firing mode is the tail.

**Diagnostic corollary [F]:** the one gate that did fire in volume and lost money was the NBA pilot, which used *point* EV ("model EV ≥ +1% vs closing line/price"): 5,028 FG-total bets at −4.8%, 5,601 1H at −4.7%, 5,280 Q1 at −4.3%, 1,529 spreads at −7.8%, every 95% CI entirely below 0. The lever is not conservatism; the model has no edge at close and closer-to-zero haircuts simply reveal that more honestly.

## B.3 Realistic achievable edge by market and sport

These are **priors [P]**, informed by the folder's own measurements, not results of this audit. Structural reasoning: edges are largest where books carry least sharp money and where the model can see a pregame fact the price has not absorbed. The folder's data shows no evidence of any edge above 0 that survives its own uncertainty.

| Market | Retail-achievable edge (prior) | Why | Folder evidence |
|---|---|---|---|
| NFL sides/totals at close | **−1% to +1%** | Sharpest market; key numbers (15.1% of games land on 3, 9.0% on 7 over 7,276 games) mean half-point placement dominates any model edge [key numbers](https://nflanalytic.com/explainer-key-numbers.html) | NFL openers 2,240 games; 6/7 primary families zero bets; Q1 302 bets +0.22% |
| NFL period (Q1/H1) | **0% to +2%** | Thinner books, less sharp attention; but small limits and higher hold | q1_open +0.22% (CI ±10.4pp); q1_close +2.21% on 135 bets |
| NBA sides/totals | **−1% to +0.5%** | Most heavily modelled market in the world | 14k-bet pilot −4.3% to −7.8%; `nba-multi` all-tiers −3.0% |
| NBA player-availability-driven totals | **+1% to +3%** | Only if injury news is digested faster than the line moves — a latency edge, not a modelling edge | injuries now provable 2021+ (`mystic_nba_v2`); `--noinj` variant 66 bets +10.10% CI [−11.97,+32.92] — inconclusive but the only direction with a mechanism |
| MLB totals (FG/F5) | **−1% to +1.5%** | Park/weather/pitcher are public and priced; F5 is thinner | 0 bets across 4 families; descriptive model-only F5 (forced w=1) −2.02% on 1,496 bets, mean CLV +0.0755 pts, 22.13% beat / 7.15% lost close |
| NHL totals | **0% to +2%** | Goalie confirmation timing is the one genuinely mispriced input | `nhl-totals` LOSS; fg_open −0.08% on 1,099; live 184 bets +6.78% (not credible at n=184) |
| CBB totals/halves | **+1% to +4%** | Largest book hold and least efficient market here; also the widest limits uncertainty | h1_open +6.42% (CI includes losses); 45,712 priced 1H opens — the biggest single opportunity |
| CFB totals | **0% to +2%** | Efficient relative to CBB; limited priced period history | 0 bets; 5 bets in h1_close |
| MLB/NHL/CBB/CFB spreads | **unmeasurable** | No priced historical data in folder | §A.2 B1 |

## B.4 Closing-line value is the honest target

**Why the close is the benchmark:** the closing price is the last aggregate of all information and money; a model that cannot systematically beat it has no exploitable information, regardless of realized ROI. This is the standard result in the market-efficiency literature, including the finding that betting-market prices are largely efficient with identifiable, small, persistent exceptions ([Moskowitz, *Asset Pricing and Sports Betting*, J. Finance 2021](https://onlinelibrary.wiley.com/doi/10.1111/jofi.13082)). CLV is the low-variance proxy for edge; ROI is the high-variance realization [concept: [CLV explainer](https://www.sportmonks.com/glossary/closing-line-value-clv/)].

The folder already computes it correctly enough to be useful [F: `nhl_daily/srgtprod/openers.py:226-236`]:
```
pnv    = de-vig close probability of picked side
clv_pts = close_line − pick_line        (totals, picked over)  [+ = beat the close]
clv_prob = Φ(Φ⁻¹(pnv) + clv_pts/σ) − implied_prob(pick_price)   σ = CLV_SD[(sport,market)]
```
`CLV_SD = {("nhl","totals"):2.3, ("nba","totals"):18.0, ("nba","spreads"):12.0}` — **only three (sport, market) pairs are calibrated**; MLB, NFL, CBB, CFB fall back to `clv_prob = pnv` with no line adjustment. That gap must be closed before CLV can be a cross-sport KPI.

**Statistical case for CLV over ROI [F] (`edge_math.json`)**

| Target | Test | n required (80% power) |
|---|---|---|
| +2% ROI at d = 1.80 | one-sided α=0.05 | **12,366** |
| +2% ROI at d = 1.909 | one-sided α=0.05 | 14,050 |
| +2% ROI at 1.80, with folder's day-cluster design effect 1.69 | | **20,956** |
| +1% ROI at 1.80 | | 49,461 |
| +5% ROI at 1.80 | | 1,979 |
| **beat-close rate 55% vs 50%** | two-sided | **1,230** |
| beat-close rate 58% vs 50% | two-sided | 477 |
| **mean CLV +1pp, per-bet sd 5pp** | two-sided | **196** |
| mean CLV +2pp, per-bet sd 5pp | two-sided | 49 |

**Volume available to the system [F]:** qualified bets per season in the folder's own backtests: NBA top10 ≈ 173/season (691 over 4 seasons); NHL fg_open ≈ 366/season (1,099 over 3 epochs); CBB 1H ≈ 183/season (550 over 3); NFL Q1 ≈ 101/season (302). At ~180–370 bets/season, **the 12,366-bet ROI bar is 33–69 seasons away**. The 196–1,230-bet CLV bar is **0.5–3.5 seasons**. Any plan that does not make CLV the primary KPI is planning to argue about noise for decades.

## B.5 Required sample size to "prove +2%" and what it means for the program

Var(unit PnL) = p(1−p)d²; n = (z_α+z_β)²·Var/μ². At d = 1.80, p = 1/1.80: Var = 0.800, sd = 0.894 [F]. With the folder's own clustering (design effect 1.69 inferred from CBB: reported CI half-width 13.47pp vs iid SE 4.06pp; effective n = **192** from 550 bets) the honest requirement for +2% is **≈21,000 bets** [F].

Sanity check on the current headline: CBB 550 bets, +6.42%, CI [−6.29%, +20.65%]. Even at the point estimate, reaching p < 0.05 requires ≈**3,800** bets at 1.9146 (2,262 × 1.69) [F]. The pipeline's own floor (200 bets/100 days/50 per epoch) is **10–100× too small** to certify a 2% return; it certifies only that data exists.

## B.6 Bankroll, Kelly, drawdown — and the missing module

No bankroll module exists anywhere in the folder: `qualification.py` returns a boolean win-probability/EV decision, `parlays.py` prices joint dependence, `settlement.py` books PnL. **There is no stake sizing, no exposure cap, no drawdown stop, no limit model, no odds-shop router, and no placement path** [F]. That is currently protective (nothing can be lost) and will be the first thing that breaks if money is added.

Kelly and drawdown, computed by Monte Carlo (200,000 paths × 550 bets) [F: `edge_math.json → kelly`]:

| Scenario | f* | f used | median final | 5th pct final | median maxDD | 5% worst maxDD | P(DD > 50%) |
|---|---|---|---|---|---|---|---|
| +2.5pp edge @1.9146, **full Kelly** | 4.75% | 4.75% | ×1.807 | ×0.319 | **−62.8%** | −86.0% | **33.3%** |
| +2.5pp edge, **quarter Kelly** | 4.75% | 1.19% | ×1.289 | ×0.818 | −19.7% | −34.9% | 0.0% |
| +0.44pp edge @1.80 (CBB at 1.80), full | 1.00% | 1.00% | ×1.022 | ×0.726 | −20.1% | −36.1% | 0.1% |
| +0.44pp edge @1.80, quarter | 1.00% | 0.25% | ×1.010 | ×0.927 | −5.3% | −10.3% | 0.0% |
| ~0 edge @1.9146, any Kelly | −0.48% | 0 | ×1.000 | ×1.000 | 0% | 0% | 0% |
| Flat 1u on 1,000u bank, 550 bets, +2.5pp | — | 0.1% | 1,024 (p05 988, p95 1,061) | | **P(loss) = 14.7%** | | |

**Recommendations [P]:** (i) no stake until a *prospective* CLV ledger clears its pre-registered bar; (ii) when staking, use **≤¼ Kelly with a hard 2% cap** — full Kelly on an *estimated* edge is not growth-optimal, because f* is itself noisy: at d = 1.9146 a 1pp error in p̂ moves f* by **2.09 percentage points** on a 4.75% base, a 44% relative error [F: derived from f* = (pd−1)/(d−1), dRef/dp = d/(d−1)]. (iii) Flat staking is defensible for the first 500 bets *precisely because* it makes P(loss) 14.7% when the edge is real — it is a measurement device, not a profit engine.

## B.7 What a retail bettor can realistically achieve at theScore Bet Arizona

**[F] from `evidence/the_score_bet_rules_research.json` + `the_score_bet_arizona_profile.json`:**
- 2-way hold on standard sides/totals ≈ 4.7% at −110/−110; the ≥1.80 filter admits prices up to an 11.1% hold. **theScore AZ is a PENN/ESPN-BET-lineage retail book** (`brand: theScore Bet; PENN confirms the completed U.S. rebrand from ESPN BET on February 26, 2026`), not a sharp book.
- Settlement is favourable-to-neutral for a model: exact total-line equality pushes; adjusted-score ties push; NBA/NCAAB full game and 2H include OT, Q4 excludes OT; NHL full game includes OT/SO with exactly one credited SO goal, period markets exclude OT/SO; NFL requires 55 minutes of action subject to determined-outcome exceptions; MLB totals need 9 innings or 8.5 with the home team ahead [F].
- **Limits, per-bet maximums, and whether the book tolerates winning accounts are [X] — no data in folder.** This matters more than model quality at the retail end: a book that cuts a +EV account to $50 stakes makes any 2% ROI worth $1/bet.

**Realistic ceiling [P]:** a disciplined retail program that is genuinely +2% ROI at 1.80 on ~300 bets/season returns ~6 units per 100 units staked per season, with a 14.7% chance of a losing season *even when the edge is real* (§B.6). At a $100 average stake that is $600/season of expected profit against a drawdown distribution whose median peak-to-trough at quarter-Kelly is −19.7%. **The capital requirement dominates the model requirement.** This is why CLV-first is not statistical pedantry; it is the only affordable way to find out whether an edge exists before funding it.

---

# C. Per-sport enhancement plan — "most efficient for every sport"

Format: (a) predictive drivers present vs missing; (b) ranked upgrades with expected effect, effort, data dependency; (c) markets/periods to prioritize or drop; (d) data needed, present or not.

Effort: **S** ≤ 1 day, **M** 2–5 days, **L** 1–3 weeks. Expected effect is an *edge-impact prior* [P], not a measured result.

## C.1 NBA

**(a) Drivers.** Present: shrunk EWMA team offence/defence, league mean, rest, back-to-back, month, season day-count [F]. Missing: **player availability (the single largest NBA pregame driver; the data exists with proved timestamps), possessions/pace, expected minutes, travel, rest asymmetry beyond days, officials, and any market signal on totals** (B7).

**(b) Ranked upgrades**
1. **Admit the 2021-26 injury/availability feed into NBA features.** `staging/mystic_nba_v2` already parsed 328,169 player-status rows from 4,391 report timestamps with 93–95% pregame coverage and a passing ≥80% gate [F]. Build a point-in-time `availability_missing_points` feature (sum of projected minutes of OUT players × team points/minute, using a prior-season minutes model) and re-run the walk-forward. Data: **present**. Effort: **M**. Expected: the only mechanism-supported edge in the whole NBA file (+1–3pp on totals) [P].
2. **Replace the 12-feature rating with a possession-based, minutes-aware model** (pace × points/possession with partial pooling; hierarchical Bayesian team strength per season, σ-team shrink). Data: box scores + possessions already in `Database/sports_stats.db` **but snapshot-dated** → needs per-game box scores; BMR games CSVs in `Game Results/` provide scores only. Effort: **L**. Data: **partially present, needs as-of box scores**.
3. **Fix the gate before touching the model.** Replace the 5th-percentile EV with a *calibrated quantity*: use the isotonic curve on held-out data to estimate p, then require EV ≥ 1% **plus** an explicit 1.645·d·σ_p haircut **and report the implied σ_p**. Effort: **S**. Effect: converts the system from "0 bets / tail bets" to an interpretable stream.
4. **Bring line movement onto totals.** `agreement.py` only defines `agree` for spreads; both daily packages are totals-only. Define totals `agree` = sign(close−open) vs picked side and re-test with the existing `lines.sqlite`. Data: **present (VI/AN)**. Effort: **S**. Effect: the only way to test whether the existing top-10 flag is a stale-opener artifact.
5. **Stale-opener guard:** refuse to bet when `(current_price − opener_price)` has moved against the pick beyond the model's claimed edge; log both. Effort: **S**. Data: present. Effect: prevents the single most likely source of fake edge (§A.2 B3).
6. Drop the h2h family entirely (out of scope, and `brier_model 0.2283` vs `0.2144` book) [F].

**(c) Markets.** Prioritize FG totals and 1H totals (10,915 / 10,904 priced opens). Keep Q1–Q4 as research only (thinner, and push-heavy). Drop spreads until priced history exists (`nba_daily/data/srgt_nba.db` has **no `odds_history` table**, so spreads cannot even be retrained in the portable package [F]).

**(d) Data.** Present: injuries (2021+), BMR games/odds 2007-26 in staging, openers/splits. Missing: historical **spread prices**, as-of per-game box scores, referee assignments.

## C.2 MLB

**(a) Drivers.** Present: EWMA team runs scored/allowed per game, rest, park? **no park**, no weather, no bullpen, no lineup, no umpire; **v2 adds starting pitcher FIP/K-BB, thinness, short-rest** (4,725 pitcher-season files, 88,775 appearances) [F]. Missing: bullpen fatigue & availability, lineup handedness/platoons, park factors, wind/temperature, umpire strike zone, catcher framing.

**(b) Ranked upgrades**
1. **Fix the qualification gate (highest ROI of any single change in the folder).** MLB is the clearest case: point-EV calibration gaps 0.51–1.06pp, Brier 0.2496–0.2499 — i.e. at coin-flip — and the pipeline still returned 0 bets, i.e. **the gate, not the model, terminated MLB** [F]. Effort **S**.
2. **Admit park + weather (free, present-ish).** Retrosheet park IDs are captured (16 zips; `staging/retrosheet_park_list_capture`), and HRRR was inspected but rejected for GRIB cost [F]. A simpler free route: per-park run factors estimated **from the folder's own 20,262 FG games** (5 seasons of park-level scoring is enough for a shrunk park factor), plus a documented wind/temp join only if a free historical weather source is acquired. Data: **park factors derivable now; weather not present**. Effort: **M** (park), **L** (weather).
3. **Bullpen state.** From Retrosheet event files: pitchers used in the last 1–3 days, pitch counts, closer availability. Data: **present** (`resources/raw/retrosheet/`), needs extraction. Effort: **M**. Expected: the second-largest MLB pregame driver after the starter; F5 markets are immune, FG is not.
4. **Lineup confirmation + handedness split.** Data: Retrosheet starting lineups **present**; platoon splits need career-vs-hand logs, derivable. Effort: **L**.
5. **Kill the F5-first sequencing that produced a dead program.** v2 ran F5 only and gated FG behind it, then had 0 F5 bets → FG never ran (18,207 complete FG rows unused) [F: `staging/mystic_mlb_v2/RESULTS.md`]. Run both, report both.
6. Two-way distribution upgrade: replace NB-on-total with **bivariate/skellam-style (home, away) run distribution** so the same fit prices FG *and* F5 coherently. Effort: **M**. Effect: coherence + correct push mass, not raw edge.

**(c) Markets.** Prioritize **F5 totals** (20,227 priced opens, less bullpen noise, thinner books) and FG totals. Drop innings 1–9 (only 2,768 priced; push-heavy). Spreads: **drop** (no priced data).

**(d) Data.** Present: starters, form, lineups, parks, 20k games. Missing: weather, umpires, bullpen pitch counts (derivable from Retrosheet), **listed-pitcher/time-of-availability proof** (the v2 report itself says "It cannot be proven that the assumed starter was known at the open" [F]).

## C.3 NHL

**(a) Drivers.** Present: 12 EWMA features [F]. Missing: **goalie (the dominant NHL driver), shots/xG, power-play/PK, manpower, travel, back-to-back asymmetry, empty-net, 5v5 score effects**. Raw MoneyPuck is on disk (10 zips) but not admitted due to an unversioned-xG leakage objection [F].

**(b) Ranked upgrades**
1. **Goalie identification + save-percentage prior.** The single highest-value NHL change; also the cleanest leakage story: use *confirmed starter* where the folder can prove pregame confirmation, else the season-to-date starter share. Data: MoneyPuck **present** (`resources/raw/moneypuck/`). Effort: **M**. Expected: 1–2pp on totals [P].
2. **Admit versioned MoneyPuck game-level shots/xG as a point-in-time feature** by re-deriving from raw per-game files with an as-of join (record file SHA, season, and a version stamp). Effort: **M**; this directly answers the leakage note in `model_method_synthesis.json`.
3. **Score-state/empty-net adjustment.** NHL totals are inflated by 6v5 and pulled-goalie goals; a model that ignores the last-2-minutes multiplier will misprice 5.5/6.5. Data: **present** (pbp-lite 2026 capture, `staging/nhl_pbp_lite_2026_csv_capture`). Effort: **M**.
4. **Fix the period-market families.** P2/P3 had 0 bets with calibration gaps 0.03pp (P2 open) and 5.57pp (P3 open) — P3 is systematically miscalibrated, P2 is excellently calibrated but never cleared the gate [F]. P2 is the best-calibrated family in the entire folder and is being thrown away by the gate (§B.2). Effort **S**.
5. **CLV σ table completion** — `CLV_SD` has an NHL totals entry (2.3) but no period entries [F]. Extend per (sport, market, period) from realized close-open dispersion. Effort **S**.

**(c) Markets.** Prioritize **FG totals** and **P2 totals** (11,197 priced opens, 0.03pp calibration gap). Drop P1/P3 until the gate is fixed. Spreads: **drop**.

**(d) Data.** Present: MoneyPuck, pbp-lite, BMR 11,250 games, VI/AN openers, public splits. Missing: **confirmed-goalie timestamps** (MoneyPuck has goalie stats but pregame confirmation is not proven), officials, travel itinerary.

## C.4 NFL

**(a) Drivers.** Present: 12 EWMA features including rest and cold-start [F]. Missing: **QB identity/quality, injuries, weather, pace/EPA, special teams, turnovers, key-number awareness, neutral site, roof**. nflverse play-by-play 2018–2026 is **on disk** and contains EPA/pace/weather/QB fields [F].

**(b) Ranked upgrades**
1. **QB-starter feature from nflverse.** The largest single NFL pregame driver; play-by-play and rosters supply it; the folder's own report flags "Current inputs lack quarterback/injury/lineup/weather…" [F: `NFL_RESULTS.md`]. Effort: **M**. Expected: 1–2.5pp on FG totals [P].
2. **Key-number-aware pricing.** Football scores are lumpy: 15.1% of 7,276 games land on exactly 3 and 9.0% on exactly 7 [F: [key numbers](https://nflanalytic.com/explainer-key-numbers.html)]. The folder's marginal NB over nonnegative integers cannot represent that mass; it even explicitly disclaims "no exact legal possession/try/OT trajectory" [F]. Implement a **scoring-event compound distribution** (drive → points) or at minimum add key-number mass at 3/7/10/14 and re-fit. Effort: **L**. Expected: improves totals calibration and, crucially, push handling.
3. **Weather** from nflverse `games.csv` (roof, temp, wind) — **present**. Effort: **S**. Expected: 0.3–1pp on outdoor totals late-season [P].
4. **Gate fix** (as §B.2) — NFL had 6/7 primary families at 0 bets with point-EV calibration gaps of 0.42–6.65pp [F]. Q1's selected mean forecast was **57.49% vs observed 51.37%** — a 6.12pp over-forecast on the *selected* bets, meaning the +0.22% return is luck against a −11pp probability error [F: `NFL_RESULTS.md` q1_open]. Any NFL deployment must first fix this overconfidence.
5. Cap/pace from nflverse (plays per game, seconds/play) — **present**, effort **S**.

**(c) Markets.** Only **Q1 totals** ever produced exposure (302 bets). Prioritize Q1 and H1 (H1: 2,239 priced opens but 0 bets). Drop Q2–Q4 and H2 (thin and/or post-start). Drop all spreads (no priced data).

**(d) Data.** Present: nflverse pbp, schedules, weather; 2,240 priced games. Missing: **injury reports with timestamps** (nflverse has practice reports but pregame designation timing is not proven), officials, inactives.

## C.5 CBB (the only positive headline — and its edge is a price artifact)

**(a) Drivers.** Present: 12 EWMA features; 46,371 games and 45,712 priced 1H opens — the **largest priced-sample asset in the folder** [F]. Missing: **pace/possessions, efficiency, rest asymmetry, conference strength, neutral-site identity, roster turnover, travel, and official team/division/gender verification** (the report itself says "Source-labelled NCAAB gender/division/sponsorship unverified") [F].

**(b) Ranked upgrades**
1. **Price-improvement first.** Recomputed: the reported +6.42% becomes **+0.26% at 1.80** and **+6.16% at −110 (1.909)** [F]. Before any model work, quantify *what prices the book actually offers* on CBB totals 1H (theScore AZ often prices CBB sides at −110/−115, not 1.9146). If the mean achievable price is ≤1.87, **the headline does not exist**. Effort: **S**; this is a data-acquisition task, not a modelling task.
2. **Population/venue identity.** 740 team keys in `input_coverage_summary.json` vs 367 in `sports_stats.db` — the dataset is unverified as men's D1. Any claim is currently un-admissible for a real book. Data: CFBD/CBBD **present** (1.36 GB) can resolve team/division/conference/neutral-site. Effort: **M**. This gates everything else.
3. **Pace/efficiency model with strong shrinkage.** CBB has the widest team-strength dispersion of the six sports → partial pooling matters most here. Data: CBBD box scores present. Effort: **M**. Expected 1–3pp on totals [P].
4. **Reverse the FDR exposure:** the 1H family fired 550 bets over 3 epochs with epoch returns **+2.09%, −17.16%, +12.10%** [F]. That is not a stable edge; it is one epoch carrying the result. Re-specify as: *bet only 1H, only when |gap| is in the calibrated top decile, and require epoch consistency before scaling.* Effort **S**.
5. Neutral-site/holiday-tournament handling (CBB totals behave differently in Maui/Bahamas events with no travel) — data derivable from venue strings; effort **M**.

**(c) Markets.** Prioritize **1H totals** (45,712 priced opens; the one market that ever fired). FG totals second (45,993 priced opens, 0 bets). Drop H2 (489 priced pregame).

**(d) Data.** Present: 188,382 rows / 46,371 games, halves, 45k priced opens. Missing: verified roster/turnover, as-of availability, officials; **no free injury source exists for CBB** — a structural cap on edge.

## C.6 CFB

**(a) Drivers.** Present: 12 EWMA features + bowl/playoff flag [F]. Missing: **QB, pace, conference strength, neutral site, weather, special teams, roster turnover, transfer portal**. nflverse does not cover CFB; CFBD (1,358 MB, 494 files) is on disk and covers play-by-play, ratings, rosters, weather [F].

**(b) Ranked upgrades**
1. **Use CFBD play-by-play for pace + EPA/play.** The raw data is the largest single unharvested asset in the folder (1.36 GB) [F]. Effort: **M–L**. Expected 1–2pp on totals [P].
2. **Conference/division strength hierarchy** (CFBD ratings + division identity) so that a MAC total is not priced off a pooled league mean. Effort: **M**.
3. **Key-number/two-point-conversion mass** for CFB (college OT rules and 2-pt tries are materially different; the folder cites the 2019-20 fifth+ OT and 2021 alternating two-point rules [F]). Effort: **L** — only after the gate fix.
4. **Gate fix** — CFB had 0 bets in 10 of 11 families (the eleventh fired 5 bets at +24.00%, a 95% interval of roughly [−49%, +108%]) with point-EV calibration gaps 0.12–2.19pp [F].
5. **Drop Q1–Q4** (3,689–6,382 priced opens only; 0 bets; disjoint season coverage).

**(c) Markets.** FG totals (11,114 priced opens) and 1H (8,540). Nothing else until the gate works.

**(d) Data.** Present: CFBD (pbp, ratings, rosters, weather per CFBD docs), 11,264 games. Missing: verified division/venue labels (present in CFBD), officials.

## C.7 Cross-sport priorities (ranked by expected edge per unit effort)

| Rank | Action | Sports | Reason |
|---|---|---|---|
| 1 | Replace conservative-EV gate with a calibrated p + explicit σ_p haircut, and report σ_p | all | It is currently the binding constraint on every program; 33 of 39 family–market tests died at it |
| 2 | Make CLV the primary KPI; complete `CLV_SD` for all six sports and all traded periods | all | 10–100× statistical efficiency (§B.4) |
| 3 | Stale-opener guard + bet-price = quoted book price | all | Removes the most likely source of fake edge |
| 4 | NBA availability features | NBA | Data present, proved timestamps, largest NBA driver |
| 5 | CBB price/identity verification | CBB | The only positive headline dies at 1.80; verify before believing |
| 6 | NHL goalie + MoneyPuck admission | NHL | Data present, dominant driver |
| 7 | NFL/NFL-weather QB + key numbers | NFL | nflverse present; key-number mass is a real structural defect |
| 8 | MLB park factors from own data + bullpen from Retrosheet | MLB | Free, present, second-order drivers |
| 9 | CFBD play-by-play harvest | CFB | Largest unused raw asset |
| 10 | Spreads: acquire free priced history or formally scope out | all | Cannot be modelled or backtested today |

---

# D. Anti-overfitting / backfitting protocol

## D.1 What the system already does right (preserve verbatim)

| # | Control | Where |
|---|---|---|
| D1 | Strict chronology: train → development/selection → calibration → sealed evaluation; all quotes of a game share the game group | `calculator/operations/README.md:60`; `staging/*/train_backtest.py` |
| D2 | Leakage assertions that **raise**, not warn: feature game must be strictly before price timestamp | `srgtprod/multi.py:_features` (`raise LeakageError`), `predict.py:48` |
| D3 | Empirical leakage proof by future-outcome permutation, with a printed PASS and max-change 0.0 | `staging/*/leakage_check.py`; `NBA_RESULTS.md` §2 |
| D4 | Frozen candidate set; candidate identity = content SHA; promotion requires 9 named checks | `artifacts.py`, `acceptance` in `operations/README.md:64 |
| D5 | Spent-holdout ledger; "once viewed it is spent"; reuse requires fresh prospective games | `calculator/artifacts/spent_evaluations/`, README:62 |
| D6 | Exact integer push mass; half-line push = 0; no fabricated void probability | `staging/*/RESULTS.md`; `oddsmath.py:total_result` |
| D7 | Family alpha with explicit correction (v1 α = 0.05/[v(v+1)]), split profit/probability, per-claim α stated | `*_RESULTS.md` "Limits" sections (e.g. NFL: 7 primaries → 0.00179 per claim) |
| D8 | Day-cluster bootstrap (4,000–8,000 replicates) and design-effect-aware reporting | `staging/*/train_backtest.py` |
| D9 | CLV computed and stored per graded pick | `srgtprod/grade.py:closes()` |
| D10 | Pick lock: unvalidated model cannot emit a bettable pick | `picklock.py`, `MODEL_STATUS.json` |

## D.2 What it does wrong (fix these)

| # | Defect | Evidence | Fix |
|---|---|---|---|
| E1 | **Tier/subset post-hoc selection is not in the multiple-testing ledger.** 4 nested tiers × 3 markets × 4 seasons; only the best (NBA top10, p=9.9e-5) is quoted | `nba_daily/registry/*.json` | Pre-declare the tier definition and *its* α before evaluating; report all tiers |
| E2 | **"Confirmatory" already failed and is not reflected in the headline.** `MODEL_STATUS` says "NBA confirmatory family exhausted with 0 PASS" while the registry still advertises top10 +8.84% | `nba_daily/MODEL_STATUS.json` | Registry metrics must carry a `claim_status: exploratory|confirmed` field; exploratory claims cannot be quoted in README/UI |
| E3 | **Selection and evaluation share the same dev data** — "development fitting/selection reuse development and are not an independent development test", repeatedly disclosed but not corrected | `NFL/NHL/CBB/CFB_RESULTS.md` | Nested walk-forward: for season S, fit on <S−1, select on S−1, evaluate S |
| E4 | **Calibration fitted on abs(gap) (a single feature) with `y_min/y_max` bounds that clip the very tail being bet** — `IsotonicRegression(y_min=0.3, y_max=0.95)` at abs(gap) ≥ 8.74 | `multi.py:_iso` | Fit on (gap, side, price) with an unbounded link; report the calibration curve and its CI per tier |
| E5 | **The EV used for qualification is the 5th percentile of parameter draws, but the *parameter* uncertainty excludes model-form and selection uncertainty** | `_RESULTS.md` "approximate sandwich draws ignore candidate-selection and model-form uncertainty" | Add a selection-uncertainty term; or qualify on point EV with a *reported* decision-theoretic interval |
| E6 | **Power floors (200 bets / 100 days / 50 per epoch) are far below what can certify +2%** (§B.5: 12,366–20,956 needed) | `_RESULTS.md` floors | Replace with a computed power table per sport/price before each evaluation; state the MDE (minimum detectable effect) the sample can support |
| E7 | **No pre-registration artifact with a timestamp that can be independently checked** (protocols exist as JSON, but the *hypothesis*, MDE, and tier definitions are not in one signed file per run) | `calculator/config/evaluation_protocol.v1.json` | Adopt the template in §D.3 |
| E8 | **No prospective ledger of the price actually available** — the "opener" is not obtainable at bet time | §A.2 B3 | Log, per pick: open, current-at-decision, close, and the price the user reports seeing. Only the last is bettable |
| E9 | **Correlated same-game/same-day rows are treated as near-independent in exposure accounting** (they do cluster, and the design effect is 1.69, but the floor does not scale with it) | `_RESULTS.md`; §B.5 | Express all floors in *effective* n = n/design effect |
| E10 | **No model-risk register** — model → market → period → claim status → evidence SHA → deactivation rule is scattered across `MODEL_STATUS.json`, registries, and READMEs | folder | One machine-readable `model_risk.json` (§D.5) |

## D.3 The protocol to adopt (exact design)

**P1. Walk-forward, season-blocked, nested.** For evaluation season *S*: (i) fit on all seasons < *S*−1; (ii) select candidate + calibrate on *S*−1 **only**; (iii) evaluate on *S* once; (iv) advance. No random splits. No K-fold on time series without purge.

**P2. Purged & embargoed CV for hyper-parameters.** Where CV is needed, purge any training game whose *outcome window* overlaps the validation window and add an **embargo ≥ 2 days** (the folder's own result-release assumption is game date + 2 days 06:00 ET [F]). For sports with weekly slates (NFL/CFB) embargo = 1 week. This matches the standard purged/embargoed scheme for overlapping-label financial ML (López de Prado) and is the only CV form compatible with the folder's leakage proof.

**P3. Pre-registration, before any evaluation run.** One JSON per claim, frozen and hashed:
```
claim_id, sport, market, period, side, hypothesis,
model_version + artifact SHA, feature list + availability rules,
candidate family + search budget (max K configurations),
tier definition + cut derivation (from dev only),
primary metric (CLV_prob mean; secondary ROI),
MDE (computed from expected volume and variance, per §B.4),
n floor in effective units, epoch definitions,
alpha_family, correction method, decision rule,
holdout_start, holdout_end, spent_at, result, verdict
```
No evaluation may start until this file exists with `holdout_start/end` and `MDE`.

**P4. Multiple-testing control.** Two-tier:
- **Confirmatory claims** (the ones that can ever be quoted): family-wise α = 0.05 / *v*(*v*+1) as already used, applied to the *number of families actually tested*, and reported as a per-claim threshold.
- **Exploratory claims** (tiers, splits, sub-periods): Benjamini–Hochberg FDR at q = 0.10 across the whole battery. **Nothing exploratory may appear in a README, UI, or summary as an edge** — only as "candidate for a confirmatory test", with the FDR-adjusted q-value.
- Ledger: one row per test ever run with `p`, `n`, `family`, `classification`, `adjusted_p`. **39 family–market tests** already exist in the five NB pipelines (plus 4 NBA-pilot markets and 3 `nba-multi` markets); the ledger must start by back-filling all of them, including the tier/subset selections that are currently uncounted.

**P5. Spend-once holdout, enforced mechanically.** The ledger already exists (`calculator/artifacts/spent_evaluations/`). Add: (i) holdout *intervals* reserved by date at pre-registration (not just by folder); (ii) a hard refusal to evaluate if the requested interval intersects any spent interval; (iii) any re-run of a spent interval is stored with `evidence_value = 0` and cannot be cited.
- The folder already spent all six retrospective holdouts [F: each `*_RESULTS.md` says "historical evaluation games are spent"]. **Therefore the next real evidence must be prospective.** This is the single hardest constraint in the whole plan.

**P6. Prospective CLV ledger (the primary KPI).** Per pick, log:
```
pick_id, sport, market, period, side, model_version,
price_dec_at_decision, book, quote_ts_utc,          # what the user can actually bet
opener_line, opener_price, open_ts, open_source,     # already captured
close_line, close_price, close_ts, close_source,     # already captured
no_vig_close_prob, clv_pts, clv_prob,
posted_line_at_decision, posted_price_at_decision,   # manual entry (the user's screen)
```
Decision rule to keep running: after **n ≥ 300** picks (≈1 season), require (i) mean `clv_prob` > 0 with a one-sided 5% test, and (ii) the *posted* price ≥ the price the model priced. If CLV ≤ 0 after 300 picks, the model is dead regardless of ROI.

**P7. Model risk / versioning.** One file per sport: `model_risk.json` with `model_version, claim_status, evidence_sha256, max_stake_fraction, deactivation_triggers[], last_drift_z, live_n, live_roi, live_clv`. Deactivation triggers (pre-registered): live drift z < −2.0 (already implemented in `health.py`), live CLV < 0 after 100 picks, or calibration gap > 3pp on 200 live picks. Promotion requires *all* of: passed pre-registered confirmatory test, positive prospective CLV, positive *posted-price* ROI, bankroll module present, and an explicit human sign-off.

**P8. Champion–challenger, never silent promotion.** Every change produces a new version; the active pointer moves only on the explicit `promote` action with immutable evidence (already the design — keep it).

**P9. Report MDE, not p-values alone.** Every evaluation summary must state: "with n = 550 effective n = 192, this sample can detect ROI ≥ X% at 80% power; the observed +6.42% has a 95% interval [−6.29%, +20.65%] and is therefore consistent with a 4.3pp loss and a 20pp gain." This single sentence prevents almost every overclaim in the folder's current documentation.

---

# E. Build order / roadmap

## E.1 What must be true before any money is staked [P]

1. Prospective CLV > 0 at a pre-registered bar (n ≥ 300, one-sided 5%).
2. Picks priced at a **price the user can actually get**, verified by a second quote source.
3. A bankroll module exists (≤¼ Kelly, 2% cap, 20% drawdown stop, per-day exposure cap).
4. Book limits and account-standing behaviour are known (§B.7 [X]).
5. Calibration gap ≤ 3pp overall and ≤ 5pp in supported bins on prospective data.

**Today: 0 of 5 are met.** [F]

## E.2 30 days — with existing data only (no new acquisition)

| # | Action | Sports | Effort | Why now |
|---|---|---|---|---|
| 1 | Replace conservative-EV gate with calibrated p + explicit σ_p haircut; report σ_p and the MDE | all | S | Unblocks every program; 33 of 39 family–market tests died at this gate. The new gate may reveal *no* edge — that is the point |
| 2 | Back-fill the multiple-testing ledger for all 39 family tests + tier selections; add `claim_status` to every registry/README number | all | S | Stops the folder from quoting exploratory numbers as edges |
| 3 | Complete `CLV_SD` for all sports/periods from realized close-open dispersion; compute CLV for MLB/NFL/CBB/CFB backtests that did produce or could produce bets | all | S–M | CLV is the only affordable KPI |
| 4 | Stale-opener guard + dual-price logging (opener, at-decision, close) in both daily packages | NBA, NHL | S | Removes the fake-edge mechanism |
| 5 | Fix `agree` for totals in `agreement.py`; re-test the existing NBA top-10 flag | NBA, NHL | S | Answers "is the only positive signal real?" |
| 6 | Establish the prospective ledger + pre-registration template (§D.3) | all | S | Makes day-31+ work admissible |
| 7 | Recompute the CBB 1H claim at ≤1.87 achievable price and re-label it | CBB | S | The headline is a price artifact at 1.80 |
| 8 | Reconcile `nba_daily` missing `odds_history` (retraining impossible in the portable copy) | NBA | S | Package is currently predict-only |

**Expected 30-day outcome:** no new edge; a trustworthy measurement system and an honest baseline. This is the highest-value month in the plan.

## E.3 60 days — first real feature work, still mostly existing data

| # | Action | Sports | Data dependency | Present? |
|---|---|---|---|---|
| 9 | NBA availability features from the 2021-26 parsed injury feed | NBA | 328,169 parsed rows | **Yes** |
| 10 | NHL goalie + MoneyPuck as-of features (versioned) | NHL | MoneyPuck 10 zips | **Yes** |
| 11 | NFL QB + weather + pace/EPA from nflverse | NFL | nflverse pbp 2018-26 | **Yes** |
| 12 | MLB park factors from own 20k games; bullpen usage from Retrosheet | MLB | Retrosheet 16 zips | **Yes** |
| 13 | CBB team/division/venue identity resolution | CBB | CBBD/CFBD | **Yes** |
| 14 | Key-number scoring distribution for NFL/CFB totals | NFL, CFB | own scores | **Yes** |
| 15 | Epoch-consistency rule: no scale-up without 2/3 positive epochs | all | — | — |

## E.4 90 days — prospective validation and (maybe) controlled staking

| # | Action | Gate |
|---|---|---|
| 16 | Run the first **prospective** pre-registered test (NHL and NBA totals, 300 picks each) | Requires 30-day ledger |
| 17 | Bankroll module: ¼ Kelly, 2% cap, 20% DD stop, per-day exposure | Requires CLV > 0 |
| 18 | Second-book price check (any free public quote page) to prove obtainability | [X] |
| 19 | CBB 1H confirmatory test on untouched prospective games | Requires identity resolution |
| 20 | Spreads: acquire free priced history or formally remove from scope | [X] |

## E.5 Cannot be fixed without new data (accept and scope around)

| # | Gap | Why unfixable in-folder |
|---|---|---|
| N1 | **Historical priced spreads for 5 of 6 sports** | No source retained; "Totals CSV has no spread handicap or team-side prices" [F] |
| N2 | **theScore AZ historical prices** | "Exact historical theScore prices … remain unresolved" (`Trial-Build-Proposal.txt` §19) [F]; all backtests use BetOnline/Bovada/BookMaker |
| N3 | **Book limits / account tolerance** | No data anywhere in folder [X] |
| N4 | **Pregame availability timestamps for MLB/NHL/NFL/CBB/CFB** | Only NBA has a proved 2021+ timestamped feed [F] |
| N5 | **CFB/NFL injuries** | Free designation-with-timestamp feeds not retained; nflverse practice reports don't prove pregame designation timing [X] |
| N6 | **Historical weather at scale** | HRRR GRIB route inspected and rejected on cost; only Ford Center geometry research exists [F] |
| N7 | **Multiple season-long prospective samples** | All retrospective holdouts are spent [F]; only time creates this |
| N8 | **Officials/umpires** | No source retained |

## E.6 Prioritized action table

| # | Action | Sport(s) | Expected edge / impact | Effort | Data dependency | Risk | Evidence |
|---|---|---|---|---|---|---|---|
| 1 | Replace conservative-EV gate | all | Unblocks all 6 programs; converts 0/39 families into interpretable output | S | none | New gate may reveal *no* edge — that is the point | `evidence/model_method_synthesis.json`, `qualification.py` |
| 2 | Make CLV primary KPI, complete CLV_SD | all | 10–100× statistical efficiency; 196–1,230 bets vs 12,366–20,956 | S | AN/VI openers (present for NHL, partial NBA) | CLV sources may disagree with bet price | `grade.py`, `openers.py` |
| 3 | Stale-opener guard + dual-price logging | NBA, NHL | Removes likely-fake edge; may kill the NBA top-10 finding | S | present | Could invalidate prior headline (good) | `predict.py:37`, `nba_daily/README.md:22` |
| 4 | NBA availability features | NBA | +1–3pp totals [P] | M | injuries 2021+ | Availability lag; lineup churn | `mystic_nba_v2/RESULTS.md` |
| 5 | CBB price/identity verification | CBB | +6.42% → +0.26% at 1.80; identity currently inadmissible | S (+M) | CBBD/CFBD | Headline may vanish | §B.1, `CBB_RESULTS.md` |
| 6 | NHL goalie + MoneyPuck admission | NHL | +1–2pp totals [P] | M | MoneyPuck | xG leakage objection must be answered | `model_method_synthesis.json`, `resources/raw/moneypuck` |
| 7 | NFL QB/weather/pace + key numbers | NFL | +1–2.5pp totals [P] | M–L | nflverse | Key-number model may not improve calibration | `NFL_RESULTS.md`, `resources/raw/nflverse` |
| 8 | MLB park + bullpen | MLB | +0.5–1.5pp FG totals [P] | M | Retrosheet | Park factors confounded with era | `MLB_RESULTS.md`, `resources/raw/retrosheet` |
| 9 | Totals `agree` (line move/splits) | NBA, NHL | Tests whether movement carries signal | S | lines.sqlite | Signals already in price | `agreement.py:76` |
| 10 | Multiple-testing ledger + claim_status | all | Prevents citation of exploratory results | S | none | Stakeholder resistance | `MODEL_STATUS.json`, registries |
| 11 | Bankroll module (¼ Kelly, caps) | all | Bounds ruin risk: full Kelly P(DD>50%)=33.3% | M | none | Creates ability to lose money | §B.6 |
| 12 | Pre-registration template + prospective ledger | all | Makes future claims admissible | S | none | Requires discipline | §D.3 |
| 13 | CFBD play-by-play harvest | CFB | +1–2pp totals [P] | L | CFBD 1.36 GB | Large effort, thin priced sample | `resources/raw/keyed/cfbd` |
| 14 | Acquire free priced spread history | all | Would open 50% of the stated scope | L | external | May not exist free | `market_period_synthesis.json` |
| 15 | Second-book price check | all | Proves obtainability | S | external | [X] | §B.7 |

---

# F. Honest verdict

## F.1 Probability of success

**Retail-level sustained profitability at theScore Bet AZ, with the system as it exists today: 5–12%** [P].

Why so low:
- 0 of 6 models beat the closing line on any accuracy metric where both are measurable (§A.3, §0.1).
- The only two positive point estimates do not survive their own statistics: CBB +6.42% on 550 bets (CI includes −6.29%; one epoch −17.16%; and +0.26% at a 1.80 price), NBA top10 +8.84% on 691 bets whose **confirmatory family already returned 0 PASS** [F].
- The live forward records are too small to matter: NBA 121 graded picks at −0.66% on the all-totals tier; NHL 184 at +6.78% (n=184 with per-bet sd ≈1.0 unit ⇒ ±14pp at 95% — no information) [F: `health.json`].
- Price reality: the ≥1.80 floor is a 55.56% break-even and up to an 11.1% hold; the mean backtest price of 1.9146 is not what the plan assumes the book will pay.
- No bankroll, no limits data, no placement path.

**Conditional on executing §E properly (gate fix + CLV-first + point-in-time capture + new features): 20–30%** [P]. The increment comes almost entirely from *measurement* (being able to detect a 1pp edge in one season instead of thirty) and from *not betting the programs that have no edge*, not from a belief that the features will produce a large edge.

**Probability that at least one (sport, market, period) family shows a genuine, confirmable, positive-CLV edge within 3 prospective seasons: ~35–45%** [P] — with CBB 1H, NFL Q1, NHL P2 and NBA availability-driven totals as the only plausible candidates in this data.

## F.2 What would falsify the approach (state these ex ante, then honour them)

1. **Prospective CLV ≤ 0 after 300 picks in a family** — the model has no information beyond the price. Kill that family, permanently.
2. **CLV > 0 but posted-price ROI ≤ 0 after 500 picks** — the edge exists only at prices not obtainable at this book. Kill the strategy (not the model).
3. **Live calibration gap > 5pp in the supported bins after 200 picks** — the probability engine is mis-specified where it matters.
4. **The top-decile "edge" disappears when bets are priced at the opener vs at the at-decision price** (the stale-opener test) — the entire historical edge was a data artifact.
5. **Key-number/period-push accounting changes the sign** of any family's ROI (NFL/CFB/NHL) — settlement, not forecasting, was generating the result.
6. **The CBB 1H result fails to replicate on 2026-27 prospective games at ≤1.87 prices** — the only positive headline is dead.
7. **Drawdown exceeds 20% at the chosen staking fraction before the CLV bar is met** — the risk model is wrong; stop and re-derive f*.

## F.3 The three things that most change the odds

1. **Make CLV the contract, not ROI.** Everything else in this report is secondary. A folder that can measure +1pp CLV in one season can iterate; a folder that needs 12,000 bets to say anything is a museum.
2. **Bet the price you can actually get.** Replace the opener-as-bet-price with a logged, user-verified posted price, with a guard that refuses a pick when the available price has decayed below the model's claimed edge. This alone may remove the system's only apparent edge — which is exactly why it must be done first.
3. **Admit the highest-information pregame inputs that are already on disk** (NBA availability 2021+, NHL goalies/MoneyPuck, NFL QB/weather/pace, MLB park/bullpen, CFBD pbp). Every live model today is 12 rating-and-rest numbers; the folder is holding the missing inputs and not using them.

---

## Appendix — reproduction

```powershell
# all arithmetic in §B reproduced here
& "C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe" -B `
  "C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\edge_math.py"
# writes audit/recompute/edge_math.json
```

**Primary files read for this report:** `Trial-Build-Proposal.txt`; `PROJECT_STATE.json` (structure); `calculator/OPERATING_INSTRUCTIONS.txt`; `calculator/operations/README.md`; `calculator/sportsrocket/{features,qualification,calibration,evaluation}.py`; `evidence/{the_score_bet_arizona_profile,the_score_bet_rules_research,market_period_synthesis,model_method_synthesis,input_coverage_summary}.json`; `staging/mystic_nba_pilot/NBA_RESULTS.md`; `staging/{mlb,nhl,nfl,cbb,cfb}_pipeline/*_RESULTS.md`; `staging/mystic_{nba,mlb}_v2/RESULTS.md`; `nba_daily/{README.md,MODEL_STATUS.json,health.json,registry/nba-multi-20261013160327.json}`; `nhl_daily/{README.md,MODEL_STATUS.json,health.json}`; `nhl_daily/srgtprod/{features,oddsmath,grade,predict,picklock,openers,agreement,multi,health}.py`; filesystem probes of `resources/raw/{keyed,moneypuck,nflverse,retrosheet}`, `staging/nba_injury_extraction`, `nba_daily/data/srgt_nba.db`, `nhl_daily/data/srgt_nhl.db`, `Database/sports_stats.db`.
