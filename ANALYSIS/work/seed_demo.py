"""为本地演示库灌入仿真数据（结构完全按 v1.0.10 真实 schema）。"""

import json
import os
import random
import sqlite3
import sys

DB = sys.argv[1] if len(sys.argv) > 1 else "demo_app.db"
N_TARGET = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
N_CLICK = int(sys.argv[3]) if len(sys.argv) > 3 else 60000

random.seed(20261026)

con = sqlite3.connect(DB)
cur = con.cursor()

depts = ["技术部", "市场部", "财务部", "人事部", "运营部", "客服部", "法务部", "采购部"]
names = [
    "张伟",
    "王芳",
    "李娜",
    "刘洋",
    "陈静",
    "杨帆",
    "赵磊",
    "黄敏",
    "周涛",
    "吴静",
    "徐磊",
    "孙丽",
    "马超",
    "朱琳",
    "胡军",
    "郭敏",
]
uas = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/17.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/119.0 Mobile",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 Chrome/86.0 Safari/537.36",
]

web_uuid = "aaaaaaaabbbbccccddddeeeeeeeeeeee"
mail_uuid = "11111111222233334444555555555555"

cur.execute(
    """INSERT OR REPLACE INTO fishweb
 (fishweb_uuid,fishweb_name,fishweb_state,fishweb_templateid,fishweb_listen_ip,fishweb_listen_port,
  fishweb_listen_domain,fishweb_tls_key,fishweb_tls_crt,fishweb_data_store_mode,fishweb_data_mask_position,
  fishweb_data_mask_ratio,fishweb_data_mask_fields,fishweb_progress_open,fishweb_progress_write,
  fishweb_time_create,fishweb_time_update)
 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    (
        web_uuid,
        "2026Q4 安全意识演练-网页",
        "run",
        1,
        "0.0.0.0",
        8080,
        "",
        "",
        "",
        "default",
        "middle",
        50,
        "[]",
        N_CLICK // 3,
        N_CLICK // 3 // 3,
        "2026-10-20 09:00:00",
        "2026-10-26 18:00:00",
    ),
)

cur.execute(
    """INSERT OR REPLACE INTO fishmail
 (fishmail_uuid,fishmail_web_enable,fishmail_web_uuid,fishmail_state,fishmail_name,fishmail_mail_title,
  fishmail_mail_text,fishmail_file_enable,fishmail_file_type,fishmail_filet_ype,fishmail_file_name,
  fishmail_file_path,fishmail_file_password,fishmail_hint_content,fishmail_demo_type,fishmail_demo_config,
  fishmail_receipt_trace,fishmail_templateid,fishmail_smtp_address,fishmail_smtp_port,fishmail_smtp_username,
  fishmail_smtp_password,fishmail_smtp_encrypt,fishmail_send_mail,fishmail_send_name,fishmail_send_sleep,
  fishmail_return_address,fishmail_progress_sendtrue,fishmail_progress_sendfalse,fishmail_progress_sendall,
  fishmail_progress_open,fishmail_progress_download,fishmail_progress_submit,fishmail_time_create,fishmail_time_update)
 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    (
        mail_uuid,
        "open",
        web_uuid,
        "run",
        "2026Q4 安全意识演练-邮件",
        "【重要】关于第四季度绩效复核的通知",
        "<p>请查收附件。</p>",
        "open",
        "exe",
        "exe",
        "Q4_绩效复核.exe",
        "",
        "",
        "<p>提示</p>",
        "exe",
        "",
        1,
        1,
        "smtp.example.com",
        465,
        "notice@example.com",
        "P@ssw0rd-demo",
        "ssl",
        "notice@example.com",
        "人事部",
        5,
        "notice@example.com",
        N_TARGET // 2,
        0,
        N_TARGET,
        0,
        0,
        0,
        "2026-10-20 09:00:00",
        "2026-10-26 18:00:00",
    ),
)

rows = []
for i in range(N_TARGET):
    tu = "t%08d" % i
    rows.append(
        (
            tu,
            "mail",
            web_uuid,
            mail_uuid,
            names[i % len(names)],
            "user%d@corp.example.com" % i,
            "138%08d" % i,
            depts[i % len(depts)],
            "success" if i % 10 else "fail",
            0,
            "",
            "2026-10-%02d 10:%02d:00" % (i % 7 + 20, i % 60),
            "",
            "",
            0,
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
    """INSERT OR REPLACE INTO fishtarget
 (target_uuid,target_type,target_web_uuid,target_mail_uuid,target_username,target_mail,target_phone,
  target_department,target_mail_state,target_mail_retry,target_mail_log,target_time_send,target_time_success,
  target_time_fail,target_click_count_mail_open,target_click_count_mail_download,target_click_count_mail_running,
  target_click_count_web_open,target_click_count_web_submit,target_click_time_mail_open,
  target_click_time_mail_download,target_click_time_mail_running,target_click_time_web_open,
  target_click_time_web_submit)
 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    rows,
)

rows = []
for i in range(N_CLICK):
    tu = "t%08d" % random.randrange(N_TARGET)
    ctype = "web" if i % 3 else "mail"
    d = random.randrange(7)
    hh, mm = random.randrange(8, 22), random.randrange(60)
    ts = "2026-10-%02d %02d:%02d:%02d" % (20 + d, hh, mm, random.randrange(60))
    content = json.dumps(
        [
            {
                "name": "username",
                "value": "user%d@corp.example.com" % random.randrange(N_TARGET),
            },
            {"name": "password", "value": "Demo%04d!" % random.randrange(9999)},
        ],
        ensure_ascii=False,
    )
    face = json.dumps(
        {
            "ipv4": "10.%d.%d.%d"
            % (random.randrange(256), random.randrange(256), random.randrange(256)),
            "ipv6": "",
            "user-agent": random.choice(uas),
        },
        ensure_ascii=False,
    )
    rows.append(
        (
            "c%08d" % i,
            ctype,
            web_uuid,
            mail_uuid,
            tu,
            names[i % len(names)],
            "139%08d" % i,
            "user%d@corp.example.com" % random.randrange(N_TARGET),
            content,
            face,
            ts,
            ts if i % 3 == 0 else "",
            random.randrange(1, 300),
            "",
        )
    )
cur.executemany(
    """INSERT OR REPLACE INTO fishclick
 (fishclick_uuid,fishclick_type,fishclick_web_uuid,fishclick_mail_uuid,fishclick_target_uuid,
  fishclick_name,fishclick_phone,fishclick_mail,fishclick_content,fishclick_face,
  fishclick_time_create,fishclick_time_record,fishclick_time_dwell,fishclick_time_close)
 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    rows,
)

con.commit()
print(
    "targets=%d clicks=%d db=%s (%.1f MB)"
    % (N_TARGET, N_CLICK, DB, os.path.getsize(DB) / 1048576)
)
for t in ("fishclick", "fishtarget", "fishweb", "fishmail"):
    print("  %-10s %d" % (t, cur.execute("select count(*) from " + t).fetchone()[0]))
con.close()
