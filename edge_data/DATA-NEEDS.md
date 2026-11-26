# What information is needed to find an edge

An edge is not a model output; it is a **price the market will move away from**, plus the
information that makes the move predictable and the price executable. The hierarchy below
is ordered by how much each item can change the answer.

## Tier 1 — edge-critical (without these, no edge can be confirmed)

| # | Information | Why it matters | Current status |
|---:|---|---|---|
| 1 | **Executable theScore Bet Arizona price** (market, period, line, American odds, limit, timestamp) | The edge must be bet at a real price. A BMR/BetOnline opener is not theScore's price. | **Missing.** No account/API. Need a manual export, app/account history, or a public theScore odds route; no auth bypass. |
| 2 | **Timestamped multi-book odds, open → close**, with book, limit, and both sides | Separates a stale opener from a real information edge; measures CLV against the close. | **Partial.** BMR has historical open/close totals (mostly BetOnline/Bovada) in `edge_data`; ESPN gives current DraftKings open/close for upcoming games; Pinnacle/Betfair are live via MCP but not historical. Full book-by-book timestamps are still missing. |
| 3 | **Injury / availability / lineup / starting-goalie / QB / pitcher** with report time and confirmation | The main information that moves totals and periods; must be point-in-time, not post-game. | **Partial.** ESPN injuries for NBA/NHL (and likely NFL/MLB/CBB/CFB); ESPN summary rosters for lineups; MLB probable pitchers from StatsAPI. NHL confirmed goalie starters and soccer team news still need a dedicated source. |
| 4 | **Weather** (temp, wind, precipitation, roof) at venue and forecast time | Outdoor totals (MLB, NFL, CFB, soccer) move on wind/rain; domes neutralize it. | **Acquiring** from Open-Meteo for venue coordinates; historical weather cache also exists in the project. |
| 5 | **Officials** (referee/umpire crew) | NBA/NFL/NHL/MLB totals have official-level effects; soccer referee style affects cards/goals. | **Partial.** ESPN summary `gameInfo.officials`; MLB StatsAPI officials. Coverage depends on the summary being published. |
| 6 | **Public betting splits / money** (tickets vs handle) | Explains why openers are shaded and whether the move is public or sharp. | **Partial.** `lines_nhl.splits` (704 rows) for NHL; no comparable table for other sports. Action Network/VegasInsider are the likely sources (paid/blocked). |
| 7 | **Schedule, rest, travel, back-to-backs, altitude** | Rest/travel are legitimate pre-open features; they are already mostly in the retained data. | **Have.** BMR dates/teams; can enrich with venue coordinates and travel distance. |
| 8 | **Settlement contract and exact period rules** (OT, shootout, extra innings, pushes) | A CLV/ROI test with the wrong settlement is invalid; this audit already corrected NHL shootouts and CBB period lines. | **Have.** Documented in the audit; period gates and shootout correction are in `system/` and `tools/period_bounds.py`. |

## Tier 2 — model features that can create an edge

| Information | Sports | Status |
|---|---|---|
| Team pace/efficiency, offensive/defensive ratings | NBA, CBB, CFB, NFL | Partial: `sports_stats.db` team-season values (3.3M rows), BMR results. |
| Starting goalie and goalie quality (GSAx) | NHL | Raw MoneyPuck data is in `resources/raw`; needs normalization. |
| Probable/confirmed pitcher, bullpen usage, park factors | MLB | StatsAPI probable pitchers; Retrosheet/park data on disk; Statcast not yet loaded. |
| QB starter/backup, offensive line, pace | NFL | Depth charts/injuries via ESPN; nflverse on disk. |
| xG, shots, set pieces, cards, referee style | Soccer | ESPN standings/fixtures; FBref/Understat via `soccerdata` or scraping needed. |
| Player usage/availability (minutes, starters) | NBA, NHL, soccer | ESPN rosters/injuries; NBA availability feed on disk needs locating. |
| Referee/umpire tendencies | NBA, NFL, NHL, MLB | Assignments acquired; historical tendency tables still needed. |
| Travel distance, time zones, altitude | All | Can be computed from venue coordinates. |

## Tier 3 — confirmation and live edge

- **Closing-line consensus** from multiple sharp books and an exchange, timestamped.
- **Live/in-play prices** (theScore, Pinnacle, Betfair) for steam and live edges.
- **Account limits and bet acceptance** for the actual theScore markets.
- **Props and alternate markets** (player totals, team totals, halves/quarters) where retail books are less efficient.
- **A prospective ledger** that records the exact price/time and computes CLV. Tools already built: `tools/clv_ledger.py`, `tools/price_guard.py`.

## Soccer scope

The user asked for soccer **main teams most likely to play**. The warehouse covers:

- **Premier League (eng.1)**
- **La Liga (esp.1)**
- **Serie A (ita.1)**
- **Bundesliga (ger.1)**
- **Ligue 1 (fra.1)**
- **UEFA Champions League (uefa.champions)**
- **MLS (usa.1)**

This includes every current participant in those competitions, not a hand-picked club list;
the major clubs are all present. Additional leagues (Eredivisie, Primeira Liga, Europa
League) can be added by extending `edge_data/espn.py:LEAGUES`.

## Current warehouse (2026-11-12)

`edge_data/edge_data.sqlite` now contains:

| Asset | Rows / coverage |
|---|---:|
| Games | 115,749 (CBB 46,068; NHL 22,687; MLB 20,248; CFB 11,258; NBA 11,017; NFL 2,268; SOC 76) |
| Upcoming games | 600 (NHL 188; CFB 133; NBA 100; SOC 76; CBB 75; NFL 28) |
| Odds | 724,278 (BMR historical totals; ESPN open/close; soccer totals/spreads/moneylines; NHL history) |
| Injuries | 1,155 (NFL 800; MLB 148; NHL 104; NBA 100; CFB 3) |
| Public splits | 1,438 (Action Network + NHL local) |
| Team stats | 3,298,389 (sports_stats all six US sports + soccer standings) |
| NHL starting goalies | 22 (DailyFaceoff, projected) |
| Weather | 80 Open-Meteo forecasts |
| Lineups / officials / player stats | 0 — still open gaps |
| theScore executable prices | Manual CSV route only |

This is enough to start **point-in-time feature work** (odds, injuries, splits, weather,
team form, goalies) and to measure **line movement**, but not yet enough to prove an
executable edge at theScore.

## What still has to be supplied by the user or a paid source

1. **theScore executable prices/limits** — account export or screen/manual entry; no
   account access is assumed or bypassed.
2. **Historical multi-book timestamped odds** beyond BMR/ESPN — paid feed (Odds API,
   OddsJam, Sports Insights) or licensed exchange history.
3. **Public betting splits for all sports** — Action Network/VegasInsider/Covers; likely
   paid or blocked, and terms must be respected.
4. **Confirmed NHL goalie starters and soccer team news** — a dedicated beat/lineup source
   (DailyFaceoff/LeftWingLock, official club feeds) or manual confirmation.

Without items 1–2 the system can still find **CLV candidates** (as it did for NHL and CBB),
but it cannot prove they are **executable money-making edges** at theScore.
