import pandas as pd, numpy as np, os, json
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
GR = os.path.join(ROOT, "Game Results", "output")
STG = os.path.join(ROOT, "staging")
out = {}

SPORTS = ["ncaab","nba","nfl","nhl","ncaaf","mlb"]
# analyst-defined hard plausibility bounds (min,max) for TOTAL points per period
BOUNDS = {
 "ncaab": {"full_game": (70, 250), "1st_half": (40, 115), "2nd_half": (40, 115), "q1": (20, 80), "q2": (20, 80)},
 "nba":   {"full_game": (150, 300), "1st_half": (80, 150), "2nd_half": (80, 150), "q1": (30, 80), "q2": (30, 80), "q3": (30, 80), "q4": (30, 80)},
 "nfl":   {"full_game": (30, 80), "1st_half": (14, 45), "2nd_half": (14, 45), "q1": (3, 25), "q2": (3, 25), "q3": (3, 25), "q4": (3, 25)},
 "ncaaf": {"full_game": (24, 110), "1st_half": (10, 60), "2nd_half": (10, 60), "q1": (3, 35), "q2": (3, 35), "q3": (3, 35), "q4": (3, 35)},
 "nhl":   {"full_game": (3.5, 12), "p1": (0.5, 4.5), "p2": (0.5, 4.5), "p3": (0.5, 4.5)},
 "mlb":   {"full_game": (5, 17), "1st_half": (1, 12), "inning_1": (0.5, 3.5)},
}

def valid_american(x):
    try:
        v = float(x)
    except Exception:
        return None
    if pd.isna(v) or v == 0: return False
    return (v <= -100) or (v >= 100)

print("="*80); print("PART B: Game Results totals CSVs"); print("="*80)
summary = {}
for sport in SPORTS:
    p = os.path.join(GR, f"{sport}_totals.csv")
    df = pd.read_csv(p, low_memory=False)
    df["date_et"] = pd.to_datetime(df["date_et"], errors="coerce")
    n = len(df); games = df.event_id.nunique()
    seasons = sorted(df.season_id.dropna().unique().tolist())
    rec = {"rows": n, "games": int(games), "seasons": len(seasons),
           "season_ids": [str(s) for s in seasons[:40]],
           "date_min": str(df.date_et.min())[:10], "date_max": str(df.date_et.max())[:10],
           "periods": {}, "flags": {}}
    # duplicate key check
    dk = df.duplicated(subset=["event_id","period","book"]).sum()
    rec["flags"]["dup_event_period_book"] = int(dk)
    rec["flags"]["dup_event_period_label_book"] = int(df.duplicated(subset=["event_id","period_label","book"]).sum())
    # odds sanity
    for c in ["open_over_price","open_under_price","close_over_price","close_under_price"]:
        bad = (~df[c].apply(valid_american)).sum() - df[c].isna().sum()
        rec["flags"]["bad_"+c] = int(bad)
    # score/result
    rec["flags"]["missing_scores"] = int(df[["away_score","home_score"]].isna().any(axis=1).sum())
    rec["flags"]["missing_total_score"] = int(df["total_score"].isna().sum())
    for col in ["result_vs_close","result_vs_open"]:
        vc = df[col].value_counts(dropna=False).to_dict()
        rec["flags"][col] = {str(k): int(v) for k, v in vc.items()}
    # odds sign validity: over decimal >1
    for c in ["open_over_price","open_under_price"]:
        pass
    # per period coverage + bounds
    pstat = {}
    for per, g in df.groupby("period"):
        b = BOUNDS.get(sport, {}).get(per)
        d = {"rows": int(len(g)),
             "open_present": int(g.open_total.notna().sum()),
             "close_present": int(g.close_total.notna().sum()),
             "open_min": None if g.open_total.notna().sum()==0 else float(g.open_total.min()),
             "open_med": None if g.open_total.notna().sum()==0 else float(g.open_total.median()),
             "open_max": None if g.open_total.notna().sum()==0 else float(g.open_total.max()),
             "close_min": None if g.close_total.notna().sum()==0 else float(g.close_total.min()),
             "close_med": None if g.close_total.notna().sum()==0 else float(g.close_total.median()),
             "close_max": None if g.close_total.notna().sum()==0 else float(g.close_total.max())}
        if b:
            lo, hi = b
            badopen = g[(g.open_total.notna()) & ((g.open_total < lo) | (g.open_total > hi))]
            badclose = g[(g.close_total.notna()) & ((g.close_total < lo) | (g.close_total > hi))]
            d["open_out_of_bounds"] = int(len(badopen))
            d["close_out_of_bounds"] = int(len(badclose))
            d["bounds"] = [lo, hi]
            d["bad_open_examples"] = badopen[["date_et","event_id","book","open_total","close_total","total_score"]].head(4).to_dict("records") if len(badopen) else []
        pstat[per] = d
    rec["periods"] = pstat
    # period open_total ~= full_game open_total (duplication signature)
    fg = df[df.period=="full_game"][["event_id","book","open_total","close_total"]].rename(columns={"open_total":"fg_open","close_total":"fg_close"})
    dupsig = []
    m = df[df.period!="full_game"].merge(fg, on=["event_id","book"], how="inner")
    if len(m):
        near_open = m[(m.open_total.notna()) & (m.fg_open.notna()) & ((m.open_total - m.fg_open).abs() <= 1.0)]
        ratio_close = m[(m.close_total.notna()) & (m.fg_close.notna()) & (m.fg_close > 0) & ((m.close_total/m.fg_close) > 0.9) & ((m.close_total/m.fg_close) < 1.1)]
        rec["flags"]["period_open_within_1_of_fg_open"] = int(len(near_open))
        rec["flags"]["period_close_within_10pct_of_fg_close"] = int(len(ratio_close))
        dupsig = near_open[["event_id","period","book","open_total","fg_open"]].head(5).to_dict("records") if len(near_open) else []
    rec["flags"]["period_open_eq_fg_open_examples"] = dupsig
    summary[sport] = rec
    print(f"\n## {sport}: rows={n:,} games={games:,} seasons={len(seasons)} dates={rec['date_min']}..{rec['date_max']}")
    print("  flags:", {k:v for k,v in rec['flags'].items() if not k.endswith('examples')})
    for per, d in pstat.items():
        print("  %-10s rows=%6s open=%6s close=%6s open[min/med/max]=%s/%s/%s badopen=%s badclose=%s" %
              (per, d["rows"], d["open_present"], d["close_present"], d["open_min"], d["open_med"], d["open_max"],
               d.get("open_out_of_bounds"), d.get("close_out_of_bounds")))
out["game_results"] = summary

print("\n" + "="*80); print("PART A: staging pipeline cohorts"); print("="*80)
runs = []
for pipe in ["cbb_pipeline","cfb_pipeline","nfl_pipeline","nhl_pipeline"]:
    rd = os.path.join(STG, pipe, "runs")
    if not os.path.isdir(rd): continue
    for run in sorted(os.listdir(rd)):
        p = os.path.join(rd, run)
        if not os.path.isdir(p): continue
        runs.append((pipe, run, p))
cohorts = {}
for pipe, run, p in runs:
    rec = {"dir": f"staging/{pipe}/runs/{run}", "files": {}}
    for fn in ["games.csv","quotes.csv","features.csv","backtest_predictions.csv"]:
        f = os.path.join(p, fn)
        if not os.path.exists(f): continue
        df = pd.read_csv(f, low_memory=False)
        rec["files"][fn] = {"rows": len(df), "cols": list(df.columns)[:60]}
        if fn == "games.csv":
            rec["files"][fn].update({"games": int(df.event_id.nunique()),
                "date_min": str(df.date.min()), "date_max": str(df.date.max()),
                "seasons": int(df.season.nunique()) if "season" in df else None,
                "season_list": sorted(df.season.dropna().astype(str).unique().tolist()) if "season" in df else []})
            if "population" in df: rec["files"][fn]["population"] = df["population"].value_counts().to_dict() if df["population"].dtype == object else {}
        if fn == "quotes.csv":
            rec["files"][fn].update({
                "events": int(df.event_id.nunique()),
                "periods": df.period.value_counts().to_dict(),
                "quote_kind": df.quote_kind.value_counts().to_dict(),
                "books": df.book.value_counts().head(10).to_dict() if "book" in df else {},
                "eligible": df.quote_eligible.value_counts().to_dict() if "quote_eligible" in df else {},
                "selected": df.model_quote_selected.value_counts().to_dict() if "model_quote_selected" in df else {},
                "line_min": float(df.line.min()), "line_max": float(df.line.max())})
            hp = df.groupby(["period","quote_kind"]).size().unstack(fill_value=0).to_dict("index")
            rec["files"][fn]["period_x_kind"] = {f"{k[0]}|{k[1]}": int(v) for k, v in
                df.groupby(["period","quote_kind"]).size().items()}
            # events with open & close
            ev = df.groupby("event_id").quote_kind.nunique()
            rec["files"][fn]["events_with_both_open_close"] = int((ev >= 2).sum())
        if fn == "features.csv":
            rec["files"][fn].update({"events": int(df.event_id.nunique()),
                "periods": df.period.value_counts().to_dict(),
                "seasons": sorted(df.season.dropna().astype(str).unique().tolist()) if "season" in df else [],
                "actual_total_nonnull": int(df.actual_total.notna().sum()) if "actual_total" in df else None,
                "outcome_valid_true": int((df.outcome_valid == True).sum()) if "outcome_valid" in df else None})
    cohorts[rec["dir"]] = rec
    print("\n##", rec["dir"])
    for fn, d in rec["files"].items():
        print("  ", fn, {k: v for k, v in d.items() if k not in ("cols",)})
out["cohorts"] = cohorts
json.dump(out, open(os.path.join(ROOT, "audit", "recompute", "cohort_and_period_audit.json"), "w"), indent=1, default=str)
print("\nwrote cohort_and_period_audit.json")
