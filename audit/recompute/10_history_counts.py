import sqlite3, time, json, sys, random
DB = r"C:\Users\psand\Desktop\Sports RocketGT\calculator\data\history.sqlite3"
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True, timeout=10)
cur = con.cursor()
cur.execute("PRAGMA query_only=1")
flush = lambda *a: print(*a, flush=True)
IDX = "INDEXED BY observations_identity_revision"

def distinct(cols, limit=300):
    cols = [cols] if isinstance(cols, str) else cols
    sel = ",".join(cols); out=[]; last=None
    while len(out) < limit:
        if last is None:
            row = cur.execute(f"SELECT {sel} FROM observations {IDX} ORDER BY {sel} LIMIT 1").fetchone()
        else:
            ph = ",".join("?"*len(cols))
            row = cur.execute(f"SELECT {sel} FROM observations {IDX} WHERE ({sel})>({ph}) ORDER BY {sel} LIMIT 1", last).fetchone()
        if row is None: break
        out.append(tuple(row)); last=tuple(row)
    return out

t0=time.time()
srcs = distinct("source")
flush("distinct_sources", len(srcs), "%.1fs" % (time.time()-t0))
res = {}
for (s,) in srcs:
    t=time.time()
    n = cur.execute(f"SELECT COUNT(*) FROM observations {IDX} WHERE source=?", (s,)).fetchone()[0]
    res[s]=n
    flush(f"  {s:60s} {n:>10,d}  {time.time()-t:6.1f}s")

# sports per source (keyset over source,sport)
flush("\n-- source x sport (exact) --")
sx = distinct(["source","sport"])
for s, sp in sx:
    n = cur.execute(f"SELECT COUNT(*) FROM observations {IDX} WHERE source=? AND sport=?", (s,sp)).fetchone()[0]
    flush(f"  {s:55s} {sp:8s} {n:>10,d}")

# sample 3000 random ids for entity_type distribution
mx = cur.execute("SELECT MAX(observation_id) FROM observations").fetchone()[0]
random.seed(7)
ids = sorted(random.sample(range(1, mx+1), 3000))
q = "SELECT observation_id,source,sport,entity_type,status,length(payload_json) FROM observations WHERE observation_id IN (%s)" % ",".join("?"*len(ids))
rows = cur.execute(q, ids).fetchall()
from collections import Counter
flush("\n-- sample n=%d (of %d) by entity_type --" % (len(rows), mx))
for k,v in Counter((r[1], r[2], r[3]) for r in rows).most_common(60):
    flush("  ", k, v)
flush("-- sample by status --", dict(Counter(r[4] for r in rows)))
lens=[r[5] for r in rows]
flush("payload len min/med/max:", min(lens), sorted(lens)[len(lens)//2], max(lens), "avg", int(sum(lens)/len(lens)))
# date ranges for biggest sources
flush("\n-- observed_at ranges per source (sampled 200 per source) --")
for (s,) in srcs[:40]:
    sub = [r for r in rows if r[1]==s]
    flush("   ", s, len(sub))
json.dump({"sources": res, "source_sport": {f"{s}|{sp}": n for (s,sp),n in
          [(x, cur.execute(f'SELECT COUNT(*) FROM observations {IDX} WHERE source=? AND sport=?', x).fetchone()[0]) for x in sx]}},
          open(r"C:\Users\psand\Desktop\Sports RocketGT\audit\recompute\history_counts.json","w"), indent=1)
flush("\ndone %.1fs" % (time.time()-t0))
