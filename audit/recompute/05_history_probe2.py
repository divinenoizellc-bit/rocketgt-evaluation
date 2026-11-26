import sqlite3, time, json
ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
db = ROOT + r"\calculator\data\history.sqlite3"
con = sqlite3.connect("file:" + db.replace("\\", "/") + "?mode=ro", uri=True, timeout=5)
cur = con.cursor()
t = lambda q: cur.execute(q).fetchall()

print("== ids ==")
print("max observation_id:", t("SELECT MAX(observation_id) FROM observations"))
print("min observation_id:", t("SELECT MIN(observation_id) FROM observations"))
print("max event_id:", t("SELECT MAX(event_id) FROM history_events"))
print("max decision_id:", t("SELECT MAX(decision_id) FROM append_decisions"))
print("history_schema:", t("SELECT * FROM history_schema"))

print("\n== latest 3 observations (truncated payload) ==")
for r in t("""SELECT observation_id,source,sport,entity_type,entity_key,substr(payload_json,1,300),
              length(payload_json),observed_at,available_at,source_published_at,event_time,status,
              substr(issues_json,1,120),revision_no,stored_at
              FROM observations ORDER BY observation_id DESC LIMIT 3"""):
    print(r)

print("\n== sampled observations by id gap ==")
for oid in [1, 10, 100, 1000, 10000, 100000, 1000000, 5000000, 10000000, 20000000]:
    r = t(f"""SELECT observation_id,source,sport,entity_type,entity_key,length(payload_json),
              observed_at,available_at,event_time,status,revision_no FROM observations WHERE observation_id={oid}""")
    print(oid, r)

print("\n== latest 2 raw_receipts ==")
for r in t("SELECT receipt_key,source,raw_path,raw_bytes,retrieved_at,source_url FROM raw_receipts ORDER BY rowid DESC LIMIT 2"):
    print(r)

print("\n== history_events kinds (last 50k) ==")
for r in t("SELECT kind, COUNT(*) FROM (SELECT kind FROM history_events ORDER BY event_id DESC LIMIT 50000) GROUP BY kind ORDER BY 2 DESC"):
    print(r)

print("\n== history_events latest 5 ==")
for r in t("SELECT event_id,kind,event_key,substr(payload_json,1,220),occurred_at FROM history_events ORDER BY event_id DESC LIMIT 5"):
    print(r)

print("\n== append_decisions action dist (last 50k) ==")
for r in t("SELECT action,link_added,COUNT(*) FROM (SELECT action,link_added FROM append_decisions ORDER BY decision_id DESC LIMIT 50000) GROUP BY 1,2"):
    print(r)
con.close()
