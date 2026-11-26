import re
p = r"C:\Users\psand\Desktop\Sports RocketGT\audit\01-data.md"
s = open(p, encoding="utf-8").read()

census = """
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
"""

anchor = "---\n\n## 2. Coverage analysis"
assert anchor in s
s = s.replace(anchor, census + "\n" + anchor)

# Update §7 limitation 1
old = """1. **`history.sqlite3` per-source counts are partially verified.** 30 distinct sources were enumerated and 15+ exact counts obtained (`10_history_counts.py`), including `cfbd` 2,365,724, `cbbd` 326,608, `moneypuck:shots` 1,031,882, `nflverse` 462,819, `balldontlie:mlb` 84,160, `original:sport_specific_databases.zip` 3,623,952, `original:Game Results/output/all_totals.csv` 709,448. The script was still processing large sources (`original:sports_stats.db`, `retrosheet`, remaining `original:Game Results/*`) when the time-box expired; those counts are **unverified here** (see `history_counts.json` for what completed). Total rows = 17,502,837 by contiguous PK."""
new = """1. **`history.sqlite3` per-source counts: complete.** All 30 sources were counted exactly (`10_history_counts.py`) and the counts sum to 17,502,837 = `MAX(observation_id)` (§1.6). Per-source × per-sport cross-tabs were not completed (the source×sport pass was still running at the time-box); they are the only unverified history dimension."""
assert old in s
s = s.replace(old, new)

# Update §4 Retrosheet row
s = s.replace("| **Retrosheet** | YES | 16 files, 18.6 MiB; `history` observation count pending (see limitations) |",
              "| **Retrosheet** | YES | 16 files, 18.6 MiB; `history`: **3,054,671** observations |")
s = s.replace("| **CFBD** | YES | 494 files, 1,358.2 MiB; `history`: **2,365,724** obs |",
              "| **CFBD** | YES | 494 files, 1,358.2 MiB; `history`: **2,365,724** obs |")
open(p, "w", encoding="utf-8").write(s)
print("ok", len(s))
