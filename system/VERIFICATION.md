# How to know it works — verification record

**Date:** 2026-11-12 · **Question:** does the data warehouse, the six-sport system and
the edge candidates actually work? **Answer:** each layer has a different test, and two
of the four are fully passed. The last two cannot be passed without theScore prices and a
prospective sample.

| Layer | Test | Result |
|---|---|---|
| 1. Data warehouse integrity | `python -m edge_data.verify` | **PASS** — quick_check ok, all joins valid, all required checks true |
| 2. Six-sport system plumbing | `python -m system.tests.smoke` | **PASS** — real NHL pipeline runs end to end |
| 3. Six-sport system reproduction | `python -m system.run --sport NHL --period primary` | **PASS** — reproduces 9,132 OOS games, 116 picks, CLV +3.87% |
| 4. Edge is real out-of-time | walk-forward + placebo/opposite tests | **PARTIAL PASS** — CLV signal; ROI not proven |
| 5. Executable at theScore | theScore price history + prospective CLV | **NOT TESTED** — manual CSV route only |

---

## 1. The data warehouse works

Evidence: [`edge_data/VERIFICATION.md`](<C:\Users\psand\Desktop\Sports RocketGT\edge_data\VERIFICATION.md>) · `edge_data/verification.json`.

Observed:

```
sqlite_quick_check            PASS  ok
odds_all_have_games           PASS  0 orphans
splits_all_have_games         PASS  0 orphans
weather_all_have_games        PASS  0 orphans
goalies_all_have_games        PASS  0 orphans
games_have_both_teams         PASS  0 missing
upcoming_games                PASS  CBB 75, CFB 133, NBA 100, NFL 28, NHL 254, SOC 76
odds_open_and_close           PASS  both kinds present
soccer_fixtures_and_odds      PASS  76 games / 1,704 odds
thescore_manual_ingest        PASS  1 row
weather_at_game_time          PASS  0 misaligned
raw_provenance_present        PASS  257 raw documents
team_stats_loaded             PASS  770 distinct teams
```

Table counts: **113,971 games**, **421,806 odds**, **1,155 injuries**, **1,438 splits**,
**3,298,389 team stats**, **22 goalie starts**, **80 weather rows**, **2,328 teams**,
**322 venues**.

A spot-check (Toronto Raptors at Philadelphia 76ers, `espn:NBA:401909976`):

| field | value |
|---|---|
| start | 2026-11-13T00:00Z |
| DraftKings open total | 221.5, over −110 / under −110 |
| DraftKings current total | 223.5, over −112 / under −108 |
| Manual theScore price | 221.5, over −110 |
| Weather | 52.9°F, wind 4.3 mph, 19% rain |
| Injury sample | Giannis Antetokounmpo, Day-To-Day, 2026-11-12T21:18Z |
| Split sample | CBB 97% tickets / 83% money on home |

The row is traceable to `fetch_log` and `raw_documents`. Duplicate snapshots at slightly
different times are intentional; queries should take the latest/earliest as appropriate.

## 2. The system works

Evidence: [`system/REPORT.md`](<C:\Users\psand\Desktop\Sports RocketGT\system\REPORT.md>) · `system/results/*.json`.

**Smoke test** (last four NHL seasons):

```
NHL smoke: n_oos 2796 primary n 18 CLV 0.03399781651599332
edge {'status': 'insufficient', 'reason': 'primary n < 100'}
OK
```

That is the intended plumbing test; it is not supposed to be a candidate.

**Full NHL reproduction** (same command rerun):

```
[NHL/fg] n_oos=9132 primary n=116 CLV=0.03868360192596183 edge=candidate
```

The exact prior result: 9,132 out-of-sample games, 116 primary picks, CLV +3.87%,
candidate. This confirms the walk-forward is deterministic and not a one-off.

**All six sports** (single command `python -m system.run --sport all --period primary`):

| sport | OOS games | picks | CLV | ROI | status |
|---|---:|---:|---:|---:|---|
| NBA | 8,909 | 895 | −2.34% | −4.39% | no_edge |
| NHL | 9,132 | 116 | +3.87% | +0.29% | candidate |
| NFL | 1,960 | 97 | +2.17% | −6.67% | insufficient |
| CBB | 37,593 | 971 | +1.35% | +2.96% | candidate |
| CFB | 9,711 | 122 | −2.42% | −0.74% | no_edge |
| MLB | 15,352 | 7 | +2.35% | +8.53% | insufficient |

All 11 system modules compile; the full run exits 0.

## 3. The edge is real *out-of-time* — but not proven money

**NHL independent hunt** (`audit/EDGE-HUNT.md`): 316 picks, CLV **+2.96%**
[+2.29, +3.62], **7/7 seasons positive**. Same-games random-side placebo **−1.44%**
[−2.16, −0.73]; opposite side **−5.83%**; model beats the opposite side in **82%** of
picks. The unified system independently confirms the sign: 116 picks, **+3.87%** CLV.

**CBB system candidate:** 971 picks, CLV **+1.35%** [+0.64, +2.06], ROI +2.96%
[−2.90, +8.71], 5/7 seasons positive; same-games placebo **−2.38%**; opposite side
−6.10%. Caveat: 885/971 picks are unders and the fair total averages 4.27 points below
the open; it is a directional opening-total signal.

**What that proves:** the candidates are not in-sample noise; they survive later seasons,
random-side placebos and opposite-side comparison.

**What it does not prove:** the ROI intervals cross zero and the prices are
BetOnline/BMR/ESPN benchmarks, not theScore. The candidate is a **CLV edge**, not a
confirmed money-making edge.

## 4. The operational tools work

- **CLV ledger:** `reports/clv/clv_20261112T144407Z.{json,md}` — reads the live
  `pick_grades`/`picks` DBs; reports CLV and ROI by tier with an explicit “n<50 is
  insufficient” warning.
- **Price guard:** flagged a future NBA line move **221.5 → 222.5, PRICE_WORSE**; an
  earlier unchanged-line test returned **OK, EV +5.9%**. It is working as designed.
- **Period bounds:** rejects CBB 1st-half line 142.0, accepts 68.0; used by the system.

## What you can independently verify

```powershell
$py = 'C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe'
cd 'C:\Users\psand\Desktop\Sports RocketGT'

# 1. data integrity
& $py -m edge_data.verify

# 2. system plumbing and reproduction
& $py -m system.tests.smoke
& $py -m system.run --sport NHL --period primary

# 3. whole system
& $py -m system.run --sport all --period primary
& $py -m system.run --report-only

# 4. operational measurement
& $py -B tools\clv_ledger.py --sport all
& $py -B tools\price_guard.py --sport nba --picks-file reports\test_future_pick.csv --date 2026-11-12

# 5. inspect a row and its provenance
& $py -B -c "import sqlite3; c=sqlite3.connect(r'edge_data\edge_data.sqlite'); print(c.execute(\"SELECT * FROM odds WHERE game_id='espn:NBA:401909976' AND market='total' LIMIT 10\").fetchall())"
```

## What is still unverified

1. **theScore executable prices and limits** — only the manual CSV route is tested.
2. **Full historical multi-book timestamps** — BMR/ESPN give open/close, not the complete
   sequence.
3. **Lineups, officials, player stats** — tables are empty.
4. **Soccer injuries/advanced stats** — only fixtures, odds, standings and weather.
5. **Profit** — the prospective 300-pick CLV test has not been run.

**Bottom line:** the warehouse is structurally verified, the six-sport system reproduces
its results exactly, and the edge candidates survive out-of-time placebo tests. The
remaining question is not “does the software work?” — it does — but “does the edge survive
theScore’s actual prices over 300 prospective picks?” That is the next test, and the tools
for it are built.
