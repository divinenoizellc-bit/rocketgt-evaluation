"""CLI entry point for the unified six-sport system."""
from __future__ import annotations

import argparse

from . import backtest, config as C, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", default="all", help="all or one of NBA,NHL,NFL,NCAAB,NCAAF,MLB")
    ap.add_argument("--period", default="primary", choices=["primary", "all"])
    ap.add_argument("--quick", action="store_true", help="last four seasons per sport/period")
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    if args.report_only:
        print(report.generate())
        return
    sports = list(C.SPORTS) if args.sport == "all" else [args.sport.upper()]
    bad = [s for s in sports if s not in C.SPORTS]
    if bad:
        raise SystemExit(f"unknown sport(s): {bad}; choose from {list(C.SPORTS)}")
    summary = backtest.run(sports=sports, period_mode=args.period, quick=args.quick)
    path = report.generate(summary)
    print("report:", path)
    print("results:", C.OUT)


if __name__ == "__main__":
    main()
