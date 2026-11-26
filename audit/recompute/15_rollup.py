import json, os, glob
R = r"C:\Users\psand\Desktop\Sports RocketGT\audit\recompute"
def load(n):
    p = os.path.join(R, n)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
fs = load("fs_inventory.json")
schema = load("db_schema.json")
cohort = load("cohort_and_period_audit.json")
season = load("season_coverage.json")
hist = load("history_counts.json")
side = load("side_dbs_probe.json")
out = {
 "generated_utc": fs["generated_utc"] if fs else None,
 "root": r"C:\Users\psand\Desktop\Sports RocketGT",
 "filesystem": {k: fs[k] for k in ["total_files","total_bytes","total_gib","dir_bytes","dir_files","ext_counts"]} if fs else {},
 "databases": {},
 "game_results_totals": (cohort or {}).get("game_results"),
 "season_coverage": season,
 "staged_cohorts": (cohort or {}).get("cohorts"),
 "history": hist,
 "side_dbs": side,
 "notes": [
   "sports_stats.db = 84 tables, 3,312,394 rows, team-season aggregates only; no games/odds.",
   "history.sqlite3 = 6 tables, max observation_id 17,502,837; 30 sources; per-source counts partial (see history).",
   "Game Results totals = 709,448 rows / 102,347 games / 2018-2026 / open+close totals only.",
   "CBB h1 contamination: 104 quote rows line>100, all eligible+selected, 80 in holdout season 44306, max 589.0.",
 ],
}
for k, v in (schema or {}).items():
    out["databases"][k] = {"path": v["path"], "bytes": v["bytes"],
        "tables": {t: {"ncol": i["ncol"], "cols": i["cols"][:40]} for t, i in v["tables"].items()} if v["tables"] else {},
        "views": [x["name"] for x in v.get("views", [])], "n_indexes": len(v.get("indexes", []))}
json.dump(out, open(os.path.join(R, "data_inventory.json"), "w"), indent=1, default=str)
print("wrote data_inventory.json", os.path.getsize(os.path.join(R, "data_inventory.json")), "bytes")
