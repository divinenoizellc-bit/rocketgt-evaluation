# Model replay — NHL and CBB on 30-day t24h theScore prices

Games with causal fair: **357**; model picks with theScore+close: **24**

| sport | bets | CLV | CLV 95% CI | ROI | ROI 95% CI | hit | sides |
|---|---:|---:|---|---:|---|---:|---|
| CBB | 16 | -4.53% | [-8.65%, -1.61%] | -40.32% | [-100.00%, +19.37%] | 31.2% | {'under': 16} |
| NHL | 8 | -1.25% | [-3.23%, +1.22%] | -34.37% | [-78.24%, +30.91%] | 37.5% | {'under': 6, 'over': 2} |

## Notes

- Model thresholds: NHL 0.25 goals, CBB 1.284 points.
- t24h theScore line is the pick line; ESPN DraftKings close is the CLV benchmark.
- CBB coverage is thin and team-name matching is imperfect; treat it as directional.
- This is a 30-day sample, not a prospective proof.

## Bottom line

- Corrected opener sample: 357 games with causal fair, 24 model picks.
- **CBB model: 16 picks, CLV -4.53%, ROI -40.3%.** **NHL model: 8 picks, CLV -1.25%, ROI -34.4%.**
- No positive model evidence; the CBB market/opener candidate is separate (see OPENER-FINDINGS.md).
