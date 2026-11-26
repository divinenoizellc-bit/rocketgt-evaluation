# Market-layer replay: opener (t24h) theScore vs Pinnacle, CLV vs close

Matched games: **206**; line move mean abs **0.369**, moved 52.4%

| sport | games | theScore games | line move (abs) | moved |
|---|---:|---:|---:|---:|
| CBB | 61 | 61 | 0.713 | 70.5% |
| NHL | 145 | 145 | 0.224 | 44.8% |

## Strategy results

| sport | EV gate | n | mean EV | CLV | CLV 95% CI | ROI | ROI 95% CI | hit |
|---|---:|---:|---:|---:|---|---:|---|---:|
| CBB | ev>=0 | 30 | 11.02% | +5.19% | [+3.07%, +6.84%] | +14.74% | [-1.87%, +37.36%] | 60.0% |
| CBB | ev>=0.02 | 25 | 13.16% | +6.60% | [+4.84%, +7.74%] | +14.94% | [-9.07%, +45.53%] | 60.0% |
| CBB | ev>=0.05 | 17 | 17.76% | +9.36% | [+7.85%, +11.44%] | +1.35% | [-21.62%, +53.59%] | 52.9% |
| NHL | ev>=0 | 47 | 1.31% | -1.40% | [-2.03%, -0.53%] | +4.35% | [-17.25%, +25.91%] | 57.4% |
| NHL | ev>=0.02 | 9 | 2.75% | -0.19% | [-1.40%, +2.01%] | -19.45% | [-80.00%, +45.49%] | 44.4% |
| NHL | ev>=0.05 | 1 | 5.37% | -2.30% | [-2.30%, -2.30%] | -100.00% | [-100.00%, -100.00%] | 0.0% |

## Reading

- The strategy is **market-only**: no model picks, just theScore price vs Pinnacle fair at the opener (t24h).
- Positive CLV means the opener theScore price beat the ESPN close; ROI is settlement at that price.
- Soccer has no theScore rows in the API, so it is absent here; manual soccer prices are needed.
- A small n or a positive CLV with a negative ROI is not an edge; this is a market baseline.