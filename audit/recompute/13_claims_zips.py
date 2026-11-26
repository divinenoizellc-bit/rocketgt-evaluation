import os, json, zipfile, collections
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
print("== resources/raw/keyed subdirs ==")
bp = os.path.join(ROOT, "resources", "raw", "keyed")
for d in sorted(os.listdir(bp)):
    dp = os.path.join(bp, d)
    if os.path.isdir(dp):
        fs = [os.path.join(r,f) for r,_,ff in os.walk(dp) for f in ff]
        sz = sum(os.path.getsize(f) for f in fs if os.path.exists(f))
        print(f"  {d:34s} files={len(fs):5d} MB={sz/1024**2:8.1f}")
    else:
        print(f"  {d:34s} FILE MB={os.path.getsize(dp)/1024**2:.1f}")

print("\n== zips: entry counts + total uncompressed ==")
for z in ["sport_specific_databases.zip","ncaab.zip","ncaaf.zip","nfl.zip","mlb.zip","nhl.zip","nba.zip","output.zip","output (2).zip","sports cleaned.zip","Fresh Session.zip"]:
    p = os.path.join(ROOT, z)
    if not os.path.exists(p):
        print("  MISSING", z); continue
    try:
        with zipfile.ZipFile(p) as zf:
            infos = zf.infolist()
            tot = sum(i.file_size for i in infos)
            names = [i.filename for i in infos]
            byext = collections.Counter(os.path.splitext(n)[1].lower() for n in names)
            print(f"  {z:36s} entries={len(infos):5d} uncompressed={tot/1024**2:9.1f} MB ext={dict(byext.most_common(6))}")
            for n in names[:6]:
                print("       -", n)
    except Exception as e:
        print("  ERR", z, e)

print("\n== PROJECT_STATE source_inventory ==")
d = json.load(open(os.path.join(ROOT, "PROJECT_STATE.json"), encoding="utf-8"))
for it in d.get("source_inventory", []):
    print(" ", json.dumps(it)[:400])
print("\n== PROJECT_STATE resource_status ==")
rs = d.get("resource_status", {})
if isinstance(rs, dict):
    for k, v in rs.items():
        print(" ", k, "=>", json.dumps(v)[:300])
print("\n== blockers ==", json.dumps(d.get("blockers"))[:800])
print("\n== current ==", json.dumps(d.get("current"))[:1200])
print("\n== objective ==", d.get("objective"))
print("\n== next_action ==", d.get("next_action"))
