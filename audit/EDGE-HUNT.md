# Edge hunt — 2026-11-12

**Question:** is there a real, exploitable edge in the retained data or the live odds
sources? **Answer:** one candidate survives out-of-time testing: **NHL full-game
totals, opening-line movement**, with a CLV edge of **+2.96%** on 316 high-conviction
picks across seven out-of-sample seasons. It is a **CLV edge, not yet a proven ROI
edge**, and it has not been validated at theScore Bet Arizona. Everything else I
tested failed.

Scripts: `audit/tools/edge_hunt.py`, `period_edge_scan.py`, `fit_nhl_edge.py`,
`nhl_edge_predict.py`. Evidence: `audit/recompute/edge_hunt/`.

---

## 1. The candidate

**Rule.** For NHL full-game totals, at the opening line, predict whether the closing
line will move up or down using only pre-open information. Bet **over** when the
predicted move is ≥ +0.25 goals and **under** when ≤ −0.25; take the opener price.

**Model.** Linear regression on 11,219 historical games (2018-01-04 → 2026-06-14):

| feature | coefficient (standardized) | meaning |
|---|---:|---|
| `gap = fair − open_line` | **+0.127** | ratings fair total above the opener → close moves up |
| `rest_h` / `rest_a` | +0.011 / +0.011 | more rest → slightly higher total |
| `b2b_h` / `b2b_a` | +0.007 / +0.009 | back-to-back → slightly higher |
| `month` | −0.007 | later season → slightly lower |
| `open_line` | −0.004 | higher lines → slightly lower move |
| `hold`, `disp`, `n_books` | ~0 | no signal |

The model is almost entirely **mean reversion of the opening line toward a causal
EWMA team-scoring fair total**. It is not a game-outcome model.

**Out-of-time result** (walk-forward by season; the test season is never used in
fitting; no line/price information from the test season feeds the features):

| metric | value |
|---|---:|
| picks | **316** (207 over / 109 under) |
| mean CLV (de-vigged close at the pick line) | **+2.96%** |
| day-cluster 95% CI | **[+2.29%, +3.62%]** |
| p(CLV ≤ 0) | **< 0.001** |
| hit rate (non-push) | 55.8% |
| ROI at the opener | +5.17% |
| ROI 95% CI | [−4.31%, +15.81%] |
| seasons with positive CLV | **7 of 7** |
| mean predicted move | +0.106 goals |

**By season** (n, ROI, CLV):

| season | n | ROI | CLV |
|---|---:|---:|---:|
| 6171 | 77 | −13.7% | +1.16% |
| 25613 | 25 | +6.0% | +1.87% |
| 26084 | 98 | +25.8% | +5.97% |
| 38171 | 33 | −9.0% | +2.10% |
| 38413 | 26 | +34.1% | +1.14% |
| 47393 | 27 | +1.0% | +1.71% |
| 70851 | 30 | −20.4% | +2.32% |

The CLV is positive in every season, including the last three. The ROI is volatile
because the sample per season is 25–98 bets; a 30-bet season can be −20% while the
process is still +EV.

**Placebo / attribution.**

- Same 316 games, **random side**: mean CLV **−1.44%** (95% [−2.16%, −0.73%],
  5,000 draws). The model's side choice is doing the work, not the game selection.
- **Opposite side** at the same games: mean CLV **−5.83%**. The model side beats the
  opposite side in **82%** of picks.
- Threshold sensitivity: |pred| ≥ 0.15 → 1,785 picks, CLV +0.96%, ROI +3.29%;
  ≥ 0.20 → 788 picks, CLV +1.85%, ROI +6.25%; **≥ 0.25 → 316 picks, CLV +2.96%**,
  ROI +5.17%; ≥ 0.30 → 130 picks, CLV +3.19%, ROI −1.47%. The edge rises with
  conviction up to ~0.3, then the sample collapses.

**Why it is economically plausible.** NHL totals openers are set early and are
adjusted toward the market close. A simple team-scoring fair total identifies when
the opener is on the wrong side of where the market will settle. The result is a
CLV edge; with a 1.89 average decimal, +2.96% CLV implies roughly +3–6% expected
ROI, which is consistent with the observed +5.17% (wide interval).

## 2. What failed

| Hunt | Result |
|---|---|
| **H2 cross-book stale openers** | Not testable on history: BetOnline is 98,177 of 101,758 open rows; for most games there is no second book. Live check (Pinnacle vs DraftKings, NBA games for 2026-11-12: PHI/TOR and PHX/CHA) showed identical lines and no positive-EV side after de-vig |
| **H3 opening-line bias, other sports** | NHL was the only sport with a positive gap-rule CLV. CBB, NFL, MLB, NBA, CFB gap rules were all negative; CBB and MLB also fail Brier/DM |
| **Period markets (H1/P1/Q1/F5)** | Walk-forward bias scan of **257,530 event-period rows** across six sports: every period family had **negative CLV** (−1.9% to −3.8%). Some positive ROI cells (NBA H2 +0.48%, NFL Q2 +1.15%, CBB H2 +0.87%) are the vig/luck, not edge |
| **Live cross-book (Pinnacle/DraftKings)** | Same lines/prices on the checked NBA games; no arbitrage or +EV side after de-vig |
| **Simple always-over/under at the NHL opener** | Always over: ROI −0.71%; always under: −4.98%. The edge is conditional on the gap, not a blanket side |

## 3. What this is not

- **Not a proven ROI edge.** The CLV interval excludes zero; the ROI interval does
  not. 316 bets is enough to see CLV, not enough to prove profit.
- **Not validated at theScore Bet Arizona.** The historical prices are BMR
  BetOnline/Bovada consensus opening totals. The live predictor must be fed the
  actual theScore opener; if theScore's opener is already at the market close, the
  edge is gone.
- **Not a game-prediction edge.** The model's point prediction is weak (MAE is worse
  than predicting no move). The edge is in the **side of the line movement** and the
  resulting closing-line value.
- **Post-hoc discovery.** The model was found in an exploratory hunt; 6 sports ×
  multiple thresholds were examined. The placebo and all-season consistency reduce
  the chance of a false positive, but they do not eliminate it. Only prospective
  evidence can.

## 4. How to exploit it

1. **At the NHL opener**, for each game, compute:
   - `fair` = (off_home + def_away + off_away + def_home) / 2 using causal EWMA
     team ratings (α = 0.05, league carry 0.995, prior games only; shootout-excluded
     actuals for settlement).
   - `gap = fair − open_line`; `open_line` = consensus opener (median across books);
     `rest_h`, `rest_a`, `b2b_h`, `b2b_a`, `month`, `hold`, `disp`, `n_books` from
     the opener.
   - Predict with `audit/recompute/edge_hunt/nhl_production_model.json` (features,
     means, sds, coefficients) via `audit/tools/nhl_edge_predict.py`.
   - Bet the side only if **|pred| ≥ 0.25**; take the opener price; do not bet if the
     current price has moved beyond the predicted close.
2. **Log the pick and the CLV** with `tools/clv_ledger.py` (or a dedicated opener
   ledger). The first **300 picks** at |pred| ≥ 0.25 decide: continue only if mean CLV
   > 0 with the clustered interval excluding zero; kill otherwise.
3. **Do not use this to justify a bankroll yet.** The current staking preconditions
   remain 0/5 until prospective CLV and executable theScore prices are confirmed.

**Production model:** `audit/recompute/edge_hunt/nhl_production_model.json`
(11,219 games, target sd 0.261, residual sd 0.228, threshold 0.25).
**Predictor:** `audit/tools/nhl_edge_predict.py --demo` (predictions on the retained
sample) or `--csv rows.csv` with the feature columns.

## 5. Verdict

**There is one surviving candidate: NHL opening-line movement.** It is a small,
statistically visible CLV edge with a plausible mechanism and positive CLV in every
out-of-sample season. It is not yet a confirmed money-making edge: the ROI interval
is wide, the historical book is not theScore, and the sample is 316 picks. The next
action is a **prospective 300-pick CLV test at the actual theScore opener** — not
another retrospective model.

Everything else in the folder — the six-sport totals models, the period markets,
the cross-book staleness, the live NBA boards — showed no edge. The audit's "no
demonstrated edge" verdict stands except for this one candidate, which is now
documented and ready for prospective validation.
