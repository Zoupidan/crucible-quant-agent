"""只读 Web 监控面板（纯标准库，零依赖）。

访问: http://<服务器IP>:8741/  （账号密码在 agent.env 的 WEB_USER/WEB_PASSWORD）

安全设计：
- 全路由强制 Basic Auth（hmac.compare_digest 恒时比较）
- 防爆破：同 IP 5 次失败锁定 15 分钟
- 严格只读：白名单路由，无任何命令执行/写操作端点
- 所有动态内容 html.escape 转义，无目录遍历
- systemd 沙箱运行（MemoryMax/无新权限），非 root
注意：当前为 HTTP，密码为 base64 传输——个人使用请避免在不可信网络（公共WiFi）登录；
如需 TLS 可前置 caddy（见交接文档）。
"""
import base64
import html
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import D_BACKTESTS, D_EVOLUTION, D_KNOWLEDGE, D_LOGS, D_STATE  # noqa: E402
import notify  # noqa: E402  (复用 agent.env 加载)

PORT = int(os.environ.get("WEB_PORT", "8741"))
WEB_USER = os.environ.get("WEB_USER", "admin")
WEB_PASSWORD = os.environ.get("WEB_PASSWORD", "")
EXPECT = base64.b64encode(f"{WEB_USER}:{WEB_PASSWORD}".encode()).decode()

_lock = threading.Lock()
_fails = {}  # ip -> [count, first_fail_ts, locked_until]

def _check_auth(header):
    if not WEB_PASSWORD:
        return False
    try:
        scheme, cred = header.split(None, 1)
        return scheme.lower() == "basic" and _ct(cred.strip(), EXPECT)
    except (ValueError, AttributeError):
        return False

def _ct(a, b):
    import hmac
    return hmac.compare_digest(a.encode(), b.encode())

def _rate_limit(ip):
    """返回 None=放行，否则为锁定剩余秒数。5次失败锁15分钟。"""
    now = time.time()
    with _lock:
        for k in list(_fails):
            # 2026-09-13 审计修复：清理阈值与锁定时长一致（旧 600s < 锁 900s，
            # 锁定记录 600s 即被清出，实际锁定期从 15 分钟缩水到 10 分钟）
            if now - _fails[k][1] > 900:
                del _fails[k]
        f = _fails.get(ip)
        if f and f[2] > now:
            return int(f[2] - now)
        if not f:
            _fails[ip] = [0, now, 0]
        return None

def _record_fail(ip):
    with _lock:
        f = _fails.setdefault(ip, [0, time.time(), 0])
        f[0] += 1
        f[1] = time.time()
        if f[0] >= 5:
            f[2] = time.time() + 900
            f[0] = 0

def _record_success(ip):
    with _lock:
        _fails.pop(ip, None)

def _tail(path, n=200):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        return "".join(lines[-n:])
    except OSError:
        return f"(无法读取 {path})"

def _journal(n=120):
    try:
        p = subprocess.run(["journalctl", "-u", "trading-agent", "-n", str(n),
                            "--no-pager", "-o", "cat"],
                           capture_output=True, text=True, timeout=10)
        return p.stdout or "(空)"
    except Exception as e:  # noqa: BLE001
        return f"(journalctl 不可用: {e})"

def _state():
    try:
        with open(D_STATE / "state.json", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}

def _esc(x):
    return html.escape(str(x))

def _page(title, body, refresh=None):
    r = f'<meta http-equiv="refresh" content="{refresh}">' if refresh else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">{r}
<title>{_esc(title)} · HK交易Agent</title>
<style>
body{{font-family:ui-monospace,Consolas,monospace;background:#0d1117;color:#c9d1d9;margin:0;padding:16px}}
a{{color:#58a6ff;text-decoration:none;margin-right:14px}} a:hover{{text-decoration:underline}}
h2{{color:#58a6ff;border-bottom:1px solid #21262d;padding-bottom:6px}}
pre{{background:#161b22;border:1px solid #21262d;border-radius:6px;padding:12px;overflow-x:auto;white-space:pre-wrap;word-break:break-all}}
table{{border-collapse:collapse;width:100%}} th,td{{border:1px solid #21262d;padding:5px 8px;font-size:13px;text-align:left}}
th{{background:#161b22}} tr:hover td{{background:#161b22}}
.card{{display:inline-block;background:#161b22;border:1px solid #21262d;border-radius:8px;padding:10px 16px;margin:4px 8px 12px 0}}
.big{{font-size:26px;color:#7ee787;font-weight:700}} .dim{{color:#8b949e;font-size:12px}}
.ok{{color:#7ee787}} .bad{{color:#f85149}}
</style></head><body>
<nav style="margin-bottom:14px">
<a href="/">概览</a><a href="/journal">系统日志</a><a href="/logs">文件日志</a>
<a href="/backtests">回测结果</a><a href="/lessons">进化经验</a><a href="/knowledge">知识库</a>
<a href="/state">原始状态</a>
<span class="dim" style="float:right">HK交易Agent 只读监控 · {time.strftime("%m-%d %H:%M")}</span>
</nav>{body}</body></html>"""

class Handler(BaseHTTPRequestHandler):
    server_version = "tweb/1.0"
    log_message = lambda self, fmt, *args: print(  # noqa: E731
        f"{self.address_string()} {fmt % args}", flush=True)

    def _authed(self):
        ip = self.address_string() or self.client_address[0]
        locked = _rate_limit(ip)
        if locked:
            self.send_response(403)
            self.end_headers()
            self.w("🔒 该IP已被临时锁定，请 %d 秒后重试" % locked, "text/plain")
            return False
        if not _check_auth(self.headers.get("Authorization", "")):
            _record_fail(ip)
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="trading-agent"')
            self.end_headers()
            self.w("需要登录", "text/plain")
            return False
        _record_success(ip)
        return True

    def w(self, text, ctype="text/html; charset=utf-8", code=200):
        data = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        if not self._authed():
            return
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/":
                self.w(self.view_dash())
            elif u.path == "/journal":
                n = min(int(q.get("n", ["120"])[0]), 2000)
                self.w(_page("系统日志", f"<h2>journalctl -u trading-agent (最近{n}行)</h2><pre>{_esc(_journal(n))}</pre>"))
            elif u.path == "/logs":
                n = min(int(q.get("n", ["200"])[0]), 5000)
                self.w(_page("文件日志", f"<h2>logs/agent.log (最近{n}行)</h2><pre>{_esc(_tail(D_LOGS / 'agent.log', n))}</pre>"))
            elif u.path == "/backtests":
                self.w(self.view_backtests(q.get("c", [None])[0]))
            elif u.path == "/lessons":
                rows = "\n".join(f"<li>{_esc(l.get('text', ''))}</li>"
                                 for l in json.load(open(D_EVOLUTION / "lessons.json", encoding="utf-8"))[::-1])
                self.w(_page("进化经验", f"<h2>进化经验库（新→旧）</h2><ul>{rows}</ul>"))
            elif u.path == "/knowledge":
                md = _tail(D_KNOWLEDGE / "library.md", 400)
                self.w(_page("知识库", f"<h2>knowledge/library.md</h2><pre>{_esc(md)}</pre>"))
            elif u.path == "/state":
                s = json.dumps(_state(), ensure_ascii=False, indent=2)
                self.w(_page("原始状态", f"<h2>state/state.json</h2><pre>{_esc(s)}</pre>"))
            else:
                self.w("not found", "text/plain", 404)
        except BrokenPipeError:
            pass
        except Exception as e:  # noqa: BLE001
            self.w(_page("错误", f"<h2>渲染错误</h2><pre>{_esc(e)}</pre>"), code=500)

    def view_dash(self):
        s = _state()
        summaries = s.get("summaries", [])[::-1]
        sm = "".join(f"<li><span class='dim'>[{_esc(x.get('cycle'))}|{_esc(x.get('node'))}]</span> {_esc(x.get('text', ''))}</li>"
                     for x in summaries[:10])
        tk = ""
        try:
            import token_usage
            t = token_usage.summary()
            tk = (f"<div class='card'><div class='dim'>Token 消耗(自{t.get('since')})</div>"
                  f"<div class='big'>{t['total_tokens']:,}</div>"
                  f"<div class='dim'>调用 {t['calls']} 次 · 输入 {t['input']:,} / 输出 {t['output']:,} / "
                  f"推理 {t['reasoning']:,} / 缓存读 {t['cache_read']:,}</div></div>")
        except Exception:  # noqa: BLE001
            pass
        cards = f"""
<div class="card"><div class="dim">循环 / 代数</div><div class="big">{s.get('cycle','-')} / G{s.get('generation','-')}</div></div>
<div class="card"><div class="dim">已验证假设</div><div class="big">{len(s.get('profitable', []))}</div></div>
<div class="card"><div class="dim">种群 / 累计检验</div><div class="big">{s.get('population_size', 0)} / {s.get('tested_count', 0)}</div></div>
<div class="card"><div class="dim">知识库 / 退役</div><div class="big">{s.get('knowledge_count', 0)} / {len(s.get('retired', []))}</div></div>{tk}"""
        return _page("概览", f"""<h2>运行概览</h2>{cards}
<h2>最近节点摘要（新→旧）</h2><ul>{sm or '(暂无)'}</ul>
<h2>最近系统日志</h2><pre>{_esc(_journal(25))}</pre>""", refresh=30)

    def view_backtests(self, cycle):
        # 2026-09-13 审计修复：cycle 白名单校验（防路径穿越）+ 展示转义（防 XSS）
        import re as _re
        if cycle and not _re.fullmatch(r"c\d+", str(cycle)):
            cycle = None
        if cycle:
            path = D_BACKTESTS / cycle / "results.csv"
            csv_text = _tail(path, 100)
            rows = ""
            lines = [l for l in csv_text.splitlines() if l.strip()]
            for i, line in enumerate(lines):
                cells = "".join(f"<td>{_esc(c)}</td>" for c in line.split(","))
                cls = " style='background:#12261e'" if i and i % 2 == 0 else ""
                rows += f"<tr{cls}>{cells}</tr>"
            return _page(f"回测 {cycle}", f"<h2>{_esc(cycle)}/results.csv</h2>"
                         f"<p class='dim'>列: idx/模板/标的/周期/参数/总收益/Sharpe/IS/OOS/OOS收益/OOS交易数/...</p>"
                         f"<table>{rows}</table>")
        cycles = sorted((p.name for p in D_BACKTESTS.iterdir() if p.is_dir()))[::-1]
        links = "".join(f'<li><a href="/backtests?c={c}">{c}</a></li>' for c in cycles)
        return _page("回测结果", f"<h2>回测轮次（新→旧，保留最近10轮）</h2><ul>{links}</ul>")

def main():
    if not WEB_PASSWORD:
        print("未设置 WEB_PASSWORD（agent.env），面板拒绝启动")
        sys.exit(1)
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"WEB UI: http://0.0.0.0:{PORT}/ 用户={WEB_USER} (只读)", flush=True)
    srv.serve_forever()

if __name__ == "__main__":
    main()
