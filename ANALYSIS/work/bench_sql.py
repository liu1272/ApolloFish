import os, random, shutil, sqlite3, string, time

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "data", "app.db")
DB = os.path.join(BASE, "bench.db")

if os.path.exists(DB):
    os.remove(DB)
shutil.copy(SRC, DB)

con = sqlite3.connect(DB)
cur = con.cursor()
cur.execute("PRAGMA journal_mode")
print("journal_mode =", cur.fetchone())

N_T = 20000
N_C = 60000
random.seed(1)

web_uuid = "web0"
mail_uuid = "mail0"
departments = [
    "技术部",
    "市场部",
    "财务部",
    "人事部",
    "运营部",
    "客服部",
    "法务部",
    "采购部",
]
names = ["张伟", "王芳", "李娜", "刘洋", "陈静", "杨帆", "赵磊", "黄敏"]

t0 = time.time()
rows = []
for i in range(N_T):
    tu = "t%06d" % i
    rows.append(
        (
            tu,
            "mail",
            web_uuid,
            mail_uuid,
            names[i % 8],
            "user%d@corp.example.com" % i,
            "138%08d" % i,
            departments[i % 8],
            "success",
            0,
            "",
            "2026-10-%02d 10:00:00" % (i % 28 + 1),
            "",
            "",
            1,
            0,
            0,
            0,
            0,
            "",
            "",
            "",
            "",
            "",
        )
    )
cur.executemany(
    """INSERT INTO fishtarget (target_uuid,target_type,target_web_uuid,target_mail_uuid,
 target_username,target_mail,target_phone,target_department,target_mail_state,target_mail_retry,
 target_mail_log,target_time_send,target_time_success,target_time_fail,
 target_click_count_mail_open,target_click_count_mail_download,target_click_count_mail_running,
 target_click_count_web_open,target_click_count_web_submit,
 target_click_time_mail_open,target_click_time_mail_download,target_click_time_mail_running,
 target_click_time_web_open,target_click_time_web_submit) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    rows,
)

rows = []
for i in range(N_C):
    tu = "t%06d" % random.randrange(N_T)
    ctype = "web" if i % 3 else "mail"
    rows.append(
        (
            "c%06d" % i,
            ctype,
            web_uuid,
            mail_uuid,
            tu,
            names[i % 8],
            "139%08d" % i,
            "user%d@corp.example.com" % random.randrange(N_T),
            '{"user":"a","pass":"b"}',
            '{"ipv4":"1.2.3.4"}',
            "2026-10-%02d 10:%02d:00" % (i % 28 + 1, i % 60),
            "2026-10-%02d 10:%02d:30" % (i % 28 + 1, i % 60),
            30,
            "",
        )
    )
cur.executemany(
    """INSERT INTO fishclick (fishclick_uuid,fishclick_type,fishclick_web_uuid,fishclick_mail_uuid,
 fishclick_target_uuid,fishclick_name,fishclick_phone,fishclick_mail,fishclick_content,fishclick_face,
 fishclick_time_create,fishclick_time_record,fishclick_time_dwell,fishclick_time_close)
 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    rows,
)
con.commit()
print("data load %.2fs" % (time.time() - t0))


def timeit(label, sql, params=(), reps=3):
    best = 1e9
    for _ in range(reps):
        t = time.time()
        cur.execute(sql, params)
        r = cur.fetchall()
        best = min(best, time.time() - t)
    print("%-42s %8.1f ms  rows=%d" % (label, best * 1000, len(r)))
    return best


LIKE_WHERE = """ WHERE (fishclick_uuid LIKE ? OR fishclick_name LIKE ? OR fishclick_phone LIKE ?
 OR fishclick_mail LIKE ? OR fishclick_content LIKE ? OR fishtarget.target_username LIKE ?
 OR fishtarget.target_mail LIKE ? OR fishtarget.target_phone LIKE ? OR fishtarget.target_department LIKE ?)"""
kw = ["%张%"] * 9

SEL = """SELECT fishclick.*, fishtarget.target_username, fishtarget.target_mail,
 fishtarget.target_phone, fishtarget.target_department
 FROM fishclick LEFT JOIN fishtarget ON fishclick.fishclick_target_uuid = fishtarget.target_uuid"""

print("\n--- 1. list search (join + 9x LIKE) ---")
timeit(
    "search page L20 OFFSET 0",
    SEL + LIKE_WHERE + " ORDER BY fishclick_id DESC LIMIT 20 OFFSET 0",
    kw,
)
timeit(
    "search page L20 OFFSET 20000",
    SEL + LIKE_WHERE + " ORDER BY fishclick_id DESC LIMIT 20 OFFSET 20000",
    kw,
)
timeit(
    "search count(*)",
    "SELECT count(*) FROM fishclick LEFT JOIN fishtarget ON fishclick.fishclick_target_uuid = fishtarget.target_uuid"
    + LIKE_WHERE,
    kw,
)

print("\n--- 2. list without keyword (no filter) ---")
timeit("list L20 OFFSET 0", SEL + " ORDER BY fishclick_id DESC LIMIT 20 OFFSET 0")
timeit(
    "list count(*)",
    "SELECT count(*) FROM fishclick LEFT JOIN fishtarget ON fishclick.fishclick_target_uuid = fishtarget.target_uuid",
)

print("\n--- 3. dashboard aggregates ---")
timeit(
    "group by web_uuid",
    """SELECT fishclick_web_uuid, COUNT(*) AS open,
 SUM(CASE WHEN fishclick_time_record IS NOT NULL AND fishclick_time_record <> '' THEN 1 ELSE 0 END) AS write
 FROM fishclick WHERE fishclick_type='web' GROUP BY fishclick_web_uuid""",
)
timeit(
    "group by mail_uuid",
    """SELECT fishclick_mail_uuid, COUNT(*) AS open,
 SUM(CASE WHEN fishclick_time_record IS NOT NULL AND fishclick_time_record <> '' THEN 1 ELSE 0 END) AS write
 FROM fishclick WHERE fishclick_type='mail' GROUP BY fishclick_mail_uuid""",
)
timeit(
    "trend by day",
    """SELECT substr(fishclick_time_create,1,10) AS d, COUNT(*) FROM fishclick
 WHERE fishclick_type='web' GROUP BY d ORDER BY d""",
)
timeit(
    "kpi sums",
    """SELECT COALESCE(SUM(fishweb_progress_open),0) AS open,
 COALESCE(SUM(fishweb_progress_write),0) AS submit FROM fishweb""",
)

print("\n--- 4. full sync (per-row correlated update) ---")
t = time.time()
cur.execute("""UPDATE fishtarget SET target_click_count_web_open = (
  SELECT COUNT(1) FROM fishclick WHERE fishclick_type='web' AND fishclick_target_uuid = fishtarget.target_uuid)""")
print("%-42s %8.1f ms" % ("sync target web counts", (time.time() - t) * 1000))
t = time.time()
cur.execute("""UPDATE fishweb SET fishweb_progress_open = (
  SELECT COUNT(1) FROM fishclick WHERE fishclick_type='web' AND fishclick_web_uuid = fishweb.fishweb_uuid)""")
print("%-42s %8.1f ms" % ("sync fishweb progress", (time.time() - t) * 1000))

print("\n--- 5. target list search ---")
timeit(
    "target search",
    """SELECT * FROM fishtarget WHERE (target_username LIKE ? OR target_mail LIKE ?
 OR target_phone LIKE ? OR target_department LIKE ?) ORDER BY target_id DESC LIMIT 20 OFFSET 0""",
    ["%张%"] * 4,
)
timeit(
    "target count",
    """SELECT count(*) FROM fishtarget WHERE (target_username LIKE ? OR target_mail LIKE ?
 OR target_phone LIKE ? OR target_department LIKE ?)""",
    ["%张%"] * 4,
)

con.close()
