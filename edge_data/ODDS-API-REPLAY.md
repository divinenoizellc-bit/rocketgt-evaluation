# The Odds API historical replay — 2026-11-12

**Purpose:** add timestamped, multi-book, executable-venue odds to the warehouse and
validate the market layer before any shadow picks.

## Credit accounting

| Item | Credits |
|---|---:|
| Starting balance | 20,000 |
| Key validation (current NHL + historical NHL) | 31 |
| One-day all-sports dry run | 390 |
| 30-day all-sports replay (390 requests) | 11,730 |
| **Remaining** | **7,849** |

The replay stayed above the 2,000-credit floor. The remaining balance is reserved for
forward/live collection and the next validation calls.

## What was collected

- **390 historical snapshots** — one per sport per day, 30 days, 3 regions
  (`us,us2,eu`), `totals` only, American odds.
- **1,760 unique games**, **302,472 total-odds rows**.
- **5,954 theScore (`espnbet`) rows** across US sports.
- **0 theScore soccer rows** — the API’s soccer feed does not include `espnbet`;
  soccer execution is manual in the theScore app.
- **Pinnacle** present for every sport, including soccer.

| Sport | Games | Odds rows |
|---|---:|---:|
| Soccer (7 competitions) | 462 | 130,034 |
| CFB | 312 | 76,418 |
| NFL | 84 | 36,810 |
| NBA | 190 | 23,514 |
| CBB | 495 | 23,006 |
| NHL | 204 | 11,720 |
| MLB | 13 | 970 |

Books include `betparx`, `betrivers`, `ballybet`, `unibet_nl`, `onexbet`, `pinnacle`,
`bovada`, `marathonbet`, `betmgm`, `gtbets`, `betonlineag`, `lowvig`, `espnbet`, and more.

## Method and caveats

- **Snapshot time is an approximation:** one snapshot per sport per day at the sport’s
  fixed UTC hour (12:00 for NHL/NBA/CBB/CFB; 06:00 for NFL/MLB/soccer). It is not exactly
  T-12h for every game. The response’s actual timestamp is stored.
- **No closing line in this replay.** It is a T-12h market-state snapshot. Closing lines
  and results must be joined from BMR/ESPN or fetched separately before CLV is calculated.
- **Soccer has no theScore API coverage.** Manual app capture is required for executable
  soccer prices.
- **Raw provenance:** every response is stored in `raw_documents`; 950 fetch-log rows now
  include the replay calls.
- **No picks were generated.** This is market data only; the model/backtest still needs
  to join results and close.

## Next step

1. Fetch results and closing lines for these 30 days (BMR/ESPN, free).
2. Join by team/date to the `the_odds_api` games.
3. Compute T-12h CLV against the close and compare theScore to Pinnacle/no-vig.
4. Only then generate shadow picks.

## Files

- `edge_data/odds_api.py` — replay collector
- `edge_data/ODDS-API-REPLAY.json` — per-sport/day counts and credits
- `edge_data/ODDS-API-CHECK.json` — key/coverage validation
- `edge_data/ODDS-API-DRYRUN.json` — one-day all-sports dry run
- `edge_data/raw/odds_api_replay/` — raw responses
- `edge_data/edge_data.sqlite` — normalized `the_odds_api` games/odds


## Results and closing-line join

- **1,344 / 1,760** Odds API games matched to ESPN events.
- **2,606 closing total rows** stored from ESPN/DraftKings summaries.
- **2,039 officials** stored from the same summaries.
- Matched by sport: SOC 452, CFB 312, NHL 204, NBA 190, CBB 89, NFL 84, MLB 13.
- CBB matching is weak (89/495) because team-name variants differ; soccer has results/close
  but no theScore execution rows.
- Market-layer result: no positive CLV at meaningful n; NHL 56 +EV bets, CLV -1.53%
  [-2.36, -0.53], ROI -7.09%. See `REPLAY-MARKET-CLV.md`.


## Model replay

Applied the NHL and CBB production movement models to the T-12h theScore lines:
**24 picks**, NHL 13 CLV -2.21% [-3.79, -0.09], CBB 11 CLV -2.47% [-4.56, +1.96].
No positive evidence at T-12h; the opener is earlier. See `MODEL-REPLAY.md`.


## Opener replay and data-quality correction

A 30-day true-opener pass for NHL and CBB (00:00 UTC, 60 requests, 1,800 credits) added
49,032 raw opener rows. The API returned some snapshots **after game start**, which mixed
live lines with pregame lines. We deleted **15,084 post-start rows**, added an ingestion
guard and an earliest-pregame selection, and re-ran every analysis.

Corrected results:

- **CBB opener:** 30 +EV bets, CLV **+5.19%** [+3.07, +6.84], ROI **+14.74%**
  [-1.87, +37.36]; the only positive signal. Needs manual theScore app verification.
- **NHL opener:** 47 +EV bets, CLV **-1.40%** [-2.03, -0.53]; no edge.
- **Model replay:** CBB 16 picks CLV -4.53%; NHL 8 picks CLV -1.25%; no model edge.

See `OPENER-FINDINGS.md` for the go/no-go. Remaining credits: **6,049**.
