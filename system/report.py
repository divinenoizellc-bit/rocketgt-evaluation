"""Generate the system completion report from results/summary.json."""
from __future__ import annotations

import json
from pathlib import Path

from . import config as C


def pct(v, d=2):
    return "—" if v is None else f"{v * 100:+.{d}f}%"


def upct(v, d=1):
    return "—" if v is None else f"{v * 100:.{d}f}%"


def generate(summary: dict | None = None) -> Path:
    summary = summary or json.loads((C.OUT / "summary.json").read_text(encoding="utf-8"))
    rows = summary.get("results", {})
    lines = [
        "# Sports RocketGT — unified six-sport system report",
        "",
        f"Generated {summary.get('generated_utc', '')} · mode `{summary.get('period_mode', 'primary')}`"
        + (" · quick sample" if summary.get("quick") else ""),
        "",
        "## What this system does",
        "",
        "One command loads the retained six-sport totals history, applies the period-range",
        "plausibility gate and the NHL shootout settlement rule, builds causal pre-open team",
        "ratings, fits a **movement model** (close − open) and a **calibrated outcome model**",
        "(fair total → over probability), then runs a season-by-season walk-forward backtest.",
        "For each sport/period it reports CLV, ROI, Brier/Diebold–Mariano and an explicit edge",
        "status. No test-season information is used in fitting.",
        "",
        "## Per-sport results",
        "",
        "| sport / period | OOS games | primary picks | CLV | CLV 95% CI | ROI | edge status |",
        "|---|---:|---:|---:|---|---:|---|",
    ]
    for key, r in rows.items():
        pr = r.get("primary", {})
        edge = r.get("edge", {})
        lines.append(
            f"| {key} | {r.get('n_oos', 0)} | {pr.get('n', 0)} | {pct(pr.get('clv'))} | "
            f"[{pct((pr.get('clv_ci') or [None, None])[0])}, {pct((pr.get('clv_ci') or [None, None])[1])}] | "
            f"{pct(pr.get('roi'))} | **{edge.get('status', '—')}** |"
        )
    lines += ["", "## Edge status", ""]
    candidates = [(k, r) for k, r in rows.items() if r.get("edge", {}).get("status") == "candidate"]
    if candidates:
        for key, r in candidates:
            pr = r["primary"]
            lines += [
                f"### Candidate: {key}",
                "",
                f"- Primary threshold: |predicted close−open| ≥ **{r.get('primary_threshold'):.3f}** "
                f"(sigma {r.get('sigma'):.2f}).",
                f"- Picks: **{pr.get('n')}**; mean CLV **{pct(pr.get('clv'))}** "
                f"[{pct(pr['clv_ci'][0])}, {pct(pr['clv_ci'][1])}]; p(CLV≤0) = {pr.get('p_clv_le_0')}.",
                f"- ROI {pct(pr.get('roi'))} [{pct(pr['roi_ci'][0])}, {pct(pr['roi_ci'][1])}], "
                f"hit {upct(pr.get('hit'))}, sides {pr.get('sides')}.",
                f"- Positive CLV seasons: "
                f"{sum(1 for v in pr.get('by_season', {}).values() if v.get('clv', 0) > 0)}"
                f"/{len(pr.get('by_season', {}))}.",
                f"- Edge reason: {r['edge'].get('reason')}.",
                "",
            ]
    for key, r in rows.items():
        if r.get("edge", {}).get("status") != "candidate":
            lines.append(f"- **{key}: {r.get('edge', {}).get('status')}** — {r.get('edge', {}).get('reason')}.")
    lines += [
        "",
        "## What the evidence means",
        "",
        "- **A candidate is a CLV signal, not a proven money-maker.** The primary bar is a",
        "  positive, day-clustered CLV interval with positive seasons; ROI is reported and may",
        "  still cross zero at the available sample size.",
        "- **No edge** means the tested movement/outcome construction did not survive out-of-time.",
        "  It does not mean no possible edge exists in untested markets or with information not in",
        "  this data (injuries, goalies, weather, lineups).",
        "- **The historical prices are BMR/BetOnline consensus**, not theScore Bet Arizona.",
        "  Any live use must log the executable theScore price and re-check CLV prospectively.",
        "",
        "## Reproduce",
        "",
        "```powershell",
        "$py = 'C:\\Users\\psand\\Desktop\\Sports RocketGT\\calculator\\.venv\\Scripts\\python.exe'",
        "cd 'C:\\Users\\psand\\Desktop\\Sports RocketGT'",
        "& $py -m system.run --sport all --period primary",
        "& $py -m system.run --sport NHL --period all --quick",
        "```",
        "",
        "## Files",
        "",
        "- `system/config.py`, `data.py`, `ratings.py`, `models.py`, `backtest.py`, `run.py`, `predict.py`",
        "- `system/results/*.json` — per-sport OOS metrics and production models",
        "- `system/REPORT.md` — this report",
        "- `audit/EDGE-HUNT.md` — the independent edge hunt and the validated NHL candidate",
        "- `tools/clv_ledger.py`, `tools/price_guard.py`, `tools/period_bounds.py` — operational measurement",
    ]
    path = C.ROOT / "system" / "REPORT.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
