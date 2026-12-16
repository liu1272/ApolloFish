import os, random, shutil, sqlite3, threading, time, statistics

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "bench.db")


def run(mode, seconds=8):
    db = os.path.join(BASE, "conc_%s.db" % mode)
    if os.path.exists(db):
        os.remove(db)
    shutil.copy(SRC, db)
    w = sqlite3.connect(db, timeout=30, isolation_level=None)
    wc = w.cursor()
    if mode == "wal":
        wc.execute("PRAGMA journal_mode=WAL")
        wc.execute("PRAGMA synchronous=NORMAL")
    wc.execute("PRAGMA busy_timeout=5000")

    stop = threading.Event()
    write_stats = {"ok": 0, "err": 0, "max_ms": 0.0, "err_msg": ""}

    def writer():
        i = 0
        while not stop.is_set():
            t = time.time()
            try:
                wc.execute(
                    """INSERT INTO fishclick (fishclick_uuid,fishclick_type,fishclick_web_uuid,
                    fishclick_target_uuid,fishclick_name,fishclick_time_create,fishclick_time_record)
                    VALUES (?,?,?,?,?,?,?)""",
                    (
                        "w%d_%d" % (time.time(), i),
                        "web",
                        "web0",
                        "t000001",
                        "x",
                        "2026-10-26 10:00:00",
                        "2026-10-26 10:00:30",
                    ),
                )
                write_stats["ok"] += 1
            except Exception as e:
                write_stats["err"] += 1
                write_stats["err_msg"] = str(e)[:80]
            dt = (time.time() - t) * 1000
            write_stats["max_ms"] = max(write_stats["max_ms"], dt)
            i += 1
            time.sleep(0.01)

    lat = []
    errs = 0

    def reader():
        nonlocal errs
        r = sqlite3.connect(db, timeout=30, isolation_level=None)
        rc = r.cursor()
        rc.execute("PRAGMA busy_timeout=5000")
        end = time.time() + seconds
        while time.time() < end:
            t = time.time()
            try:
                rc.execute("""SELECT fishclick_web_uuid, COUNT(*), SUM(CASE WHEN fishclick_time_record <> '' THEN 1 ELSE 0 END)
                    FROM fishclick WHERE fishclick_type='web' GROUP BY fishclick_web_uuid""").fetchall()
                rc.execute("""SELECT count(*) FROM fishclick LEFT JOIN fishtarget
                    ON fishclick.fishclick_target_uuid=fishtarget.target_uuid
                    WHERE fishclick_name LIKE '%x%' OR fishtarget.target_mail LIKE '%x%'""").fetchall()
                lat.append((time.time() - t) * 1000)
            except Exception as e:
                errs += 1
            time.sleep(0.02)
        r.close()

    th_w = threading.Thread(target=writer)
    th_r = threading.Thread(target=reader)
    th_w.start()
    th_r.start()
    th_r.join()
    stop.set()
    th_w.join()
    w.close()
    if lat:
        lat.sort()
        p50 = lat[len(lat) // 2]
        p95 = lat[int(len(lat) * 0.95) - 1]
        print(
            "%-6s reads=%4d p50=%7.1fms p95=%7.1fms max=%7.1fms | writes ok=%4d err=%3d max=%7.1fms %s"
            % (
                mode,
                len(lat),
                p50,
                p95,
                lat[-1],
                write_stats["ok"],
                write_stats["err"],
                write_stats["max_ms"],
                write_stats["err_msg"],
            )
        )
    else:
        print(mode, "no reads", errs)


print("concurrent writer + panel-style reader (SQLite)")
run("delete")
run("wal")
