import csv, os, json
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
paths = [
    r"Game Results\output\ncaab_totals.csv",
    r"Game Results\output\nba_totals.csv",
    r"Game Results\output\nfl_totals.csv",
    r"Game Results\output\nhl_totals.csv",
    r"Game Results\output\ncaaf_totals.csv",
    r"Game Results\output\mlb_totals.csv",
    r"Game Results\output\all_totals.csv",
    r"staging\cbb_pipeline\runs\CBB-v1-20261012T070233Z\quotes.csv",
    r"staging\cbb_pipeline\runs\CBB-v1-20261012T070233Z\games.csv",
    r"staging\cbb_pipeline\runs\CBB-v1-20261012T070233Z\features.csv",
]
for p in paths:
    full = os.path.join(ROOT, p)
    if not os.path.exists(full):
        print("MISSING", full); continue
    with open(full, newline="", encoding="utf-8", errors="replace") as f:
        r = csv.reader(f)
        hdr = next(r)
        n = 1
        for _ in r:
            n += 1
    print(f"\n### {p}  rows={n-1:,} cols={len(hdr)}")
    print("   ", hdr)
