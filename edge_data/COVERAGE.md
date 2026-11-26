# Edge-data coverage — 2026-11-12

**Database:** `edge_data/edge_data.sqlite` (SQLite/WAL, ~906 MB at this checkpoint).
**Sources:** BMR historical totals, ESPN public API, MLB StatsAPI, NHL API, DailyFaceoff,
Action Network public splits, Open-Meteo, and the project's live NHL/NBA DBs.

## Table counts

| Table | Rows | What it holds |
|---|---:|---|
| `games` | 115,749 | historical + upcoming fixtures/results |
| `odds` | 760,832 | totals/spreads/moneylines, open/close, multi-book |
| `teams` | 3,072 | team registry across sources |
| `venues` | 322 | venue name/city/country, geocoded coordinates |
| `injuries` | 1,155 | ESPN injury reports (NBA/NHL/NFL/MLB/CFB) |
| `goalie_starts` | 22 | DailyFaceoff NHL starting goalies |
| `splits` | 1,438 | public bets%/money% (Action Network + NHL local) |
| `weather` | 80 | Open-Meteo forecast at game time |
| `team_stats` | 3,298,389 | team-season stats (sports_stats DB) + soccer standings |
| `lineups` | 0 | gap: pregame lineups not returned for future games |
| `officials` | 0 | gap: pregame officials not returned for future games |
| `player_stats` | 0 | gap: not yet loaded |

## Games by sport

| Sport | Games | Upcoming (from 2026-11-12) |
|---|---:|---:|
| CBB | 46,068 | 75 |
| NHL | 22,687 | 188 |
| MLB | 20,248 | 0 (offseason) |
| CFB | 11,258 | 133 |
| NBA | 11,017 | 100 |
| NFL | 2,268 | 28 |
| SOC | 76 | 76 |
| **Total** | **115,749** | **600** |

## Odds

- **Historical totals:** 407,088 BMR rows (mostly BetOnline/Bovada, open + close) across
  all six US sports.
- **Current US odds:** DraftKings totals, spreads and moneylines from ESPN, including
  **open and close** where ESPN supplies both.
- **NHL:** 11,249 `srgt_nhl.odds_history` rows plus ESPN.
- **Soccer:** 568 moneyline + 568 spread + 568 total rows for 76 upcoming fixtures
  (DraftKings via ESPN summary/pickcenter).
- **theScore Bet Arizona:** **not present**; use the manual CSV template.

## Information coverage

| Need | Status |
|---|---|
| Executable theScore price | **Missing** — manual CSV route at `edge_data/manual/thescore_prices_template.csv` |
| Multi-book open/close | **Partial** — BMR historical + ESPN current; full book-by-book timestamps still missing |
| Injuries | **Partial** — 1,155 ESPN rows; soccer injuries absent |
| Lineups | **Missing** — ESPN summaries do not return rosters for future games |
| NHL starting goalies | **22** from DailyFaceoff; confirmed flag not exposed |
| Weather | **80** Open-Meteo forecasts; more can be collected |
| Officials | **Missing** — no pregame source yet |
| Public splits | **1,438** — Action Network NBA/NFL/NHL/CBB/CFB/SOC + NHL local |
| Team form/stats | **3,298,389** rows; soccer has standings only |
| Schedule/rest/travel | **Have** (fixtures + venues; travel can be computed) |
| Settlement rules | **Have** (audit + system) |

## Known gaps and how to close them

1. **theScore executable prices/limits** — fill the manual CSV from the app/account
   export; or use a licensed third-party theScore odds API. No auth bypass is used.
2. **Historical timestamped multi-book odds** — BMR/ESPN give open/close; a paid feed
   (The Odds API, OddsJam, Sports Insights) or exchange history is needed for the full
   sequence.
3. **Lineups/officials** — pregame sources are not returning data this far out; collect
   closer to game time or scrape official league assignment pages.
4. **NHL confirmed goalie starters** — DailyFaceoff names are present; confirmation is
   not exposed in the JSON; parse the visible "Confirmed" label or add LeftWingLock.
5. **Soccer injuries/team news** — ESPN injuries is empty for EPL; add a dedicated
   team-news/lineup source.
6. **Advanced soccer stats** — current coverage is ESPN standings only; add FBref/Understat
   (`soccerdata`) for xG, shots, possession, etc.
7. **Player stats/usage** — not loaded; add per-sport player stat feeds if the models need
   usage/minutes/goalie workloads.
