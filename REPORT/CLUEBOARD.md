# CLUEBOARD — ApolloFish v1.0.10 逆向分析

> 记录本项目中确认的凭据、密钥、路径、否定证据。**本地分析实例，非生产数据。**

## 1. 凭据 / 密钥（明文）

| 类型 | 值 | 来源 | 备注 |
|---|---|---|---|
| 面板账号 | `etkab3yk` | `_analysis/config.yaml`（首次启动自动生成） | 本次本地实例随机值 |
| 面板密码 | `bvcbw4rk` | 同上 | 同上 |
| 面板路径 | `/cf3dea0792e78fa927e15ace8591d433` | 同上 `panel.path` | 32 位 hex 随机 |
| 面板端口 | 3333（默认，被系统占用后改为 18080/18081） | 同上 | |
| 登录会话 | `logintoken.token_hash`（主键，哈希存储） | `data/app.db` | 非明文，无法直接复用 |
| 授权文件 | `data/authorization/config.json`、`deployment.json` | 本地实例 | 离线校验，无外联 license 服务器 |

> 说明：`fishmail.fishmail_smtp_password`、`mail_config.mail_smtp_password`、
> `system_config.ai_*_token` 是明文字段（表结构层面确认），本次未导入真实数据，故无实际值。

## 2. 关键路径 / 端点

| 项 | 值 |
|---|---|
| 数据库 | `<程序目录>/data/app.db`（无 DSN 参数，rollback journal） |
| 上传目录 | `<程序目录>/data/`（邮件附件、LNK、ZIP 演示件） |
| 审计日志 | `audit.jsonl` |
| 推送日志表 | `pushlog`（钉钉/企微/飞书） |
| 授权网关 | `GET /<panel>/api/protected`、`api/protected` 后缀路由 |
| 面板 API 前缀 | `/<panel.path>/api` |
| 授权页面 | `/<panel.path>/authorization/`（独立内嵌 SPA，`assets/index-BlQgIGS8.js`） |
| 静态资源 | `/<panel.path>/assets/*`、`/ico/*`、`/img/*`、`/lnk/*`、`/fonts/*` |

## 3. 启动期外联（注意隔离环境）

| 用途 | 地址 |
|---|---|
| 公网 IP 探测 | `https://api.ipify.org`、`https://ifconfig.me/ip`、`https://ipv4.icanhazip.com` |
| 系统地址写入 | 直接改写 `/etc/hosts`（`SetSystemAddressHosts`） |
| AI 网关 | `https://api.deepseek.com`、`https://dashscope.aliyuncs.com`、`https://api.minimaxi.com`、`https://api.siliconflow.cn`、`https://integrate.api.nvidia.com` |

> 无外网环境下 `fetchPublicIPv4()` 会阻塞到 HTTP 超时（仅影响启动阶段）。

## 4. 否定证据（已排除）

- ❌ 不是 Go goroutine 泄漏 / 忙等：Windows 实例静置 20 s，CPU 增量 **0.00 s**，线程 11，句柄 336。
- ❌ 不是定时任务风暴：`stamp.init`、`push.init` 无高频 ticker；面板轮询固定 30 s（`SL=30`）。
- ❌ 不是前端打包体积导致的"首屏"单点问题：即使缓存，轮询仍每 30 s 拉 25 MB。
- ❌ 不是 `licensing` 每请求外联：`licensing.Middleware` 只是把内嵌 `dist/` 挂在 `/authorization/` 下（`fs.Sub + http.FileServer`）。
- ❌ 不是 `SyncTarget*Counts` 全表 UPDATE：仅按 `target_uuid` 单条更新（`CountTargetMailEvents` 命中 `idx_fishclick_fish_click_target_uuid`）。
- ⚠ 未能验证：真实面板接口的业务逻辑（授权未激活，全部 API 返回 `403 authorization_required`）。

## 5. 关键常量

| 常量 | 值 | 位置 |
|---|---|---|
| 首页轮询间隔 | 30 s | `home-*.js` `SL=30` |
| 大屏轮询间隔 | 30 s | `datascreen_mail` `Os=30`、`datascreen_web` `bs=30` |
| 发信默认间隔 | 5 s/封（`fishmail_send_sleep` ≤0 时取 5） | `fishmailsrv.runWorker` |
| 无任务轮询 | 3 s | `runWorker` |
| gorm 慢查询阈值 | 200 ms | `db.Init` `SlowThreshold: 200000000` |
| gorm 日志级别 | Silent（debug 时 Info） | `db.Init` |
| 分页默认 size | 50 | `FishClickSearch` |

## 6. 补丁指纹

| 文件 | 说明 |
|---|---|
| `ApolloFish_v1.0.10_linux_amd64.patched` | 41 570 456 B（与原版等长） |
| `ApolloFish_v1.0.10_windows_amd64.exe.patched` | 42 072 064 B（与原版等长） |
| 补丁位置 | 内嵌 `dist/assets/home-Bu1Ad_Cg.js` 资源区内，共 2 处（1 处 +11 B，1 处 -11 B） |
| 校验 | `go version -m` 正常；`node --check` 通过；实测启动并返回 `limit:2e3` |
