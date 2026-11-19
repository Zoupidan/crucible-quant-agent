#!/usr/bin/env bash
# render_units.sh — 把 deploy/ 里的单元渲染成"不硬编码"的部署版（D134 返工）
#
# 用法：
#   bash deploy/render_units.sh --home /srv/trading --user trader --out /tmp/units \
#        health-watchdog.service health-watchdog.timer
#   不给 --out 时打印到 stdout（逐个文件）。
#
# 规则：只做三件确定的事，不做别的替换——
#   1) /home/ubuntu/trading            -> $HOME_DIR
#   2) User=ubuntu                     -> User=$RUN_USER
#   3) TRADING_HOME=/home/ubuntu/trading -> TRADING_HOME=$HOME_DIR
# 其余内容逐字保留；渲染后由安装脚本 cp 到 /etc/systemd/system。
set -euo pipefail

HOME_DIR="/home/ubuntu/trading"
RUN_USER="ubuntu"
OUT=""
UNITS=()

while [ $# -gt 0 ]; do
  case "$1" in
    --home) HOME_DIR="$2"; shift 2 ;;
    --user) RUN_USER="$2"; shift 2 ;;
    --out)  OUT="$2"; shift 2 ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) UNITS+=("$1"); shift ;;
  esac
done

[ ${#UNITS[@]} -gt 0 ] || { echo "usage: $0 [--home DIR] [--user USER] [--out DIR] UNIT..." >&2; exit 2; }
[ -d "$OUT" ] || [ -z "$OUT" ] || mkdir -p "$OUT"

here="$(cd "$(dirname "$0")" && pwd)"
for u in "${UNITS[@]}"; do
  src="$here/$u"
  [ -f "$src" ] || { echo "missing unit: $src" >&2; exit 2; }
  rendered="$(sed -e "s#/home/ubuntu/trading#${HOME_DIR}#g" \
                  -e "s#^User=ubuntu\$#User=${RUN_USER}#" "$src")"
  if [ -n "$OUT" ]; then
    printf '%s\n' "$rendered" > "$OUT/$u"
    echo "rendered $OUT/$u"
  else
    printf '%s\n' "$rendered"
  fi
done
