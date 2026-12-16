// apollofish-gate —— ApolloFish 面板前置网关
//
// 功能:
//  1. HTTP BasicAuth（第一层保护，挡在面板登录之前）
//  2. gzip 压缩（原程序完全不做压缩，前端 15MB 资源首屏很慢）
//  3. 静态资源强缓存（文件名带 hash，可 immutable 30 天）
//  4. 只读轮询接口微缓存（/api/fishclick/search、/api/home/mail 等，默认 20s，
//     小于前端 30s 的轮询间隔，多个页面同时在线也不会重复打 DB）
//  5. 兜底限流：/api/fishclick/search 没带 page/size/limit 时自动补 limit=2000，
//     防止任何客户端再次把整张上钩表拉空
//
// 编译:
//
//	GOOS=linux   GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -ldflags "-s -w" -o apollofish-gate-linux
//	GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -ldflags "-s -w" -o apollofish-gate.exe
//
// 运行:
//
//	./apollofish-gate-linux -listen :80 -upstream http://127.0.0.1:18080 \
//	     -user admin -pass 'ChangeMe_2026' \
//	     -tls-cert /etc/ssl/apollo.crt -tls-key /etc/ssl/apollo.key
package main

import (
	"bytes"
	"compress/gzip"
	"crypto/subtle"
	"encoding/base64"
	"flag"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"
)

type cacheEntry struct {
	status int
	header http.Header
	body   []byte
	exp    time.Time
}

type ttlCache struct {
	mu sync.Mutex
	m  map[string]*cacheEntry
}

func newCache() *ttlCache { return &ttlCache{m: map[string]*cacheEntry{}} }

func (c *ttlCache) get(k string) *cacheEntry {
	c.mu.Lock()
	defer c.mu.Unlock()
	e := c.m[k]
	if e == nil || time.Now().After(e.exp) {
		return nil
	}
	return e
}

func (c *ttlCache) put(k string, e *cacheEntry) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if len(c.m) > 4096 { // 简单防膨胀
		c.m = map[string]*cacheEntry{}
	}
	c.m[k] = e
}

type gate struct {
	upstream   string
	user       string
	pass       string
	limit      string
	cacheTTL   time.Duration
	authHeader string
	cache      *ttlCache
	client     *http.Client
}

// 需要微缓存的只读接口（后缀匹配，兼容随机的 panel.path）
var cacheSuffixes = []string{
	"/api/fishclick/search",
	"/api/home/mail",
	"/api/home",
	"/api/home/datascreen3",
	"/api/home/datascreen_web",
	"/api/fishweb/search",
	"/api/fishmail/search",
	"/api/templateweb/export",
}

var staticPrefixes = []string{"/assets/", "/ico/", "/img/", "/fonts/", "/lnk/"}

func (g *gate) isCacheable(path string) bool {
	for _, s := range cacheSuffixes {
		if strings.HasSuffix(path, s) {
			return true
		}
	}
	return false
}

func (g *gate) isStatic(path string) bool {
	for _, p := range staticPrefixes {
		if strings.Contains(path, p) {
			return true
		}
	}
	return false
}

func (g *gate) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	// ---------- BasicAuth ----------
	if g.user != "" {
		ok := false
		if h := r.Header.Get("Authorization"); strings.HasPrefix(h, "Basic ") {
			if raw, err := base64.StdEncoding.DecodeString(h[6:]); err == nil {
				if i := bytes.IndexByte(raw, ':'); i > 0 {
					u, p := string(raw[:i]), string(raw[i+1:])
					ok = subtle.ConstantTimeCompare([]byte(u), []byte(g.user)) == 1 &&
						subtle.ConstantTimeCompare([]byte(p), []byte(g.pass)) == 1
				}
			}
		}
		if !ok {
			w.Header().Set("WWW-Authenticate", `Basic realm="ApolloFish", charset="UTF-8"`)
			http.Error(w, "401 unauthorized", http.StatusUnauthorized)
			return
		}
	}

	path := r.URL.Path

	// ---------- 兜底限流 ----------
	if r.Method == http.MethodGet && strings.HasSuffix(path, "/api/fishclick/search") {
		q := r.URL.Query()
		if q.Get("page") == "" && q.Get("size") == "" && q.Get("limit") == "" {
			q.Set("limit", g.limit)
			r.URL.RawQuery = q.Encode()
		}
	}

	// ---------- 缓存命中 ----------
	var key string
	if r.Method == http.MethodGet && g.cacheTTL > 0 && (g.isCacheable(path) || g.isStatic(path)) {
		key = r.URL.RequestURI() + "|" + r.Header.Get("Cookie")
		if e := g.cache.get(key); e != nil {
			h := e.header.Clone()
			if g.isCacheable(path) {
				h.Set("X-Gate-Cache", "HIT")
			}
			g.write(w, r, e.status, h, e.body, g.isStatic(path))
			return
		}
	}

	// ---------- 转发 ----------
	out := r.Clone(r.Context())
	out.RequestURI = ""
	out.URL.Scheme = "http"
	out.URL.Host = g.upstream
	// 保留客户端 Host（程序的 CSRF 校验会比较 Origin 与 Host）
	out.Host = r.Host

	// 真实客户端 IP
	ip, _, _ := net.SplitHostPort(r.RemoteAddr)
	if ip == "" {
		ip = r.RemoteAddr
	}
	if prior := r.Header.Get("X-Forwarded-For"); prior != "" {
		out.Header.Set("X-Forwarded-For", prior+", "+ip)
	} else {
		out.Header.Set("X-Forwarded-For", ip)
	}
	out.Header.Set("X-Real-IP", ip)
	out.Header.Del("Accept-Encoding") // gzip 由网关统一处理

	resp, err := g.client.Do(out)
	if err != nil {
		http.Error(w, "502 upstream unavailable: "+err.Error(), http.StatusBadGateway)
		return
	}
	defer resp.Body.Close()

	body, err := readAllLimited(resp.Body)
	if err != nil {
		http.Error(w, "502 upstream read error", http.StatusBadGateway)
		return
	}

	hdr := resp.Header.Clone()
	hdr.Del("Transfer-Encoding")
	hdr.Del("Connection")
	hdr.Del("Keep-Alive")

	// 静态资源：长缓存
	if g.isStatic(path) && resp.StatusCode == 200 {
		hdr.Set("Cache-Control", "public, max-age=2592000, immutable")
		hdr.Del("Expires")
	}

	// 写入缓存（只缓存 200 的 GET）
	if key != "" && resp.StatusCode == 200 {
		ttl := g.cacheTTL
		if g.isStatic(path) {
			ttl = 24 * time.Hour
		}
		g.cache.put(key, &cacheEntry{status: resp.StatusCode, header: hdr.Clone(), body: body, exp: time.Now().Add(ttl)})
		if g.isCacheable(path) {
			hdr.Set("X-Gate-Cache", "MISS")
		}
	}

	g.write(w, r, resp.StatusCode, hdr, body, g.isStatic(path))
}

func readAllLimited(r io.Reader) ([]byte, error) {
	return io.ReadAll(r)
}

func (g *gate) write(w http.ResponseWriter, r *http.Request, status int, hdr http.Header, body []byte, static bool) {
	// 客户端是否接受 gzip
	acceptsGzip := strings.Contains(r.Header.Get("Accept-Encoding"), "gzip")
	ctype := hdr.Get("Content-Type")
	compressible := acceptsGzip &&
		(strings.HasPrefix(ctype, "text/") ||
			strings.Contains(ctype, "json") ||
			strings.Contains(ctype, "javascript") ||
			strings.Contains(ctype, "svg") ||
			strings.Contains(ctype, "xml") ||
			ctype == "") &&
		len(body) > 1024

	if compressible {
		var zbuf bytes.Buffer
		zw, _ := gzip.NewWriterLevel(&zbuf, gzip.BestSpeed)
		_, _ = zw.Write(body)
		_ = zw.Close()
		if zbuf.Len() < len(body) {
			body = zbuf.Bytes()
			hdr.Set("Content-Encoding", "gzip")
			hdr.Add("Vary", "Accept-Encoding")
		}
	}

	hdr.Set("Content-Length", strconv.Itoa(len(body)))
	for k, vs := range hdr {
		for _, v := range vs {
			w.Header().Add(k, v)
		}
	}
	if static {
		w.Header().Set("Cache-Control", "public, max-age=2592000, immutable")
	}
	w.WriteHeader(status)
	if r.Method != http.MethodHead {
		_, _ = w.Write(body)
	}
}

func main() {
	listen := flag.String("listen", ":8080", "监听地址")
	upstream := flag.String("upstream", "http://127.0.0.1:18080", "ApolloFish 面板地址")
	user := flag.String("user", "", "BasicAuth 用户名（留空则不启用）")
	pass := flag.String("pass", "", "BasicAuth 密码")
	limit := flag.String("limit", "2000", "fishclick 列表兜底最大条数")
	cacheTTL := flag.Duration("cache", 20*time.Second, "轮询接口微缓存时长，0 关闭")
	cert := flag.String("tls-cert", "", "TLS 证书（可选）")
	key := flag.String("tls-key", "", "TLS 私钥（可选）")
	flag.Parse()

	if *pass == "" {
		*pass = os.Getenv("APOLLOFISH_GATE_PASS")
	}
	if *user != "" && *pass == "" {
		log.Fatal("BasicAuth 已启用但密码为空：请用 -pass 或环境变量 APOLLOFISH_GATE_PASS")
	}

	g := &gate{
		upstream: strings.TrimPrefix(strings.TrimSuffix(*upstream, "/"), "http://"),
		user:     *user,
		pass:     *pass,
		limit:    *limit,
		cacheTTL: *cacheTTL,
		cache:    newCache(),
		client: &http.Client{
			Timeout: 5 * time.Minute,
			Transport: &http.Transport{
				MaxIdleConns:        200,
				MaxIdleConnsPerHost: 200,
				IdleConnTimeout:     90 * time.Second,
			},
		},
	}

	srv := &http.Server{
		Addr:              *listen,
		Handler:           g,
		ReadHeaderTimeout: 15 * time.Second,
	}

	if *user != "" {
		log.Printf("BasicAuth enabled for user %q", *user)
	}
	log.Printf("ApolloFish gate listening on %s -> http://%s (cache %s, fishclick limit %s)",
		*listen, g.upstream, *cacheTTL, *limit)

	var err error
	if *cert != "" && *key != "" {
		err = srv.ListenAndServeTLS(*cert, *key)
	} else {
		err = srv.ListenAndServe()
	}
	if err != nil {
		log.Fatal(err)
	}
}
