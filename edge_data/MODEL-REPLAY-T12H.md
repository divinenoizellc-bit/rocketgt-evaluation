# Model replay — NHL and CBB on 30-day t12h theScore prices

Games with causal fair: **353**; model picks with theScore+close: **25**

| sport | bets | CLV | CLV 95% CI | ROI | ROI 95% CI | hit | sides |
|---|---:|---:|---|---:|---|---:|---|
| CBB | 19 | -3.13% | [-5.05%, -1.47%] | -20.24% | [-77.77%, +32.65%] | 42.1% | {'under': 19} |
| NHL | 6 | -3.85% | [-5.60%, -2.66%] | -41.50% | [-100.00%, +17.47%] | 33.3% | {'under': 4, 'over': 2} |

## Notes

- Model thresholds: NHL 0.25 goals, CBB 1.284 points.
- t12h theScore line is the pick line; ESPN DraftKings close is the CLV benchmark.
- CBB coverage is thin and team-name matching is imperfect; treat it as directional.
- This is a 30-day sample, not a prospective proof.