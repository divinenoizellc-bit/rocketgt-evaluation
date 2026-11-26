import sqlite3, time, json, os
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
con = sqlite3.connect(f"file:{ROOT}/calculator/data/history.sqlite3?mode=ro", uri=True, timeout=5)
cur = con.cursor()
print("PRAGMA page_count", cur.execute("PRAGMA page_count").fetchone())
print("PRAGMA page_size", cur.execute("PRAGMA page_size").fetchone())
print("PRAGMA freelist_count", cur.execute("PRAGMA freelist_count").fetchone())
print("PRAGMA journal_mode", cur.execute("PRAGMA journal_mode").fetchone())
for typ, name, tbl, sql in cur.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name"):
    print(f"-- {typ} {name} on {tbl}")
    print((sql or "").replace("\n", " ")[:500])
print("\n== rowcounts ==")
for t in ["history_schema", "history_events", "observations", "raw_receipts", "observation_receipts", "append_decisions"]:
    t0 = time.time()
    try:
        n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        print(f"{t:24s} {n:>12,d}  {time.time()-t0:.1f}s")
    except Exception as e:
        print(t, "ERR", e)
con.close()
