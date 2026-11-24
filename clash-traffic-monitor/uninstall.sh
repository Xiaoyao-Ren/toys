#!/bin/bash
# 卸载 Clash 流量监测：停止后台采集，删掉 LaunchAgent、程序和启动器。
# 流量数据库默认保留；加 --purge 连数据一起删。
set -euo pipefail

DATA_DIR="$HOME/Library/Application Support/ClashTrafficMonitor"
LABEL="com.local.clash-traffic-monitor"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LAUNCHER="${LAUNCHER_DIR:-$HOME/Applications}/流量监测.app"

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$PLIST"
rm -rf "$DATA_DIR/app" "$LAUNCHER"

if [ "${1:-}" = "--purge" ]; then
  rm -rf "$DATA_DIR"
  echo "已卸载，流量数据也已删除。"
else
  echo "已卸载。流量数据还在 $DATA_DIR（要删掉就加 --purge 再运行一次）。"
fi
