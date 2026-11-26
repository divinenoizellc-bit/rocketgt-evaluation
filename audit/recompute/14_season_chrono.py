import pandas as pd, os, json
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"; GR = os.path.join(ROOT,"Game Results","output")
res = {}
for sport in ["ncaab","nba","nfl","nhl","ncaaf","mlb"]:
    df = pd.read_csv(os.path.join(GR,f"{sport}_totals.csv"), low_memory=False)
    df["date_et"]=pd.to_datetime(df.date_et,errors="coerce")
    # per-season summary
    per = {}
    for (sid), g in df.groupby("season_id", dropna=False):
        d = {"rows": int(len(g)), "games": int(g.event_id.nunique()),
             "fg_open": int(((g.period=="full_game") & g.open_total.notna()).sum()),
             "fg_close": int(((g.period=="full_game") & g.close_total.notna()).sum())}
        for p in g.period.unique():
            d["n_"+p] = int((g.period==p).sum())
            d[p+"_open"] = int(((g.period==p) & g.open_total.notna()).sum())
        per[str(sid)] = d
    res[sport] = per
    # chronology
    ot = pd.to_datetime(df.open_time_et, errors="coerce", utc=True)
    ct = pd.to_datetime(df.close_time_et, errors="coerce", utc=True)
    st = pd.to_datetime(df.date_et.astype(str)+" "+df.start_time_et.astype(str), errors="coerce", utc=True)
    print(f"{sport:6s} rows={len(df):7,d} open>close={int((ot>ct).sum()):5d} close>start={int((ct>st).sum()):5d} open_null={int(ot.isna().sum()):6d} close_null={int(ct.isna().sum()):6d} open_after_start={int((ot>st).sum()):5d}")
    print("        per-season:", {k:(v["rows"],v["games"]) for k,v in per.items()})
# extreme examples
def show(sport, period, thr, col="open_total"):
    df = pd.read_csv(os.path.join(GR,f"{sport}_totals.csv"), low_memory=False)
    s = df[(df.period==period)]
    bad = s[(s[col].notna()) & ((s[col]>thr) if col.endswith("open_total") else (s[col]>thr))]
    print(f"\n-- {sport} {period} {col}>{thr}: n={len(bad)}")
    if len(bad): print(bad[["date_et","event_id","book","period","open_total","close_total","total_score"]].head(8).to_string())
show("nba","full_game",300)
show("nba","q1",90)
show("nhl","p1",4.5); show("nhl","p2",4.5); show("nhl","p3",4.5)
show("mlb","1st_half",12)
show("mlb","inning_1",4)
show("nfl","1st_half",0.1,"open_total")
show("ncaaf","full_game",110)
show("cbb" if False else "ncaab","1st_half",115)
json.dump(res, open(os.path.join(ROOT,"audit","recompute","season_coverage.json"),"w"), indent=1)
