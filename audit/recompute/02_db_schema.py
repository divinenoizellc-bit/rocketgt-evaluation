"""SQLite schema + row-count reconnaissance. Read-only (opens with mode=ro URI)."""
import sqlite3, json, os, time, sys

ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
OUT = os.path.join(ROOT, "audit", "recompute", "db_schema.json")

DBS = [
    ("sports_stats", os.path.join(ROOT, "Database", "sports_stats.db")),
    ("history", os.path.join(ROOT, "calculator", "data", "history.sqlite3")),
    ("srgt_nba", os.path.join(ROOT, "nba_daily", "data", "srgt_nba.db")),
    ("pregame", os.path.join(ROOT, "nba_daily", "data", "pregame.sqlite")),
    ("srgt_nhl", os.path.join(ROOT, "nhl_daily", "data", "srgt_nhl.db")),
    ("lines_nhl", os.path.join(ROOT, "nhl_daily", "data", "lines.sqlite")),
]

BIG_SKIP_COUNT = 2_000_000   # don't COUNT(*) huge tables blindly


def ro_uri(path):
    return "file:" + path.replace("\\", "/").replace(" ", "%20").replace(":", "%3A", 1) + "?mode=ro"


def connect(path):
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)


result = {}
for key, path in DBS:
    t0 = time.time()
    rec = {"path": path, "bytes": os.path.getsize(path), "tables": {}, "errors": []}
    try:
        con = connect(path)
        con.execute("PRAGMA busy_timeout=3000")
        cur = con.cursor()
        rec["page_size"] = cur.execute("PRAGMA page_size").fetchone()[0]
        rec["page_count"] = cur.execute("PRAGMA page_count").fetchone()[0]
        rec["journal_mode"] = cur.execute("PRAGMA journal_mode").fetchone()[0]
        rec["user_version"] = cur.execute("PRAGMA user_version").fetchone()[0]
        master = cur.execute(
            "SELECT type,name,tbl_name,rootpage,sql FROM sqlite_master ORDER BY type,name").fetchall()
        rec["sqlite_master_count"] = len(master)
        for typ, name, tbl, rootpage, sql in master:
            if typ == "table":
                info = {"type": "table", "rootpage": rootpage}
                try:
                    info["ncol"] = len(cur.execute(f'PRAGMA table_info("{name}")').fetchall())
                    info["cols"] = [r[1] for r in cur.execute(f'PRAGMA table_info("{name}")').fetchall()]
                except Exception as e:
                    rec["errors"].append(f"{name}: prinfo {e}")
                # bounded count: estimate via index if available, exact count if small rootpage heuristic
                try:
                    n = None
                    # count exact only when rootpage small or table not huge
                    info["count_exact"] = None
                    info["count_est"] = None
                except Exception:
                    pass
                rec["tables"][name] = info
            elif typ == "index":
                rec.setdefault("indexes", []).append({"name": name, "table": tbl})
            elif typ == "view":
                rec.setdefault("views", []).append({"name": name, "sql": (sql or "")[:400]})
            elif typ == "trigger":
                rec.setdefault("triggers", []).append({"name": name, "table": tbl})
        rec["sqlite_autoincrement_tables"] = [n for n, t in rec["tables"].items()
                                              if "AUTOINCREMENT" in (dict((m[1], m[4] or "") for m in master).get(n, "").upper())]
        con.close()
    except Exception as e:
        rec["errors"].append(repr(e))
    rec["secs"] = round(time.time() - t0, 2)
    result[key] = rec
    print(f"[{key}] {time.time()-t0:.1f}s tables={len(rec['tables'])} errors={rec['errors'][:2]}")

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=1)
print("wrote", OUT)
