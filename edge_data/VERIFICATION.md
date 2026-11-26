# Edge-data warehouse verification

Database: `C:\Users\psand\Desktop\Sports RocketGT\edge_data\edge_data.sqlite`

**All required checks pass: True**

| check | ok | detail |
|---|---|---|
| sqlite_quick_check | PASS | ok |
| tables_present | PASS | {'meta': 0, 'sources': 10, 'fetch_log': 1706, 'raw_documents': 707, 'leagues': 47, 'teams': 3072, 'venues': 322, 'games': 115749, 'odds': 760832, 'injuries': 1155, 'lineups': 0, 'goalie_starts': 22, 'weather': 80, 'officials': 2039, 'splits': 1438, 'team_stats': 3298389, 'player_stats': 0, 'game_map': 1344} |
| odds_all_have_games | PASS | 0 |
| splits_all_have_games | PASS | 0 |
| weather_all_have_games | PASS | 0 |
| goalies_all_have_games | PASS | 0 |
| games_have_both_teams | PASS | 0 |
| no_post_start_odds_rows | PASS | 0 |
| upcoming_games | PASS | {'CBB': 151, 'CFB': 207, 'NBA': 130, 'NFL': 55, 'NHL': 271, 'SOC': 198} |
| odds_open_and_close | PASS | [{'sport': 'SOC', 'market': 'total', 'kind': 't12h', 'n': 129126}, {'sport': 'CBB', 'market': 'total', 'kind': 'close', 'n': 92138}, {'sport': 'CBB', 'market': 'total', 'kind': 'open', 'n': 91990}, {'sport': 'CFB', 'market': 'total', 'kind': 't12h', 'n': 76418}, {'sport': 'MLB', 'market': 'total', 'kind': 'close', 'n': 40520}, {'sport': 'MLB', 'market': 'total', 'kind': 'open', 'n': 40496}, {'sport': 'NFL', 'market': 'total', 'kind': 't12h', 'n': 36810}, {'sport': 'NHL', 'market': 'total', 'kind': 'open', 'n': 33797}] |
| soccer_fixtures_and_odds | PASS | {'games': 538, 'odds': 131716} |
| thescore_manual_ingest | PASS | 1 |
| weather_at_game_time | PASS | 0 |
| fetch_errors_logged | PASS | 0 |
| raw_provenance_present | PASS | 707 |
| team_stats_loaded | PASS | {'distinct_teams': 770} |
| reproducible_query | PASS | 23256 |

## What this proves

- The SQLite file is structurally valid and every odds/splits/weather/goalie record joins to a game.
- Every game has both team IDs; the key tables are populated and the manual theScore ingester works.
- Weather is stored at the game start; raw provenance is retained for audit.

## What this does not prove

- That the historical prices are executable at theScore.
- That the edge candidates are profitable; that requires the prospective CLV test.
- That lineups/officials/player stats are complete; those tables are still empty.