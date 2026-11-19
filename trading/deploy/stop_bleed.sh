#!/usr/bin/env bash
# D134 停血：停掉自动动作，但**保留审计与工单数据**（永不删 tickets.jsonl / watchdog.jsonl）。
# 回滚主服务前先清 failed 计数（09 已知取舍）。可随时再由 install 脚本恢复。
set -u
TRADING="${TRADING_HOME:-/home/ubuntu/trading}"
echo "== 停 health-watchdog.timer（不影响 trading-agent 自身状态）=="
sudo systemctl stop health-watchdog.timer 2>/dev/null || true
sudo systemctl disable health-watchdog.timer 2>/dev/null || true
echo "  timer: $(systemctl is-active health-watchdog.timer)"
echo "== 撤防：删除 armed + escalated 标记（删除 escalated 即解除熔断）=="
rm -f "$TRADING/state/watchdog.armed" "$TRADING/state/watchdog.escalated"
# 同时清 watchdog.json 里的 escalated 残留（H2：以 marker 文件为唯一真源）
python3 - "$TRADING" <<'PY' 2>/dev/null || true
import json, os, sys
p = os.path.join(sys.argv[1], "state", "watchdog.json")
try:
    d = json.load(open(p, encoding="utf-8"))
except Exception:
    raise SystemExit(0)
if isinstance(d, dict) and d.get("escalated"):
    d["escalated"] = False
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
PY
echo "== 回滚前置：reset-failed trading-agent（09）=="
sudo -n systemctl reset-failed trading-agent 2>/dev/null || true
echo "== 审计文件保留（不删除）=="
ls -la "$TRADING/evolution/watchdog.jsonl" "$TRADING/evolution/tickets.jsonl" 2>/dev/null || echo "  (尚无审计文件)"
echo "停血完成。恢复：bash $TRADING/deploy/install_health_watchdog.sh"
