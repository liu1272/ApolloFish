import json, os, sqlite3, time

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "bench.db")

SEL = """SELECT fishclick.*, fishtarget.target_username, fishtarget.target_mail,
 fishtarget.target_phone, fishtarget.target_department
 FROM fishclick LEFT JOIN fishtarget ON fishclick.fishclick_target_uuid = fishtarget.target_uuid
 WHERE fishclick_type = 'web' ORDER BY fishclick_time_create DESC"""

Q_MAIL = """SELECT fishclick_mail_uuid, fishclick_time_create, fishclick_time_record
 FROM fishclick WHERE fishclick_type='mail'"""

Q_WEBMAIL = """SELECT fishclick_mail_uuid, fishclick_time_create, fishclick_time_record
 FROM fishclick WHERE fishclick_type = 'web' AND fishclick_mail_uuid IS NOT NULL AND fishclick_mail_uuid != ''"""


def run(label, ddl=()):
    if os.path.exists(SRC.replace("bench.db", "bench_idx.db")):
        os.remove(SRC.replace("bench.db", "bench_idx.db"))
    import shutil

    db = SRC.replace("bench.db", "bench_idx.db")
    shutil.copy(SRC, db)
    con = sqlite3.connect(db)
    cur = con.cursor()
    for d in ddl:
        cur.execute(d)
    if ddl:
        cur.execute("ANALYZE")
    con.commit()

    t = time.time()
    rows = cur.execute(SEL).fetchall()
    dt = time.time() - t
    n = len(rows)
    payload = json.dumps(
        [dict(zip([c[0] for c in cur.description], r)) for r in rows],
        ensure_ascii=False,
    )
    print(
        "%-46s rows=%-6d %7.1fms  json=%7.2f MB"
        % ("home web list (no limit)", n, dt * 1000, len(payload.encode()) / 1048576)
    )

    t = time.time()
    rows = cur.execute(SEL + " LIMIT 2000").fetchall()
    dt = time.time() - t
    payload = json.dumps(
        [dict(zip([c[0] for c in cur.description], r)) for r in rows],
        ensure_ascii=False,
    )
    print(
        "%-46s rows=%-6d %7.1fms  json=%7.2f MB"
        % (
            "home web list (limit 2000)",
            len(rows),
            dt * 1000,
            len(payload.encode()) / 1048576,
        )
    )

    for name, q in (("home mail clicks", Q_MAIL), ("home mail+web clicks", Q_WEBMAIL)):
        best = 1e9
        for _ in range(3):
            t = time.time()
            r = cur.execute(q).fetchall()
            best = min(best, time.time() - t)
        print("%-46s rows=%-6d %7.1fms" % (name, len(r), best * 1000))
    con.close()


print("=== baseline (v1.0.10 schema, rollback journal) ===")
run("baseline")

print()
print("=== + WAL + covering indexes ===")
run(
    "fixed",
    ddl=[
        "PRAGMA journal_mode=WAL",
        "CREATE INDEX IF NOT EXISTS idx_af_click_type_time ON fishclick(fishclick_type, fishclick_time_create DESC)",
        "CREATE INDEX IF NOT EXISTS idx_af_click_mail_cover ON fishclick(fishclick_type, fishclick_mail_uuid, fishclick_time_create, fishclick_time_record)",
        "CREATE INDEX IF NOT EXISTS idx_af_click_web_cover ON fishclick(fishclick_type, fishclick_web_uuid, fishclick_time_create, fishclick_time_record)",
        "CREATE INDEX IF NOT EXISTS idx_af_target_web ON fishtarget(target_web_uuid)",
    ],
)
