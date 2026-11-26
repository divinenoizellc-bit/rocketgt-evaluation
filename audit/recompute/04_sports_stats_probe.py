import sqlite3, time, json
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
db = ROOT + r"\Database\sports_stats.db"
con = sqlite3.connect("file:" + db.replace("\\", "/") + "?mode=ro", uri=True, timeout=5)
cur = con.cursor()
print("sqlite_stat tables:", cur.execute("SELECT name FROM sqlite_master WHERE name LIKE 'sqlite_stat%'").fetchall())
print("leagues:", cur.execute("SELECT * FROM leagues").fetchall())
print("meta:", cur.execute("SELECT * FROM meta").fetchall())
print("seasons sample:", cur.execute("SELECT * FROM seasons ORDER BY league_id, season_label LIMIT 8").fetchall())
print("seasons count:", cur.execute("SELECT COUNT(*) FROM seasons").fetchone())
print("teams count:", cur.execute("SELECT COUNT(*) FROM teams").fetchone())
print("team_stat_values count:", cur.execute("SELECT COUNT(*) FROM team_stat_values").fetchone())
print("scrape_log count:", cur.execute("SELECT COUNT(*) FROM scrape_log").fetchone())
print("scrape_log last 5:", cur.execute("SELECT * FROM scrape_log ORDER BY run_id DESC LIMIT 5").fetchall())
print("stats count:", cur.execute("SELECT COUNT(*) FROM stats").fetchone())
print("stats sample:", cur.execute("SELECT * FROM stats LIMIT 5").fetchall())
print("\n-- all table counts (sports_stats) --")
t0 = time.time()
tot = 0
for (t,) in cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
    try:
        n = cur.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
        tot += n
        if not t.startswith("wide_"):
            print("  %-28s %10d" % (t, n))
        else:
            pass
    except Exception as e:
        print("  ERR", t, e)
print("wide_* tables: %d, total rows in ALL tables: %d, secs %.1f" %
      (len([1 for (t,) in cur.execute("SELECT name FROM sqlite_master WHERE name LIKE 'wide_%'").fetchall()]), tot, time.time()-t0))
# quick wide table row counts only for 2025_26
print("\n-- sample wide tables --")
for t in ["wide_nba_2025_2026_season", "wide_nfl_2025_season", "wide_nhl_2025_26_season", "wide_mlb_2025_season", "wide_ncaab_2025_2026_season", "wide_ncaaf_2025_season"]:
    try:
        print("  %-30s %6d cols_demo=%s" % (t, cur.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0],
              cur.execute('SELECT team_key,team_name FROM "%s" LIMIT 2' % t).fetchall()))
    except Exception as e:
        print(t, "ERR", e)
con.close()
