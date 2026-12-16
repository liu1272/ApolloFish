# ApolloFish v1.0.10 卡顿问题：根因与修复

> 对象：`ApolloFish_v1.0.10_linux_amd64` / `ApolloFish_v1.0.10_windows_amd64.exe`
> 方式：Go 符号恢复（pclntab）+ IDA 9.3 Go 插件反编译 + `go:embed` 前端资源提取 + SQLite 实测
> 结论：**卡顿不是服务器性能不够，是程序自己每 30 秒把整张上钩表拉一遍**

---

## 一、一句话结论

首页（仪表盘）每 30 秒发一次 `GET /<panel>/api/fishclick/search?fishclick_type=web`。
后端 `internal/api.FishClickSearch` 在**没有 page/size/limit 参数时直接 `Find()` 全表**，
于是每次轮询都把**全部 web 上钩记录（含 `fishclick_content` 明文表单、`fishclick_face` 浏览器指纹）
一次性塞成 JSON 返回，前端再在浏览器里逐行 `JSON.parse` 做统计**。

实测（6 万条上钩记录，20 次点击/任务规模）：

| 指标 | 数值 |
|---|---|
| 单次轮询返回行数 | 40 000 行 |
| 单次轮询 JSON 体积 | **25.8 MB** |
| 传输 | 无 gzip（实测无 `Content-Encoding`），约 0.86 MB/s 持续占用，每个打开的标签页一份 |
| 浏览器 | 40 000 行 × 每行 `JSON.parse(fishclick_face)` → 主线程卡死数秒，每 30 秒重来一次 |
| 服务端 | 每次 264 ms SQL + 26 MB 序列化；`/home/mail` 另外再全表扫一遍（40 000 行） |

这就是"用起来非常卡"的直接原因。数据量越大越卡，并且是**线性放大**：
10 万条 → 约 65 MB/次，20 万条 → 约 130 MB/次，基本不可用。

---

## 二、其它 4 个叠加因素（都已给出修复）

| # | 问题 | 证据 | 影响 |
|---|---|---|---|
| 2 | SQLite 处于**默认 rollback journal** 模式，没开 WAL、没设 `busy_timeout`、连接池无上限 | `internal/db.Init` 反编译：只做了 `MkdirAll` + `filepath.Join("data","app.db")` + `gorm.Open`，**没有任何 PRAGMA**；`data/app.db` 实测 `journal_mode=delete` | 发信期间写操作独占锁，面板所有读请求排队/报 `database is locked`；实测写入吞吐 82 次/8s，WAL 下 668 次/8s（8 倍），单次写延迟 163 ms → 7 ms（23 倍） |
| 3 | `/api/home/mail` 每次轮询**全表扫描上钩表两遍**并在 Go 里逐行 `json.Unmarshal` | `HomeMailGet` 反编译：`Find` 无 `Limit`；SQL 为 `SELECT fishclick_mail_uuid, fishclick_time_create, fishclick_time_record FROM fishclick WHERE ...` | 单纯浪费 CPU/IO，数据量大时每次 40~100 ms，且随数据线性增长 |
| 4 | 前端共 **15 MB**（JS 14.2 MB，gzip 后 3.7 MB），无压缩、无缓存头 | 实测 `GET /assets/index-DbySKUTO.js` 返回 1 136 457 B、**无 `Content-Encoding`**、无 `Cache-Control/ETag`；`webui.serveStaticFile` 仅 `ReadFile + Write` | 首次打开慢（公网/弱网尤其明显），每次刷新重新下载 |
| 5 | gin 运行在 **debug 模式** | 二进制含 gin 的 release 提示串且 main 未调用 `gin.SetMode`；启动日志出现 `[WARNING] ... export GIN_MODE=release`、`You trusted all proxies` | 每请求写一行日志，增加 IO；日志无限增长 |

另外两处较重的设计（未改，仅记录）：`fishmail_edit` 页面 `/fishtarget/search` 不分页（任务目标多时一次性返回全部目标）；
`/templateweb/export` 被首页每 30 秒调用（模板少时无感，模板多时偏重）。

---

## 三、已交付文件

```
ApolloFish_v1.0.10_linux_amd64.patched          ← 直接替换原程序（推荐）
ApolloFish_v1.0.10_windows_amd64.exe.patched    ← Windows 版
FIX/
  apply_db_fix.sh        一键：停服 → 备份 → WAL+索引 → 校验 → 起服
  fix_db.sql             WAL + 4 个索引 + ANALYZE
  nginx-apollofish.conf  gzip + 静态强缓存 + 轮询接口 20s 微缓存（可选）
  apollofish.service     systemd（含 GIN_MODE=release）
  README-修复说明.md     本文件
ANALYSIS/
  patch_frontend.py      二进制补丁脚本（可复现/可审查）
  schema.sql             从运行实例导出的完整表结构
  recovered/             恢复出的模型定义与关键函数伪代码
REPORT/
  ApolloFish-逆向与性能分析报告.md
  CLUEBOARD.md
```

---

## 四、二进制补丁做了什么（为什么它安全）

`internal/api.FishClickSearch` 的分支逻辑是：

```go
if page <= 0 && size <= 0 {                 // 首页请求就是这个分支
    if limit := atoi(Query("limit")); limit > 0 {
        db = db.Limit(limit)                // ← 只有带 limit 才限制
    }
    db.Select(...).Order("fishclick_time_create DESC").Find(&rows)
    return rows                              // 裸数组，前端按数组消费
}
```

前端 `dist/assets/home-*.js` 里对应的一句是：

```js
bn.get(xn+"/fishclick/search",{withCredentials:!0,params:{fishclick_type:"web"}})
```

补丁把它改成：

```js
bn.get(xn+"/fishclick/search",{withCredentials:!0,params:{fishclick_type:"web",limit:2e3}})
```

- 只加 `limit`，**不加 page/size**，所以后端仍走同一个分支、仍然返回**裸数组**，
  前端 `Array.isArray(gt.data.data)` 的判断不变，不会出现"列表变空"。
- 尾部只取**最近 2000 条** web 上钩记录（`ORDER BY fishclick_time_create DESC`）。
- `go:embed` 按**文件长度**索引资源，所以补丁必须是**等长替换**：
  加进去 11 字节，就在同一个 JS 文件里把一段用不到的 echarts
  `return console.warn("Not implemented."),null` 缩成 `return 0 ... ,null` 腾出 11 字节。
  文件总长 558 209 B 保持不变，embed 元数据无需改动，**不会破坏二进制结构**。
- 已验证：`go version -m` 仍可正常读取；补丁仅落在该 JS 资源区间内；
  Node `--check` 语法校验通过；**打补丁后的 Windows 版实际启动并成功返回了补丁后的 JS**。

### 补丁带来的唯一行为变化

首页"终端分布 / 浏览器分布"这类**由前端自己统计**的卡片，统计口径从"全部上钩记录"变成
"最近 2000 条上钩记录"（样本，不是全量）。趋势图、任务数、发送/打开/提交等 KPI
来自 `/api/home/mail` 的服务端聚合，**不受影响**。

如果你要求这些分布也必须是全量精确值，就不要用 `.patched` 二进制，改用
`nginx` 的 gzip + 微缓存（能解决带宽与服务端压力，但浏览器端仍会周期性卡顿）；
彻底修法需要厂商改前端，见报告"给厂商的修复建议"。

---

## 五、落地步骤（Linux，3 步）

```bash
# 0. 停服并备份
systemctl stop apollofish
cp -a /opt/apollofish/data /opt/apollofish/data.bak-$(date +%F)

# 1. 换二进制
cp ApolloFish_v1.0.10_linux_amd64.patched /opt/apollofish/
chmod +x /opt/apollofish/ApolloFish_v1.0.10_linux_amd64.patched

# 2. 数据库优化（WAL + 索引，带备份与回滚）
sudo APP_DIR=/opt/apollofish ./FIX/apply_db_fix.sh

# 3. 起服（用 systemd 单元，带 GIN_MODE=release）
sudo cp FIX/apollofish.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl start apollofish
```

只想做最小改动（不换二进制）也行：**只执行第 2 步 + 设置 `GIN_MODE=release`**，
能解决发信期间"假死"和写锁冲突，但首页 25 MB 轮询的问题依旧存在。

---

## 六、效果验证

| 场景 | 修复前 | 修复后 |
|---|---|---|
| 首页单次轮询（60 000 条数据） | 40 000 行 / 25.8 MB / SQL 264 ms | 2 000 行 / 1.29 MB / SQL 20 ms（加索引） |
| 首页 30s 内浏览器主线程占用 | 数秒级阻塞（4 万次 `JSON.parse`） | 百毫秒级 |
| 发信期间面板读写 | 写独占锁，读排队 | WAL：读不阻塞写 |
| 首次打开面板 | 2 MB+ 未压缩、不可缓存 | nginx 后 gzip + 30 天强缓存 |
| 日志 | 每请求一行 + gin debug 警告 | release 模式，仅错误 |

验证方法（替换后）：

```bash
# 1) 确认补丁生效：返回的 JS 里应出现 limit:2e3
curl -s http://127.0.0.1:18080/<panel_path>/assets/home-Bu1Ad_Cg.js | grep -c 'limit:2e3'

# 2) 确认 WAL 生效
sqlite3 /opt/apollofish/data/app.db "PRAGMA journal_mode;"      # 应为 wal

# 3) 观察一次轮询的响应体大小（登录后从浏览器 F12 看 /api/fishclick/search）
```

---

## 七、回滚

```bash
systemctl stop apollofish
cp ApolloFish_v1.0.10_linux_amd64 /opt/apollofish/           # 换回原版
cp /opt/apollofish/data/app.db.bak-<时间戳> /opt/apollofish/data/app.db
rm -f /opt/apollofish/data/app.db-wal /opt/apollofish/data/app.db-shm
systemctl start apollofish
```

`journal_mode=WAL` 是**持久化**属性，写进 DB 文件头；即使换回原版二进制也仍然生效，
不影响原版运行（原版是标准 database/sql + SQLite，天然支持 WAL）。

---

## 八、给厂商的修复建议（如果愿意改代码）

1. 首页不要拉明细：新增 `/api/home/summary`，用 5~6 条聚合 SQL 直接返回
   `终端分布/浏览器分布/每日趋势/KPI`；`fishclick` 明细只走分页接口。
2. `FishClickSearch`：没有 `page/size/limit` 时强制默认值（例如 `limit=200`）并打日志，避免任何调用方把库拉空。
3. `HomeMailGet`：把 Go 侧逐行 `json.Unmarshal` 改成 SQL 聚合（`GROUP BY`），或加时间窗。
4. `db.Init`：DSN 改为 `data/app.db?_pragma=busy_timeout(5000)&_pragma=journal_mode(WAL)&_pragma=synchronous(NORMAL)`，
   并 `sqlDB.SetMaxOpenConns(1)`（SQLite 单写者）。
5. `webui.serveStaticFile`：加 `Cache-Control: immutable` + `ETag`，或直接用 `gin.StaticFS` + gzip 中间件。
6. 默认 `gin.SetMode(gin.ReleaseMode)`。
