import pandas as pd, numpy as np, os, csv
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
GR = os.path.join(ROOT, "Game Results", "output")

# --- 1. the exact cited rows ---
ncaab = pd.read_csv(os.path.join(GR, "ncaab_totals.csv"), dtype={"event_id": "Int64"}, low_memory=False)
print("ncaab_totals rows:", len(ncaab), " distinct event_id:", ncaab.event_id.nunique())
cols = ["date_et","event_id","period","period_label","market_id","book","open_total","open_over_price",
        "open_under_price","open_time_et","close_total","close_over_price","close_under_price","close_time_et",
        "away_score","home_score","total_score","result_vs_open","result_vs_close"]
print("\n-- event_id 3933838 rows --")
sub = ncaab[ncaab.event_id == 3933838]
print(sub[cols].to_string())
print("\n-- season 44306 periods present --")
s = ncaab[ncaab.season_id == 44306]
print(s.groupby(["period","period_label"]).size())
print("season 44306 event count:", s.event_id.nunique(), " rows:", len(s))
print("\n-- distinct period values / counts (ncaab) --")
print(ncaab.groupby(["period","period_label"]).size())

# --- 2. global period label inventory per sport ---
for sport in ["ncaab","nba","nfl","nhl","ncaaf","mlb"]:
    p = os.path.join(GR, f"{sport}_totals.csv")
    if not os.path.exists(p):
        print("MISSING", p); continue
    df = pd.read_csv(p, usecols=["event_id","period","period_label","open_total","close_total","total_score"], low_memory=False)
    print(f"\n### {sport}: rows={len(df):,} games={df.event_id.nunique():,}")
    g = df.groupby(["period","period_label"]).agg(rows=("event_id","size"),
          open_min=("open_total","min"), open_max=("open_total","max"),
          close_min=("close_total","min"), close_max=("close_total","max"))
    print(g.to_string())
