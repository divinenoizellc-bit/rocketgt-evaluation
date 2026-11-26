"""Render the corrected-analysis JSONs into audit/CORRECTED-ANALYSIS.md."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")
SRC = ROOT / "audit" / "recompute" / "corrected"
OUT = ROOT / "audit" / "CORRECTED-ANALYSIS.md"


def pct(v, d=2):
    return "—" if v is None else f"{v * 100:+.{d}f}%"


def upct(v, d=2):
    return "—" if v is None else f"{v * 100:.{d}f}%"


def pp(v, d=2):
    return "—" if v is None else f"{v * 100:+.{d}f} pp"


def num(v, d=3):
    return "—" if v is None else f"{v:.{d}f}"


def load(name):
    p = SRC / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def main():
    e1, e2, e3, e4, e5, e6 = (load(k) for k in (
        "e1_period_gate", "e2_nhl_shootout", "e3_clv", "e4_skill", "e5_gate", "e6_opener"))
    lines = [
        "# Corrected analysis — E1–E6",
        "",
        "**Generated from the retained cohorts on 2026-11-11/12. Post-hoc corrections of "
        "already-spent retrospective samples. This is diagnostic evidence, not fresh "
        "prospective evidence and not a profitability claim.**",
        "",
        "Method: exact re-use of the pipeline predictions and quotes; no new model is "
        "fitted. E3/E5/E6 use the E1-cleaned cohorts (out-of-bounds period lines excluded). "
        "CLV = no-vig consensus closing probability at the pick line minus the "
        "breakeven of the pick price, with the line shift approximated by the cohort's "
        "residual sd. Day-cluster bootstrap = 1,200 resamples.",
        "",
        "---",
        "",
        "## E1 — period-range plausibility gate",
        "",
        "| sport | bets | out-of-bounds | as-reported ROI | clean ROI | clean 95% CI | clean p(ROI≤0) |",
        "|---|---:|---:|---:|---:|---|---:|",
    ]
    for sport, d in e1.items():
        if not d.get("rows"):
            lines.append(f"| {sport} | 0 | — | — | — | — | — |")
            continue
        a, c = d["rows"][0], d["rows"][-1]
        lines.append(f"| {sport} | {d['bets']} | {d.get('oob_bets', 0)} | {pct(a.get('roi'))} | "
                     f"**{pct(c.get('roi'))}** | [{pct(c['ci'][0])}, {pct(c['ci'][1])}] | {num(c.get('p_le_0'), 3)} |")
    lines += ["", "Out-of-bounds detail:", ""]
    for sport, d in e1.items():
        for row in d.get("oob_detail", []):
            lines.append(f"- **{sport} {row['family']}**: n={row['n']}, mean line {row['mean_line']:.1f}, "
                         f"{row['wins']}W/{row['losses']}L, ROI {pct(row['roi'])}")
    lines += ["", "---", "", "## E2 — NHL shootout correction", ""]
    if e2:
        lines += [
            "| settlement | n | ROI | 95% CI | p(ROI≤0) | hit (nonpush) |",
            "|---|---:|---:|---|---:|---:|",
        ]
        for label in ("as_recorded_incl_so", "market_reg_plus_ot"):
            d = e2.get(label, {})
            lines.append(f"| {label} | {d.get('n', '—')} | {pct(d.get('roi'))} | "
                         f"[{pct(d['ci'][0])}, {pct(d['ci'][1])}] | {num(d.get('p_le_0'), 3)} | "
                         f"{upct(d.get('hit_nonpush'))} |")
        so = e2.get("so_affected_bets", {})
        lines.append("")
        lines.append(f"Shootout-affected bets: n={so.get('n')}, mean SO tally {num(so.get('mean_so'))}, "
                     f"market ROI {pct(so.get('roi_market'))}.")
    lines += ["", "---", "", "## E3 — closing-line value (open bets only)", ""]
    bench = {}
    csv_path = SRC / "e3_clv_bets.csv"
    if csv_path.exists():
        d = pd.read_csv(csv_path)
        d = d[(d.quote_kind == "open") & d.clv_valid.astype(bool)]
        for sport, g in d.groupby("sport"):
            be = (1.0 / g.decimal.astype(float)).mean()
            pclose = (g.clv_prob.astype(float) + 1.0 / g.decimal.astype(float)).mean()
            bench[sport] = (be, pclose)
    if e3:
        lines += [
            "| sport | open bets | mean CLV prob | 95% CI | p(CLV≤0) | share +ve | price-only CLV | mean breakeven | mean close fair p |",
            "|---|---:|---:|---|---:|---:|---:|---:|---:|",
        ]
        for sport, d in e3.items():
            if "mean_clv_prob" not in d:
                continue
            be, pc = bench.get(sport, (None, None))
            lines.append(f"| {sport} | {d.get('open_bets_used')} | **{pct(d['mean_clv_prob'])}** | "
                         f"[{pct(d['ci_prob'][0])}, {pct(d['ci_prob'][1])}] | {num(d.get('p_le_0_prob'), 3)} | "
                         f"{upct(d.get('share_prob_positive'))} | {pct(d.get('mean_clv_price_pct'))} | "
                         f"{upct(be)} | {upct(pc)} |")
        lines.append("")
        lines.append("CLV is measured against the **de-vigged** closing probability. A bet at −110 with no "
                     "line movement has CLV ≈ −2.4 pp by construction (the vig); positive CLV requires beating "
                     "the fair close, not merely matching the closing price. Price-only CLV ignores both the "
                     "vig and the line move, which is why NFL/CBB can look flat there while probability CLV is "
                     "negative. The breakeven/close-fair columns decompose the gap.")
        lines.append("")
        lines.append("CFB is omitted: all 5 recorded bets are close-family, so open-bet CLV is undefined.")
        lines += ["", "By family:", "", "| sport | family | n | mean CLV | 95% CI | share +ve |",
                  "|---|---|---:|---:|---|---:|"]
        for sport, d in e3.items():
            for fam, f in (d.get("families") or {}).items():
                lines.append(f"| {sport} | {fam} | {f['n']} | {pct(f['mean_clv_prob'])} | "
                             f"[{pct(f['ci_prob'][0])}, {pct(f['ci_prob'][1])}] | {upct(f['share_prob_positive'])} |")
    lines += ["", "---", "", "## E4 — Brier / Diebold–Mariano vs the de-vigged book", ""]
    if e4:
        lines += ["| sport | n | Brier model | Brier book | Δ | DM t | p (model worse) |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for sport, d in e4.items():
            lines.append(f"| {sport} | {d['n']} | {num(d['brier_model'], 4)} | {num(d['brier_book'], 4)} | "
                         f"{num(d['delta'], 5)} | {num(d['dm_t'], 2)} | {num(d['p_one_sided'], 4)} |")
        lines += ["", "By family (open families):", "",
                  "| sport | family | n | Brier model | Brier book | DM t | p |",
                  "|---|---|---:|---:|---:|---:|---:|"]
        for sport, d in e4.items():
            for fam, f in (d.get("families") or {}).items():
                lines.append(f"| {sport} | {fam} | {f['n']} | {num(f['brier_model'], 4)} | "
                             f"{num(f['brier_book'], 4)} | {num(f['dm_t'], 2)} | {num(f['p_one_sided'], 4)} |")
    lines += ["", "---", "", "## E5 — alternative qualification gates (open quotes)", ""]
    if e5:
        for sport, d in e5.items():
            if "gates" not in d:
                continue
            lines += [f"### {sport}", "", "| gate | n | ROI | 95% CI | mean CLV | CLV 95% CI | share +ve |",
                      "|---|---:|---:|---|---:|---|---:|"]
            for gate, g in d["gates"].items():
                if not g.get("n"):
                    lines.append(f"| {gate} | 0 | — | — | — | — | — |")
                    continue
                lines.append(f"| {gate} | {g['n']} | {pct(g['roi'])} | "
                             f"[{pct(g['roi_ci'][0])}, {pct(g['roi_ci'][1])}] | "
                             f"{pct(g['clv_mean'])} | [{pct(g['clv_ci'][0])}, {pct(g['clv_ci'][1])}] | "
                             f"{upct(g['share_clv_positive'])} |")
            lines.append("")
    lines += ["---", "", "## E6 — opener vs close decay (open bets only)", ""]
    if e6 and "bets" in e6:
        b = e6["bets"]
        lines += [
            f"- n = **{b['n']}** open bets",
            f"- mean model edge at open: **{pp(b['mean_edge_at_open'])}**",
            f"- mean edge at the closing line: **{pp(b['mean_edge_at_close'])}**",
            f"- share with positive edge at open: {upct(b['share_edge_positive_at_open'])}",
            f"- share with positive edge at close: {upct(b['share_edge_positive_at_close'])}",
            f"- mean decay: **{b['mean_decay_pp']:.2f} pp**",
            f"- share where the close price is worse: {upct(b['share_close_worse_price'])}",
            f"- mean price CLV: {pct(b['mean_clv_price_pct'])}",
            f"- share of bets with any line move: {upct(b['share_line_moved'])}; mean abs move {b['mean_abs_line_move']:.3f}",
            "",
            "| sport | n | edge at open | edge at close | mean CLV | close worse |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for sport, s in e6.get("by_sport", {}).items():
            lines.append(f"| {sport} | {s['n']} | {pp(s['mean_edge_open'])} | {pp(s['mean_edge_close'])} | "
                         f"{pct(s['mean_clv_prob'])} | {upct(s['share_close_worse_price'])} |")
    lines += [
        "", "---", "", "## What the corrected evidence says", "",
        "1. **CBB +6.42% is a data artifact.** 41/550 bets on impossible 1st-half lines "
        "(mean line 142.9 against ~68 actual) won 41/41; the clean 509-bet result is "
        "**−0.39%** (line≤80 cut: −3.04%). The pipeline had no period-range gate.",
        "2. **NHL's already-negative result is worse under the correct settlement rule.** "
        "Removing shootout goals moves the 1,099-bet result from −0.08% to **−0.85%**; "
        "the 51 SO-affected bets are −12.6% on the market rule.",
        "3. **Open-bet CLV is negative for every sport.** Once close-family bets are "
        "excluded, no cohort has positive closing-line value. This is the outcome-"
        "independent test; it says the apparent edges are price noise, not information.",
        "4. **The models do not beat the de-vigged book on Brier.** NHL is significantly "
        "worse (DM t≈5.2, p≈9e-8 on 19,508 quotes; every family worse); MLB is worse "
        "(t≈2.3); NFL/CBB/CFB are indistinguishable from the market. A calibrated "
        "market clone can pass calibration and still add no information.",
        "5. **The alternative gates do not rescue the system.** Point-EV gates select "
        "hundreds to thousands of extra bets, but their mean CLV remains negative. "
        "CBB's small positive ROI at the 1–5% gates is luck, not edge — its CLV is "
        "−1.6 to −1.9% with intervals excluding zero on the negative side.",
        "6. **The 'edge' exists at the opener and dies by the close.** Mean model edge "
        "at open is about +7.6 pp, at the close about −1.4 pp; ~44% of picks get a worse "
        "price than the opener; only ~29% still have positive edge at the close. The "
        "opener is not an executable price. This is the stale-opener mechanism the "
        "audit flagged, now measured.",
        "",
        "**Consequence:** the system's next admissible evidence is prospective CLV on a "
        "price the user can actually obtain. No retrospective re-gating, model tweak or "
        "holdout rerun can manufacture that. The path is: fix the data/validity defects, "
        "run the CLV shadow ledger, and only then consider staking.",
        "",
        "---",
        "",
        "Files: `audit/recompute/corrected/*.json`, `e3_clv_bets.csv`; scripts "
        "`audit/tools/corrected_analysis.py`; run `python audit/tools/corrected_analysis.py`.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
