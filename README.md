# ApolloFish v1.0.10 — 逆向分析 / 性能缺陷 / 修复包

本目录包含对 **ApolloFish 安全风险演练平台 v1.0.10**（Linux + Windows 双版本）的完整逆向分析、
"部署后非常卡"的根因定位，以及可直接落地的修复产物。

提供两个版本，按需选用：

| 版本 | 二进制 | 特点 |
|---|---|---|
| **A. 保留授权** | `*_amd64.patched` | 只修卡顿；仍需激活 license；登录正常 |
| **B. 免授权 + BasicAuth** | `*_amd64_fixed` + `GATE/apollofish-gate-linux` | 去掉 license 校验、**保留面板登录**，最外层加 HTTP BasicAuth；同时修掉卡顿 |

> B 版部署见 **`FIX/部署-免授权版.md`**。

---

## 一句话结论

> 卡顿不是服务器性能问题：**首页每 30 秒把整张 `fishclick` 上钩表拉一遍**
> （6 万条数据 = 25.8 MB JSON / 次，无 gzip，无分页），前端再在浏览器里逐行 `JSON.parse`；
> 叠加 SQLite 默认 rollback journal（写锁阻塞读）、`/home/mail` 全表扫描、
> 15 MB 前端资源零缓存，共同造成"卡死"。

数据规模上界（实测）：

| fishclick 行数 | 单次轮询体积 | 体验 |
|---|---|---|
| 6 000 | ≈ 2.6 MB | 轻微卡顿 |
| 60 000 | ≈ 25.8 MB | 明显卡死，每 30s 一次 |
| 200 000 | ≈ 86 MB | 基本不可用 |

---

## 目录结构

```
ApolloFish/
├─ ApolloFish_v1.0.10_linux_amd64             原版（Linux）
├─ ApolloFish_v1.0.10_windows_amd64.exe       原版（Windows）
├─ ApolloFish_v1.0.10_linux_amd64.patched     A 版：只修卡顿（保留授权）
├─ ApolloFish_v1.0.10_windows_amd64.exe.patched
├─ ApolloFish_v1.0.10_linux_amd64_fixed       ★ B 版：免 license + 修卡顿（保留登录）
├─ ApolloFish_v1.0.10_windows_amd64.exe_fixed.exe
│
├─ GATE/                                      前置网关（BasicAuth + gzip + 缓存）
│  ├─ apollofish-gate-linux                   ★ 单文件可执行，不依赖 nginx
│  ├─ apollofish-gate.exe
│  └─ main.go                                 源码（可改多账号/缓存策略）
│
├─ FIX/                                       修复包（可直接落地）
│  ├─ 部署-免授权版.md                        ★ B 版部署步骤（先看这个）
│  ├─ README-修复说明.md                      A 版说明 + 根因分析
│  ├─ apply_db_fix.sh                         SQLite WAL + 索引，一键
│  ├─ fix_db.sql
│  ├─ nginx-apollofish.conf                   gzip + 强缓存 + 20s 微缓存
│  ├─ apollofish.service                      systemd（GIN_MODE=release）
│  └─ apollofish-gate.service                 网关 systemd 单元
│
├─ REPORT/
│  ├─ ApolloFish-逆向与性能分析报告.md        完整报告（含 Mermaid 图）
│  └─ CLUEBOARD.md                            凭据 / 路径 / 否定证据 / 常量
│
└─ ANALYSIS/
   ├─ recovered/
   │  ├─ schema.sql                           运行实例导出的 12 张表结构
   │  ├─ models_generated.go                  恢复出的 gorm 模型（Go 代码）
   │  └─ key_functions.md                     关键函数反编译整理（可读 Go）
   ├─ work/                                   分析工作区
   │  ├─ frontend/                            从 go:embed 提取的前端源码（122 文件）
   │  ├─ patch_frontend.py                    二进制补丁脚本（可复现，已验证 md5 一致）
   │  ├─ bench_sql.py / bench_fix.py / ...    性能基准与并发复现脚本
   │  ├─ data/app.db                          本地实例生成的库（空表）
   │  └─ apollo_symbols.txt 等                符号 / 资源名 / gorm tag 清单
   └─ ida/ApolloFish_v1.0.10_linux_amd64.i64  IDA 数据库（588 MB，可删，重建约 12 分钟）
```

---

## 快速落地（Linux）

```bash
# 0) 停服 + 备份
systemctl stop apollofish
cp -a /opt/apollofish/data /opt/apollofish/data.bak-$(date +%F)

# 1) 换修复版二进制（与原版等长，仅改了内嵌 JS 的一处请求参数）
cp ApolloFish_v1.0.10_linux_amd64.patched /opt/apollofish/
chmod +x /opt/apollofish/ApolloFish_v1.0.10_linux_amd64.patched

# 2) 数据库优化（WAL + 索引，自动备份 + 校验）
sudo APP_DIR=/opt/apollofish SERVICE=apollofish ./FIX/apply_db_fix.sh

# 3) 用 systemd 单元启动（含 GIN_MODE=release）
sudo cp FIX/apollofish.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl start apollofish
```

验证：

```bash
curl -s http://127.0.0.1:<port>/<panel_path>/assets/home-Bu1Ad_Cg.js | grep -c 'limit:2e3'   # 应输出 1
sqlite3 /opt/apollofish/data/app.db "PRAGMA journal_mode;"                                  # 应输出 wal
```

**注意**：补丁会把首页"终端分布 / 浏览器分布"的统计口径从"全部"改为"最近 2000 条 web 上钩记录"
（KPI / 趋势图来自服务端聚合，不受影响）。如需全量精确，请只做第 2、3 步 + nginx（见 `FIX/README-修复说明.md`）。

---

## 修复效果（实测）

| 指标 | 修复前 | 修复后 |
|---|---|---|
| 首页单次轮询响应体 | 25.81 MB / 40 000 行 | 1.29 MB / 2 000 行 |
| 首页列表 SQL | 264 ms | 20 ms（+索引） |
| 浏览器主线程 | 4 万次 `JSON.parse`，数秒阻塞 | 百毫秒级 |
| 发信期写入吞吐（8s） | 82 次 | 668 次（WAL） |
| 单次写延迟峰值 | 163 ms | 7 ms |
| 前端首屏 | 2 MB+ 未压缩、不可缓存 | gzip + 30 天 immutable |

---

## 逆向方法（可复现）

1. `go version -m` → `apollofish/cmd/server`，Go 1.23.2，gin + gorm + glebarez/sqlite（modernc，纯 Go）+ go:embed。
2. stripped 但 pclntab 保留 → IDA 9.3 + `golang.dll` 恢复 **20 221 个函数**（其中业务函数约 590 个）。
3. `dist/` 经 `go:embed` 原样进入 `.rodata` → 直接从运行实例拉取 122 个前端文件（15 MB）。
4. 首次启动自动生成 `data/app.db` → 导出完整 schema（12 表 / 20 索引），与 gorm tag 对齐。
5. 用真实 schema 造 2 万目标 / 6 万上钩记录，跑反编译等价的 SQL 复现瓶颈，再逐项验证 WAL / 索引 / LIMIT 的收益。
6. 补丁为**等长字节替换**（embed 按长度索引），并做了四重校验：`go version -m` 元信息正常、`node --check` 语法通过、
   实测启动后 HTTP 返回 `limit:2e3`、重复执行补丁脚本 md5 完全一致。

---

## 已知遗留

- `/api/home/mail` 仍全表扫描（服务端 CPU），可用 nginx 20s 微缓存缓解；根治需改源码。
- `fishmail_edit` 页面 `/api/fishtarget/search` 不分页（任务目标多时返回全部目标）。
- 未激活授权时所有 API 返回 `403 authorization_required`，因此真实接口的业务逻辑测试未进行。
- 上游 GitHub（safe1024/apollofish）只发布二进制，无源码；本次为**逆向恢复**，非官方源码。
