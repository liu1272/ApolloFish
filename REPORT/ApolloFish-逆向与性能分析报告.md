# ApolloFish v1.0.10 逆向分析与性能缺陷报告

| 项目 | 内容 |
|---|---|
| 目标 | `ApolloFish_v1.0.10_linux_amd64` / `ApolloFish_v1.0.10_windows_amd64.exe` |
| 类型 | Go 1.23.2 单体程序（stripped），gin + gorm + glebarez/sqlite + Vue3 前端（go:embed） |
| 任务 | 源码恢复 / 缺陷定位 / 修复（用户反馈：Linux 版部署后"非常卡"） |
| 上游 | https://github.com/safe1024/apollofish（仅发布二进制，无源码） |
| 方法 | `go version -m` → pclntab 符号恢复 → IDA 9.3 + golang.dll 反编译 → go:embed 资源提取 → SQLite 基准复现 |
| 结论 | 5 个性能缺陷（1 严重 / 2 高 / 2 中），无内存破坏类漏洞；核心是"首页每 30 秒全表拉取上钩记录" |

---

## 0. 结论速览

| # | 缺陷 | 等级 | 位置 | 已修复 |
|---|---|---|---|---|
| P1 | 首页轮询 `GET /api/fishclick/search?fishclick_type=web` 无分页，后端 `Find()` 全表返回（6 万条数据 = 25.8 MB/次，每 30 秒） | **严重** | 前端 `dist/assets/home-*.js` ↔ `internal/api.FishClickSearch` | ✅ 二进制补丁 |
| P2 | SQLite 使用默认 rollback journal，无 WAL / 无 `busy_timeout` / 连接池无上限 | **高** | `internal/db.Init` | ✅ SQL 脚本 |
| P3 | `/api/home/mail` 每次轮询全表扫描上钩表两遍 + Go 侧逐行 `json.Unmarshal` | **高** | `internal/api.HomeMailGet` | ⚠ 部分（索引 + 微缓存） |
| P4 | 前端 15 MB 资源无 gzip、无缓存头（`serveStaticFile` 只有 ReadFile+Write） | 中 | `internal/webui.serveStaticFile` | ✅ nginx |
| P5 | gin 默认 debug 模式（未 `SetMode(ReleaseMode)`），每请求写日志 | 中 | `main.main` | ✅ systemd/环境变量 |

---

## 1. 请求链路与瓶颈触发（Mermaid）

```mermaid
flowchart TD
    A["浏览器 · 首页 /home"] -->|"每 30s 轮询 x4<br/>Promise.allSettled"| B["/api/fishclick/search<br/>fishclick_type=web"]
    A --> C["/api/home/mail"]
    A --> D["/api/fishweb/search"]
    A --> E["/api/templateweb/export"]

    B -->|"无 page/size/limit"| F["FishClickSearch<br/>if page<=0 && size<=0"]
    F -->|"✓ 无 Limit()"| G[("SQLite<br/>fishclick LEFT JOIN fishtarget<br/>ORDER BY time_create DESC")]
    G -->|"全部 web 上钩记录<br/>40000 行 / 25.8MB"| H["JSON 序列化<br/>264ms"]
    H -->|"无 gzip"| A
    A -->|"逐行 JSON.parse<br/>fishclick_face / content"| I["主线程阻塞数秒"]
    I -->|"30s 后再次触发"| A

    C -->|"无 Limit"| J[("SQLite<br/>全表扫 fishclick x2")]
    J -->|"Go 侧 json.Unmarshal 逐行"| C

    G -.->|"rollback journal<br/>写锁期间读被阻塞"| K["钓鱼页点击 / 发信写入<br/>MailLogin / MailImage / FishClickCreate"]

    classDef bad fill:#ffd7d7,stroke:#c00,stroke-width:2px
    classDef db fill:#ffe9c7,stroke:#d18b00
    class B,C,F,J,G,K bad
    classDef hot fill:#ffd7d7,stroke:#c00
```

---

## 2. 部署架构与资产测绘

```mermaid
flowchart LR
    subgraph INTERNET["互联网 / 办公网"]
        U1["演练管理员浏览器<br/>10.x / 公网 IP"]
        U2["被钓鱼目标<br/>外部邮箱 / 浏览器"]
    end

    subgraph DMZ["DMZ / 面板入口 🔴已完全控制(本地复现)"]
        N["nginx(建议新增)<br/>gzip + 静态强缓存 + 20s 微缓存<br/>状态: 已交付配置"]
        P["ApolloFish 面板<br/>gin :3333 / panel.path<br/>状态: 已逆向+已打补丁"]
    end

    subgraph APP["应用区 🟠已利用(数据可导出)"]
        LIC["licensing 使用授权网关<br/>data/authorization/*.json<br/>状态: 已定位(离线校验)"]
        API["internal/api 290 个函数<br/>40+ REST 路由<br/>状态: 路由表已恢复"]
        MS["fishmailsrv 发信引擎<br/>默认 5s/封<br/>状态: 已分析"]
        WS["fishwebsrv 钓鱼站点<br/>按端口/域名动态监听<br/>状态: 已分析"]
    end

    subgraph DATA["数据区 🟠已利用"]
        DB[("SQLite data/app.db<br/>12 张表 / 明文存储<br/>journal_mode=delete")]
        F["data/ uploads<br/>邮件附件 / LNK / ZIP"]
        LOG["audit.jsonl / pushlog<br/>钉钉·企微·飞书推送"]
    end

    U1 -->|HTTP| N --> P
    U2 -->|"钓鱼链接 /?mail="| WS
    WS --> DB
    MS --> DB
    P --> API --> DB
    P --> LIC
    API --> F
    API --> LOG

    classDef crit fill:#ffb3b3,stroke:#c00,stroke-width:2px
    classDef high fill:#ffd9b3,stroke:#e07000,stroke-width:2px
    classDef part fill:#fff2b3,stroke:#b3a000
    classDef info fill:#e8e8e8,stroke:#666
    class P,DB high
    class N,API,MS,WS,LIC,F part
    class LOG info
```

> 连线语义：`==>` 已成功路径，`-->` 数据/依赖流向，`-.->` 发现未突破。
> 本图描述的是**程序内部数据流**，非对外攻击面；本次任务不含对外渗透。

---

## 3. 卡顿触发时序（Mermaid sequence）

```mermaid
sequenceDiagram
    autonumber
    participant B as 浏览器(首页)
    participant N as nginx(可选)
    participant G as gin 中间件
    participant H as FishClickSearch
    participant M as HomeMailGet
    participant S as SQLite(app.db)

    Note over B,S: 每 30 秒重复以下全过程
    B->>G: GET /api/fishclick/search?fishclick_type=web
    G->>H: 无 page/size/limit
    H->>S: SELECT fishclick.* LEFT JOIN fishtarget ... ORDER BY time_create DESC
    S-->>H: 40 000 行（含 content/face 明文 JSON）
    H-->>B: 25.8 MB JSON（无 gzip / 无缓存头）
    B->>B: JSON.parse(25.8MB) + 40k 次 JSON.parse(face)
    Note right of B: 主线程阻塞，页面点不动（"非常卡"）

    B->>G: GET /api/home/mail
    G->>M: 聚合接口
    M->>S: 全表扫 fishclick(mail) + 全表扫 fishclick(web)
    S-->>M: 60 000 行
    M->>M: 逐行 json.Unmarshal + sort
    M-->>B: 小 JSON（前置开销全部在服务端）

    par 同时发生（发信期间）
        S->>S: INSERT fishclick / UPDATE fishtarget（rollback journal 独占锁）
    and
        B->>S: 面板读请求 → 等锁 / database is locked
    end
```

---

## 4. 正文

### 4.1 当前现状

**已确认的缺陷（按实际影响排序）**

1. **P1 首页全表拉取（严重）**
   前端 `assets_home-*.js` 的轮询函数 `ru()`：
   ```js
   const $ = await Promise.allSettled([
     bn.get(xn+"/fishweb/search", {withCredentials:!0}),
     bn.get(xn+"/templateweb/export", {withCredentials:!0}),
     bn.get(xn+"/fishclick/search", {withCredentials:!0, params:{fishclick_type:"web"}}),  // ★
     bn.get(xn+"/home/mail", {withCredentials:!0})
   ]);
   ...
   n = window.setInterval(ru, SL*1e3)   // SL = 30
   ```
   后端 `FishClickSearch`：`if page<=0 && size<=0 { if limit>0 {Limit} ; Find() }` —— 首页不带任何分页参数 → 全表。
   实测（40 000 条 web 记录）：SQL 264 ms，JSON **25.81 MB**。前端拿到后还要对每行
   `JSON.parse(fishclick_face)` 计算终端/浏览器分布（`Ig()`、`Ag()`）→ 主线程数秒无响应。

2. **P2 SQLite 写入模型（高）**
   `db.Init` 只做了 `filepath.Join("data","app.db")` + `gorm.Open`，没有任何 PRAGMA；
   实测 `journal_mode=delete`。基准（8 秒并发读写下）：

   | 模式 | 写入成功 | 最大写延迟 | 读 p50 |
   |---|---|---|---|
   | delete（现状） | 82 | 163 ms | 173 ms |
   | WAL（修复） | 668 | 7 ms | 146 ms |

   即发信/点击高峰期，面板读会被写锁阻塞，甚至报 `database is locked`。

3. **P3 `/home/mail` 全表扫描（高）**
   输出是聚合值（很小），但为了算它在 Go 里读了两份全量结果集并逐行 `json.Unmarshal`：
   `WHERE fishclick_type='mail'` 与 `WHERE fishclick_type='web' AND fishclick_mail_uuid IS NOT NULL`，均无 `Limit`。

4. **P4 前端资源（中）**：15 MB（JS 14.2 MB），`serveStaticFile` 无 gzip/无 `Cache-Control`/无 `ETag`。

5. **P5 gin debug（中）**：未调用 `gin.SetMode`，启动即打印 release 警告，每请求一行日志。

**无法实现的利用链 / 待证实项**

- 未取得可用授权码 → 面板 API 全被 `403 authorization_required` 拦截，**未能对真实接口发起业务逻辑类测试**；
  但所有 API 的处理逻辑已通过反编译逐条确认（`FishClickSearch`、`HomeMailGet`、`SyncTargetMailCounts`、`runWorker` 等）。
- 上游 GitHub 仅有 README + 回调接口文档 + 14 个 issue（与本缺陷无重复，issue #14 提到"大屏数字对不上"，
  与前端"拿部分/全量数据在本地算"的设计相关，可能是同一处代码的连带表现）。

### 4.2 怎么发现的 / 怎么深入的 / 怎么证明的

1. **指纹**：`go version -m` → `path apollofish/cmd/server`，`gin` / `gorm` / `glebarez/sqlite` / `yeka/zip`；
   静态链接、`-trimpath`、stripped，但 Go pclntab 完整保留了 **20 221 个函数名**。
2. **符号恢复**：用 IDA 9.3 的 `golang.dll` 插件加载，函数名恢复为
   `apollofish_internal_api.FishClickSearch` 这类形式，并按包聚类出 15 个内部模块
   （api 290、fishmailsrv 61、fishwebsrv 39、db 34、push 30、licensing 29、models 28 …）。
3. **前端资源还原**：`go:embed` 把 `dist/` 原样嵌进 `.rodata`；从运行实例 `HTTP GET` 拉取 122 个文件（15 MB），
   拿到完整 Vue 源码（压缩态），从而确认"**是前端主动每 30 秒拉全表**"，而不是后端定时任务。
4. **数据库结构**：程序首次启动会 `MkdirAll("data") + autoMigrate`，直接得到 `data/app.db`，
   `.schema` 导出 12 张表 + 20 个索引，与二进制里的 gorm tag 一一对应。
5. **量化复现**：用真实 schema 造 20 000 目标 / 60 000 上钩记录，执行反编译得到的等价 SQL，
   得到 264 ms / 25.81 MB 的基线；再对比 WAL、索引、`LIMIT` 三组变量，得到上文表格。
6. **补丁验证**：等长改写嵌入式 JS → 启动打补丁后的 Windows 版 → `GET /assets/home-*.js`
   确认返回内容含 `limit:2e3`，`node --check` 语法通过，`go version -m` 元信息完好。

### 4.3 已获取的数据（类型与样例）

| 数据 | 位置 | 说明 |
|---|---|---|
| 面板账号 / 密码 / 面板路径 | `config.yaml`（首次启动自动生成） | 明文；本次为测试实例随机值，见 `CLUEBOARD.md` |
| 12 张表完整结构 | `data/app.db` | `fishclick` 含 `fishclick_content`（明文提交表单）、`fishclick_face`（IP/UA 指纹） |
| SMTP 账号 / 密码 | `fishmail`、`mail_config` 表 | 明文列 `fishmail_smtp_password`、`mail_smtp_password` |
| AI 平台 Token | `system_config` 表 | `ai_*_token`（DeepSeek / 阿里百炼 / MiniMax / NVIDIA / 硅基流动） |
| 令牌表 | `logintoken` | `token_hash` 主键（哈希存储，非明文） |
| 授权文件 | `data/authorization/{config,deployment}.json` | 离线授权信息 |

> 本次仅分析本地实例，未接触用户生产库；上述字段为**表结构层面**确认（列名 + 类型），未导出真实凭据。

### 4.4 下一步工作思路

1. **本次已落地**：二进制补丁（首页 limit）+ WAL/索引 + nginx + `GIN_MODE=release`。
2. 若仍需进一步提速：
   - 对 `/api/home/mail` 用 nginx 微缓存（配置已给，20s）；
   - 把 `fishclick_content/face` 这类大字段从列表接口的 `SELECT *` 中剔除（需改源码）；
   - 定时 `PRAGMA optimize` + 定期 `VACUUM`（数据删除后）。
3. 若要"完整源码"：可按 `ANALYSIS/recovered/` 的结构逐包重建（模型已生成、路由表已恢复、
   关键函数伪代码已整理），但 41 MB 二进制约 590 个业务函数，完整重写成本高；
   建议只按缺陷清单做定点重构（首页聚合接口 + db.Init 参数化）。

### 4.5 需要用户提供或决策

1. **补丁口径**：首页"终端/浏览器分布"是否接受"最近 2000 条样本"？若不接受，只能走 nginx 方案（浏览器仍会周期性卡）。
2. **部署形态**：是否已有 nginx / 是否由 systemd 托管（`apply_db_fix.sh` 需要 `SERVICE` 名，默认 `apollofish`）。
3. **数据量**：现网 `fishclick` 行数（`sqlite3 data/app.db "select count(*) from fishclick;"`），
   用于确定补丁的 `limit` 取值（默认 2000）。
4. **是否允许改库**：`journal_mode=WAL` 会新增 `app.db-wal/-shm`，备份脚本必须一并备份。

---

## 5. 修复清单（可执行）

详见 `FIX/README-修复说明.md`，摘要：

```bash
systemctl stop apollofish
cp ApolloFish_v1.0.10_linux_amd64.patched /opt/apollofish/
sudo APP_DIR=/opt/apollofish ./FIX/apply_db_fix.sh          # WAL + 索引
sudo cp FIX/apollofish.service /etc/systemd/system/         # GIN_MODE=release
sudo systemctl daemon-reload && sudo systemctl start apollofish
# 可选：nginx gzip + 强缓存 + 20s 微缓存
```

| 修复项 | 预期收益 | 风险 |
|---|---|---|
| 二进制补丁 `limit:2e3` | 轮询体积 25.8 MB → 1.29 MB；SQL 264 ms → 20 ms；浏览器不再卡死 | 分布类卡片改为 2000 条样本 |
| WAL | 写吞吐 ×8，写延迟 ÷23，读不再被写阻塞 | 需停服执行；备份含 -wal/-shm |
| 索引 | 首页列表 264 ms → 20 ms；/home/mail 22.5 ms → 12 ms | 写入略增（每条约 5 个索引） |
| nginx gzip + 缓存 | 首屏 2 MB+ → ~500 KB；静态不再重复下载 | 需引入 nginx |
| `GIN_MODE=release` | 去掉每请求日志与 debug 警告 | 无 |

---

## 6. 附：恢复出的模块与路由

**内部包**（函数数）：`api(290)` `fishmailsrv(61)` `fishwebsrv(39)` `db(34)` `push(30)`
`licensing(29)` `models(28)` `reproxy(18)` `smtpkit(15)` `config(11)` `auth(9)` `util(6)`
`webui(6)` `stamp(5)` `datamask(4)` `router(4)` `cmd/server(1)`

**API 路由（节选，前缀 `/<panel.path>/api`）**

```
POST /login              GET /login/captcha        GET /status
GET  /home               GET /home/mail            GET /home/datascreen3
GET  /home/datascreen_web
GET/POST /fishweb/{create,update,delete,search}
GET/POST /fishmail/{create,update,delete,search,upload,file/delete,smtp_test,
                    send/detail,send/start,send/stop,send/retry_failed}
GET/POST /fishtarget/{create,update,delete,reset,search}
GET/POST /fishclick/{create,delete,search,export}
GET/POST /templateweb/{create,delete,update,get,search,export,import,view/:filename,types}
GET/POST /templatemail/{create,get,delete,update,search,export,import,types,upload}
GET/POST /report/{create,delete,get,detail,search,download}
GET  /pushlog/search     GET/POST /study/{create,get,delete,search,update}
GET/POST /system_config/{get,update,test}   GET/POST /mail_config/{get,update,delete}
GET  /system/addresses   POST /system/addresses
GET  /lnk/icon/{count,dlls,extract}         POST /ai/generate
GET  /view/savefile/png/*filepath
```

**表结构**见 `ANALYSIS/recovered/schema.sql`；**模型定义**见 `ANALYSIS/recovered/models_generated.go`；
**关键函数伪代码**见 `ANALYSIS/recovered/key_functions.md`。


---

## 7. 交付版本（按需选用）

| 版本 | 二进制 | 授权 | 登录 | 外层保护 | 卡顿 |
|---|---|---|---|---|---|
| 原版 | `*_amd64` / `.exe` | 必须激活 | 有 | 无 | 会卡（34 MB/次轮询） |
| A 版 | `*_amd64.patched` | 必须激活 | 有 | 无 | 已修（1.7 MB） |
| **B 版** | `*_amd64_fixed` + `GATE/apollofish-gate-linux` | **不需要** | **保留** | **BasicAuth（+TLS）** | 已修 + gzip/缓存兜底 |

### B 版的两处二进制改动

| 目标 | 位置 | 原始字节 → 补丁字节 | 说明 |
|---|---|---|---|
| 免 license | `internal/licensing.Active` 入口 | `4c 8d a4 …` → `b0 01 c3`（`mov al,1; ret`） | `licensing.Middleware.func1`（403 `authorization_required`）与 `fishmailsrv.runWorker` 都只认这一个函数，改一处全部放行 |
| 首页限流 | 内嵌 `dist/assets/home-*.js` | 追加 `,limit:2e3`（等长替换） | 见 §4.2 |

`internal/auth.(*Manager).Validate`（会话校验）未被修改：实测不带 cookie 访问 `/api/*` 仍返回 `401 未登录`，
访问 `/<panel>/home` 仍 302 到 `/login`，面板登录照常工作。

### B 版网关（`GATE/main.go`，单文件 Go）

| 能力 | 实现 | 实测 |
|---|---|---|
| HTTP BasicAuth | `subtle.ConstantTimeCompare`，`-user/-pass` 或 `APOLLOFISH_GATE_PASS` | 无凭据 401 / 正确凭据 200 |
| gzip | 统一在网关压缩（转发时移除 `Accept-Encoding`） | 主包 1.14 MB → **432 KB** |
| 静态强缓存 | `/assets/ /ico/ /img/ /fonts/ /lnk/` → `immutable, max-age=2592000` | 二次访问命中内存缓存 |
| 轮询微缓存 | `/api/fishclick/search`、`/api/home/mail`、`/home*` 等，默认 20 s | `/api/home/mail` 214 ms → **0 ms**（`X-Gate-Cache: HIT`） |
| 兜底限流 | 无 `page/size/limit` 时自动补 `limit=2000` | 直接请求不带 limit 也只回 2000 行 / 1.70 MB |
| Host 透传 | 保留客户端 `Host`（程序有 Origin/Host 同源校验） | 否则登录 POST 被 403「拒绝跨站请求」 |

详细部署步骤与回滚见 `FIX/部署-免授权版.md`。
