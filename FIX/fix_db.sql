-- =====================================================================
-- ApolloFish v1.0.10  SQLite 优化脚本
--   适用: data/app.db (glebarez/sqlite + modernc.org/sqlite, 无 CGO)
--
--   作用:
--     1) 打开 WAL 日志模式 —— 读不再被写阻塞(发信期间面板不再"假死")
--        journal_mode 是持久化属性, 执行一次即永久生效(重启不丢)
--     2) 补齐热点查询缺失的索引
--     3) 刷新统计信息, 让查询计划器选对索引
--
--   执行前必须先停服务:  systemctl stop apollofish
--   执行:  sqlite3 data/app.db < fix_db.sql
--   校验:  sqlite3 data/app.db "PRAGMA journal_mode; PRAGMA integrity_check;"
-- =====================================================================

-- ---------- 1. WAL (持久化, 只改文件头) ----------
PRAGMA journal_mode = WAL;
PRAGMA wal_autocheckpoint = 1000;   -- 每 1000 页做一次 checkpoint(默认值)

-- ---------- 2. 索引 ----------
-- 首页/列表: WHERE fishclick_type=? ORDER BY fishclick_time_create DESC
--   -> 配合前端 limit 补丁, 查询从 264ms 降到 20ms
CREATE INDEX IF NOT EXISTS idx_af_fishclick_type_time
    ON fishclick(fishclick_type, fishclick_time_create DESC);

-- /api/home/mail 每 30s 扫描全量上钩记录(只取 3 列)
--   -> 覆盖索引, 走 index-only scan, 不再回表
CREATE INDEX IF NOT EXISTS idx_af_fishclick_mail_cover
    ON fishclick(fishclick_mail_uuid, fishclick_time_create, fishclick_time_record);

CREATE INDEX IF NOT EXISTS idx_af_fishclick_web_cover
    ON fishclick(fishclick_web_uuid, fishclick_time_create, fishclick_time_record);

-- 目标列表按任务/类型过滤(邮件任务详情页)
CREATE INDEX IF NOT EXISTS idx_af_fishtarget_mail_uuid_type
    ON fishtarget(target_mail_uuid, target_type);

-- ---------- 3. 统计信息 ----------
PRAGMA optimize;
ANALYZE;

-- ---------- 4. 自检输出 ----------
SELECT 'journal_mode', (SELECT * FROM pragma_journal_mode);
SELECT 'fishclick rows', (SELECT COUNT(*) FROM fishclick);
SELECT 'fishtarget rows', (SELECT COUNT(*) FROM fishtarget);
