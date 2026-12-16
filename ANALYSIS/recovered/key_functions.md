# 关键函数恢复（反编译 → 可读 Go）

> 来源：`ApolloFish_v1.0.10_linux_amd64.i64`（IDA 9.3 + golang.dll），
> 所有函数名来自 Go pclntab（stripped 二进制仍完整保留），逻辑为 Hex-Rays 伪代码人工整理。
> 变量名按语义重命名，结构与原代码一致；**不是逐字节等价源码**。

---

## 1. `internal/db/db.go` — `db.Init(debug bool)`

```go
func Init(debug bool) error {
    if db != nil {
        return nil
    }
    if err := os.MkdirAll("data", 0o755); err != nil {
        return fmt.Errorf("make data dir: %w", err)
    }
    dsn := filepath.Join("data", "app.db")          // ← 纯路径，没有任何 DSN 参数

    level := logger.Silent                          // 非 debug 时静默
    if debug {
        level = logger.Info
    }
    gormLog := logger.New(log.New(os.Stdout, "", log.LstdFlags), logger.Config{
        SlowThreshold: 200 * time.Millisecond,
        LogLevel:      level,
        Colorful:      true,
    })

    g, err := gorm.Open(sqlite.Open(dsn), &gorm.Config{Logger: gormLog})
    if err != nil {
        return fmt.Errorf("open db: %w", err)
    }
    db = g
    return autoMigrate()                            // 含 ensure*Columns 的一堆一次性回填 UPDATE
}
```

**问题**：
- `dsn` 没有 `_pragma=journal_mode(WAL)` / `_pragma=busy_timeout(5000)` / `_pragma=synchronous(NORMAL)`；
- 没有 `sqlDB.SetMaxOpenConns(1)`（SQLite 只能单写者，多连接会互相抢锁）。
- 结果：默认 `journal_mode=delete`，写事务期间**所有读被阻塞**，且 `busy_timeout=0` → 立即返回 `SQLITE_BUSY`。

---

## 2. `internal/api/fishclick.go` — `FishClickSearch`

```go
func FishClickSearch(c *gin.Context) {
    var rows []fishclickWithTarget
    q := db.Model(&models.FishClick{}).
        Joins("LEFT JOIN fishtarget ON fishclick.fishclick_target_uuid = fishtarget.target_uuid")
    q = applyFishClickFilters(q, c)          // 内部没有 Limit()

    page := atoi(c.Query("page"))
    size := atoi(c.Query("size"))

    if page <= 0 && size <= 0 {
        // ★ 首页走的就是这里
        if limit := atoi(c.Query("limit")); limit > 0 {
            q = q.Limit(limit)
        }
        q.Select("fishclick.*, fishtarget.target_username, fishtarget.target_mail, " +
                 "fishtarget.target_phone, fishtarget.target_department").
          Order("fishclick_time_create DESC").
          Find(&rows)
        util.Ok(c, rows)                     // 裸数组
        return
    }

    var total int64
    q.Count(&total)
    if size <= 0 { size = 50 }
    if page <= 0 { page = 1 }
    db.Select(...).Order("fishclick_time_create DESC").
        Offset(size * (page - 1)).Limit(size).Find(&rows)
    util.Ok(c, gin.H{"total": total, "page": page, "size": size, "list": rows})
}
```

**问题**：无 page/size/limit 时**完全不分页**。首页正是这样调的 → 全表。

---

## 3. `internal/api/home_mail.go` — `HomeMailGet`（调用序列）

```go
func HomeMailGet(c *gin.Context) {
    // 1) 任务列表
    db.Order("fishmail_time_update DESC").Find(&mails)

    // 2) 发送统计
    db.Model(&models.FishTarget{}).Where(...).Count(&sendAll)
    db.Model(&models.FishTarget{}).Where(...).Count(&sendOK)
    db.Model(&models.FishTarget{}).Where(...).Count(&sendFail)
    db.Model(&models.FishMail{}).Where("fishmail_uuid = ?", uuid).Updates(...)  // 无（这是 RecalcProgress）

    // 3) ★ 全量上钩记录（无 Limit、无时间窗）
    db.Select("fishclick_mail_uuid, fishclick_time_create, fishclick_time_record").
        Find(&mailClicks)                    // WHERE fishclick_type='mail' ...

    db.Select("fishclick_mail_uuid, fishclick_time_create, fishclick_time_record").
        Where("fishclick_type = 'web' AND fishclick_mail_uuid IS NOT NULL AND fishclick_mail_uuid != ''").
        Find(&webClicks)                     // ★ 同样全量

    // 4) Go 侧逐行处理
    for _, r := range mailClicks { json.Unmarshal(...); pickMailEventTime(...) }
    for _, r := range webClicks  { ... }
    sort.Slice(...)
    util.Ok(c, resp)                         // 返回体很小，但前置开销线性增长
}
```

**问题**：输出很小（聚合值），但为了算它把两张全量结果集读进内存并逐行 JSON 解析；
每 30 秒一次，且每多开一个页面就多一份。

---

## 4. `internal/db/target_mail_counts.go` — `SyncTargetMailCounts` / `CountTargetMailEvents`

```go
func CountTargetMailEvents(mailUUID, targetUUID string) (counts, error) {
    var rows []row   // {Content string}
    db.Model(&models.FishClick{}).
        Select("fishclick_content").
        Where("fishclick_type = 'mail' AND fishclick_mail_uuid = ? "+
              "AND (fishclick_web_uuid IS NULL OR fishclick_web_uuid = '') "+
              "AND fishclick_target_uuid = ?", mailUUID, targetUUID).
        Find(&rows)                    // 命中 idx_fishclick_target_uuid
    for _, r := range rows {           // 逐行 JSON 解析 fishclick_content
        json.Unmarshal([]byte(r.Content), &recs)
        for _, rec := range recs { accumulate(&counts, rec) }
    }
}

func SyncTargetMailCounts(mailUUID, targetUUID string) error {
    ev := CountTargetMailEvents(mailUUID, targetUUID)
    updates := map[string]interface{}{
        "target_click_count_mail_open":     ev.Open,
        "target_click_count_mail_download": ev.Download,
        "target_click_count_mail_running":  ev.Running,
        // 时间字段用 CASE WHEN 保留最早值
        "target_click_time_mail_open": gorm.Expr(
            "CASE WHEN target_click_time_mail_open IS NULL OR target_click_time_mail_open = '' "+
            "THEN ? ELSE target_click_time_mail_open END", ev.OpenTime),
        ...
    }
    return db.Model(&models.FishTarget{}).
        Where("target_type = 'mail' AND target_mail_uuid = ? AND target_uuid = ?",
              mailUUID, targetUUID).
        Updates(updates).Error
}
```

**调用方**（IDA 交叉引用）：`FishClickCreate`、`MailLogin`、`MailImage`、`syncMailCountsAfterFishclickDelete`。
即**每访问一次钓鱼页/点一次邮件像素图，就额外做 1 次 SELECT + 1 次 UPDATE**。
在 rollback journal 模式下，这些写会与面板读互斥。

---

## 5. `internal/fishmailsrv/manager.go` — `runWorker`

```go
func runWorker(m *Manager, mailUUID string, cfg ...) {
    for {
        if !licensing.Active() { return }
        select {
        case <-m.stopCh(mailUUID): return
        default:
        }

        var fm models.FishMail
        db.Where("fishmail_uuid = ?", mailUUID).First(&fm)
        if !strings.EqualFold(fm.FishMailState, "run") { return }

        RecalcProgress(mailUUID)                  // 每个收件人前重算一次进度

        tgt, err := pickNextTarget(mailUUID)      // 取一个待发目标
        if err != nil {
            if errors.Is(err, gorm.ErrRecordNotFound) { ... }
            time.Sleep(3 * time.Second)           // 无任务时 3s 轮询
            continue
        }
        if tgt == nil {
            waitOrStop(m, mailUUID, 3*time.Second)
            continue
        }

        var tpl *models.TemplateMail
        if fm.FishMailTemplateID != nil {
            db.First(tpl, *fm.FishMailTemplateID)
        }
        if err := sendOne(m, mailUUID, fm, tpl, tgt); err != nil {
            markTargetFail(err)
        } else {
            markTargetSuccess(...)
            sleep := fm.FishMailSendSleep
            if sleep <= 0 { sleep = 5 }           // 默认 5 秒/封
            waitOrStop(m, mailUUID, time.Duration(sleep)*time.Second)
        }
    }
}
```

**观察**：发送节奏本身合理（默认 5s/封，可配）；但 `RecalcProgress` 每封都做
`CountMailEventStats` + 3 次 `COUNT(fishtarget)` + 1 次 `UPDATE fishmail`，
目标数很多时是稳定的小额写入压力，叠加 rollback journal 就会拖慢面板。

---

## 6. 启动流程 `main.main`

```go
config.EnsureConfigOrCreateTemplate()
cfg := config.LoadFromFile()
cfg.Validate()

push.Init(cfg)
db.Init(debug)                    // ← 没有 PRAGMA，见 §1
reproxy.RefreshTrustedProxies()
licensing.Initialize()

r := gin.New()
r.Use(gin.RecoveryWithWriter(...), cors.New(...), licensing.Middleware(), ...)
router.Register(r)                // 全部 API
webui.RegisterRoutes(r, cfg.Panel.Path)   // go:embed dist/
localIPv4List()
fetchPublicIPv4()                 // 启动时访问 api.ipify.org / ifconfig.me / icanhazip.com
SetSystemAddressHosts()           // 写 /etc/hosts
r.Run(fmt.Sprintf(":%d", cfg.Panel.Port))
```

**注意**：`gin.New()` 前没有 `gin.SetMode(gin.ReleaseMode)`，默认 debug；
`fetchPublicIPv4()` 在无外网的服务器上会阻塞到 HTTP 超时（只影响启动）。
