# Sports RocketGT — edge-data warehouse

A normalized SQLite warehouse for the information needed to find and confirm a betting
edge across **NBA, NHL, NFL, MLB, CBB, CFB and soccer** (Premier League, La Liga, Serie A,
Bundesliga, Ligue 1, Champions League, MLS).

**Database:** `edge_data/edge_data.sqlite` (WAL, provenance-first).
**Information requirements:** [`DATA-NEEDS.md`](DATA-NEEDS.md).
**Coverage snapshot:** [`COVERAGE.md`](COVERAGE.md) · **Queries:** [`queries.sql`](queries.sql).

## Quick start

```powershell
$py = 'C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe'
cd 'C:\Users\psand\Desktop\Sports RocketGT'

# initialize and load the retained history + live NHL/NBA DBs
& $py -m edge_data.collect --init --local

# ESPN: fixtures, teams, DraftKings open/close odds, injuries, lineups, officials
& $py -m edge_data.collect --espn --days 14 --summary-days 2

# official MLB schedule/probable pitchers/lineups/weather/officials
& $py -m edge_data.collect --mlb --days 7

# NHL schedule
& $py -m edge_data.collect --nhl --days 7

# weather for upcoming games with venue coordinates
& $py -m edge_data.collect --weather --days 7

# NHL starting goalies, public splits, soccer standings
& $py -m edge_data.collect --goalies --splits --standings

# manually supplied theScore Bet Arizona prices
& $py -m edge_data.collect --thescore edge_data\manual\thescore_prices_template.csv

# The Odds API historical replay (30 days, 3 regions, totals, 1 snapshot/day)
& $py -m edge_data.odds_api --days 30 --sports all
```

## Tables

| Table | Contents |
|---|---|
| `sources`, `fetch_log`, `raw_documents` | provenance: every URL, status, hash, raw body |
| `leagues`, `teams`, `venues` | registry |
| `games` | fixture/result, start UTC, teams, venue, status, scores |
| `odds` | book, market (`total`/`spread`/`moneyline`), side, line, price, snapshot, open/close |
| `injuries` | player, team, status, description, report time |
| `lineups` | game, team, player, position, starter, confirmation time |
| `goalie_starts` | starting goalie (when a source is added) |
| `weather` | forecast at game time: temp F, wind mph, precip probability, condition |
| `officials` | referee/umpire role and name |
| `splits` | bets % and money % by market/side |
| `team_stats`, `player_stats` | sport-specific stat values |

## Current coverage (2026-11-12)

- **115,749 games**, **760,832 odds rows**, **3,072 teams**, **322 venues**.
- **Historical totals:** 101,772 BMR games / 407,088 odds rows (open/close, mostly
  BetOnline/Bovada), all six US sports.
- **ESPN:** current fixtures and DraftKings open/close totals, spreads and moneylines;
  NBA/NHL/NFL/MLB/CFB injuries; soccer fixtures and current odds from `pickcenter`.
- **Soccer:** 76 fixtures across EPL, La Liga, Serie A, Bundesliga, Ligue 1, UCL and MLS;
  568 moneyline + 568 spread + 568 total odds rows; standings stats.
- **NHL:** 22,687 games, 11,249 odds-history rows, 22 DailyFaceoff starting goalies,
  704 local splits.
- **Splits:** 1,438 rows — Action Network NBA/NFL/NHL/CBB/CFB/SOC plus NHL local.
- **Team stats:** 3,298,389 rows from `sports_stats` (all six US sports) + soccer
  standings.
- **Weather:** 80 Open-Meteo forecasts at game time.
- **Provenance:** 950 fetch calls, 647 raw documents, full URL/status/hash log.
- **The Odds API replay:** 390 historical snapshots, 1,760 unique games, **302,472 odds
  rows**; 5,954 `espnbet` (theScore) rows across US sports; Pinnacle present everywhere;
  **soccer has no theScore rows** in the API feed. Remaining credits: **7,849**.
- **Still zero:** lineups, officials, player stats; see `COVERAGE.md` for the gap list.

## Important limits

- **theScore US prices are now in the warehouse** through The Odds API’s `espnbet` key.
  Soccer is the exception: the API’s soccer feed has no `espnbet`, so soccer execution
  must be captured manually in the app.
- Historical multi-book **timestamps** now include 30 days of one T-12h-approximate
  snapshot per sport per day. It is not the full intraday sequence, and it is not a
  closing line; results/close still need a separate join.
- Public splits are now cross-sport via Action Network (1,438 rows), but coverage is
  limited to games whose team/date match and whose page carries splits.
- **Lineups and officials are still empty.** ESPN summaries do not return rosters or
  officials for future games; MLB StatsAPI is out of season. Collect closer to game time
  or add league assignment pages.
- NHL confirmed goalie starters: DailyFaceoff names are present, but the JSON does not
  expose a confirmed flag; treat them as projected.
- Soccer injuries/team news and advanced stats are not yet loaded; current soccer
  coverage is fixtures, odds, standings and weather.
- Every row carries `source`/`raw_id` where applicable; do not use a row without
  checking its provenance.

## Design rules

1. **Point-in-time only.** A pre-game feature must have `report_at`/`snapshot_at` before
   the game; post-game injury reports and closing lines are not features.
2. **No fabricated prices.** Missing prices are left null; they are not imputed.
3. **One source per row, with provenance.** `fetch_log` and `raw_documents` preserve the
   exact response for audits.
4. **Settlement-aware.** NHL shootout and period rules are handled by the system layer;
   this warehouse stores the raw result and market line.
