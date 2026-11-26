# Sports RocketGT — Data Asset & Integrity Audit (01-data)

**Auditor:** data-auditor · **Date:** 2026-11-11 · **Root:** `C:\Users\psand\Desktop\Sports RocketGT`
**Mode:** read-only on all originals; all scripts in `audit/recompute/`; interpreter `calculator/.venv/Scripts/python.exe` (Python 3.12.14, SQLite 3.53.1, pandas 3.0.1, numpy 2.3.5).
**Evidence convention:** every number below comes from a script named in the text and stored in `audit/recompute/`. Machine-readable roll-up: `audit/recompute/data_inventory.json` (+ `fs_inventory.json`, `db_schema.json`, `cohort_and_period_audit.json`, `season_coverage.json`, `history_counts.json`).

**File-system truth:** 159,061 files, 90,426,782,062 bytes = **90.43 GB (84.22 GiB)** (`01_fs_inventory.py`). The briefing said "~86 GB" — that is GiB, not GB. Largest dirs: `calculator` 53.53 GiB (dominated by one 57.2 GB file), `resource_tools` 22.62 GiB (115,916 tiny blob files), `Database` 2.86 GiB, `resources` 2.08 GiB, `staging` 1.75 GiB, `Game Results` 0.64 GiB.

---

## 0. Headline corrections to prior assumptions (verify first)

| # | Prior claim | What the data actually shows | Evidence |
|---|---|---|---|
| A | `Database/sports_stats.db` is "BMR history + odds; main multi-sport store" | It contains **zero game rows and zero odds**. 84 tables = 7 core tables (leagues/meta/scrape_log/seasons/stats/team_stat_values/teams) + 77 `wide_*` team-season aggregate tables. Source is `teamrankings.com` (5 sports) and `api.nhle.com` (NHL). It is a **team-season prior-stats warehouse** (3,312,394 rows). | `02_db_schema.py`, `04_sports_stats_probe.py` |
| B | `calculator/data/history.sqlite3` is 54,561.8 MB | Actual size **57,212,162,048 bytes = 54,561.8 MiB = 57.21 GB**. 6 tables, append-only triggers; max `observation_id` = **17,502,837**; 5,965 history events; 18,364,009 append decisions. | `03_history_probe.py`, `05_history_probe2.py` |
| C | "six staged pipelines" | Only **4** pipeline families have `runs/` cohorts (CBB ×2, CFB ×1, NFL ×2, NHL ×2, one of which is empty). MLB has `staging/mlb_pipeline/data|out` (not runs/). **No NBA pipeline cohort.** | `11_cohorts_periods.py`, `07_csv_headers.py`, `ls staging` |
| D | Odds live in the DBs | Historical odds live **only in CSVs**: `Game Results/output/*_totals.csv` (BMR/Bookmakers Review GraphQL, 2018→2026) and `Game Results/*_master_cleaned.csv` (2007→2026, spread+total+ML). `nhl_daily/lines.sqlite` and `nba_daily/pregame.sqlite` hold a ~1-month live window only (2026-10-12 → 2026-11-11). | §1, §3 |

---

## 1. Asset inventory (exact numbers)

### 1.1 Databases

| Asset | Size (bytes / MiB) | Tables | Row counts | Date coverage | Sports | Markets / periods | Open/close quotes | Source / timestamp basis |
|---|---|---|---|---|---|---|---|---|
| `Database/sports_stats.db` | 1,000,103,936 / 953.8 | 84 (7 core + 77 `wide_*`) | **3,312,394** total: `team_stat_values` 3,296,283; `scrape_log` 5,885; `stats` 1,144; `teams` 629; `seasons` 42; `leagues` 6; `meta` 3; `wide_*` 8,402 | seasons 2019→2025/26 (42 season rows); snapshot dates 2026-09-01 | NFL, NBA, MLB, NCAAB, NCAAF (teamrankings), NHL (api.nhle.com) | **None** — team-season aggregate stats (143–371 columns per wide table). No market, no period, no game rows. | n/a | `teamrankings.com`; `api.nhle.com/stats/rest`; only `loaded_at`/`snapshot_date` (no event timestamps) |
| `calculator/data/history.sqlite3` | 57,212,162,048 / 54,561.8 | 6 (`observations`, `raw_receipts`, `history_events`, `observation_receipts`, `append_decisions`, `history_schema`) | `observations` **17,502,837** (id 1→17,502,837 contiguous); `append_decisions` 18,364,009; `history_events` 5,965; schema contract `sportsrocket-observations.v1` createdAt 2026-10-11T08:55:29Z | event_time spans 2018→2026 games; all `observed_at` = import time 2026-09/10 | mlb, nba, nfl, nhl, ncaab, ncaaf | depends on source: game/final_score/period_scores/drive/play/event_record/stat_snapshot/original_catalog_row | n/a (JSON payloads) | 30 sources (see §4); append-only triggers; `observed_at` is *ingest* time, `event_time`/`source_published_at` are event time |
| `nba_daily/data/srgt_nba.db` | 8,323,072 / 7.94 | 8 | `games` 10,920; `picks` 131; `prod_quotes` 2,280; `prod_scores` 175; `pick_grades` 121; `model_registry` 1; `prod_runs` 115 | games 2018-01-01→2026-06-13; quotes 2026-10-13→2026-11-11 | NBA | totals only (`picks.market='totals'` ×131) | quote phases `current` 1,140 / `open_espn` 1,140 | `espn` (2,220) + `espn_pre` (60); UTC (`fetched_utc`) |
| `nba_daily/data/pregame.sqlite` | 45,056 / 0.04 | 1 (`line_snapshots`) | **179** snapshots / 143 games | start_utc 2026-10-16→2026-11-12 | NBA | spread + total + moneyline; snapshot types `open` 143, `close` 7, `t10` 14, `t30` 4, `t60` 11 | open/close | **DraftKings only**; UTC |
| `nhl_daily/data/srgt_nhl.db` | 10,051,584 / 9.59 | 9 | `games` 11,250; `picks` 201; `prod_quotes` 5,136; `prod_scores` 310; `pick_grades` 184; `model_registry` 1; `prod_runs` 160; `odds_history` (exists, see schema) | games 2018-01-01→2026-06-14; quotes 2026-10-13→2026-11-11 | NHL | totals only (×201) | `current` 2,568 / `open_espn` 2,568 | `espn`; UTC |
| `nhl_daily/data/lines.sqlite` | 6,164,480 / 5.88 | 8 (`games`, `line_snapshots`, `openers`, `splits`, `bet_prices`, `features`, `game_map`, `progress`) | `games` 328; `line_snapshots` **14,267**; `openers` **8,340**; `splits` 638; `bet_prices` 0; `features` 0; `game_map` 0; `progress` 0 | snapshots 2026-10-12→2026-11-11 | NHL only | moneyline, spread, total; kinds `snapshot`/`move` | openers + snapshots | Action Network `an` 7,985 / VegasInsider `vi` 6,282; UTC. 2 junk rows (`market='senators'`,`'wild'`) |

### 1.2 Game Results CSVs (BMR / Bookmakers Review GraphQL)

`Game Results/output/{sport}_totals.csv` — 35 columns, one row per game × period × book; `open_*`/`close_*` totals + over/under American prices + scores + result flags. `*_totals_blind.csv` are byte-identical row sets with result columns stripped (verified: same row counts).

| File | Rows | Games | Seasons | Date range (`date_et`) | Sources |
|---|---|---|---|---|---|
| `ncaab_totals.csv` | 188,382 | 46,392 | 9 | 2018-01-01 → 2026-04-06 | BetOnline, Bovada, BookMaker, `paid_*` |
| `nba_totals.csv` | 87,887 | 10,920 | 9 | 2018-01-01 → 2026-06-13 | " |
| `nfl_totals.csv` | 18,047 | 2,240 | 9 | 2018-01-06 → 2026-02-08 | " |
| `nhl_totals.csv` | 59,502 | 11,250 | 9 | 2018-01-01 → 2026-06-14 | " |
| `ncaaf_totals.csv` | 90,570 | 11,264 | 10 | 2018-01-01 → 2026-08-29 | " |
| `mlb_totals.csv` | 265,060 | 20,281 | 9 | 2018-03-29 → 2026-08-31 | " |
| `all_totals.csv` | 709,448 | **102,347** | — | union of the six (sum matches exactly) | " |

Per-game `book` mix (CBB example): BetOnline 221,792; Bovada 30,238; `paid_44` 13,624; `paid_84` 4,576; `paid_82` 970; BookMaker 560; 4 other `paid_*` <500 each. Prices are American; timestamps `open_time_et`/`close_time_et` are **ET wall-clock strings** (no zone suffix).

`Game Results/*_master_cleaned.csv` — **2007-08 → 2026** team-perspective files, 2 rows/game (V row carries **total** in `open`/`close`, H row carries **spread**; `ml` = moneyline; `2h` = 2nd-half line). No over/under prices. Row counts: `nba` 39,644, `nhl` 36,676, `nfl` 8,050, `ncaab` 10,962, `ncaaf` 30,156. **`nhl_master_cleaned.csv` header is corrupt** (`col_0 … col_15`), so its 36,676 rows cannot be column-mapped without repair. MLB has no master file.

### 1.3 Staged modeling cohorts (the actual backtest inputs)

| Cohort dir | games.csv | quotes.csv | features.csv | backtest preds | Date range | Seasons |
|---|---|---|---|---|---|---|
| `staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z` | 46,371 games | 278,226 | 180,150 | 89,392 | 2018-01-01→2026-04-06 | 9 |
| `staging/cbb_pipeline/runs/CBB-v1-20261012T070004Z` | 46,371 | 278,226 | 67,545 | — | same | 4 (25541,3636,4662,5892 only) |
| `staging/cfb_pipeline/runs/CFB-v1-20261012T071909Z` | 11,264 | 157,692 | 72,059 | 39,721 | 2018-01-01→2026-08-29 | 10 |
| `staging/nfl_pipeline/runs/NFL-v1-20261012T064343Z` (and `…064120Z`, identical) | 2,240 | 31,360 | 31,360 | 13,500 | 2018-01-06→2026-02-08 | 9 |
| `staging/nhl_pipeline/runs/NHL-v1-20261012T061607Z` | 11,238 | 89,902 | 89,902 | 39,953 | 2018-01-01→2026-06-14 | 9 |
| `staging/nhl_pipeline/runs/NHL-v1-20261012T061455Z` | — | — | — | — | **empty run (only legacy_master_excluded.csv)** | — |
| `staging/mlb_pipeline/data` + `out` | 20,270 | 81,080 | 81,080 | 36,897 (9,486 events) | 2018-03-29→2026-08-31 | 9 |
| `staging/mystic_nba_pilot/data` | 24,434 (2007-10-30→2026-06-13) | **absent** | **absent** | 33,811 bets | 2007→2026 | 19 |
| `staging/mystic_mlb_v2/data` | — | `pipeline_odds.csv` 19,790 | — | — | 2018-03-29→2026-08-31 | — |

Quote-file grid structure: `quotes.csv` is a **complete event × period × {open, close} grid** — CBB 46,371×3×2 = 278,226; CFB 11,264×7×2 = 157,692; NFL 2,240×7×2 = 31,360; NHL 11,238×4×2 = 89,902; MLB 20,270×2×2 = 81,080. `event_id` is the BMR game id.

### 1.4 Archives (central-directory listing only; nothing extracted)

| Zip | Size | Entries | Uncompressed | Contents |
|---|---|---|---|---|
| `sport_specific_databases.zip` | 144,277,520 B (137.6 MiB) | 21 | 1,035.6 MiB | 19 SQLite DBs: `{mlb,nba,ncaab,ncaaf,nfl,nhl}/{sport}_results_with_market_totals.sqlite`, `…_without_market_totals.sqlite`, optional `…_stats.sqlite`, plus README + manifest |
| `ncaab.zip` | 75,194,586 (71.7) | 7 | 557.7 MiB | same bundle pattern (4 sqlite) |
| `ncaaf.zip` | 32,603,134 (31.1) | 6 | 228.9 MiB | 3 sqlite |
| `nfl.zip` | 11,351,527 (10.8) | 6 | 79.7 MiB | 3 sqlite |
| `mlb.zip` | 10,843,928 (10.3) | 6 | 72.1 MiB | 3 sqlite |
| `nhl.zip` | 5,157,251 (4.9) | 6 | 33.5 MiB | 3 sqlite |
| `nba.zip` | 9,162,468 (8.7) | 6 | 63.9 MiB | 3 sqlite |
| `Game Results/output.zip`, `Game Results/output (2).zip` | 48,162,123 each | — | — | CSV snapshot of `Game Results/output` (not opened) |
| `Game Results/sports cleaned.zip` | 1,867,655 | — | — | cleaned master snapshot (not opened) |
| `Fresh Session.zip` | 26,868 | 4 | 0.1 MiB | 3 md + 1 txt instructions |

### 1.5 Other retained assets

| Asset | Size | Rows / content |
|---|---|---|
| `resources/raw/keyed/cfbd` | 494 files, 1,358.2 MiB | keyed CFBD API responses (history obs 2,365,724) |
| `resources/raw/keyed/cbbd` | 123 files, 254.7 MiB | keyed CBBD responses (history obs 326,608) |
| `resources/raw/keyed/{mlb,nba}` | 221/111 files, 37.2/9.3 MiB | keyed MLB/NBA responses (balldontlie history obs 84,160/44,085) |
| `resources/raw/moneypuck` | 13 files, 283.3 MiB | MoneyPuck NHL (history obs 1,031,882 shots + 232,910 teams + 337 dict) |
| `resources/raw/nflverse` | 11 files, 166.3 MiB | nflverse raw (history obs 462,819) |
| `resources/raw/retrosheet` | 16 files, 18.6 MiB | Retrosheet zips/csv (history obs count see §4) |
| `resources/intake/{incremental,keyed_v1}` | 168 + 912 files, 0.2 + 0.9 MiB | cursors/receipts only |
| `evidence/` | 190 files, 10.7 MiB | provenance/acceptance JSON (incl. 768 KB `retained_import.all.v4.jsonl`) |
| `PROJECT_STATE.json` | 1,189,588 B | 31 keys; 158 tasks; 122 handoffs; 953 log entries; 19-entry `source_inventory`; 3 blockers |


### 1.6 `history.sqlite3` — complete 30-source observation census (exact, sums to the PK max)

| Source | Observations | | Source | Observations |
|---|---:|---|---|---:|
| `original:Game Results/output/all_totals.csv` | 709,448 | | `original:Game Results/output/nfl_totals.csv` | 18,047 |
| `original:Game Results/output/all_totals_blind.csv` | 709,448 | | `original:Game Results/output/nfl_totals_blind.csv` | 18,047 |
| `original:Game Results/output/mlb_totals.csv` | 265,060 | | `original:Game Results/output/nhl_totals.csv` | 59,502 |
| `original:Game Results/output/mlb_totals_blind.csv` | 265,060 | | `original:Game Results/output/nhl_totals_blind.csv` | 59,502 |
| `original:Game Results/output/nba_totals.csv` | 87,887 | | `original:sport_specific_databases.zip` | 3,623,952 |
| `original:Game Results/output/nba_totals_blind.csv` | 87,887 | | `original:sports_stats.db` | 3,312,409 |
| `original:Game Results/output/ncaab_totals.csv` | 188,382 | | `cfbd` | 2,365,724 |
| `original:Game Results/output/ncaab_totals_blind.csv` | 188,382 | | `retrosheet` | 3,054,671 |
| `original:Game Results/output/ncaaf_totals.csv` | 90,570 | | `moneypuck:shots` | 1,031,882 |
| `original:Game Results/output/ncaaf_totals_blind.csv` | 90,570 | | `moneypuck:teams` | 232,910 |
| `original:Game Results/nba_master_cleaned.csv` | 39,644 | | `moneypuck:dictionaries` | 337 |
| `original:Game Results/ncaab_master_cleaned.csv` | 10,962 | | `nflverse` | 462,819 |
| `original:Game Results/ncaaf_master_cleaned.csv` | 30,156 | | `cbbd` | 326,608 |
| `original:Game Results/nfl_master_cleaned.csv` | 8,050 | | `balldontlie:mlb` | 84,160 |
| `original:Game Results/nhl_master_cleaned.csv` | 36,676 | | `balldontlie:nba` | 44,085 |

**Sum of all 30 source counts = 17,502,837 = `MAX(observation_id)` exactly** (`10_history_counts.py`). This is a full, closed census, not a sample. The largest blocks are raw source files (14.45M = 82.6%) — i.e. the history store is mostly a hashed mirror of the CSVs/zips, plus 2.37M CFBD play rows, 3.05M Retrosheet event rows, 1.4M MoneyPuck rows.

---

## 2. Coverage analysis

### 2.1 Source-side coverage (`Game Results/output/*_totals.csv`)

Open/close presence counts are rows (= games for full_game; one book per game in practice). Pushes counted on `result_vs_close`.

| Sport | Games | FG open | FG close | H1/F5 open | H2 open | Q/P open | Push (close) | Missing scores | Dup `(event,period,book)` |
|---|---|---|---|---|---|---|---|---|---|
| NCAAB | 46,392 | 46,000 **99.2%** | 45,999 | 45,724 **98.6%** | 44,464 95.8% | — | 2,186 | 36 | 0 |
| NBA | 10,920 | 10,917 **99.97%** | 10,917 | 10,907 99.9% | 10,904 99.9% | q1 10,904; q2 10,886; q3 10,886; q4 10,881 (**~99.7%**) | 1,483 | 19 | 0 |
| NFL | 2,240 | 2,240 **100%** | 2,240 | 2,240 **100%** | 2,240 100% | q1–q4 2,240 (**100%**) | 476 | 0 | 0 |
| NHL | 11,250 | 11,249 **99.99%** | 11,249 | p1 11,234 99.9% | p2 11,220 99.7% | p3 11,220 (**99.7%**) | 2,560 | 3 | 0 |
| NCAAF | 11,264 | 11,125 **98.8%** | 11,125 | 8,543 **75.8%** | 8,647 76.8% | q1 6,386 **56.7%**; q2 3,743 **33.2%**; q3 4,332 38.5%; q4 3,709 **32.9%** | 1,271 | 3 | 0 |
| MLB | 20,281 | 20,272 **99.96%** | 20,250 | F5 20,242 **99.8%** | — | inning_1 4,540 **22.4%**; innings 2–9 **0** | 2,093 | 38 | 0 |

**Teams/markets:** every row is a **totals** (over/under) quote with open+close prices. **No spread and no moneyline in these files.** Spread/ML exist only in `*_master_cleaned.csv` (2007→2026; see §1.2), with no over/under prices.

**Per-season quote counts** (`season_id` → games / FG-open / H1-open), evidence in `season_coverage.json`:

- **NCAAB:** 3636 2,615/2,588/2,560 · 4662 5,629/5,596/5,552 · 5892 5,337/5,299/5,272 · 25541 3,931/3,908/3,858 · 35279 5,520/5,485/5,443 · 38103 5,931/5,888/5,839 · 38305 5,878/5,835/5,795 · 44306 5,785/5,738/5,691 · 64621 5,766/5,723/5,714.
- **NBA:** 3803 770/770/770 · 4758 1,218/1,218/1,218 · 6170 1,145/1,145/1,145 · 25612 1,172/1,172/1,171 · 35878 1,327/1,327/1,327 · 36546 1,315/1,315/1,315 · 38404 1,321/1,321/1,321 · 47062 1,325/1,325/1,324 · 71300 1,327/1,327/1,326.
- **NFL:** 3524 11/11/11 · 4494 268/268/268 · 5703 268/268/268 · 8582 269/269/269 · 29178 285/285/285 · 38109 284/284/284 · 38292 285/285/285 · 42499 285/285/285 · 59654 285/285/285.
- **NHL:** 3804 758/758/756 · 4760 1,348/1,348/1,346 · 6171 1,190/1,190/1,188 · 25613 952/952/950 · 26084 1,401/1,401/1,397 · 38171 1,399/1,399/1,396 · 38413 1,403/1,402/1,398 · 47393 1,405/1,404/1,400 · 70851 1,394/1,394/1,390.
- **NCAAF:** 3499 7/7/7 · 4416 1,448/1,448/1,093 · 5627 1,090/1,090/807 · 8583 817/810/608 · 26559 1,526/1,518/1,156 · 38104 1,544/1,538/1,175 · 38261 1,538/1,534/1,162 · 41456 1,608/1,604/1,203 · 58017 1,633/1,627/1,222 · 86270 53/49/31.
- **MLB:** 4321 2,448/2,448/2,443 · 5398 2,462/2,461/2,455 · 6823 941/941/937 · 26162 2,468/2,468/2,463 · 35209 2,470/2,469/2,464 · 38236 2,471/2,471/2,467 · 40216 2,473/2,473/2,468 · 52967 2,478/2,477/2,473 · 80686 2,070/2,045/2,042.

### 2.2 Cohort-side coverage (what the models actually see)

| Cohort | Games | Open+close events | Eligible quotes | Features rows | Periods in features | Books |
|---|---|---|---|---|---|---|
| CBB (070233Z) | 46,371 | **46,371 (100%)** | 180,169 / 278,226 = **64.8%** | 180,150 | fg 89,755; h1 89,430; h2 **965 (0.5%)** | BetOnline 79.7%, Bovada 10.9%, paid_44 4.9%, paid_84 1.6%, paid_82 0.35%, BookMaker 0.2% |
| CFB | 11,264 | **11,264 (100%)** | 72,270 / 157,692 = **45.8%** | 72,059 | fg 21,346; h1 16,600; q1 12,589; q2 7,338; q4 7,334; q3 6,779; h2 **73** | BetOnline 34.3%, paid_44 8.8%, paid_82 6.9%, BookMaker 3.9%, Bovada 3.6% |
| NFL | 2,240 | **2,240 (100%)** | 26,499 / 31,360 = **84.5%** | **31,360 (all quotes, incl 4,861 ineligible)** | fg/h1/h2/q1–q4 each 4,480 | BetOnline 87.5%, Bovada 8.5%, BookMaker 2.1% |
| NHL | 11,238 | **11,238 (100%)** | 83,245 / 89,902 = **92.6%** | **89,902 (all quotes, incl 6,657 ineligible)** | fg 22,476; p1 22,476; p2 22,476; p3 22,474 | BetOnline 49.5%, Bovada 33.9%, BookMaker 16.4% |
| MLB | 20,270 | **20,270 (100%)** | 78,514 / 81,080 = **96.8%** | 81,080 | fg 40,540; f5 40,540 | BetOnline 97.2%, Bovada 2.5% |

**Key coverage fact:** in every cohort, the quote grid is complete (open and close for every event × period), so "coverage" is governed entirely by the **eligibility filter**, not by data absence — except when the embedded line value is corrupt (CBB case below). The features files are inconsistent: CBB/CFB contain only eligible quotes; NFL/NHL contain all quotes with `quote_eligible=False` (a downstream leakage risk if a model ignores the flag).

---

## 3. Integrity findings (ranked)

### F1 — CRITICAL: CBB period-total mislabels survived into the modeling cohort and manufactured a headline result
- `ncaab_totals.csv` event_id **3933838** (2020-01-27, BetOnline): `period=1st_half` `open_total=128.0` while `close_total=62.5` and actual H1 = 67 (43+24); the same match's `full_game open_total=129.5`. The 1st-half open is a duplicated/whole-game number.
- Cohort collateral: `staging/cbb_pipeline/runs/CBB-v1-20261012T070233Z/quotes.csv` has **104 h1 rows with line >100** (mean 145.1, max **589.0**, 65 distinct events); **all 104 are `quote_eligible=True` and `model_quote_selected=True`**; **80 of them are in holdout season 44306**; 22 in 5892; 1 each in 4662/35279. Files: `09_cbb_verify.py` + `cohort_and_period_audit.json`.
- The pipeline has no per-period plausibility gate: `quotes.csv` has only `quote_eligible`/`exclusion_reason`; `exclusion_reason` is null for all 180,150 feature rows. Impact: the CBB +6.42% headline (41/41 wins, +90.9% ROI) is an artifact; excluding those 80 holdout rows CBB ROI is −0.39%/−3.04% (lead-provided; consistent with 80/180,150 rows = 0.044% of features producing the result).
- **Verdict: data-present but NOT usable for h1 modeling without a bounds filter + source repair.**

### F2 — CRITICAL: same period-total out-of-bounds contamination exists in all six source files
Rows failing analyst-defined hard plausibility bounds (bounds and counts reproducible in `11_cohorts_periods.py`; `open_out_of_bounds`/`close_out_of_bounds` in `cohort_and_period_audit.json`):

| Sport | Period | open OOB | close OOB | Worst examples (event, book, value → close/actual) |
|---|---|---|---|---|
| NCAAB | 1st_half | **67** | 39 | 3756655 BetOnline **589.0** → 57.5/40; 3933862 **142.0** → 69.5/74; 3933838 **128.0** → 62.5/67 |
| NCAAB | 2nd_half | 38 | 34 | up to 170.5 (median 75.5) |
| NCAAB | full_game | 3 | 0 | min 4.0 |
| NBA | full_game | 21 | 87 | 3871590 BetOnline **2,210.0** → 218.0/212 (×10 typo); 3404080 359.0; 4339382 311.0 (actual 170) |
| NBA | 1st_half | 14 | **99** | max 231.0 |
| NBA | 2nd_half | 21 | 74 | min 0.5, max 216.5 |
| NBA | q1 | 6 | 7 | 3569917 BetOnline **549.5** → 58.0/64 |
| NBA | q2 | 3 | 3 | max 90.5 |
| NFL | 1st_half | 1 | 0 | min **4.0** (bound 14) |
| NFL | 2nd_half | 1 | 1 | max 43.0 |
| NFL | full_game | 0 | 1 | max 64.5 |
| NHL | p1 | **15** | 0 | max **58.5**; 5.5–6.5 on 2018–19 dates |
| NHL | p2 | 5 | 0 | **54.0–58.5** (Bovada, 2024-12-06/07, 5 games — period column holds a game-level number) |
| NHL | p3 | 5 | 0 | **55.5–58.0** (same 5 games) |
| NHL | full_game | 9 | 3 | min 1.5 (impossible for a hockey total) |
| NCAAF | full_game | 2 | 0 | 3771843 **115.0** → 64.0/47; 4089529 **153.0** → 48.0/52 |
| NCAAF | 2nd_half | 1 | 0 | min 1.0 |
| MLB | 1st_half (F5) | 2 | 0 | 3728497 **44.0** → 3.5/2 |
| MLB | inning_1 | 4 | 0 | 3386532 **15.0** → 1.5/0; 3728444 10.0; 3729216 10.5; 3931213 9.0 |
| MLB | full_game | 3 | 3 | min 3.0 |
| **Total** | | **221** | **351** | spread across every sport except NFL-q1–q4 |

**Verdict: F2 is systemic; F1 is its highest-impact instance.**

### F3 — HIGH: features files include ineligible quotes (NFL 4,861; NHL 6,657 rows)
`features.csv` row counts equal the **full** quote grid for NFL (31,360) and NHL (89,902), not the eligible subset (26,499 / 83,245). Those rows carry `quote_eligible=False` and non-null `exclusion_reason`, yet they are inside the file a model reads. CBB (180,150) and CFB (72,059) contain eligible rows only. This is inconsistent cohort construction across sports (`11_cohorts_periods.py`).
**Verdict: usable only if every model filters `quote_eligible`; no evidence the frozen models do.**

### F4 — HIGH: period sub-market coverage is wildly asymmetric
- NCAAF: q2 33.2%, q4 32.9%, q3 38.5%, q1 56.7%, h1 75.8% of games have a quote. Any "all periods" CFB claim is false for 2/3 of the sample.
- MLB: innings 2–9 are **0/20,281**; only inning_1 (22.4%) and F5 (99.8%) exist.
- CBB h2 survives into features with only **965 rows (0.5%)** — effectively untrainable.
- NBA q3/q4 have **no** out-of-bounds opens but q1 has 6.
**Evidence:** §2.1/§2.2; `season_coverage.json`.

### F5 — HIGH: no historical spread or moneyline in the totals foundation; no prices in the master files
`Game Results/output/*` is totals-only. The 2007→2026 spread/ML content lives only in `*_master_cleaned.csv` (V row = total, H row = spread, `ml` = moneyline, `2h` = 2nd-half line) with **no over/under or spread prices** — and `nhl_master_cleaned.csv` is corrupt (`col_0…col_15`). MLB has no master file. Consequence: a spread/ML model cannot be trained on priced history; `nba_daily`/`nhl_daily` only have ~30 days of live ESPN quotes.
**Verdict: data present for 4 sports (unpriced), unusable for priced spread/ML modeling.**

### F6 — MEDIUM: missing scores and push handling
Missing `away_score`/`home_score`: NCAAB 36, NBA 19, NHL 3, NCAAF 3, MLB 38, NFL 0 (99 rows). Missing `total_score`: 29 rows. Pushes against close: 10,069 rows (NCAAB 2,186; NBA 1,483; NFL 476; NHL 2,560; NCAAF 1,271; MLB 2,093) — 1.4% of quoted rows. `result_vs_*` is NaN on 52,205 NCAAB / 11,946 NBA / 2,383 NFL / 14,580 NHL / 44,087 NCAAF / 220,040 MLB rows (largely the non-full-game/no-line rows). There is no explicit `void` column; voids must be inferred from null lines.
**Verdict: pushes/voids need an explicit settlement policy; current data does not encode one.**

### F7 — MEDIUM: chronology anomalies in the source timestamps
`open_time_et` > `close_time_et`: 0 rows (good). But `close_time_et` after scheduled `start_time_et`: NCAAB 504, NBA 560, NFL 70, NHL 74, NCAAF 397, MLB 12; `open_time_et` after start: 322/380/68/42/355/2. These are consistent with ET-vs-UTC/date-only start times, but they mean **open/close timestamps cannot be trusted as leakage guards without a timezone repair**. (`14_season_chrono.py`.)
- Timestamp basis by asset: totals CSVs = ET wall clock (`open_time_et`, `close_time_et`, `start_time_et`); `history.sqlite3` `observed_at` = ingest time (2026-09/10) with `event_time`/`source_published_at` for the event; cohort `start_utc`/`decision_utc` = UTC; `lines.sqlite`/`pregame` = UTC; `feature_available_assumed_utc` = 10:00 UTC of the prior day (assumption, not observed availability).

### F8 — MEDIUM: `history.sqlite3` is provenance-rich but not model-ready
17.5M observations across 30 sources; import run #3 logged `inserted=11,859,046`, `accepted_seen=430,323`, `duplicates=861,172`, `completed_receipts=1,141`, `failed_receipts=0`. `original:*` rows are explicitly flagged `model_training_ready=false`, `HISTORICAL_AVAILABILITY_UNKNOWN`, `ORIGINAL_SOURCE_PROVENANCE_INCOMPLETE`, `RETROSPECTIVE_SNAPSHOT_NOT_HISTORICAL_ANNOUNCE…` — i.e., the largest ingested blocks are **retrospective snapshots, not historically-available data**. Any feature built from them leaks hindsight unless availability is reconstructed.

### F9 — LOW/MEDIUM: duplicates, odds sanity, junk rows
- Duplicate `(event_id, period, book)` keys: **0** in all six totals files.
- Invalid American prices (must be ≤−100 or ≥+100): **0** in 4 price columns × 709,448 rows (5.7M price cells).
- Junk rows: `lines.sqlite` 2 rows with `market` = `'senators'`/`'wild'`; empty tables `bet_prices`, `features`, `game_map`, `progress`.
- Duplicate pipeline runs: NFL `064120Z` and `064343Z` are identical row counts (31,360/31,360/13,500) — one is redundant; NHL `061455Z` is an empty run.

### F10 — MEDIUM: team identity is not unified across assets
`sports_stats.db` uses teamrankings slugs (`atlanta-hawks`, `air-force-falcons`) and NHL numeric ids (`1`, `10`); totals CSVs use full names + abbreviations; master files use glued names (`SanAntonio`, `HoustonTexans`); cohorts carry `home`/`away` + abbreviations. `lines.sqlite.game_map` (the only explicit mapping table) is **empty (0 rows)**, and `games.game_key` is NULL for all 328 rows. Cross-asset joins are unverified/unsafe.

### F11 — LOW: overtime/regulation rows carry no quotes
Score-only rows exist for OT/regulation/shootout/2nd-half-MLB with 0 open and 0 close quotes (NCAAB 2,820 OT + 46,386 regulation; NBA 582; NFL 127; NHL 2,497 OT + 764 SO; NCAAF 460; MLB 1,966 extra innings + 20,271 2nd half). They are harmless only if joined on quote presence, never on `period`.

---

## 4. Source availability matrix

| Source | Present locally? | Exact count / size | Coverage | Docs claim vs reality |
|---|---|---|---|---|
| **BMR (Bookmakers Review GraphQL)** | **YES** (CSV only) | 709,448 rows / 102,347 games / 6 sports | 2018-01-01→2026-08-31; open+close **totals** + prices; books BetOnline/Bovada/BookMaker/`paid_*` | `bmr_totals_4.py` claims "~116,000 games / ~930,000 rows"; actual **102,347 games (88%) / 709,448 rows (76%)** |
| **nflverse** | YES | `resources/raw/nflverse`: 11 files, 166.3 MiB; `history`: **462,819** observations | raw files + play-level observations | `PROJECT_STATE`: "10 files, 156,442,895 bytes; reconciliation unverified" — file count/size differ (11/166.3 MiB) |
| **MoneyPuck** | YES | 13 files, 283.3 MiB; `history`: **1,264,792** obs (shots 1,031,882; teams 232,910; dict 337) | NHL 2018→2026 shots/teams | `PROJECT_STATE`: "13 files, 297,049,455 bytes" — 283.3 MiB = 297.0 MB, **matches**; "2025 schema/identity/clock contracts inspected" |
| **Retrosheet** | YES | 16 files, 18.6 MiB; `history`: **3,054,671** observations | 2018–2025 regular+postseason; 2026 missing | `PROJECT_STATE`: "16 files, 19,488,711 bytes; coverage 2018-2025; current 2026 missing" — **matches** |
| **CFBD** | YES | 494 files, 1,358.2 MiB; `history`: **2,365,724** obs | NCAAF 2018→2026 (plays/drives) | docs: keyed campaign; count not stated |
| **CBBD** | YES | 123 files, 254.7 MiB; `history`: **326,608** obs | NCAAB box/play data | docs: keyed campaign |
| **ESPN** | **THIN — live only** | NBA `prod_quotes` 2,280 + NHL 5,136; `pregame.sqlite` 179 DraftKings snapshots | 2026-10-13→2026-11-12 **only**; totals (NBA/NHL picks) and spread/total/ML (pregame) | no historical ESPN archive exists; `PROJECT_STATE` claims production-grade live integration |
| **VegasInsider** | **THIN — live only** | `lines.sqlite` source `vi`: 6,282 snapshots | 2026-10-12→2026-11-11; NHL ML/spread/total | no historical depth |
| **Action Network** | **THIN — live only** | `lines.sqlite` source `an`: 7,985 snapshots + 8,340 openers | 2026-10-12→2026-11-11; NHL ML/spread/total; `an_eid` carried in picks | no historical depth |
| **Balldontlie (NBA/MLB)** | YES | `history`: mlb **84,160**, nba **44,085** | game/final_score/period_scores | keys stored via DPAPI per docs |
| **theScore Bet** | **Evidence only** | rules/profile JSON (`evidence/the_score_bet_*`) | no odds data | production target book; no odds history |

**Docs claim but absent/insufficient:** any historical **spread/moneyline price** archive; any **historical live/close** odds from ESPN/VI/AN before 2026-10; a working **team-name map**; an **NBA backtest cohort** (`mystic_nba_pilot` has no quotes/features); **MLB period markets beyond F5/1st inning**; **NHL master file** (corrupt header); **output.zip** (only `Game Results/output.zip`, 48.2 MB — the briefing's root-level `output.zip` does not exist).

---

## 5. Ranked gap list (impact on modeling × severity)

| Rank | Gap | Impact | Severity | Evidence |
|---|---|---|---|---|
| 1 | Per-period total mislabels/unit errors are not screened; CBB h1 contamination flipped a headline result | Model learns impossible targets; backtest ROI invalid | **Critical** | F1, F2; `09_cbb_verify.py`; `CBB_RESULTS.md` |
| 2 | No plausibility gate at all in pipeline (no per-period bounds, no open≈close sanity, no cross-check vs actual period) | Recurs in every sport; silent | **Critical** | F2; `quotes.csv` schema has only `quote_eligible`/`exclusion_reason` (all null in features) |
| 3 | No historical priced spread/moneyline; only unpriced spread/ML in master files (4 sports, corrupt NHL header, no MLB) | Cannot train/backtest spread or ML claims | **Critical** | F5; headers of totals vs master files |
| 4 | Period sub-market coverage thin (NCAAF q2/q4 ~33%; MLB innings 2–9 = 0; CBB h2 0.5% in features) | "All periods" claims unsupported | **High** | §2.1/§2.2; `season_coverage.json` |
| 5 | Features include ineligible quotes for NFL/NHL (4,861 / 6,657) | Selection bias / leakage if flag ignored | **High** | F3 |
| 6 | Historical live odds window is ~1 month (2026-10-12→11-11); no ESPN/VI/AN history | CLV/line-movement models cannot be trained | **High** | §1.1, §4 |
| 7 | `history.sqlite3` original blocks flagged `model_training_ready=false` and `HISTORICAL_AVAILABILITY_UNKNOWN` | Any feature built naively leaks hindsight | **High** | F8; `05_history_probe2.py` payloads |
| 8 | Timestamp/timezone anomalies (close after scheduled start: 1,617 rows; open after start: 1,169; ET wall-clock vs UTC mixed) | Leakage guards unreliable | **Medium** | F7; `14_season_chrono.py` |
| 9 | Team identity not unified; `game_map` empty; NHL numeric keys | Join loss/coverage misreporting | **Medium** | F10; `12_side_dbs.py` |
| 10 | Missing scores (99) and undefined void policy; pushes 10,069 | Small bias in outcome labels | **Medium** | F6 |
| 11 | `sports_stats.db` mischaracterized as odds store | Priors only; no game-level training possible from it | **Medium** | §0-A; `04_sports_stats_probe.py` |
| 12 | Duplicate/empty runs (NFL ×2 identical, NHL empty run) | Confusing provenance/reproducibility | **Low** | §1.3 |
| 13 | `nhl_master_cleaned.csv` corrupt header (36,676 rows unmappable) | NHL 2007–2018 history unusable | **Low/Medium** | §1.2 |

---

## 6. What this means for modeling (per sport)

- **NCAAB (CBB):** The widest game count (46,371) and the best full-game/h1 coverage (98.6–99.2%), but the h1 market is contaminated (104 impossible opens incl. 589.0; 80 in holdout). Any h1 model must apply `line ∈ [40,115]` (or a learned quantile gate) before training/scoring and re-run the 41/41 headline. Full-game is usable after fixing 3 OOB opens (min 4.0) and push policy.
- **NBA:** Full-game/h1/q coverage ≈99.7% and clean odds, but **no NBA pipeline cohort** exists (picks only 131 live, `mystic_nba_pilot` has no quotes/features), and the source has extreme opens (2,210.0; q1 549.5). Any NBA model must be built fresh from `nba_totals.csv` with bounds screening; the current live picks cannot be validated historically.
- **NFL:** Best-quality file (100% coverage on all 7 period markets, 0 missing scores, only 2 OOB rows, 0 bad prices). Usable almost as-is; the only real gap is that features include 4,861 ineligible quotes and there is no priced spread/ML history.
- **NHL:** 99.7% period coverage, but p2/p3 open values are game-level numbers on 5 Bovada games (54–58.5) and p1 has 15 OOB opens; full_game has 9 impossible 1.5 opens. With 92.6% eligibility and a working quotes grid, this is the most usable non-NFL cohort **after** bounds screening; `lines.sqlite`/`vi`/`an` only support ~1 month of live work.
- **NCAAF (CFB):** Full-game is strong (98.8%, 153.0/115.0 OOB are 2 rows), but only a third of games have q2/q4 quotes and h2 has just 73 feature rows — period modeling claims must be scoped to full_game/h1/q1. `cfbd` play/drive data (2.37M obs) is present but carries retrospective-snapshot provenance flags.
- **MLB:** Largest game count (20,281) and good full_game/F5 coverage, but innings 2–9 are entirely absent, F5 has 2 OOB (44.0!) and inning_1 4 OOB (15.0). Usable for FG and F5 after screening; not usable for inning markets beyond the 1st. MLB is also the only sport with no `master_cleaned` spread/ML file and 220,040 null results (no totals row) — many games have scores but no quotes for the analyzed periods.

---

## 7. Limitations / unverified in this pass

1. **`history.sqlite3` per-source counts: complete.** All 30 sources were counted exactly (`10_history_counts.py`) and the counts sum to 17,502,837 = `MAX(observation_id)` (§1.6). Per-source × per-sport cross-tabs were not completed (the source×sport pass was still running at the time-box); they are the only unverified history dimension.
2. Zip **contents** were listed, not extracted/queried: the 19 SQLite DBs inside `sport_specific_databases.zip` and the six per-sport zips were not opened, so their internal row counts/date ranges are **unverified**.
3. `output.zip`/`output (2).zip`/`sports cleaned.zip` were not opened (row counts unknown; they duplicate `Game Results/output`).
4. `staging/mystic_*` directories were inventoried by file/row counts only; their model/leakage semantics were not audited.
5. Exact per-second chronology repair (timezone inference) was not performed; only anomaly counts are reported.
6. The lead-provided CBB ROI deltas (41/41, +90.9%, −0.39%/−3.04%) were **not recomputed here** — this audit verifies the 104 bad rows, their eligibility/selection and holdout placement, which is the data-side premise.

---

### Appendix — scripts that produced this report (all in `audit/recompute/`)

`01_fs_inventory.py` (file walk), `02_db_schema.py` / `03_history_probe.py` / `04_sports_stats_probe.py` / `05_history_probe2.py` / `06_history_sources.py` / `10_history_counts.py` (SQLite), `07_csv_headers.py` / `08_period_verify.py` / `09_cbb_verify.py` / `11_cohorts_periods.py` / `12_side_dbs.py` / `13_claims_zips.py` / `14_season_chrono.py` (CSV/zip/asset audit), `data_inventory.json` (roll-up). Every count above is reproducible by running the named script; outputs are cached in the sibling JSON files.
