# Sports RocketGT — Full-Saturation Audit

**Audit date:** 2026-11-11 · **Target:** `C:\Users\psand\Desktop\Sports RocketGT` (84.2 GiB / 90.4 GB, 159,061 files)
**Method:** independent recomputation from row-level artifacts; no project summary number was trusted as input. All originals read-only. Evidence scripts and machine-readable outputs are under `audit/`.
**Companion reports (this file synthesises them):**

| Report | Scope | Evidence |
|---|---|---|
| [`01-data.md`](<01-data.md>) | every data asset, coverage, integrity | `recompute/data_inventory.json` |
| [`02-math.md`](<02-math.md>) | every formula from features to settlement, 21-defect register | `recompute/{formula,row,live,db}_checks.json` |
| [`03-backtests.md`](<03-backtests.md>) | every backtest claim, leakage, power, overfitting, CLV | `recompute/{backtest_metrics.csv,backtest_checks.json}` |
| [`04-enhancements.md`](<04-enhancements.md>) | market reality, per-sport upgrades, roadmap, falsifiers | `recompute/edge_math.json` |

---

## 0. Bottom line (read this first)

1. **This is a genuinely well-engineered research system whose inference does not survive.** The data plumbing, causal feature guards, frozen chronological splits, push-aware EV in the research pipelines, spent-holdout policy and self-critical documentation are better than most retail builds. The problem is not the plumbing; it is that **no model in the folder has demonstrated forecasting skill over the de-vigged market price**, and the one positive headline is a data artifact.
2. **The only positive result — CBB first-half totals, +6.42% on 550 bets — is manufactured by impossible data.** 41 of those bets were "1st-half totals" quoted at **120.0–173.0** when a college first half scores about 68. All 41 won. Excluding them: **509 bets, −0.39%**; at a stricter line ≤ 80 cut: **437 bets, −3.04%**. The source defect (`1st_half.open_total` carrying a full-game number for 65 of 46,392 rows) was ingested, marked eligible, and then *selected* by the EV gate because it looked like the biggest edge in the program.
3. **Everything else is negative or powerless.** NHL −0.08% (and −0.85% once the shootout-goal settlement error is removed) with **significantly negative closing-line value** (−0.84%, t = −4.54, p = 6.4×10⁻⁶). NFL +0.22% on 302 bets with a ±10.4 pp interval. CFB 5 bets. MLB **never tested** (the fitted model weight is exactly 0 — its "model" is a two-parameter recalibration of the market). The NBA pilot — the largest, best-powered test in the folder — loses **−4.8% [−7.4%, −2.1%]** on 5,028 bets, roughly the vig.
4. **The evidence system is honest but underpowered by construction.** Every arithmetic claim reproduces (hit rate, ROI, CI, epochs, calibration, Brier to ≤0.7 pp), and every report says NOT SIGNED OFF. But the program contains **7,195 total bets**; proving +2% ROI at these odds needs **≈8,700 bets i.i.d. / ≈25,000 day-clustered**. The only affordable KPI is **closing-line value**, which needs 196–1,230 bets — and where it can be measured, it is negative (NHL) or ~0 (NFL).
5. **The "conservative EV" gate is not conservative and is the binding constraint.** A 5th percentile over 192 parameter draws covers only parameter covariance — not model misspecification, not selection, not transport to another book. Empirically it let through bets whose realised return was 6–10 pp below the predicted point EV. It is also *inoperative*: at σ_p = 1 pp it requires +3.96% point EV at 1.80, which is why **33 of 39 family–market tests produced zero bets**. The gate did not protect the bankroll; it masked that the models have nothing to say.
6. **The live daily systems cannot currently be trusted or even reproduced.** The NBA registry marks its model **UNPROVEN** and every pick "TEST ONLY — NOT FOR BETTING"; the NHL registry marks **LOSS** yet its pick rows carry no bet-status label. The documented "send filter" (decimal ≥ 1.80, EV ≥ 1%) exists only in the print/app tools — the run writes every candidate to `picks/*.csv`, and the shipped NBA package has **no `odds_history` table**, so its model cannot be retrained locally.
7. **The path to a real edge is information and price, not more fitting.** Every live model is 12 rating-and-rest numbers. The folder already contains the highest-information inputs — 328,169 timestamped NBA availability rows, MoneyPuck for NHL goalies, nflverse play-by-play for NFL QB/weather/pace, Retrosheet for MLB parks/bullpens, 1.36 GB of CFBD play-by-play — and uses none of them. It also bets an **opener price the user cannot obtain**, which is the most likely source of any apparent edge.
8. **Honest probability of sustained retail profitability at theScore Bet Arizona: 5–12% as built; 20–30% if re-architected around CLV, obtainable price and point-in-time information.** No profitability claim is supported in either direction.

**One-sentence verdict:** *a careful, honest, data-rich betting research harness with correct arithmetic, no demonstrated edge, one fabricated headline, and a measurement system too weak to tell the difference — which is exactly why the next step is CLV-first measurement, not more models.*

---

## 1. What the user asked, and what this audit answers

| Question | Answer location | Short answer |
|---|---|---|
| What do we have? | §3 | Three generations: a 57.2 GB provenance/calculator platform, six frozen research pipelines, two live daily packages. Strong plumbing; no accepted model. |
| What would we need to overpower the market? | §7 | A price you can actually get, probability accuracy better than ~0.34 pp at 1.80, positive CLV, fractional Kelly, and book limits — not a better fit. |
| What needs enhancement to be most efficient per sport? | §8 | Availability/goalie/QB/park/bullpen/play-by-play features already on disk; period markets where the book is weakest; fix the gate first. |
| Are the formulas right? | §5 | Research layer: essentially yes. Live layer: 1 S1 (NHL shootout), 3 material S2s. App layer: correct but never run, feature-blind, weaker protocol than approved. |
| What backtesting can we do without backfitting/overfitting? | §9 | A pre-registered, holdout-once Brier/CLV test on existing quote files; a prospective shadow ledger; period-range plausibility gates; purged walk-forward only. |
| Fine tooth comb | whole document + appendices | 21-defect register, 39-cohort recomputation, exact line references, reproducible commands. |

---

## 2. Executive findings (ranked by consequence)

**F1 — The CBB +6.42% headline is a data artifact (S1).** 41/550 bets on impossible 1st-half lines (120–173); 41/41 wins; +90.91% ROI on that subset; the remaining 509 bets return −0.39%. Source: 65 of 46,392 `1st_half` rows in `Game Results/output/ncaab_totals.csv` carry a full-game-like `open_total` (max 589.0) while the same rows' `close_total` is correct. The pipeline has no period-range plausibility gate, marked all 104 contaminated quote rows eligible, and the conservative-EV gate *preferentially selected* them (their claimed point EV was +14.8%). This finding changes the program's only positive claim from "inconclusive" to **contradicted**.

**F2 — No model demonstrates forecasting skill over the de-vigged market (S1).** Where the comparison is possible, the model is *worse* than the book: Brier 0.25076 vs 0.24910 on NHL fg_open (Diebold–Mariano t = +3.23, p = 0.001) and 0.24257 vs 0.23952 on NHL p3_open (t = +3.99, p = 0.000). Live registries concur (NHL 0.2518 vs 0.2490; NBA 0.2590 vs 0.2500). MLB's fitted model weight is exactly 0 in all four families, i.e. the "forecast" is a monotone two-parameter transform of the market's own de-vigged price — its zero-bet result and its "calibration pass" are tautologies, not evidence.

**F3 — The EV gate is neither conservative nor operational (S2).** Predicted point EV vs realised ROI: NHL +6.13% → −0.08%; NFL q1_open +12.23% → +0.22%; CBB +8.62% → +6.42% (artifact). Two of six cohorts landed below the gate's own claimed 5th percentile (binomial p = 0.033). Meanwhile at σ_p = 1 pp the gate demands +3.96% point EV at 1.80, so it fired in only 6 of 39 cohorts — always in the tail.

**F4 — The NHL target and live settlement include shootout goals (S1).** `home_score + away_score` in `nhl_daily/data/srgt_nhl.db` equals BMR `full_game`, which includes the whole shootout tally: 760/11,250 games (6.76%), mean +1.783 goals on those games, **+0.1237 goals on the training target overall**. Market totals settle on regulation + overtime only. Direct recomputation: removing shootout goals from the 1,099 NHL bets moves ROI from **−0.075% to −0.846%**; the 51 SO-affected bets alone go to −12.6%. Live grading uses the official ESPN final (also +1 credited SO goal), so live PnL/hit is overstated for those games.

**F5 — The live daily packages are informational only, and their governance is inconsistent (S2/S3).** NBA: model UNPROVEN, all 158 pick rows "TEST ONLY — NOT FOR BETTING". NHL: model LOSS but pick rows have a **blank `bet_status`**; 259 rows over 21 files; one file (`2026-10-20_nhl_rederived_vimatch.csv`) duplicates a slate. The send filter is not in the run; `picks/*.csv` are full candidate lists, and the filter lives only in `latest_plays.json` (NBA 3/10 pass, NHL 1/17). Live CLV is tracked but not used: NBA 121 graded picks mean clv_prob −1.68 pp; NHL 184 graded picks −1.17 pp.

**F6 — The app layer is a correct but never-run scaffold, weaker than the approved protocol (S2/S3).** `calculator/artifacts/` and `calculator/backups/` do not exist; no campaign has ever been sealed. The frozen protocol uses `reliability_tolerance = 0.08` (8 pp) versus the approved 3 pp overall / 5 pp bins, `bootstrap_replicates = 20` versus the research pipelines' 192, and `min_evaluation_games = 120` versus the 200-bet/100-day floor. Its `rate_fit` ignores every engineered feature (`models/common.py:116-191`), and its settlement defaults NFL/NCAAF second halves to include overtime. If run as frozen, it would certify a featureless model against a weaker bar.

**F7 — Overfitting is controlled where it matters, but the search space is uncontrolled where it is cited.** The research pipelines do preserve causal splits, spend holdouts and apply within-sport family alpha. But the program searched **39 family cohorts × 3 candidate models × 192 parameter draws = 22,464 logical fits** (before tier choices), and only within-sport alpha is applied. Under a no-edge null, the probability that at least one of the six bet-producing cohorts shows ≥ +6.42% is **0.44–0.84**; across all 39 modelled families the family-wise probability is ≈ 1.0. The CBB result is exactly what that search produces when a contaminated line enters the sample.

**F8 — Price, not probability, is the dominant lever (S2).** The ≥ 1.80 floor is not neutral: 1.80/1.80 is an **11.11% hold**, break-even 55.56%. A 1% EV filter at 1.80 tolerates only **0.338 pp** of probability error for a 5% false-positive rate. A 1 pp error in p̂ moves Kelly f* by 2.09 percentage points on a 4.75% base. The only result that looked positive (CBB) collapses to **+0.26% at 1.80** even before the artifact is removed.

**F9 — The program cannot prove +2% with its own data (S2).** 7,195 bets total; required ≈8,700 (i.i.d.) to ≈25,000 (day-clustered). Max detectable effect at the largest cohort is ±5.3 pp. The NBA pilot is the only cohort with enough power to say anything, and it says the model loses the vig.

**F10 — The highest-value improvements are already on disk and unused (S2).** NBA availability (328,169 rows, 4,391 timestamps, 93–95% pregame coverage), NHL MoneyPuck goalie/shot data (10 zips), NFL nflverse play-by-play (QB/weather/pace), MLB Retrosheet (parks, bullpens, lineups), CFBD (1.36 GB play-by-play). Every live model is 12 rating-and-rest numbers. No bankroll, no stake sizing, no limits model, no placement path exists.

---

## 3. What we have — the system inventory

### 3.1 Three generations in one folder

| Generation | What it is | Where | Status |
|---|---|---|---|
| **1. Calculator platform** | FastAPI app + `sportsrocket` package: append-only history store, six sports, spreads/totals, period scopes, settlement rules, qualification, parlay dependence, sealed evaluation, backups, Cloudflare tunnel ops | `calculator/` | Code complete and unit-campaign accepted (61/61); **model campaign never run** (no `calculator/artifacts`, no `calculator/backups`); local app at 127.0.0.1:8000 |
| **2. Six frozen research pipelines** | Per-sport end-to-end research: clean games → causal features → NB count model + market blend → development selection → frozen holdout → day-cluster evaluation → written sign-off | `staging/{mlb,nhl,nfl,cbb,cfb}_pipeline`, `staging/mystic_nba_{pilot,v2}` | All six ran; **none signed off**; all retrospective holdouts spent; only NHL/NFL/CBB/CFB produced bets; MLB produced none; NBA pilot lost the vig |
| **3. Two live daily packages** | Self-contained Windows copies of the production pipeline: ESPN ingest, opener attach, model, pick lock, picks CSV, health, app JSON | `nba_daily/`, `nhl_daily/` | Running daily (last run 2026-11-11); NBA **UNPROVEN/TEST ONLY**, NHL **LOSS/unbettable**; small live samples |

The three generations are not one system. They share concepts and team names but not code paths, data stores or calibration. This is the single most important architectural fact: **what was validated (research pipelines) is not what runs (daily packages), and what runs is not what the app would use (calculator).**

### 3.2 Data assets (as found)

| Asset | Size | Contents | Used by |
|---|---|---|---|
| `calculator/data/history.sqlite3` | **57.2 GB (54,561.8 MiB)**, 17,502,837 observations, 30 sources, 6 tables | Append-only provenance ledger: complete 30-source census (cfbd 2.37M, retrosheet 3.05M, sports_stats 3.31M, moneypuck 1.26M, nflverse 462,819, cbbd 326,608, balldontlie 128,245, hashed CSV mirror 3.1M); `original:*` rows explicitly flagged `model_training_ready=false` | Calculator import/reconcile; **not** used by any model |
| `Database/sports_stats.db` | 953.8 MiB, 84 tables, 3,312,394 rows | Team-season aggregates from teamrankings.com (5 sports) and api.nhle.com — **zero games, zero odds, no markets**. Snapshot-dated; not an odds store | **Not used by any model**; prior-stats warehouse |
| `Game Results/output/*_totals.csv` | 709,448 rows / **102,347 games** / 2018–2026 | BMR totals: full game, halves, quarters, periods, innings; open/close lines and American prices; scores. **Totals only — no spread/ML** | **The six research pipelines** (source of every backtest) |
| `Game Results/*_master_cleaned.csv` | 2007–2026; 2 rows/game | Spread (H row), total (V row), moneyline; **no prices**. `nhl_master_cleaned.csv` header corrupt (36,676 rows unmappable); no MLB master | Unused |
| `staging/*/runs/*/{games,quotes,features,backtest_predictions}.csv` | ~400 MB | The actual modeling cohorts, per-sport, with timestamps. Complete event × period × {open,close} grids; eligibility filters determine usable rows | Audit recomputation |
| `nba_daily/data/srgt_nba.db` | 8.3 MB: 10,920 games, 131 picks, 121 grades, 2,280 quotes, 175 scores — **no `odds_history`** | NBA live inference; **cannot retrain** |
| `nhl_daily/data/srgt_nhl.db` | 10.1 MB: 11,250 games, 201 picks, 184 grades, 11,249 opening totals, 5,136 quotes | NHL live inference and retraining |
| `nhl_daily/data/lines.sqlite` | 6.2 MB: 328 games, 14,267 AN snapshots, 8,340 openers, 638 splits; `features`/`bet_prices` empty | NHL openers/CLV; market layer falls back to gap-only |
| `nba_daily/data/pregame.sqlite` | 45 KB, 179 snapshots/143 games, DraftKings only | NBA live "opener" |
| `private/` | — | DPAPI credentials, Cloudflare tunnel token | Operations; never read by this audit |
| `resources/raw` + `resources/intake` | 22.6 GiB, 115,916 small blobs | Retained raw source files (keyed, nflverse, MoneyPuck, Retrosheet, CFBD, NOAA) | Import only |
| Zips | ~370 MB | `sport_specific_databases.zip` 144 MB (19 SQLite DBs), `ncaab.zip` 75 MB, `ncaaf.zip` 32 MB, `nfl/mlb/nba/nhl.zip`, `output.zip` | Packaging/backups; internal row counts unverified |
| `evidence/` | 190 files, 10.7 MiB | Evidence documents: acquisitions, inspections, acceptance, heartbeats | Provenance |
| `PROJECT_STATE.json` | 1.19 MB | 158 tasks, 122 handoffs, 953 log entries, blockers, approvals | Sole state record |

**What the data can support:** a six-sport, multi-season, quote-level backtest of totals (and some period markets) against **offshore retail books** (BetOnline/Bovada/BookMaker), with causal timestamps and opening/closing prices for NHL/NFL/CFB/CBB and opening-only for MLB/NBA. **What it cannot support:** any claim about theScore Bet Arizona prices (absent), historical priced spreads for five of six sports (absent), priced period markets outside the few captured, or prospective evidence (all holdouts spent).

### 3.3 Models

| Layer | Model | Features | Calibration | Registry status |
|---|---|---|---|---|
| Research (6 sports) | Negative-binomial/zero-truncated count model; market benchmark; logistic blend selected on development | 7 causal features: log expected total, point/goal-strength imbalance, rest (2), playoff, cold start (2) | Development-fitted logit blend; 3 pp/5 pp bars; 4000 day-cluster bootstrap; 192 parameter draws | **None signed off** |
| Live NBA | `nba-multi-20261013160327`: LightGBM (400 trees) + EWMA ratings blend; margin model trained but not live | 12 rating/rest features; market forbidden | Isotonic P(win \| \|gap\|), walk-forward backtest; production fit on all OOS | **UNPROVEN** (top10 +7.0 pp, p=9.9e-5 naive; top25/50/all not significant; spreads/ML negative) |
| Live NHL | `nhl-totals-20261013011617`: same architecture, totals only | 12 features | Isotonic, 20 thresholds, 43.75–66.7% | **LOSS** (top25 +3.85 pp naive p=3.1e-4; "verdict NOT real") |
| App | Quasi-Poisson team ratings + block bootstrap, joint score trajectories, 4-state settlement | ~30 engineered features computed — **unused by `rate_fit`** | Measured offer cohorts; never run | No artifact |

### 3.4 Per-sport status at a glance

| Sport | Data (games / priced quotes) | Markets tested | Bets | Best result | Verdict |
|---|---|---|---|---|---|
| **NBA** | 24,434 pilot games (game rows only); 10,920 daily; ~5,213 registry-scored totals quotes; **no backtest cohort with `quotes.csv`/`features.csv`** | FG/1H/Q1 totals, spreads, ML | 5,028 pilot FG + 5,601 1H + 5,280 Q1 + 1,529 spread; v2 0 MAIN / 66 noinj | **−4.3% to −7.8%** (pilot); v2 noinj +10.1% n=66 | **Contradicts** edge; UNPROVEN live; history not reproducible from shipped artifacts |
| **MLB** | 20,270 games; 9,475 FG opens, 9,484 F5 opens | FG/F5 totals | **0** | — | **Not tested** (model weight 0) |
| **NHL** | 11,238 games; 22,476 FG quotes | FG + P1/P2/P3 totals | 1,099 | −0.08% (true ≈ −0.85%) | **Inconclusive ROI; contradicts market edge** (CLV −0.84%) |
| **NFL** | 2,240 games; 4,480 FG quotes | FG/H1/H2/Q1–Q4 totals | 447 (302 primary) | +0.22% q1_open | **Inconclusive** (no power) |
| **CBB** | 46,371 games; 45,712 H1 opens | FG/H1/H2 totals | 550 | +6.42% → **−0.39%** ex-artifact | **Contradicts** the headline |
| **CFB** | 11,264 games; 6,299 FG opens | FG/H1/Q1–Q4 totals | 5 | +24% (3–2) | **No evidence** |

### 3.5 The app/product

A local FastAPI application (`/api/status`, `/api/catalog`, `/api/analyze`, `/api/plays`, `/`) and a single-page UI for manual offer entry: sport, competition cohort, fixture, market, interval, side, line, price, exact book wording, OT clause, interruption clause, MLB pitcher/action clause, football action minutes; then a single/parlay desk with a conservative EV gate. It is deliberately decision-support: no auto-placement, no bankroll, no live betting, manual theScore price is authoritative. Cloudflare remote access is coded but not configured (hostname/email/account pending). The app is the right product shape; it has never had an accepted model behind it.

---

## 4. Is the data sound? (inventory, coverage, integrity)

*Full detail: [`01-data.md`](<01-data.md>). The findings below were independently reproduced by the lead and the backtest auditor.*

### 4.0 Inventory and coverage at a glance

| Asset | Size / rows | Date range | What it is |
|---|---|---:|---|
| `calculator/data/history.sqlite3` | **57.2 GB**, 17,502,837 observations, 30 sources, 6 tables | 2018–2026 | Append-only provenance ledger; **not a model input** (`original:*` rows flagged `model_training_ready=false`) |
| `Database/sports_stats.db` | 1.00 GB, 84 tables, 3,312,394 rows | 2019–2026 | Team-season aggregates (teamrankings.com + NHL API); **zero games, zero odds**; snapshot-dated |
| `Game Results/output/*_totals.csv` | 709,448 rows / **102,347 games** | 2018-01-01 … 2026-08-31 | BMR totals, open+close+prices, all periods, all six sports; **totals only** |
| `Game Results/*_master_cleaned.csv` | 2007–2026, 2 rows/game | 2007–2026 | Spread/ML/total **without prices**; NHL header corrupt; no MLB |
| `staging/*/runs/*/{games,quotes,features}.csv` | ~400 MB | per-sport | The actual modeling cohorts; complete quote grids, eligibility-filtered |
| `nba_daily/data/srgt_nba.db` | 8.3 MB: 10,920 games, 131 picks, 121 grades, 2,280 quotes | 2018–2026 | NBA live; **no `odds_history`** |
| `nhl_daily/data/srgt_nhl.db` | 10.1 MB: 11,250 games, 201 picks, 184 grades, 11,249 odds | 2018–2026 | NHL live + retraining |
| `nhl_daily/data/lines.sqlite` | 6.2 MB: 14,267 AN snapshots, 8,340 openers, 638 splits; `features`/`bet_prices` empty | 2026 | NHL openers/CLV |
| `nba_daily/data/pregame.sqlite` | 45 KB, 179 snapshots / 143 games, DraftKings | 2026 | NBA live "opener" |

**Per-sport coverage of the source totals files** (open present / games):

| Sport | Games | Seasons | Full-game opens | Period opens (best-covered) |
|---|---:|---:|---:|---|
| NBA | 10,920 | 9 (2018–2026) | 10,917 / 10,920 (99.97%) | 1H 10,907; Q1 10,904 (~99.7% all quarters) |
| NHL | 11,250 | 9 (2018–2026) | 11,249 / 11,250 (99.99%) | P1 11,234; P2 11,220; P3 11,220 (99.7%) |
| NFL | 2,240 | 9 (2018–2026) | 2,240 / 2,240 (100%) | Q1–Q4 2,240 each (100%) |
| CBB | 46,392 | 9 (2018–2026) | 46,000 / 46,392 (99.2%) | 1H 45,724 (98.6%); H2 44,464 (95.8%) |
| CFB | 11,264 | 10 (2018–2026) | 11,125 (98.8%) | 1H 8,543 (75.8%); Q1 6,386 (56.7%); Q2 33.2%; Q4 32.9% |
| MLB | 20,281 | 9 (2018–2026) | 20,272 (99.96%) | F5 20,242 (99.8%); inning_1 22.4%; **innings 2–9 = 0** |

**What the data can support:** six-sport, multi-season, quote-level backtests of totals (and some period markets) against **offshore retail books** (BetOnline/Bovada/BookMaker), with causal timestamps and opening/closing prices for NHL/NFL/CFB/CBB and opening-only for MLB/NBA. **What it cannot support:** any claim about theScore Bet Arizona prices (absent), historical priced spreads for five of six sports (absent), priced period markets outside the few captured, or prospective evidence (all holdouts spent).

### 4.1 The CBB period-line contamination (the headline defect)

- **Source:** `Game Results/output/ncaab_totals.csv`, `period = 1st_half`. **65 of 46,392** rows carry an `open_total` that is a full-game-like number (max **589.0**; examples 128.0, 142.0, 173.0) while the same row's `close_total` is correct. Root pattern: the 1st-half opening total was populated with the full-game opening total. Event 3933838 (2020-01-27, BetOnline): `1st_half open_total = 128.0` vs `close_total = 62.5` and actual H1 = 67, while `full_game open_total = 129.5`.
- **Ingestion:** the CBB pipeline read **104** such quote rows (65 open + 39 close; mean line 145.1; max 589.0; 65 distinct events; 2019-03-28 … 2025-02-19), marked **all 104 `quote_eligible = True` and `model_quote_selected = True`**. The distribution: **80 in holdout season 44306**, 22 in 5892, 1 each in 4662/35279.
- **Selection:** because a 142.9 line against a model forecast of ~67 looks like a colossal under, the EV gate selected them. **41 of the 550 bets** have line > 100, mean line 142.9 vs mean actual 68.0, and **41/41 won** (+90.91% ROI on that subset).
- **Impact:** CBB ROI falls from +6.42% to **−0.39%** (509 bets, CI [−8.34, +7.66], p(ROI≤0)=0.53) and to **−3.04%** at a line ≤ 80 cut (437 bets, CI [−11.57, +5.71], p=0.75). Season 44306 collapses from +33.94% to **−13.73%** (line ≤ 100) or **−16.41%** (line ≤ 80). The correct verdict for CBB is **contradicts**, not inconclusive.
- **Why it matters beyond CBB:** the pipeline has **no per-period range plausibility gate**; `exclusion_reason` is null on all 180,150 CBB feature rows. The EV gate did not merely fail to catch the corruption; it preferentially selected it (the artifact bets had the highest claimed point EV, +14.8%). Any future data with a period-field error will be selected the same way.

### 4.2 Systemic contamination, and the other integrity findings

**The CBB case is the highest-impact instance of a systemic defect.** Across the six source totals files, **221 open rows and 351 close rows fall outside hard plausibility bounds**; only NFL is clean apart from one H1 row:

| Sport / period | Open OOB | Close OOB | Worst example |
|---|---:|---:|---|
| CBB 1st half | **67** | **39** | 3756655 BetOnline **589.0** → 57.5 / actual 40 |
| CBB 2nd half | 38 | 34 | up to 170.5 |
| CBB full game | 3 | 0 | min 4.0 |
| NBA full game | 21 | **87** | 3871590 **2,210.0** → 218 / actual 212 (×10 typo) |
| NBA 1st half | 14 | **99** | max 231.0 |
| NBA 2nd half | 21 | 74 | min 0.5, max 216.5 |
| NBA Q1 / Q2 | 6 / 3 | 7 / 3 | Q1 3569917 **549.5** → 58 / actual 64; Q2 max 90.5 |
| NHL P1 / P2 / P3 | 15 / 5 / 5 | 0 | 54.0–58.5 (game-level number in a period column, 5 Bovada games) |
| NHL full game | 9 | 3 | min 1.5 (impossible) |
| CFB full game / H2 | 2 / 1 | 0 / 0 | 153.0 → 48 / actual 52 |
| MLB F5 / inning_1 / FG | 2 / 4 / 3 | 0 / 0 / 3 | F5 44.0 → 3.5 / actual 2 |
| NFL H1 / H2 / FG | 1 / 1 / 0 | 0 / 1 / 1 | H1 min 4.0; otherwise the cleanest file |
| **Total** | **221** | **351** | every sport except NFL Q1–Q4 |

**Other integrity findings:**

- **Features include ineligible quotes (NFL 4,861; NHL 6,657 rows).** CBB/CFB feature files contain only eligible rows; NFL/NHL contain the full quote grid with `quote_eligible=False` and a non-null `exclusion_reason` still inside the file the model reads. This is a leakage/selection risk unless every model filters the flag — no evidence the frozen models do.
- **No priced spread or moneyline history.** The totals foundation is totals-only; spread/ML live only in the 2007–2026 `*_master_cleaned.csv` files with **no prices**, a corrupt NHL header, and no MLB file. Spreads cannot be trained or backtested for five of six sports.
- **Missing scores / pushes / voids.** 99 missing score rows; 10,069 pushes against the close (1.4% of quoted rows); no explicit `void` column — voids must be inferred from null lines. A settlement policy for voids is absent.
- **Timestamp/timezone anomalies.** `close_time_et` after scheduled start in 1,617 rows; `open_time_et` after start in 1,169; the totals CSVs are ET wall-clock strings while the cohorts are UTC. The leakage guards are only as good as the timezone repair, which has not been done.
- **`history.sqlite3` is provenance-rich but not model-ready.** 17.5 M observations across 30 sources; the largest blocks are retrospective snapshots (`original:*` flagged `model_training_ready=false`, `HISTORICAL_AVAILABILITY_UNKNOWN`, `RETROSPECTIVE_SNAPSHOT_NOT_HISTORICAL_ANNOUNCE…`). Building features naively from it leaks hindsight.
- **Period sub-market thinness.** CFB Q2 33.2% / Q4 32.9% / Q3 38.5% / Q1 56.7% coverage; MLB innings 2–9 **0 of 20,281**; CBB H2 survives into features with **965 rows (0.5%)**. Claims about "all periods" are unsupported for two-thirds of the CFB sample and all MLB innings beyond the first.
- **Team identity is not unified.** `sports_stats.db` uses teamrankings slugs and NHL numeric ids; totals CSVs use full names + abbreviations; master files use glued names; `lines.sqlite.game_map` is empty. Cross-asset joins are unverified.
- **A documentation overclaim.** `bmr_totals_4.py` claims "~116,000 games / ~930,000 rows"; the actual file has **102,347 games (88%) / 709,448 rows (76%)**.
- **Book provenance is mixed.** "One book per cohort" is false: MLB includes 16 Bovada, 8 `paid_28`, 6 BookMaker, 4 `paid_82` rows against 36,863 BetOnline; CFB has 8,927 `paid_82` and 3,820 `paid_44` unmapped ids out of 39,721. The `book` column mixes named books and opaque internal ids.
- **Result-availability is an assumption.** Every pipeline assumes results are available at game date + 2 days 06:00 ET. The perturbation tests pass under that assumption (and 115 NHL feature rows are conservative because the lag is looser than reality), but actual completion/correction/suspension timestamps are absent.
- **Split hygiene is mostly good.** CBB has 5 heldout games dated inside the development window (2022-02-02…03-23) — they persist in `games.csv` but no quoted row or bet predates 2022-11-07; CFB has 53 unallocated 2026 games correctly excluded. Formal defects, no material contamination.
- **The decisive quote gap.** Every backtest is against BetOnline/Bovada/BookMaker, **not theScore Bet Arizona**; exact theScore prices, limits and account tolerance are absent. Priced spreads exist for no sport except an NBA Odds-API slice that is missing from the shipped portable DB.

**Source availability matrix** (what is actually local, not what the docs claim):

| Source | Local status | Used as a model input? |
|---|---|---|
| **BMR** (Bookmakers Review) | Present, CSV only: 709,448 rows / 102,347 games / 6 sports, 2018–2026, **totals only**, open+close+prices; BetOnline ~58%, Bovada/`paid_*` the rest | **Yes** — the six research pipelines |
| **ESPN** (public scoreboard/DraftKings) | **Thin, live only:** 2,280 NBA + 5,136 NHL quotes (2026-10-13→11-11); 179 DK snapshots | **Yes** — live daily quotes/scores |
| **VegasInsider** | **Thin, live only:** 6,282 snapshots (2026-10-12→11-11); store has column-shift exclusions | **Yes** — NHL true opener |
| **Action Network** | **Thin, live only:** 7,985 snapshots + 8,340 openers (2026-10-12→11-11); 638 split rows | **Yes** — NHL opener/close/CLV |
| **nflverse** | 11 files / 166.3 MiB; 462,819 history observations (play-by-play/schedules/weather) | **No** (not admitted) |
| **MoneyPuck** | 13 files / 283.3 MiB; 1,264,792 observations (shots/teams) | **No** (not admitted; xG leakage objection) |
| **Retrosheet** | 16 files / 18.6 MiB; 3,054,671 observations; 2018–2025 (2026 missing) | **No** (parks captured, not admitted) |
| **CFBD / CBBD** | CFBD 494 files / 1,358.2 MiB / 2,365,724 obs; CBBD 123 files / 254.7 MiB / 326,608 obs | **No** (only team identity hints) |
| **Balldontlie** | 128,245 observations (MLB 84,160; NBA 44,085) | Import only |
| **NOAA / HRRR** | Partial; 4,292 weather jobs decoded; GRIB route rejected on cost | **No** |
| **theScore Bet Arizona** | **Evidence only** (rules/profile JSON); **no prices, no API, manual entry only** | Only via manual offers in the app |

**What this means:** the entire six-sport backtest is against offshore retail totals prices, not the book the user would bet. The richest feature sources are on disk and unused. The only source that matters for settlement — actual theScore prices and limits — is absent. **And there is no NBA backtest cohort at all**: `mystic_nba_pilot` has games but no `quotes.csv`/`features.csv`; the live NBA model's history cannot be reproduced from the shipped artifacts.

**Data readiness by sport (for modeling, after cleanup):**

| Sport | What is usable now | What is not | First action |
|---|---|---|---|
| **NBA** | Full-game/H1/quarter opens ~99.7%; clean American prices | No cohort with quotes/features; extreme opens (2,210.0; Q1 549.5); no `odds_history` in the portable DB | Build a fresh cohort from `nba_totals.csv` with bounds screening; do not trust the live picks' history |
| **NHL** | FG totals 99.99%; periods 99.7%; P2 best-calibrated | P1/P2/P3 have game-level numbers (54–58.5) on 5 games; full-game min 1.5; SO target error | Bounds screen + SO correction, then re-run |
| **NFL** | 100% on all seven period markets; 0 missing scores; 0 bad prices; cleanest file | Features include 4,861 ineligible quotes; no priced spread/ML | Filter `quote_eligible`; add nflverse features |
| **CBB** | Largest sample (46,371 games); FG 99.2%, H1 98.6% | H1 67 open / 39 close OOB (max 589); H2 only 0.5% in features; identity unverified | Period-range gate + population/venue resolution |
| **CFB** | FG 98.8%, H1 75.8%, but Q2/Q4 ~33% | Thin period coverage; 2 FG OOB (max 153) | Scope to FG/H1/Q1; harvest CFBD |
| **MLB** | FG 99.96%, F5 99.8% | Innings 2–9 = 0; F5 2 OOB (44.0); no master spread/ML | FG/F5 only; park/bullpen features |

---

## 5. Are the formulas right?

**Short answer:** the research layer is essentially correct; the live layer has one critical and three material defects; the app layer's math is careful but its model is feature-blind, its protocol is weaker than approved, and it has never been run. Full register: [`02-math.md`](<02-math.md>) (M-01…M-21 with file:line).

### 5.1 Verdict by layer

| Layer | Probability / EV | Calibration | Evaluation | Overall |
|---|---|---|---|---|
| **Research pipelines** (`staging/*/train_backtest.py`) | ✅ NB push mass, zero truncation, continuity, push-aware EV, un-conditioning | ✅ dev-only logit blend, 3 pp/5 pp bars | ✅ 4000 day-cluster bootstrap, family alpha, 3 epochs, frozen splits | **Correct** (the "conservative EV" label is empirically false — M-03) |
| **Live daily** (`nba_daily`, `nhl_daily`) | ⚠ S1 NHL shootout target; ⚠ S2 conditional EV at integer lines; ⚠ S2 no gate in path | ✅ isotonic monotone, walk-forward in backtest | ❌ naive game-level z-test, no clustering/multiplicity (M-05) | **Material defects** |
| **Calculator app** (`calculator/sportsrocket`) | ✅ 4-state EV, conservative bounds, Fréchet parlay bounds | ✅ proper scores, Wilson bins | ✅ sealed/spent-holdout design | **Correct design, never run** (M-18), weaker protocol (M-08), feature-blind (M-06), wrong OT defaults (M-07) |

### 5.2 What is correct (do not re-open)

1. **Odds math:** American↔decimal, implied probability, multiplicative de-vig, breakeven = 1/decimal. Reproduced to ≤1e-5.
2. **NB / continuity math:** exact integer/half-line probabilities, zero truncation, push mass; `p_over = P(over)/(P(over)+P(under))` is the correct conditional normalisation.
3. **Push-aware EV in research and app:** `p_win·(d−1) − p_loss` and `d·p_win + p_push + p_void − 1` are correct per-unit EVs; the un-conditioning order in the research pipeline is right.
4. **Leakage guards:** market columns forbidden and asserted; model number computed before seeing the line; ratings strictly before the price date; future-perturbation tests pass.
5. **Evaluation architecture:** day-cluster bootstrap, family alpha, predeclared epochs, 3 pp/5 pp calibration bars, frozen-before-holdout, spent-holdout reservation, one side per event/period/quote.
6. **Parlays:** Fréchet worst-case joint bounds; no unqualified multiplication of independent probabilities; dependence must be validated.
7. **Settlement basics:** totals/spreads/push signs and PnL are correct; pushes handled; no decimal below 1.80 in any cohort.

### 5.3 The defects that change results

**M-01 (S1) — NHL shootout target and settlement.**
`nhl_daily/srgtprod/model.py:16-18`, `grade.py:10-24`; `staging/nhl_pipeline/build_games.py:63,78-83`; `calculator/sportsrocket/settlement.py:242-247,337-347`.
The target/grade uses the official final, which includes the shootout tally. Market totals settle on regulation + overtime. 760/11,250 games (6.76%), mean +1.783 goals on those games → **+0.1237 goals on the target overall**, ≈ +2 pp P(over) near the line. Live grading uses the ESPN final (+1 credited SO goal) → ≈1.5% of graded bets flip at line 6.5 (68% of live picks are 6.5).
**Lead recomputation:** removing shootout goals from the 1,099 NHL bets moves ROI from **−0.075% to −0.846%** (540W/498L/61P; non-push hit 52.02%); the 51 SO-affected bets alone go to **−12.59%**. This is the difference between "inconclusive" and "contradicted" for the NHL cohort.
**Fix:** target/grade = sum(regulation) + sum(overtime), never `*_shootout`; add a sport/market settlement matrix; re-grade live picks.

**M-03 (S2) — "Conservative EV" is not conservative.**
`staging/nhl_pipeline/train_backtest.py:189-206,388` (and siblings). The 5th percentile of 192 parameter draws covers parameter covariance only — not model misspecification, development selection, book transport or push. Empirically: NHL point EV +6.13% → 5th pct +1.69% → realised **−0.08%**; NFL q1 +12.23% → +2.63% → +0.22%; CBB +8.62% → +2.06% → +6.42% (artifact). Two of six cohorts landed below the claimed 5th percentile (binomial p = 0.033). **Impact:** the 1% floor selected bets whose realised return was 6–10 pp worse than the point estimate. **Fix:** calibrate p on holdout, then require EV ≥ 1% + 1.645·d·σ_p with an explicit, reported σ_p; validate realised ROI by EV decile.

**CBB period contamination (S1, data):** see §4.1. This is not a formula error, but it is a *validation* error: the pipeline's eligibility screen has no plausibility bound on the line, and the EV gate selects the most implausible line.

### 5.4 The defects that change the decision path

**M-02 (S2, latent) — conditional probability used as unconditional in the live send filter.**
`nhl_daily/tools/plays.py:41`, `nba_daily/tools/plays.py:60`, `latest_plays.py:35`. `cal_hit_prob` is fitted on non-push rows, so it is P(win | no push). The code computes `EV = cal_hit_prob·d − 1`, which equals `EV_true/(1−p_push)`. At line 6.0 with p_push = 16.8%, a displayed +6.88% is +5.73% true; a 1.00% pick is 0.83% true. **No current exposure:** 0 of 158 NBA and 0 of 248 NHL pick rows have an integer line (all x.5, where p_push = 0). **Fix:** un-condition (`p_win = cal·(1−p_push)`) or refuse integer lines.

**M-04 (S2) — no EV/price gate in the daily run.**
README claims "pass = decimal ≥1.80 AND EV ≥1%"; `__main__.py:10,21` says "nothing is filtered … No odds floor/EV gate". The gate is a print flag in `tools/plays.py`; the run writes every candidate to `picks/*.csv`. The only hard gate is `picklock.py`, which marks everything TEST ONLY (NBA) or leaves it blank (NHL). **Impact:** any consumer treating the picks file as actionable gets negative-EV rows (31/158 NBA and 48/248 NHL pass the stated filter; the rest do not). **Fix:** apply the gate before writing, or rename it a display filter and add a `bettable` column.

**M-05 (S2) — naive significance evidence.**
`nhl_daily/srgtprod/model.py:91-94`, `nba_daily/srgtprod/multi.py:153-155`. The registry p-values are game-level one-sided z-tests with no day clustering and no multiplicity correction, on nested overlapping tiers. This is why the registry shows NHL top25 +3.85 pp (p = 3.09e-4) and NBA top10 +7.01 pp (p = 9.9e-5) while `MODEL_STATUS.json` says "NOT real" and "UNPROVEN". **Impact:** the only significance evidence in the shipped artifact is anti-conservative. **Fix:** use the research pipeline's evaluator (day-cluster bootstrap, family alpha, simultaneous bins) for the live registry too.

**M-06 (S2, unrun) — the app model ignores every engineered feature.**
`calculator/sportsrocket/models/common.py:116-191`. `rate_fit` never reads `FeatureRow.values`; the predictor is intercept + team offense/defence + team-season + season + period + home. ~30 features are computed and unused (the project's own `mathematical_protocol.txt:36` admits it). **Impact:** any campaign run today is a plain team-ratings model, not the injury/weather/rest/pace model the proposal describes.

**M-07 (S2, unrun) — wrong overtime defaults in the app settlement.**
`settlement.py:175` defaults second halves to include OT for every sport; NFL/NCAAF second halves and Q4 settle on regulation only. The protocol also offers NFL/NCAAF `quarter_4` with `include_overtime: [false, true]`. NHL full game uses the official final (M-01). **Impact:** wrong targets if the campaign is run.

**M-08 (S2, unrun) — the frozen app protocol is weaker than the approved bar.**
`calculator/config/evaluation_protocol.v1.json:33` uses `reliability_tolerance = 0.08` (8 pp) and tests interval containment; the approved requirement is 3 pp overall / 5 pp supported bins with simultaneous coverage. `bootstrap_replicates = 20` vs the research pipelines' 192; `min_evaluation_games = 120` vs 200 bets/100 days. **Impact:** a campaign could report `calibration_supported = True` while violating the approved bar.

### 5.5 Remaining register (condensed)

| ID | Sev | File:line | Issue | Impact |
|---|---|---|---|---|
| M-09 | S3 | `nba_daily/.../nba-multi-*.joblib`; `multi.py:135-141` | Isotonic tail: gap 18.19–22.29 → 0.706; gap ≥22.61 → **0.95** cap | Extreme-gap picks display 95% win prob; not reachable in current live data |
| M-10 | S3 | `model.py:108-116` vs `:84-87`; `multi.py:194` | Production calibrator/cuts fit on all OOS, not walk-forward; NBA model 16 months old | Displayed calibration never evaluated out-of-sample; stale NBA |
| M-11 | S3 | `model.py:53-59`; `multi.py:101-108` | Residual sd from one season, reused globally | Minor p_model error |
| M-12 | S3 | `model.py:19-20`; `multi.py:67,83` | `drop_duplicates` without ordering; NBA DB has no `odds_history` | NBA training not reproducible locally |
| M-13 | S3 | live `features.py:33` vs staging | Live rest uncapped (~150 d offseason); staging caps 0–7; carry 0.6 vs 0.7 | Feature drift between validated and live inputs |
| M-14 | S3 | `grade.py:15-23`, `db.py:13-16` | No void/correction path; final-score sign only | Postponed/cancelled games can be misrecorded |
| M-15 | S3 | `train_backtest.py` `V1_ALPHA = .05/(1*2)` | Lifetime budget hardcoded v=1 | New versions reuse the same alpha |
| M-16 | S3 | `train_backtest.py:323-344` | Blend fitted and selected on the same development season | Development metrics optimistic (holdout untouched) |
| M-17 | S3 | `openers.py:256-266` | CLV ignores integer push mass; fixed sd; mixes conditional/unconditional | CLV diagnostic bias |
| M-18 | S3 | `qualification.py:25-28` | App path never run; no artifacts/backups | No production evidence |
| M-19/20/21 | S4 | assorted | Dead variable; tie-break min line; NBA spreads/ML trained but never live | Cosmetic / latent |

---

## 6. Do the backtests prove anything?

*Full detail and reproduction: [`03-backtests.md`](<03-backtests.md>).*

### 6.1 The arithmetic is sound — and reproduces

Every reported number was recomputed from `backtest_predictions.csv`. Hit rates, ROI, day-clustered CIs (within 0.7 pp, bootstrap RNG), per-epoch returns, calibration gaps and Brier scores all reproduce. Settlement accounting matches to ≤ 6.7×10⁻¹⁶ with zero sign mismatches, including 52/10/15/0 pushes. **No bet in any cohort is below decimal 1.80.** This is a real achievement: the system is honest about its own numbers.

### 6.2 The one positive result does not survive

| CBB h1_open cut | n | hit% | ROI | 95% CI | p(ROI≤0) |
|---|---:|---:|---:|---|---:|
| As reported | 550 | 55.70 | **+6.42%** | [−5.62, +20.50] | 0.18 |
| Exclude impossible lines (>100) | 509 | 52.02 | **−0.39%** | [−8.34, +7.66] | 0.53 |
| Exclude line > 80 | 437 | 50.59 | **−3.04%** | [−11.57, +5.71] | 0.75 |

The 41 impossible-line bets were **41/41 winners** at +90.91% ROI; the remaining sample is negative. The report's own temporal bar also fails (epochs +2.09%, **−17.16%**, +12.10%; epoch 1 has 17 bets, below the report's own 50-bet floor).

### 6.3 Per-sport verdict after independent recomputation

| Sport | Claim | Verdict | Basis |
|---|---|---|---|
| **MLB** | 0 bets, "inconclusive" | **Not tested** | Fitted model weight w = 0 in all 4 families → forecast is a 2-parameter transform of the de-vigged market; "calibration pass" vacuous |
| **NHL** | −0.08% ROI | **Inconclusive on ROI; contradicts market edge** | CI [−5.40, +5.28]; CLV **−0.84%**, t=−4.54, p=6.4e-6 (n=805); SO-corrected ROI **−0.85%** |
| **NFL** | +0.22% q1_open | **Inconclusive** | CI [−10.10, +10.41]; 447 bets total +1.24%; CLV +0.07% (p=0.78) |
| **CBB** | +6.42% | **Contradicts** | 41/550 impossible lines; ex-artifact −0.39%; epoch −17.16%; one epoch carries the result |
| **CFB** | +24% | **No evidence** | 5 bets, 3–2, p=0.47; model mean 6.6 pts below the line while realised totals were 2.4 above |
| **NBA pilot** | — | **Contradicts edge** | 5,028 FG total bets **−4.8% [−7.4, −2.1]**; 1H −4.7%, Q1 −4.3%, spreads −7.8%; model MAE worse than closing line |
| **NBA v2** | 0 MAIN bets | **Inconclusive** | 0 bets; `--noinj` 66 bets +10.1%, CI [−12.3, +32.4], p=0.185 |
| **Pooled** | — | **−2.69% on 7,195 bets; −3.23% ex-artifact** | Dominated by the only well-powered cohort (NBA pilot), which is the most negative |

### 6.4 No model beats the market at forecasting

Where the model's probability can be compared with the de-vigged book on all eligible quotes, the model is worse:

| Cohort | n | Brier model | Brier book | Δ | DM t (day-clustered) | p |
|---|---:|---:|---:|---:|---:|---:|
| NHL fg_open (primary, bet) | 5,115 | 0.25076 | 0.24910 | +0.00166 | **+3.23** | **0.001** |
| NHL p3_open (primary) | 4,485 | 0.24257 | 0.23952 | +0.00305 | **+3.99** | **0.000** |
| NFL h1_close | 1,044 | 0.25214 | 0.24842 | +0.00373 | +3.27 | 0.001 |
| CBB h1_open (primary, bet) | 22,417 | 0.24975 | 0.24997 | −0.00022 | −0.85 | 0.398 |
| MLB fg_open | 9,088 | 0.24986 | 0.24991 | −0.00005 | −0.29 | 0.768 |

The live registries say the same about themselves: NHL Brier 0.2518 vs 0.2490; NBA 0.2590 vs 0.2500; MAE worse in every market. The model is a **market clone that is slightly worse than the market**.

### 6.5 The design is underpowered by construction

- **Total program: 7,195 recorded bets.** Required for +2% ROI: ≈8,157 (NHL, i.i.d.) to ≈25,476 (CBB, day-clustered). For +1%: ≈49,000.
- Max detectable ROI at 95% in the largest cohort: **±5.3 pp**. Power to detect a true +2% at the observed n: 4.8–11%.
- CLV is 10–100× more efficient: **196 bets** to detect +1 pp mean CLV; **1,230** to distinguish 55% from 50% beat-close. The folder's volume (180–370 bets/season) makes ROI proof 33–69 seasons away and CLV proof 0.5–3.5 seasons away.
- **Multiplicity:** 39 family cohorts × 3 candidate models × 192 draws; only within-sport alpha. Under a no-edge null, P(at least one of six bet cohorts ≥ +6.42%) = 0.44–0.84; across all 39 families ≈ 1.0. The CBB result is exactly what the search produces when a contaminated line enters.

### 6.6 Overfitting, backfitting, leakage — what is and is not true

**What is true (credit where due):**
- Chronological splits, frozen before holdout, spent-holdout reservation, one side per event/period/quote.
- Causal features: 0 eligible quotes at or after start in every pipeline; all 2,093 staged bets pregame (min lead 1–572 min); future-score perturbations leave current features unchanged; calibration fitted on development only.
- No line/price in model features; model number computed before the market comparison.
- The NFL rerun's predictions/bets/games/quotes/features are **byte-identical** to the failed run (SHA prefixes match); only the report writer changed. That is a protocol deviation (rerunning a spent split), but not outcome-dependent reselection.
- All six reports say NOT SIGNED OFF and disclose their own failures.

**What is not true / not controlled:**
- The claim "conservative EV" is empirically false (M-03).
- The production calibrator/cuts are fit on all OOS seasons, not walk-forward (M-10); the displayed calibration has never been evaluated out-of-sample.
- The live registry p-values are naive (M-05).
- The program's family alpha is within-sport, not program-wide; 39 cohorts were examined.
- The CBB contamination proves the eligibility screen is not a guardrail.
- The `evidence/evaluation_protocol.v1.json` file does not exist; the only protocol (`calculator/config/…`) describes a different design than the runs used, so the runs' bars are **self-declared in code**, not pinned by a versioned protocol document.
- No study in the folder isolates the count model from the market blend. The blend weight w is 0 for MLB, 0 for several NHL/NFL families, and 0.13–0.42 elsewhere; the model's probability is a market price plus 20–40% of its own disagreement. A purer model evaluated on Brier alone would answer whether the count model has signal; it does not exist in the retained artifacts.

### 6.7 The live record

| Layer | n | Result | Labels |
|---|---:|---|---|
| NBA live grades | 121 | −0.66% (all tiers); 21 EV-pass picks −9.37% (tiny n) | UNPROVEN; all rows TEST ONLY |
| NBA live top10 | 9 | +27.1% (noise) | same |
| NHL live grades | 184 | +6.78% (n=184, ±14 pp at 95%) | LOSS; **blank bet_status** |
| NHL live top10 | 17 | +16.6% (noise) | same |
| NBA live CLV | 121 | mean clv_prob **−1.68 pp**; 20.7% positive clv_pts | computed in `pick_grades` |
| NHL live CLV | 184 | mean clv_prob **−1.17 pp**; 10.9% positive clv_pts | `close_src`: 124 AN, 60 ESPN |

Live forward records are too small to matter and are not used by any decision. The NHL +6.78% on 184 bets is not evidence; the per-bet sd is ≈1 unit, so the 95% interval is roughly ±14 pp.

### 6.8 What the evidence can honestly support

**Supported:** the pipelines are causally disciplined; the reports are honest; every arithmetic claim reproduces; the models are not better than the de-vigged market; NHL CLV is significantly negative; no cohort has the power to prove +2%; the CBB headline is an artifact.

**Not supported:** any claim of positive expectation; any claim that the EV filters identify value; any claim that the "top10/top25" tiers are real; any claim that the research models are distinct from the market (MLB proves the limit case); any claim that the app's models have been validated.

### 6.9 Post-audit corrected analyses (2026-11-12)

A separate E1–E6 recomputation was executed after the audit (scripts `audit/tools/corrected_analysis.py`, outputs `audit/recompute/corrected/`, summary [`CORRECTED-ANALYSIS.md`](<CORRECTED-ANALYSIS.md>)). It re-uses the retained cohorts, fits no new model, and is diagnostic — not fresh evidence.

| Test | Corrected result |
|---|---|
| **E1 period gate** | CBB: 41/550 bets out of bounds; clean 509 bets **−0.39%** (line≤80 cut: 437 bets, **−3.04%**); CBB h1 quotes: 107 OOB, max 589.0; no other cohort's *bets* affected (NHL period OOB rows never qualified) |
| **E2 NHL shootout** | As recorded **−0.08%** → market rule (reg+OT) **−0.85%**; the 51 SO-affected bets are **−12.6%** on the market rule |
| **E3 CLV, open bets only** | NHL **−0.87%** [−1.11, −0.63]; NFL **−2.18%** [−2.44, −1.94]; CBB **−1.91%** [−2.37, −1.35]; CFB has no open bets. Price-only CLV looks flat/positive (NFL +0.07%, CBB +0.24%) because it ignores the vig and the move in the fair probability; probability CLV is negative |
| **E4 Brier/DM vs de-vigged book** | NHL model significantly **worse** (t=5.21, p=9×10⁻⁸ on 19,508 quotes; every family worse); MLB worse (t=2.33, p=0.010); NFL/CBB/CFB indistinguishable from the market |
| **E5 alternative gates** | Every point-EV threshold (1–5%) still produces **negative mean CLV** in every sport. CBB's small positive ROI at the 1–5% gates (+0.18% to +1.27%) is luck: its CLV is −1.6 to −1.9% with a clustered interval excluding zero |
| **E6 opener decay** | Mean model edge at open **+7.6 pp** → **−1.4 pp** at the close; **44.1%** of picks get a worse price than the close; only **29.4%** still have positive edge at the close; 36.1% of bets see a line move |

The corrected evidence strengthens the audit's conclusion: **no retrospective gate or model change produces positive CLV**; the apparent edges exist only at the opener, which is not an executable price. The only admissible next evidence is prospective CLV on a price the user can actually obtain.

**One edge candidate emerged from the follow-up hunt** (see [`EDGE-HUNT.md`](<EDGE-HUNT.md>)): NHL full-game totals, opening-line movement model, **+2.96% mean CLV [2.29, 3.62] on 316 out-of-sample picks, positive in all 7 test seasons**, with a same-games random-side placebo at −1.44% and the opposite side at −5.83%. The ROI is +5.17% but its interval [−4.31%, +15.81%] still crosses zero, the historical prices are BetOnline/consensus rather than theScore, and the sample is 316 picks. It is a **CLV candidate, not a confirmed money-making edge**; the next step is a 300-pick prospective CLV test at the actual theScore opener. All other hunts (other sports, period markets, cross-book stale lines, live NBA boards) found no edge.

---

## 7. What it would take to overpower the market

### 7.1 Price math: the ≥ 1.80 rule is a trap, not a floor

| Price | Decimal | Break-even | EV = +1% needs |
|---|---:|---:|---:|
| +110 | 2.100 | 47.62% | 48.10% |
| +100 | 2.000 | 50.00% | 50.50% |
| −105 | 1.952 | 51.22% | 51.74% |
| **−110** | **1.909** | **52.38%** | **52.91%** |
| −115 | 1.870 | 53.49% | 54.03% |
| **−125** | **1.800** | **55.56%** | **56.11%** |

Two-way hold: −110/−110 = **4.77%**; 1.80/1.80 = **11.11%**. The ≥ 1.80 filter is not neutral — it is the worst price the book will show on a two-way market, and every dollar is staked at ≥ 55.56% break-even. The mean selected price in the folder's own backtests was 1.9146 (CBB), 1.9556 (NFL q1 open), 1.9802 (NFL q4 close). **Price dispersion dominates modest edge:** a 5.8% mean-price shortfall (1.9146 → 1.80) drops the CBB headline from +6.42% to +0.26% *even before* the artifact bets are removed (and the cleaned result at 1.80 is negative).

### 7.2 Required accuracy and why the "conservative" gate is inoperative

EV = p·d − 1, so dEV/dp = d. At 1.80, **1 pp of probability error = 1.80 pp of EV**, nearly twice the filter threshold. A 1% EV bar corresponds to **0.556 pp** above break-even. For a 5% one-sided false-positive rate you need **σ_p ≤ 0.338 pp at 1.80** (0.318 pp at 1.909). In NBA-total terms (residual sd 18.6 points) that is a **systematic bias of ~0.19 points** in the mean — the model must be unbiased to two-tenths of a point, not "accurate per game".

Using the 5th percentile of parameter draws as the EV input makes this far worse: the gate fires only when point EV ≥ 0.01 + 1.645·d·σ_p. At σ_p = 1 pp that is **+3.96% point EV at 1.80** (4.14% at 1.909). **This is why 33 of 39 family–market tests produced zero bets.** The gate is not conservative; it is inoperative, and its only firing mode is the tail — exactly where selection noise lives. The one gate that fired in volume and lost money was the NBA pilot, which used *point* EV against the close: 5,028 bets at −4.8%, every CI below zero. The lever is not conservatism; the model has no edge at the close.

### 7.3 Closing-line value is the honest target

The closing price is the last aggregate of all information and money. A model that cannot systematically beat it has no exploitable information, regardless of realised ROI. CLV is the low-variance proxy: **196 bets** detect +1 pp mean CLV (per-bet sd 5 pp); **1,230** distinguish a 55% from a 50% beat-close rate. Compare with **12,366 bets** for +2% ROI at 1.80 (20,956 with the folder's own day-cluster design effect 1.69). The folder already computes CLV correctly enough to use (`openers.py:226-236`) but only for three (sport, market) pairs (`CLV_SD` has NHL totals, NBA totals, NBA spreads). MLB/NFL/CBB/CFB fall back to no line adjustment. **Complete the σ table and make CLV the primary KPI.**

Where CLV can be measured today, it is negative or zero: NHL −0.84% (t = −4.54, p = 6.4×10⁻⁶, n = 805); NFL +0.07% (p = 0.78); CBB +0.22% (p = 0.021, but that sample includes the artifact bets and is ~30× smaller than the claimed edge); live NBA −1.68 pp and live NHL −1.17 pp mean clv_prob.

### 7.4 Sample-size reality

| Target | Test | n required (80% power) |
|---|---|---:|
| +2% ROI at 1.80 | one-sided 5% | **12,366** |
| +2% ROI at 1.80, day-cluster design effect 1.69 | | **20,956** |
| +1% ROI at 1.80 | | 49,461 |
| +5% ROI at 1.80 | | 1,979 |
| Beat-close 55% vs 50% | two-sided | **1,230** |
| Beat-close 58% vs 50% | two-sided | 477 |
| Mean CLV +1 pp, per-bet sd 5 pp | two-sided | **196** |
| Mean CLV +2 pp, per-bet sd 5 pp | two-sided | 49 |

The program's total is **7,195 bets across all sports**. Qualified volume is 180–370 bets/season per family. **ROI proof is 33–69 seasons away; CLV proof is 0.5–3.5 seasons away.** Any plan that does not make CLV primary is planning to argue about noise for decades. The pipeline's own floor (200 bets / 100 days / 50 per epoch) is 10–100× too small to certify a 2% return; it certifies only that data exists.

### 7.5 Bankroll, Kelly and drawdown — the missing module

No bankroll module exists anywhere: no stake sizing, no exposure cap, no drawdown stop, no limit model, no odds-shop router, no placement path. That is currently protective (nothing can be lost) and will be the first thing to break if money is added.

Monte Carlo (200,000 paths × 550 bets, from `edge_math.json`):

| Scenario | f* | f used | median final | 5th pct final | median max DD | 5% worst max DD | P(DD > 50%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| +2.5 pp edge @1.9146, **full Kelly** | 4.75% | 4.75% | ×1.807 | ×0.319 | **−62.8%** | −86.0% | **33.3%** |
| +2.5 pp edge, **quarter Kelly** | 4.75% | 1.19% | ×1.289 | ×0.818 | −19.7% | −34.9% | 0.0% |
| +0.44 pp edge @1.80, full | 1.00% | 1.00% | ×1.022 | ×0.726 | −20.1% | −36.1% | 0.1% |
| +0.44 pp edge @1.80, quarter | 1.00% | 0.25% | ×1.010 | ×0.927 | −5.3% | −10.3% | 0.0% |
| ~0 edge, any Kelly | −0.48% | 0 | ×1.000 | ×1.000 | 0 | 0 | 0 |
| Flat 1u on 1,000u, 550 bets, +2.5 pp | — | 0.1% | 1,024 | 988 (p05) | — | — | P(loss) = 14.7% |

**Recommendation:** no stake until a prospective CLV ledger clears its pre-registered bar; then **≤ ¼ Kelly with a hard 2% cap and a 20% drawdown stop**. Full Kelly on an estimated edge is not growth-optimal because f* is itself noisy: at 1.9146 a 1 pp error in p̂ moves f* by 2.09 percentage points on a 4.75% base (44% relative error).

### 7.6 Execution, limits and legal reality

- **theScore Bet Arizona is a PENN/ESPN-BET-lineage retail book**, not a sharp book: 2-way hold ≈ 4.7% at −110/−110; the ≥ 1.80 filter admits prices up to an 11.1% hold.
- Settlement is favourable-to-neutral for a model: exact total-line equality pushes; NBA/NCAAB full game and 2H include OT; Q4 excludes OT; NHL full game includes OT/SO with exactly one credited SO goal (period markets exclude OT/SO); NFL requires 55 minutes of action subject to determined-outcome exceptions; MLB totals need 9 innings or 8.5 with the home team ahead.
- **Limits, per-bet maximums and whether the book tolerates winning accounts are absent from the folder.** That matters more than model quality at the retail end: a book that cuts a +EV account to $50 stakes makes any 2% ROI worth $1/bet.
- No placement path exists; the app is manual. Any "overpower" plan must include a second price source to prove obtainability and a logged posted price at decision time.

### 7.7 What edge is realistically available, and the honest probability

These are priors informed by the folder's own measurements, not results of this audit:

| Market | Retail-achievable edge (prior) | Why |
|---|---|---|
| NFL sides/totals at close | −1% to +1% | Sharpest market; key numbers dominate half-point placement |
| NFL period (Q1/H1) | 0% to +2% | Thinner books, smaller limits |
| NBA sides/totals | −1% to +0.5% | Most heavily modelled market; pilot −4.3% to −7.8% |
| NBA availability-driven totals | +1% to +3% | Only if injury news is digested faster than the line moves — a latency edge, not a modelling edge |
| MLB totals (FG/F5) | −1% to +1.5% | Park/weather/pitcher public and priced; F5 thinner |
| NHL totals | 0% to +2% | Goalie confirmation timing is the one genuinely mispriced input |
| CBB totals/halves | +1% to +4% | Widest hold, least efficient; 45,712 priced 1H opens — the largest asset |
| CFB totals | 0% to +2% | Efficient relative to CBB; thin priced period history |
| Spreads (all) | unmeasurable | No priced historical data |

**Probability of sustained retail profitability at theScore AZ:** **5–12% as built**; **20–30% if re-architected around CLV, obtainable price and point-in-time information**; **~35–45%** that at least one (sport, market, period) family shows a genuine, confirmable, positive-CLV edge within three prospective seasons. The increment comes almost entirely from measurement — being able to detect a 1 pp edge in one season instead of thirty — and from not betting the programs that have no edge.

---

## 8. What needs enhancement, per sport

The organising principle: **fix the gate and the measurement first** (it is the binding constraint on every program), then add the highest-information point-in-time inputs that are already on disk. Effort: S ≤ 1 day, M 2–5 days, L 1–3 weeks. Expected effect is an edge prior, not a measured result.

### 8.1 NBA

**Present:** shrunk EWMA team offence/defence, league mean, rest, back-to-back, month, season day-count (12 features). **Missing:** player availability (the single largest NBA pregame driver), possessions/pace, expected minutes, travel, officials, any market signal on totals.

1. **Admit the 2021–26 availability feed** (`staging/mystic_nba_v2`: 328,169 parsed player-status rows, 4,391 timestamps, 93–95% pregame coverage, passing ≥80% gate). Build a point-in-time `availability_missing_points` feature (projected minutes of OUT players × team points/minute, prior-season minutes model). **Data: present. Effort M. Expected +1–3 pp on totals** — the only mechanism-supported NBA edge.
2. **Possession-based, minutes-aware model** (pace × points/possession, partial pooling, hierarchical team strength). Needs as-of per-game box scores; `sports_stats.db` is snapshot-dated, so it cannot be used naively. **Effort L.**
3. **Fix the gate before touching the model** (see §9): calibrated p + explicit σ_p haircut, reported. Otherwise the next model change will also produce 0 bets or tail bets.
4. **Bring line movement onto totals.** `agreement.py` defines `agree` only for spreads; both daily packages are totals-only. Define totals `agree` = sign(close−open) vs the picked side and re-test the existing top-10 flag.
5. **Stale-opener guard:** refuse a pick when `(current_price − opener_price)` has moved against the pick beyond the claimed edge; log both. **This is the single most likely source of fake edge.**
6. **Drop h2h** (out of scope; Brier 0.2283 vs 0.2144). Keep FG and 1H totals; Q1–Q4 research only; spreads until priced history exists — the shipped NBA DB has no `odds_history`, so spreads cannot be retrained.

### 8.2 MLB

**Present:** EWMA team runs scored/allowed, rest; v2 adds starting-pitcher FIP/K-BB, thinness, short rest (4,725 pitcher-season files, 88,775 appearances). **Missing:** bullpen fatigue, lineup handedness, park, weather, umpire, catcher framing.

1. **Fix the qualification gate — highest ROI of any single change.** MLB point-EV calibration gaps are 0.51–1.06 pp, Brier 0.2496–0.2499 (coin-flip), and the pipeline returned **0 bets**: the gate, not the model, terminated MLB. **Effort S.**
2. **Park factors from the folder's own 20,270 cohort games (20,272 FG opens)** (5+ seasons of park-level scoring is enough for a shrunk factor). **Data: present/derivable. Effort M.**
3. **Bullpen state from Retrosheet** (pitchers used in last 1–3 days, pitch counts, closer availability). **Data: present. Effort M.** Second-largest pregame driver after the starter; F5 is immune, FG is not.
4. **Lineup confirmation + handedness splits** from Retrosheet starting lineups and derivable career-vs-hand logs. **Effort L.**
5. **Kill the F5-first sequencing** that produced a dead program — v2 gated FG behind F5, then had 0 F5 bets and 18,207 complete FG rows unused. Run both, report both.
6. **Two-way (home, away) run distribution** (bivariate/Skellam-style) instead of NB on the total, so FG and F5 are coherent and push mass is right.
**Markets:** F5 totals (20,227 priced opens, thinner books) and FG totals; drop innings 1–9 (push-heavy); spreads unavailable.

### 8.3 NHL

**Present:** 12 EWMA features. **Missing:** goalie (the dominant driver), shots/xG, PP/PK, manpower, travel, back-to-back asymmetry, empty-net, 5v5 score effects. Raw MoneyPuck is on disk but not admitted due to an unversioned-xG leakage objection.

1. **Goalie identification + save-percentage prior.** Highest-value NHL change; cleanest leakage story: use *confirmed starter* where pregame confirmation can be proved, else season-to-date starter share. **Data: MoneyPuck present. Effort M. Expected +1–2 pp.**
2. **Admit versioned MoneyPuck game-level shots/xG** as a point-in-time feature (as-of join, file SHA, season, version stamp). Answers the leakage note directly. **Effort M.**
3. **Score-state / empty-net adjustment.** NHL totals are inflated by 6v5 and pulled-goalie goals; a model that ignores the last two minutes will misprice 5.5/6.5. **Data: pbp-lite present. Effort M.**
4. **Fix the period families.** P2 is the best-calibrated family in the folder (gap 0.03 pp) and never cleared the gate; P3 is systematically miscalibrated (5.57 pp). Fix the gate, not P2.
5. **Complete `CLV_SD`** for NHL periods/markets. **Effort S.**
6. **Fix the shootout target and re-grade** (M-01). This alone changes the NHL conclusion from "inconclusive −0.08%" to "contradicts −0.85%".
**Markets:** FG totals and P2 totals; drop P1/P3 until the gate is fixed; spreads unavailable.

### 8.4 NFL

**Present:** 12 EWMA features including rest and cold start. **Missing:** QB identity/quality, injuries, weather, pace/EPA, special teams, turnovers, key-number awareness, neutral site, roof. nflverse play-by-play 2018–26 is on disk (EPA/pace/weather/QB fields).

1. **QB-starter feature from nflverse.** Largest single NFL pregame driver; the folder's own report flags its absence. **Effort M. Expected +1–2.5 pp on FG totals.**
2. **Key-number-aware pricing.** 15.1% of 7,276 games land on exactly 3 and 9.0% on exactly 7. The marginal NB cannot represent that mass and explicitly disclaims legal scoring paths. Implement a scoring-event compound distribution, or at minimum add key-number mass at 3/7/10/14. **Effort L.** Improves totals calibration and push handling.
3. **Weather** from nflverse `games.csv` (roof, temp, wind). **Present. Effort S. Expected 0.3–1 pp on outdoor late-season totals.**
4. **Gate fix** — 6/7 primary families produced 0 bets; q1_open's selected mean forecast was 57.49% vs observed 51.37% (6.12 pp over-forecast). Fix overconfidence first.
5. **Cap/pace** from nflverse (plays/game, seconds/play). **Present. Effort S.**
**Markets:** Q1 and H1 totals only (Q1 produced 302 bets; H1 has 2,239 priced opens and 0 bets); drop Q2–Q4/H2; spreads unavailable.

### 8.5 CBB

**Present:** 12 EWMA features; 46,371 games; **45,712 priced 1H opens — the largest priced-sample asset in the folder**. **Missing:** pace/possessions, efficiency, rest asymmetry, conference strength, neutral-site identity, roster turnover, travel, verified team/division/gender.

1. **Period-range plausibility gate + full re-audit** (the artifact). Then **price improvement first**: the reported +6.42% drops to **+0.26% at 1.80** (before the artifact bets are removed; the cleaned result is negative); if the achievable mean price is ≤ 1.87, the headline does not exist even after cleaning. **Effort S.**
2. **Population/venue identity.** 740 team keys in `input_coverage_summary.json` vs 367 in `sports_stats.db`; the dataset is unverified as men's D1. CFBD/CBBD (1.36 GB) can resolve team/division/conference/neutral site. **Effort M. This gates everything else.**
3. **Pace/efficiency model with strong shrinkage** — CBB has the widest team-strength dispersion of the six sports, so partial pooling matters most. **Effort M. Expected +1–3 pp.**
4. **Re-specify the 1H family:** only 1H, only when |gap| is in the calibrated top decile, and require epoch consistency before scaling. The current 550 bets were one epoch carrying the result (+2.09%, −17.16%, +12.10%).
5. **Neutral-site/holiday-tournament handling.** **Effort M.**
**Markets:** 1H totals first, FG totals second; drop H2 (489 priced pregame).

### 8.6 CFB

**Present:** 12 EWMA features + bowl/playoff flag. **Missing:** QB, pace, conference strength, neutral site, weather, special teams, roster turnover, transfer portal. CFBD (1,358 MB, 494 files) is on disk.

1. **CFBD play-by-play for pace + EPA/play** — the largest unharvested raw asset in the folder. **Effort M–L. Expected +1–2 pp.**
2. **Conference/division strength hierarchy** so a MAC total is not priced off a pooled league mean. **Effort M.**
3. **Key-number / two-point-conversion mass** for college OT and 2-pt rules. **Effort L**, only after the gate fix.
4. **Gate fix** — 0 bets in 10 of 11 families; the eleventh fired 5 bets at +24% with a CI of roughly [−49%, +108%].
5. **Drop Q1–Q4** (thin, disjoint coverage).
**Markets:** FG and 1H totals only.

### 8.7 Cross-sport priorities, ranked by expected edge per unit effort

| Rank | Action | Sport(s) | Why |
|---|---|---|---|
| 1 | Replace the conservative-EV gate with calibrated p + explicit σ_p haircut; report σ_p and MDE | all | It is the binding constraint; 33 of 39 tests died there |
| 2 | Make CLV primary; complete `CLV_SD` for all sports/periods | all | 10–100× statistical efficiency |
| 3 | Stale-opener guard + dual-price logging (opener / at-decision / close) | NBA, NHL | Removes the most likely fake-edge mechanism |
| 4 | Period-range plausibility gate + data-integrity screen | all | Prevents another CBB artifact |
| 5 | NBA availability features | NBA | Data present, proved timestamps, largest driver |
| 6 | CBB price/identity verification | CBB | The only positive headline dies at 1.80; identity inadmissible |
| 7 | NHL goalie + MoneyPuck admission; fix shootout target | NHL | Data present, dominant driver, S1 settlement |
| 8 | NFL QB/weather/pace + key-number mass | NFL | nflverse present; key numbers are a structural defect |
| 9 | MLB park factors + bullpen from Retrosheet | MLB | Free, present; the gate killed MLB, not the model |
| 10 | CFBD play-by-play harvest | CFB | Largest unused raw asset |
| 11 | Spreads: acquire free priced history or formally scope out | all | Cannot be modelled or backtested today |
| 12 | Bankroll module (¼ Kelly, 2% cap, 20% DD stop) | all | Full Kelly P(DD>50%) = 33.3% |
| 13 | Multiple-testing ledger + `claim_status` on every published number | all | Stops citing exploratory results as edges |
| 14 | Pre-registration template + prospective shadow ledger | all | The only design that cannot be back-fitted |

---

## 9. The backtest we should run now — without backfitting or overfitting

The goal is not "find a winning configuration". It is to **measure whether any configuration has information** using designs that cannot be tuned after the fact. The following can be done with data already in the folder; no purchases, no new sources.

### 9.1 What to preserve from the current system (do not re-open)

1. Causal, point-in-time features; market columns forbidden; model number computed before seeing the line.
2. Chronological splits frozen before holdout; spent-holdout reservation; no rerun against a spent split.
3. Day-cluster bootstrap and family alpha in the research evaluator.
4. Predeclared epochs, 3 pp/5 pp calibration bars, exact push/void handling.
5. One side per event/period/quote; no unqualified parlay independence.
6. The habit of writing NOT SIGNED OFF when the bars fail.

### 9.2 What to fix before running anything

1. **Add a per-period range plausibility gate** (e.g. H1 total 20–100, Q 5–60, P 0.5–12, innings 0–30) and re-audit every cohort. No EV result can be trusted until this exists.
2. **Fix the NHL target/grade** to regulation + overtime (exclude shootout), then re-run and re-grade.
3. **Replace the conservative-EV gate** with: calibrated p from a held-out calibration set, explicit σ_p, and require `p·d − 1 ≥ 0.01 + 1.645·d·σ_p`. Report σ_p and the minimum detectable edge for every cohort.
4. **Make CLV the primary endpoint**, not ROI. Complete the σ table.
5. **Fix the registry evaluator** to use the same day-cluster/family-alpha machinery as the research pipelines.
6. **Align the app protocol** to 3 pp/5 pp, 192 draws, 200 bets/100 days, and correct OT defaults.

### 9.3 The protocol (write it down before looking)

- **Unit of inference:** sport × market × period family, fixed before the run.
- **Splits:** train < development < calibration < evaluation by strict UTC date; all records of a game in one split; no game crosses a boundary.
- **Selection:** candidate models fitted on train, selected on development only; dispersion/calibration selected on calibration only; evaluation read once.
- **Primary endpoint:** mean CLV vs closing price, day-clustered, one-sided 5%, with a pre-registered minimum (+2 pp suggested). Secondary: Brier vs de-vigged book with a clustered Diebold–Mariano test; ROI with a day-clustered CI; calibration 3 pp/5 pp.
- **Multiplicity:** Bonferroni/Holm over the number of families pre-registered; report the family-wide alpha; one primary family per sport.
- **Spend-once:** once evaluation is opened, it is spent. A failed run is a result; a repaired run is not fresh evidence.
- **Stopping:** a family is killed after 300 prospective picks with CLV ≤ 0; no re-entry without new information.

### 9.4 Eight experiments that can be run on existing data

| # | Experiment | Inputs | What it answers | Acceptance |
|---|---|---|---|---|
| **E1** | Period-range plausibility re-audit of all six cohorts | `quotes.csv` | How many other rows are impossible; does any other result depend on them? | 0 qualified bets on implausible lines; full re-report |
| **E2** | Shootout-corrected NHL re-backtest and re-grade | `games.csv`, `backtest_bets.csv`, `pick_grades` | Does the NHL result become clearly negative? | Recomputed ROI/CLV with reg+OT target |
| **E3** | CLV-first evaluation on every quote file | open/close quotes in `quotes.csv` | Do the picks beat the close out-of-sample? | Mean CLV > +2 pp, clustered CI excluding 0 |
| **E4** | Brier/DM skill test on **all** modelled quotes, not just selected bets | `backtest_predictions.csv` | Does the model rank better than the de-vigged book? | DM p < 0.005 in the model's favour, Bonferroni |
| **E5** | Gate replacement: calibrated p + σ_p haircut | existing forecasts | How many bets survive an honest gate, and what is their CLV? | Positive CLV with n ≥ 300 |
| **E6** | Stale-opener test: opener vs at-decision vs close | `lines.sqlite`, `pregame.sqlite`, `openers.py` | Is the apparent edge only the opener the user cannot get? | Edge persists at the obtainable price |
| **E7** | Pure-model vs market-blend skill | `frozen_model.json`, `features.csv` | Does the count model contain signal independent of the market? | Pure model Brier < book (DM p < 0.005) |
| **E8** | Prospective shadow ledger (no money) | daily packages | Can the system log pre-registered picks and CLV for 300 bets? | 300 picks, CLV computed, no gate leakage |

**E1–E4 and E7 are analysis-only and can start immediately.** E5–E6 require a small change to the pick path. E8 requires 300 picks of wall-clock time (roughly one season at current volume). None requires new data.

### 9.5 What not to do

- Do not rerun a spent holdout with a new model and call it fresh evidence.
- Do not tune any threshold against the evaluation seasons.
- Do not add features without a point-in-time proof of availability (the snapshot-dated `sports_stats.db` is the trap).
- Do not quote exploratory p-values from the live registry as evidence; use the clustered evaluator.
- Do not add more EV-gate fishing (thresholds, tiers, families) without a multiplicity ledger.
- Do not scale stakes before CLV is positive; full Kelly on an estimated edge is a drawdown machine.

---

## 10. Roadmap: 30 / 60 / 90 days

**Gate: 0 of 5 conditions for staking are met today** — (1) prospective CLV > 0 at a pre-registered bar; (2) picks priced at a price the user can actually get, verified by a second quote; (3) a bankroll module; (4) known book limits/account tolerance; (5) calibration ≤ 3 pp / 5 pp on prospective data.

**Days 1–30 — measurement only, no new data**
1. Period-range plausibility gate + re-audit (E1).
2. Shootout-corrected NHL re-backtest/re-grade (E2).
3. Replace the conservative-EV gate; report σ_p and MDE (E5).
4. CLV-first evaluator for all six sports; complete `CLV_SD` (E3).
5. Stale-opener guard + dual-price logging (E6).
6. Totals `agree` in `agreement.py`; re-test the NBA top-10 flag.
7. Multiple-testing ledger + `claim_status` on every published number.
8. Pre-registration template + prospective shadow ledger (E8).
**Expected outcome:** no new edge; a trustworthy measurement system and an honest baseline. This is the highest-value month in the plan.

**Days 31–60 — first feature work, mostly existing data**
9. NBA availability features (328,169 rows).
10. NHL goalie + versioned MoneyPuck as-of features.
11. NFL QB + weather + pace/EPA from nflverse.
12. MLB park factors from own data; bullpen usage from Retrosheet.
13. CBB team/division/venue identity resolution.
14. Key-number scoring distribution for NFL/CFB totals.
15. Epoch-consistency rule: no scale-up without 2/3 positive epochs.

**Days 61–90 — prospective validation, maybe controlled staking**
16. First pre-registered prospective test (NHL and NBA totals, 300 picks each).
17. Bankroll module (¼ Kelly, 2% cap, 20% DD stop, per-day exposure).
18. Second-book price check to prove obtainability.
19. CBB 1H confirmatory test on untouched prospective games (after identity resolution).
20. Spreads: acquire free priced history or formally remove from scope.

**Cannot be fixed without new data (accept and scope around):** historical priced spreads for five sports; historical theScore AZ prices; book limits/account tolerance; pregame availability timestamps for MLB/NHL/NFL/CBB/CFB; CFB/NFL injury designations with proved timing; historical weather at scale; multiple season-long prospective samples (time only); officials/umpires.

---

## 11. Honest verdict and falsifiers

**Verdict.** The system is a **credible research harness with no demonstrated betting edge**. Its arithmetic is right, its causal discipline is good, and its self-reporting is unusually honest. Its inference fails because the models do not beat the de-vigged market, the sample is far too small to prove a 2% return, the "conservative" gate is neither conservative nor operational, and its only positive headline is a data artifact. The correct operating posture today is exactly what `MODEL_STATUS.json` enforces: **no bettable picks**.

**What would falsify the approach (state ex ante, then honour):**
1. Prospective CLV ≤ 0 after 300 picks in a family → kill that family permanently (the model has no information beyond the price).
2. CLV > 0 but posted-price ROI ≤ 0 after 500 picks → the edge exists only at prices not obtainable at this book; kill the strategy, not the model.
3. Live calibration gap > 5 pp in supported bins after 200 picks → the probability engine is mis-specified where it matters.
4. The top-decile edge disappears when bets are priced at the opener vs the at-decision price → the historical edge was a data artifact.
5. Key-number/period-push accounting changes the sign of any family's ROI → settlement, not forecasting, generated the result.
6. CBB 1H fails to replicate on 2026-27 prospective games at ≤1.87 prices → the only positive headline is dead.
7. Drawdown exceeds 20% at the chosen staking fraction before the CLV bar is met → the risk model is wrong; stop and re-derive f*.

**What would change this audit's mind fastest:** a pre-registered, holdout-once test showing (a) CLV > +2 pp with a clustered CI excluding zero, (b) Brier better than the de-vigged book at DM p < 0.005 after Bonferroni, and (c) ROI CI lower bound > 0 — on the same frozen model and price path the user can actually bet.

---

## Appendix A — Formula reference card (condensed)

| Step | Research pipeline | Live daily | App |
|---|---|---|---|
| Features | Period score ratings, EWMA, rest capped 0–7, cold start, playoff; leakage perturbation check | Shrunk EWMA team for/against, rest uncapped, month, day-of-season; market forbidden | ~30 features computed; **unused by `rate_fit`** |
| Point estimate | Penalised NB2 `μ = exp(Xβ)`, ridge 8, FG zero-truncated | `w·GBM + (1−w)·ratings`, `w` by lstsq on last season, clipped [0,1]; margin adds HCA | Quasi-Poisson team attack/defence + season/period/home |
| Probability | Exact NB over/under/push, zero-truncated | Normal CDF with exact 0.5 continuity correction; conditional on no push at integer lines | Joint score trajectories → discrete histograms with push/void |
| De-vig | Multiplicative `ia/(ia+ib)` | Same | n/a (actual prices) |
| Calibration | Development-fitted logit blend, then un-condition | Isotonic `P(win \| \|gap\|)`, walk-forward backtest; production on all OOS | Measured, not fitted |
| EV | `p_win·(d−1) − p_loss`, push 0 | `cal_hit_prob·d − 1` (conditional → M-02) | `d·p_win + p_push + p_void − 1` |
| Gate | decimal ≥ 1.80; 5th pct of 192 draws ≥ 1% (M-03) | print-only decimal ≥ 1.80, point EV ≥ 1% (M-04) | decimal ≥ 1.80, conservative EV ≥ 1% |
| Parlay | unsupported | — | Fréchet bounds; independence only if validated |
| Settlement | recorded final; push = equality (M-01 NHL) | sign(actual − thr), push 0 PnL (M-01) | full rules engine (M-07 OT defaults) |
| Evaluation | 4000 day-cluster bootstrap, family alpha, 3 epochs | naive z-test (M-05) | seal/spend-once, day-block bootstrap, Wilson bins (M-08 tolerance) |

## Appendix B — Reproduction

```powershell
$py = 'C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe'
# math checks
& $py -B 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\formula_checks.py'
& $py -B 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\row_checks.py'
# backtest recomputation
& $py -B 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\recompute_v2.py'
& $py -B 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\final_stats.py'
# market/Kelly math
& $py -B 'C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\edge_math.py'
```

Key machine-readable outputs: `recompute/backtest_metrics.csv`, `recompute/backtest_checks.json`, `recompute/backtest_skill.json`, `recompute/formula_checks.json`, `recompute/live_checks.json`, `recompute/db_checks.json`, `recompute/edge_math.json`, `recompute/market_math.json`, `recompute/data_inventory.json`.

## Appendix C — Glossary

- **CLV (closing-line value):** the difference between the price/line obtained and the closing price; the low-variance test of whether a model has information.
- **De-vig:** removing the bookmaker's margin from two-way prices (`ia/(ia+ib)`).
- **Hold/overround:** `1/d_a + 1/d_b − 1`; −110/−110 = 4.77%.
- **Brier score:** mean squared error of probability forecasts; lower is better.
- **DM test:** Diebold–Mariano test of equal predictive accuracy, day-clustered here.
- **RPS:** ranked probability score (ordinal forecast); used by the app.
- **Push:** stake returned (exact line/score equality); **void:** bet cancelled by rule.
- **SO:** shootout (NHL) — excluded from market totals, included in the official final.
- **Conservative EV:** the research pipeline's 5th percentile over 192 parameter draws (parameter uncertainty only; empirically not conservative).
- **Spent holdout:** an evaluation split that has been read; it can never be fresh evidence again.
- **Design effect:** variance inflation from day/game clustering (CBB 1.69×).
- **The three layers:** research pipelines (`staging/`), live daily packages (`nba_daily/`, `nhl_daily/`), calculator app (`calculator/`).

## Appendix D — Report set and evidence index

| File | Contents |
|---|---|
| `audit/Sports-RocketGT-FULL-AUDIT.md` | this master report |
| `audit/01-data.md` | data assets, coverage, integrity, source matrix, ranked gaps |
| `audit/02-math.md` | 21-defect register, formula reference card, claims-vs-code |
| `audit/03-backtests.md` | per-sport verdicts, CBB artifact, skill/power/multiplicity, CLV |
| `audit/04-enhancements.md` | market reality, per-sport plans, anti-overfitting design, roadmap |
| `audit/recompute/` | scripts and machine-readable evidence |
| `PROJECT_STATE.json` | the project's own sole state record (158 tasks, 122 handoffs) |
| `Trial-Build-Proposal.txt` | the approved scientific bars (3 pp/5 pp, 1% EV, spent holdouts) |
| `calculator/config/evaluation_protocol.v1.json` | the frozen app protocol (8 pp tolerance — M-08) |

*End of master report. The four specialist reports contain the full tables, line references and reproduction details.*
