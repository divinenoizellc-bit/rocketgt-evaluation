import json
p = r"C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\db_schema.json"
d = json.load(open(p, encoding="utf-8"))
v = d["sports_stats"]
wide = [t for t in v["tables"] if t.startswith("wide_")]
other = [t for t in v["tables"] if not t.startswith("wide_")]
print("sports_stats total tables:", len(v["tables"]), " wide_:", len(wide), " other:", len(other))
print("\n-- NON-WIDE TABLES --")
for t in other:
    print("  %-30s (%2d) %s" % (t, v["tables"][t]["ncol"], ",".join(v["tables"][t]["cols"])))
print("\n-- WIDE TABLE NAMES --")
for t in wide:
    print("  ", t, v["tables"][t]["ncol"])
print("\n-- INDEXES --")
for i in v.get("indexes", []):
    print("  ", i)
