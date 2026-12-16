import json, os, sqlite3, time

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "bench.db")

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
cur = con.cursor()

SEL = """SELECT fishclick.*, fishtarget.target_username, fishtarget.target_mail,
 fishtarget.target_phone, fishtarget.target_department,
 COALESCE(NULLIF(fishweb.fishweb_data_store_mode,''),'default') AS data_store_mode
 FROM fishclick LEFT JOIN fishtarget ON fishclick.fishclick_target_uuid = fishtarget.target_uuid
 LEFT JOIN fishweb ON fishclick.fishclick_web_uuid = fishweb.fishweb_uuid
 WHERE fishclick_type = ?
 ORDER BY fishclick_id DESC"""

for ctype in ("web", "mail"):
    t = time.time()
    rows = cur.execute(SEL, (ctype,)).fetchall()
    dt = time.time() - t
    payload = json.dumps([dict(r) for r in rows], ensure_ascii=False)
    print(
        "%s rows=%-6d query=%7.1fms json=%8.2f MB"
        % (ctype, len(rows), dt * 1000, len(payload.encode()) / 1048576)
    )

# what the UI then does: filter/paginate in the browser
print("\n--- per-request cost if the browser polls every 30s ---")
print("two poll cycles (web+mail) per page per 30s; multiply by open tabs")
con.close()
