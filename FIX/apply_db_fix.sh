#!/usr/bin/env bash
# =====================================================================
# ApolloFish SQLite 修复脚本 (Linux)
#   1. 停服务 -> 备份 -> 应用 fix_db.sql(WAL + 索引) -> 校验 -> 重启
#
# 用法:
#   sudo ./apply_db_fix.sh                     # 默认 APP_DIR=/opt/apollofish
#   sudo APP_DIR=/root/apollo ./apply_db_fix.sh
# =====================================================================
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/apollofish}"
DB="${APP_DIR}/data/app.db"
SERVICE="${SERVICE:-apollofish}"
SQL="$(cd "$(dirname "$0")" && pwd)/fix_db.sql"

ts=$(date +%Y%m%d-%H%M%S)

echo "== ApolloFish DB fix =="
echo "APP_DIR = ${APP_DIR}"
echo "DB      = ${DB}"

[ -f "${DB}" ] || { echo "!! 找不到 ${DB}，请用 APP_DIR 指定程序目录"; exit 1; }
command -v sqlite3 >/dev/null || { echo "!! 需要 sqlite3 (apt install -y sqlite3)"; exit 1; }

echo "[1/5] 停止服务 ${SERVICE}"
systemctl stop "${SERVICE}" 2>/dev/null || echo "   (服务未由 systemd 管理，请确认进程已停止)"
sleep 1
if pgrep -f 'ApolloFish|apollofish' >/dev/null 2>&1; then
  echo "!! 仍有 ApolloFish 进程在运行，请手动结束后重试"; pgrep -af 'ApolloFish|apollofish'; exit 1
fi

echo "[2/5] 备份数据库"
sqlite3 "${DB}" ".backup '${DB}.bak-${ts}'"
ls -lh "${DB}.bak-${ts}"

echo "[3/5] 应用 WAL + 索引"
sqlite3 "${DB}" < "${SQL}"

echo "[4/5] 校验"
sqlite3 "${DB}" "PRAGMA integrity_check;"
MODE=$(sqlite3 "${DB}" "PRAGMA journal_mode;")
echo "journal_mode = ${MODE}"
if [ "${MODE}" != "wal" ]; then echo "!! WAL 未生效"; exit 1; fi

echo "[5/5] 启动服务"
systemctl start "${SERVICE}" 2>/dev/null || echo "   (请手动启动程序)"
echo
echo "完成。若需回滚:"
echo "  systemctl stop ${SERVICE}"
echo "  cp ${DB}.bak-${ts} ${DB} && rm -f ${DB}-wal ${DB}-shm"
echo "  systemctl start ${SERVICE}"
