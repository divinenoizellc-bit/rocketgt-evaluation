import json, sys
p = r"C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\db_schema.json"
d = json.load(open(p, encoding="utf-8"))
for k in ["sports_stats", "history", "srgt_nba", "srgt_nhl", "lines_nhl", "pregame"]:
    v = d[k]
    print("=" * 25, k, "tables:", len(v["tables"]))
    for t, i in v["tables"].items():
        print("  %-40s (%2d)  %s" % (t, i["ncol"], ",".join(i["cols"])))
    if v.get("views"):
        print("  VIEWS:", [x["name"] for x in v["views"]])
        for x in v["views"]:
            print("   ", x["name"], "=>", x["sql"].replace("\n", " ")[:300])
