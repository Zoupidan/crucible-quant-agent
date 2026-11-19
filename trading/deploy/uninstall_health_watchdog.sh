#!/usr/bin/env bash
# D134 卸载 health-watchdog 单元（保留审计与工单数据）。回滚点：重跑 install 即恢复。
set -u
echo "== 停止并禁用 timer =="
sudo systemctl stop health-watchdog.timer 2>/dev/null || true
sudo systemctl disable health-watchdog.timer 2>/dev/null || true
echo "== 移除单元文件 =="
sudo rm -f /etc/systemd/system/health-watchdog.service /etc/systemd/system/health-watchdog.timer
sudo systemctl daemon-reload
echo "== 撤防 =="
rm -f "${TRADING_HOME:-/home/ubuntu/trading}/state/watchdog.armed"
echo "已卸载 health-watchdog 单元。数据文件（tickets.jsonl / watchdog.jsonl）保留。"
