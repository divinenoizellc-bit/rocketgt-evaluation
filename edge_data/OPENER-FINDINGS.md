# Opener replay — findings and go/no-go

**Date:** 2026-11-12 · **Scope:** NHL and CBB, last 30 days, true opener snapshot
(00:00 UTC), 3 regions, totals only, theScore (`espnbet`) executable prices.

## Data-quality correction

The first opener pass mixed in **post-start snapshots**. The Odds API historical
response returned snapshots whose timestamp was after the game start (e.g., an 8.5 live
total on a game that opened 6.5). Those rows were removed:

- **15,084 post-start rows deleted** from `the_odds_api` odds.
- Ingestion now rejects any event whose start is at or before the snapshot timestamp.
- Analysis now uses the **earliest pregame row per side/book**.
- Remaining post-start rows: **0**.

All results below are from the corrected data.

## Corrected market baseline — opener vs close

| Sport | +EV bets | Mean CLV | CLV 95% CI | ROI | ROI 95% CI | Hit |
|---|---:|---:|---|---:|---|---:|
| **CBB** | **30** | **+5.19%** | [+3.07%, +6.84%] | **+14.74%** | [−1.87%, +37.36%] | 60.0% |
| NHL | 47 | −1.40% | [−2.03%, −0.53%] | +4.35% | [−17.25%, +25.91%] | 57.4% |

At a +2% EV gate: CBB **25 bets, CLV +6.60%** [+4.84, +7.74], ROI +14.94%
[−9.07, +45.53]; NHL **9 bets, CLV −0.19%**, ROI −19.45%.

At +5%: CBB **17 bets, CLV +9.36%** [+7.85, +11.44], ROI +1.35%; NHL 1 bet.

**T-12h comparison:** CBB at T-12h had only 7 +EV bets and CLV +0.34% with ROI −18.75%;
the opener signal decays by T-12h.

## Model replay — no edge

| Sport | Picks | CLV | CLV 95% CI | ROI | Hit |
|---|---:|---:|---|---:|---:|
| CBB | 16 | −4.53% | [−8.65%, −1.61%] | −40.32% | 31.2% |
| NHL | 8 | −1.25% | [−3.23%, +1.22%] | −34.37% | 37.5% |

The production movement models do **not** produce positive CLV on this 30-day sample.
The CBB model is all unders; the NHL model has only 8 picks.

## Verdict

- **NHL: no edge.** Market CLV negative; model CLV negative; 47 and 8 bets respectively.
- **CBB: one candidate, not a proven edge.** The **market/opener** strategy — bet theScore
  when its total is +EV vs Pinnacle at the opener — shows **+5.19% CLV** and **+14.74% ROI**
  on 30 bets. But:
  - the ROI interval still crosses zero;
  - only 61 CBB games matched to close/results;
  - several theScore lines differ from Pinnacle by **5–7 points**, which is either a real
    stale opener or an API/alternate-line artifact;
  - the theScore app must confirm those lines are actually offered and executable.
- The CBB **model** is negative; this is a **line-shopping/market** candidate, not a model
  edge.

## Go/no-go

**No-go for real money.** The CBB opener is worth a **manual verification and a prospective
shadow test**, not staking.

### Next actions

1. **Manual verification:** in the theScore app, check 5–10 of the CBB opener lines against
   Pinnacle and the ESPN close. Confirm the line is offered and the max stake is real.
2. If confirmed, log **300 prospective CBB opener picks** at theScore; primary endpoint
   mean CLV > 0 with a clustered interval excluding zero; kill if CLV ≤ 0.
3. Do **not** bet NHL on this evidence.
4. Keep the remaining **6,049 credits** for forward/live collection — no more historical
   spend.

## Files

- `REPLAY-MARKET-CLV-OPENER.md` / `.json` — corrected market baseline
- `MODEL-REPLAY-OPENER.md` / `.json` — corrected model replay
- `REPLAY-MARKET-CLV-T12H.md` — corrected T-12h comparison
- `REPLAY-JOIN.json` — 1,344 games matched to ESPN results/close
- `edge_data.verify` — warehouse integrity
