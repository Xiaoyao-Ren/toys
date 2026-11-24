#!/bin/bash
# 安装 Clash 流量监测：复制程序、注册开机自启的 LaunchAgent、生成「流量监测」启动器。
# 重复运行即可升级，已记录的流量数据库不会被动。
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DATA_DIR="$HOME/Library/Application Support/ClashTrafficMonitor"
APP_DIR="$DATA_DIR/app"
LABEL="com.local.clash-traffic-monitor"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LAUNCHER="${LAUNCHER_DIR:-$HOME/Applications}/流量监测.app"
PORT="${CTM_PORT:-9277}"

echo "复制程序到 $APP_DIR"
mkdir -p "$APP_DIR/web" "$HOME/Library/LaunchAgents"
cp "$HERE/monitor.py" "$APP_DIR/monitor.py"
cp "$HERE/web/index.html" "$APP_DIR/web/index.html"

echo "写入 LaunchAgent $PLIST"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>$APP_DIR/monitor.py</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict><key>CTM_PORT</key><string>$PORT</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>Nice</key><integer>5</integer>
  <key>LowPriorityIO</key><true/>
  <key>StandardOutPath</key><string>$DATA_DIR/stderr.log</string>
  <key>StandardErrorPath</key><string>$DATA_DIR/stderr.log</string>
</dict>
</plist>
EOF

echo "启动后台采集"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"

echo "生成启动器 $LAUNCHER"
mkdir -p "$(dirname "$LAUNCHER")"
rm -rf "$LAUNCHER"
osacompile -o "$LAUNCHER" -e "open location \"http://127.0.0.1:$PORT\""

echo
echo "装好了。打开「流量监测」或浏览器访问 http://127.0.0.1:$PORT"
