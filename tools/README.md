# Sports RocketGT — operational tools

These are the measurement/guard tools built after the 2026-11-11 audit. They do
not place bets and do not change the models.

| File | Purpose |
|---|---|
| `clv_ledger.py` | Read `pick_grades` + `picks` from the shipped NBA/NHL DBs and report closing-line value, PnL and calibration by tier/close-source. Writes `reports/clv/`. |
| `price_guard.py` | Compare the latest picks against the current ESPN DraftKings total before betting; flags STARTED, NO_QUOTE, LINE_MOVED, PRICE_WORSE, FLOOR, EV_NEG, LINE_IMPLAUSIBLE. Writes `reports/price_guard/`. |
| `period_bounds.py` | Shared per-sport/per-period plausibility bounds (the gate the pipelines lacked). Import `in_bounds(sport, period, line)`. |

## Usage

```powershell
$py = 'C:\Users\psand\Desktop\Sports RocketGT\calculator\.venv\Scripts\python.exe'
& $py -B tools\clv_ledger.py --sport all
& $py -B tools\price_guard.py --sport nba
& $py -B tools\price_guard.py --sport nhl --date 2026-11-12
```

`price_guard.py` fetches `site.api.espn.com` (public; no key). It reports and
exits; it never sends a bet. `clv_ledger.py` is read-only on the SQLite DBs.

## Status

Both were verified on the shipped artifacts on 2026-11-12. The CLV ledger shows
**negative mean CLV for both live systems** despite the NHL's positive realised
ROI — the exact luck-vs-information distinction the audit warned about.

## Caveats

- The ESPN current total is a DraftKings benchmark, not theScore Bet Arizona; the
  app's manual theScore entry remains authoritative for the executable price.
- `cal_hit_prob` is the model's calibrated probability at the *pick* line; if the
  line has moved, the displayed `EV now` is approximate and the row is flagged
  `LINE_MOVED`.
- No tool writes to the project DBs, and none is wired into the scheduled daily
  run. Run them manually before using a pick.
