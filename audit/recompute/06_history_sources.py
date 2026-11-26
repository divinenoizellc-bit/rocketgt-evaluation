import sqlite3, time, json, sys
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
db = ROOT + r"\calculator\data\history.sqlite3"
con = sqlite3.connect("file:" + db.replace("\\", "/") + "?mode=ro", uri=True, timeout=10)
cur = con.cursor()
cur.execute("PRAGMA query_only=1")
IDX = "INDEXED BY observations_identity_revision"
t0 = time.time()

def distinct(cols, limit=500):
    cols = [cols] if isinstance(cols, str) else cols
    sel = ",".join(cols)
    out = []
    last = None
    while len(out) < limit:
        if last is None:
            q = f"SELECT {sel} FROM observations {IDX} ORDER BY {sel} LIMIT 1"
            row = cur.execute(q).fetchone()
        else:
            ph = ",".join("?" * len(cols))
            rv = "(" + sel + ")"
            q = f"SELECT {sel} FROM observations {IDX} WHERE {rv} > ({ph}) ORDER BY {sel} LIMIT 1"
            row = cur.execute(q, last).fetchone()
        if row is None:
            break
        out.append(tuple(row))
        last = tuple(row)
    return out

t = time.time()
srcs = distinct("source")
print(f"distinct sources: {len(srcs)} in {time.time()-t:.1f}s")
for s in srcs:
    print("  ", s)

print("\n== per-source counts (index range scan) ==")
tot = 0
for (s,) in srcs:
    t = time.time()
    n = cur.execute(f"SELECT COUNT(*) FROM observations {IDX} WHERE source=?", (s,)).fetchone()[0]
    print(f"  {s:55s} {n:>11,d}  {time.time()-t:5.1f}s")
    tot += n
print("sum:", f"{tot:,}", "max(observation_id):", cur.execute("SELECT MAX(observation_id) FROM observations").fetchone()[0])

print("\n== payload shape samples ==")
for oid in [1, 1000, 10000, 1000000, 5000000, 10000000]:
    r = cur.execute("SELECT observation_id,source,sport,entity_type,entity_key,payload_json FROM observations WHERE observation_id=?", (oid,)).fetchone()
    if r:
        p = json.loads(r[5])
        print(f"\n[{r[0]} {r[1]} {r[2]} {r[3]} {r[4]}] keys={list(p.keys())}")
        print("  ", json.dumps(p)[:700])
con.close()
print("\nsecs", time.time()-t0)
