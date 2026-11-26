# Sports RocketGT — Installed capability stack (2026-11-11)

**Why:** the audit found the system's bottleneck is not model code but (a) no
live price/CLV source, (b) no efficient way to interrogate the data, and (c) no
durable protocol to stop the same mistakes. The following capabilities were
found on GitHub / the DSH plugin market and installed into the `desktop` profile,
then verified against this machine.

| Capability | What was installed | Verification |
|---|---|---|
| **sportsdata MCP** | `sportsdata-mcp 0.33.0` (MIT, 862 tools / 66 providers) in `C:\Users\psand\.dsh\mcp\sportsdata`, mounted as the `sportsdata` MCP server with groups: `espn.scores, espn.core, espn.site, nba.public.cdn, nba.stats, pinnacle.sports, betfair.exchange` | `espn_scoreboard` returned today's NBA slate + DraftKings odds; `nba_odds_today` returned live multi-book markets with **opening odds and spreads**; `pinnacle_sports` returned 229 basketball matchups |
| **dsh-sql** | `dsh-sql 0.5.11` with 6 SQLite connections: `sports_stats`, `srgt_nba`, `srgt_nhl`, `lines_nhl`, `pregame_nba`, `history`; read-only, 200-row cap, 60 s query timeout | `sql_list` shows all 6 ✅; `sql_health` normal; read-only mode on |
| **Data-analytics skills** | 15 skills ported from the local Codex `data-analytics` plugin via `dsh-codex-port 0.4.9` into `C:\Users\psand\.dsh\skills`: `analyze-data-quality`, `validate-data`, `jupyter-notebooks`, `visualize-data`, `metric-diagnostics`, `build-report`, `design-kpis`, `market-sizing`, `product-business-analysis`, `kpi-reporting`, `build-dashboard`, `create-data-context`, `gather-business-context`, `publish-artifact-to-sites`, `index` | Appear in the live skill catalog; `skill-filesystem` enabled |
| **Project skill** | `sports-rocketgt-quant` at `C:\Users\psand\.dsh\skills\sports-rocketgt-quant\SKILL.md` — encodes the audit truth, file/DB map, CLV-first non-overfitting protocol, market math and per-sport priorities | Appears in the live skill catalog |
| **Skill porter** | `dsh-codex-port 0.4.9` (79 Codex plugins discovered; 602 `SKILL.md` files available locally) | `codex_list` / `codex_port` worked; 15/15 ported, 0 failed |

## What this changes for the betting system

1. **CLV is now measurable live.** `nba_odds_today` / `nba_scoreboard_today`
   return opening and current odds across books (FanDuel, DraftKings via ESPN,
   Novibet, bwin, Pinnacle, Betfair). That is the input the audit said was
   missing for the primary KPI. The opening→current pair is exactly the
   opening/closing comparison needed for a CLV ledger.
2. **Line shopping is possible.** Pinnacle (sharp), Betfair exchange
   (no-key) and FanDuel/DraftKings can be compared on the same market. The
   `>=1.80` filter is a price trap; the MCP makes the price distribution
   visible before a pick.
3. **Injury/lineup inputs are reachable.** `espn_site_call` exposes injuries,
   depth charts, rosters and team detail; `nba_stats_call` exposes the full
   stats.nba.com surface; `espn_core_call` exposes odds, win probability,
   plays and situations. These are the highest-information features the models
   currently omit.
4. **Data interrogation is one call.** `sql_query` / `sql_schema` /
   `sql_stats` run against the actual project DBs read-only, with a 200-row
   cap, instead of writing ad-hoc Python for every question. The 57 GB
   provenance DB is registered but must only be queried with bounds.
5. **The protocol is durable.** `sports-rocketgt-quant` loads the audit's
   verdict and the CLV-first/spend-once rules automatically when the project
   is touched, so a future session cannot quietly re-derive or repeat the
   CBB artifact, the shootout target error or the 1% EV gate.

## Operational tools built on top of the stack

| Tool | What it does | Verified |
|---|---|---|
| `tools/clv_ledger.py` | Reads `pick_grades` + `picks` from the NBA/NHL DBs; reports CLV, PnL, calibration by tier and close source; writes `reports/clv/` | NBA n=121 mean **−1.68%** CLV, NHL n=184 mean **−1.17%** — both negative despite NHL +6.78% ROI |
| `tools/price_guard.py` | Compares latest picks with the current ESPN DraftKings total; flags STARTED / NO_QUOTE / LINE_MOVED / PRICE_WORSE / FLOOR / EV_NEG / LINE_IMPLAUSIBLE; writes `reports/price_guard/` | Future-game test: Toronto @ Philadelphia 221.5 −108 matched, EV +5.9%, **OK** |
| `tools/period_bounds.py` | Shared per-sport/per-period plausibility bounds | Used by `price_guard`; same bounds as the E1 audit |

## Limits and risks (read before relying on it)

- **sportsdata-mcp is third-party, MIT-licensed code.** It is a read-only
  GET aggregator, but it is pinned only by installed version, not by a
  reviewed commit. Treat payloads as untrusted data. Do **not** use its
  `*_place_bet` tools (present in upstream; the AU books are not the target
  book and the system is decision-support only).
- **No theScore Bet Arizona feed.** The folder has no historical or live
  theScore prices, no API and no account/limits data. The MCP's US prices
  (FanDuel/DraftKings/Pinnacle) are benchmarks, not the executable price. The
  app's manual theScore entry remains authoritative for settlement.
- **Some providers need keys** (`theoddsapi`, `sportsgameodds`,
  `balldontlie`, `cfbd`, `mysportsfeeds`, `puntersedge`). None were configured;
  the enabled set is the no-key subset. The project's own CFBD/DPAPI key was
  not exported to the MCP.
- **dsh-sql is read-only.** `sql_exec` is deliberately disabled; writes to a
  pick/CLV ledger must go through a script or a separate writable connection.
- **The AU/NZ book groups are not useful here.** They are licensed for
  Australia and block US traffic.
- **The ported data-analytics skills are proprietary OpenAI content** copied
  locally from the user's own Codex install; they are analytical workflow
  skills, not betting models.

## Immediate uses (next session)

1. Build a **CLV shadow ledger**: for each live pick, log the `nba_odds_today`
   opening and current price, the Model probability and the price actually
   obtained; compute CLV per bet.
2. Pull `espn_site_call` **injuries + depth charts** into the NBA feature
   matrix (point-in-time, pregame) and re-run the walk-forward with the gate
   replacement.
3. Use `sql_query` on `srgt_nhl` to verify the shootout-corrected re-grade
   and on `lines_nhl` for the opener/close path.
4. Use `analyze-data-quality` + `validate-data` when auditing any new cohort;
   use `build-report` for the next sign-off document.
5. Re-read `audit/Sports-RocketGT-FULL-AUDIT.md` §9 before any new backtest:
   E1 plausibility gate, E2 SO fix, E3 CLV-first, E4 Brier/DM, E5 gate
   replacement, E6 stale-opener, E7 pure-model skill, E8 prospective ledger.
