#!/usr/bin/env bash
# D134 T6 —— 安装/启用 health-watchdog（既有资产，非新单元）。
# 幂等；可在 WSL 里直接跑：sudo bash ~/trading/deploy/install_health_watchdog.sh
set -u
TRADING="${TRADING_HOME:-/home/ubuntu/trading}"
RUN_USER="${RUN_USER:-$(id -un)}"   # 不硬编码 ubuntu：默认取当前用户
UNIT_DIR=/etc/systemd/system
SRC="$TRADING/deploy"

echo "== 1) 检测 sudoers 是否允许免密 restart trading-agent =="
SUDO_LINE="ubuntu ALL=(root) NOPASSWD: /usr/bin/systemctl restart trading-agent"
if sudo -n true 2>/dev/null && sudo -n systemctl --version >/dev/null 2>&1; then
  if sudo -n grep -qE 'NOPASSWD:\s*ALL' /etc/sudoers 2>/dev/null || \
     sudo -n grep -rqE 'NOPASSWD:\s*ALL' /etc/sudoers.d 2>/dev/null; then
    echo "   [OK] 已存在 NOPASSWD: ALL ⇒ 免密 restart 可用，无需新增。"
  elif sudo -n grep -rqE 'systemctl restart trading-agent' /etc/sudoers /etc/sudoers.d 2>/dev/null; then
    echo "   [OK] 已存在 systemctl restart trading-agent 的专用免密条目。"
  else
    echo "   [需人工] 未发现免密 restart。请人工执行一次（不由本脚本自动改 sudoers）："
    echo "     echo '$SUDO_LINE' | sudo tee /etc/sudoers.d/hk-trading-watchdog && sudo chmod 440 /etc/sudoers.d/hk-trading-watchdog"
  fi
else
  echo "   [跳过] 无法 sudo -n（非免密环境）；--apply 需要人工配置 sudoers 后才有意义。"
fi

echo "== 2) 渲染并安装单元（不硬编码路径/用户）=="
RENDER="$(mktemp -d)"
bash "$SRC/render_units.sh" --home "$TRADING" --user "$RUN_USER" --out "$RENDER" health-watchdog.service health-watchdog.timer
sudo cp "$RENDER/health-watchdog.service" "$UNIT_DIR/health-watchdog.service"
sudo cp "$RENDER/health-watchdog.timer"   "$UNIT_DIR/health-watchdog.timer"
rm -rf "$RENDER"
sudo systemctl daemon-reload

echo "== 3) enable --now health-watchdog.timer =="
sudo systemctl enable --now health-watchdog.timer

echo "== 4) 状态 =="
echo "  timer: $(systemctl is-active health-watchdog.timer)"
echo "  service(oneshot 最近一次): $(systemctl is-active health-watchdog.service) rc=$(systemctl show -p ExecMainStatus --value health-watchdog.service)"
systemctl list-timers health-watchdog.timer --no-pager 2>/dev/null | sed -n '1,3p'
echo "提示：armed 缺失时看门狗零动作（不重启 trading-agent）。布防：touch $TRADING/state/watchdog.armed"
echo "停血（rollback 前）：bash $TRADING/deploy/stop_bleed.sh"
