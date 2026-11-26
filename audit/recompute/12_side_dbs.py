import sqlite3, os, json, time
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
def conn(p):
    c = sqlite3.connect("file:" + p.replace("\\","/") + "?mode=ro", uri=True, timeout=5)
    c.execute("PRAGMA query_only=1"); return c
out = {}

# --- nhl lines.sqlite (odds history store) ---
p = os.path.join(ROOT, "nhl_daily", "data", "lines.sqlite")
c = conn(p); cur = c.cursor()
print("== lines.sqlite ==")
for t in ["games","line_snapshots","openers","bet_prices","splits","features","game_map","progress"]:
    try:
        n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        print(f"  {t:16s} {n:>8,d}")
        out.setdefault("lines_nhl", {})[t] = n
    except Exception as e: print(t, "ERR", e)
for q, lab in [("SELECT * FROM games LIMIT 3","games sample"),
               ("SELECT * FROM line_snapshots LIMIT 3","line_snapshots sample"),
               ("SELECT * FROM openers LIMIT 3","openers sample"),
               ("SELECT market,kind,COUNT(*) FROM line_snapshots GROUP BY market,kind","snap market/kind"),
               ("SELECT MIN(snap_ts),MAX(snap_ts) FROM line_snapshots","snap ts range"),
               ("SELECT source,COUNT(*) FROM line_snapshots GROUP BY source","snap sources")]:
    try: print(" ", lab, "=>", cur.execute(q).fetchall())
    except Exception as e: print(" ", lab, "ERR", e)
c.close()

# --- pregame.sqlite ---
p = os.path.join(ROOT, "nba_daily", "data", "pregame.sqlite")
c = conn(p); cur = c.cursor()
print("\n== pregame.sqlite ==")
n = cur.execute("SELECT COUNT(*) FROM line_snapshots").fetchone()[0]
print("  line_snapshots", n)
for q, lab in [("SELECT * FROM line_snapshots LIMIT 3","sample"),
               ("SELECT league,snapshot_type,COUNT(*) FROM line_snapshots GROUP BY 1,2","league/snapshot_type"),
               ("SELECT MIN(start_utc),MAX(start_utc) FROM line_snapshots","start range"),
               ("SELECT COUNT(DISTINCT game_id) FROM line_snapshots","distinct games")]:
    try: print(" ", lab, "=>", cur.execute(q).fetchall())
    except Exception as e: print(" ", lab, "ERR", e)
c.close()

# --- srgt_nba / srgt_nhl ---
for key, p in [("srgt_nba", os.path.join(ROOT,"nba_daily","data","srgt_nba.db")),
               ("srgt_nhl", os.path.join(ROOT,"nhl_daily","data","srgt_nhl.db"))]:
    c = conn(p); cur = c.cursor()
    print(f"\n== {key} ==")
    for t in ["games","picks","prod_quotes","prod_scores","pick_grades","model_registry","prod_runs"]:
        try:
            n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
            print(f"  {t:16s} {n:>8,d}")
            out.setdefault(key, {})[t] = n
        except Exception as e: print(" ", t, "ERR", e)
    for q, lab in [("SELECT MIN(date),MAX(date) FROM games","games date range"),
                   ("SELECT COUNT(DISTINCT event_id) FROM picks","distinct pick events"),
                   ("SELECT market,COUNT(*) FROM picks GROUP BY market","pick markets"),
                   ("SELECT phase,COUNT(*) FROM prod_quotes GROUP BY phase","quote phases"),
                   ("SELECT source,COUNT(*) FROM prod_quotes GROUP BY source","quote sources"),
                   ("SELECT MIN(fetched_utc),MAX(fetched_utc) FROM prod_quotes","quote fetched range"),
                   ("SELECT state,COUNT(*) FROM prod_scores GROUP BY state","score states")]:
        try: print(" ", lab, "=>", cur.execute(q).fetchall())
        except Exception as e: print(" ", lab, "ERR", e)
    c.close()

# --- PROJECT_STATE top-level ---
p = os.path.join(ROOT, "PROJECT_STATE.json")
try:
    d = json.load(open(p, encoding="utf-8"))
    print("\n== PROJECT_STATE.json keys ==")
    print(" type", type(d), "len", len(d) if hasattr(d,'__len__') else None)
    if isinstance(d, dict):
        for k in list(d.keys())[:40]:
            v = d[k]
            print("  ", k, type(v).__name__, (len(v) if hasattr(v,'__len__') else v))
except Exception as e:
    print("PROJECT_STATE ERR", e)

# --- resources dirs ---
print("\n== resources ==")
for base in ["resources/raw", "resources/intake", "private"]:
    bp = os.path.join(ROOT, base.replace("/", os.sep))
    if not os.path.isdir(bp): continue
    for d in sorted(os.listdir(bp)):
        dp = os.path.join(bp, d)
        if os.path.isdir(dp):
            fs = []
            for r, _, ff in os.walk(dp):
                for f in ff: fs.append(os.path.join(r, f))
            sz = sum(os.path.getsize(f) for f in fs if os.path.exists(f))
            print(f"  {base}/{d:28s} files={len(fs):5d} MB={sz/1024**2:8.1f}")
        else:
            print(f"  {base}/{d:28s} FILE {os.path.getsize(dp)/1024**2:.1f} MB")
json.dump(out, open(os.path.join(ROOT,"audit","recompute","side_dbs_probe.json"),"w"), indent=1)
