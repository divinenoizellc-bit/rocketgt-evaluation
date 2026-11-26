# Sports RocketGT — six-sport betting model evaluation (portfolio)

A quantitative evaluation system for six-sport (NBA, NHL, NFL, CBB, CFB, MLB) totals markets,
built with a **pre-registered, CLV-first, walk-forward protocol**. This repo is the *evaluation*
evidence — not a trading system, and not a profitability claim.

## The honest headline

- Input universe: **709,448 historical odds rows** (102,347 games, 2018–2026)
- **Caught a false positive:** a +6.42% CBB result was traced to 41 impossible first-half lines
  (totals of 120–173). Clean subset: **−0.39%**. (See `audit/CORRECTED-ANALYSIS.md`)
- Adversarial placebos (random-side / opposite-side) run on every candidate
- Two retrospective CLV candidates (NHL +3.87% [2.61, 5.05]; CBB +1.35% [0.64, 2.06]),
  **no proven ROI edge**, negative results published as-is
- Prospective 300-pick pre-registration plan (`audit/PROSPECTIVE-PLAN.md`)

## Charts — the evidence at a glance

![Walk-forward CLV by sport](charts/chart-clv-by-sport.png)

![The artifact catch](charts/chart-artifact-catch.png)

![Placebo controls](charts/chart-placebos.png)

## The desk — live app screenshots

The evaluation estate ships a local research application ("Totals Desk"): a Python (stdlib) server bound to loopback, reading a read-only immutable database. You enter a matchup and a market quote; it returns the model-implied total, calibrated two-way probabilities, the no-vig comparison, and the full list of gates that block a play.

![Totals Desk — matchup workspace](screenshots/01-totals-desk-landing.png)

![Totals Desk — governed decision receipt](screenshots/02-totals-desk-receipt.png)

Every receipt is **NO PLAY** by design — execution risk is fixed at 0%, wagering is disabled, and the "why it stopped" panel lists the blocking gates (point-in-time history missing, provenance failure, stale snapshot, prior-season-only). That fail-closed behavior is the same principle as the audit: the system is built to say no until the evidence says otherwise.

## Development modality (honest disclosure)

Built through an **AI-directed workflow**: the author defined the evaluation protocol, acceptance
criteria, and audit questions; AI-assisted tooling implemented the pipeline; the author verified
results against the protocol and wrote the audit verdicts.

## What's in this repo

| Path | Contents |
|---|---|
| `system/` | Unified six-sport pipeline: plausibility gates, NHL shootout settlement, causal ratings, movement + calibrated outcome models, walk-forward CLV/Brier/Diebold–Mariano reporting |
| `system/results/` | Per-sport OOS metrics (JSON) — no data CSVs |
| `audit/` | Full audit write-ups: data quality, math, backtests, corrected analysis, edge hunt, prospective plan |
| `audit/tools/` | Edge prediction, verification helpers |
| `audit/recompute/` | All 57 analysis scripts (py + small JSONs) that produced the audit |
| `tools/` | Operational measurement: CLV ledger, price guard, period plausibility bounds |
| `edge_data/` | Opener-price replays and negative-replication findings (docs only) |

## What's excluded (and why)

- Raw odds CSVs, SQLite databases, the 57 GB provenance ledger (data, large, licensed)
- `.env`, credentials, private workspaces, the live betting app (`calculator/`)
- No model weights, no keys, no account identifiers

## Key documents

- [`system/REPORT.md`](system/REPORT.md) — per-sport walk-forward results
- [`system/COMPLETION.md`](system/COMPLETION.md) — goal criteria vs evidence
- [`system/CANDIDATES.md`](system/CANDIDATES.md) — candidate evidence and caveats
- [`audit/Sports-RocketGT-FULL-AUDIT.md`](audit/Sports-RocketGT-FULL-AUDIT.md) — the full audit
- [`audit/CORRECTED-ANALYSIS.md`](audit/CORRECTED-ANALYSIS.md) — the artifact catch and correction
