# Clash 流量监测 · Clash Traffic Monitor

[中文](#中文) · [English](#english)

## 中文

记录 Mac 上每个应用、每个域名、每个代理节点各用了多少流量。数据来自 Clash Verge 的 mihomo 内核，存在本机，用浏览器看。

- **概览**：今天 / 昨天 / 近 7 天 / 近 30 天 / 全部的总流量，直连和走代理各多少。
- **按应用 / 按域名 / 按节点**：排行榜，点进去看这个应用连了哪些域名、走了哪些节点，或这个域名被哪些应用访问。
- **流量趋势**：按小时或按天的上传、下载曲线。
- **实时连接**：当前每条连接的速度。
- **连接记录**：每条连接的明细，可搜索。

### 原理

- 每秒向内核发一次 `GET /connections`，算出每条连接新增的字节数。只读，不改任何 Clash 设置。
- 内核没给出进程名时（比如 TUN 模式下的部分系统进程），用 `lsof` 按本地端口反查。
- 流量按「小时 × 应用 × 进程 × 域名 × 节点」汇总后写进 SQLite，永久保留；单条连接明细保留 90 天。
- 网页界面只监听 `127.0.0.1`，局域网里的其他设备打不开。
- 只用 Python 标准库，macOS 自带的 `/usr/bin/python3` 就能跑，不用装任何依赖。

### 需要

- macOS，装了 [Clash Verge Rev](https://github.com/clash-verge-rev/clash-verge-rev) 并正在运行。
- 内核控制接口从这几处自动找：Clash Verge 服务模式的 Unix socket、配置里的 `external-controller-unix`、`external-controller`（带 `secret`）。

### 安装

```sh
git clone https://github.com/Xiaoyao-Ren/toys.git
cd toys/clash-traffic-monitor
./install.sh
```

脚本会：

1. 把 `monitor.py` 和 `web/` 复制到 `~/Library/Application Support/ClashTrafficMonitor/app/`。
2. 写入 `~/Library/LaunchAgents/com.local.clash-traffic-monitor.plist`，开机自动在后台运行，崩溃会自动重启。
3. 在 `~/Applications/` 生成一个「流量监测」应用，双击就打开 http://127.0.0.1:9277 。

想把启动器放到 `/Applications`：`LAUNCHER_DIR=/Applications ./install.sh`。端口冲突可以用 `CTM_PORT=xxxx ./install.sh` 换一个。

更新代码后重新运行 `./install.sh` 即可，已有数据不受影响。

不想装成后台服务，也可以直接跑：`python3 monitor.py`。

### 数据在哪

`~/Library/Application Support/ClashTrafficMonitor/`：

| 文件 | 内容 |
|---|---|
| `traffic.db` | SQLite 数据库。`hourly` 表是按小时的汇总，`conns` 表是单条连接明细 |
| `monitor.log` | 运行日志，超过 1 MB 自动轮换 |

数据只在本机，不上传任何地方。

### 卸载

```sh
./uninstall.sh          # 保留流量数据
./uninstall.sh --purge  # 连数据一起删
```

## English

Tracks how much traffic each app, domain and proxy node uses on a Mac. It reads from the mihomo core inside Clash Verge, stores everything locally, and shows it in a browser page (the interface is in Chinese).

- **Overview**: totals for today, yesterday, the last 7 or 30 days, or all time, split into direct and proxied.
- **By app / domain / node**: ranked lists. Open one to see which domains an app reached and through which nodes, or which apps hit a domain.
- **Trend**: upload and download per hour or per day.
- **Live**: current speed of every open connection.
- **Connection log**: searchable per-connection records.

### How it works

- Sends `GET /connections` to the core once a second and counts new bytes per connection. Read-only; it never changes Clash settings.
- When the core does not report a process (some system processes in TUN mode), it looks the local port up with `lsof`.
- Traffic is summed per hour × app × process × domain × node in SQLite and kept forever. Per-connection rows are kept for 90 days.
- The web page listens on `127.0.0.1` only.
- Standard library only. Runs on the `/usr/bin/python3` that ships with macOS.

### Requirements

macOS with [Clash Verge Rev](https://github.com/clash-verge-rev/clash-verge-rev) running. The controller is found automatically: the service-mode Unix socket, `external-controller-unix`, or `external-controller` with its `secret`.

### Install

```sh
git clone https://github.com/Xiaoyao-Ren/toys.git
cd toys/clash-traffic-monitor
./install.sh
```

This copies the program to `~/Library/Application Support/ClashTrafficMonitor/app/`, registers a LaunchAgent that starts at login and restarts on crash, and creates a `流量监测` launcher in `~/Applications/` that opens http://127.0.0.1:9277 .

Options: `LAUNCHER_DIR=/Applications` puts the launcher elsewhere, `CTM_PORT=xxxx` changes the port. Run `./install.sh` again to upgrade; recorded data is kept. To try it without installing, run `python3 monitor.py`.

### Data

Everything lives in `~/Library/Application Support/ClashTrafficMonitor/`: `traffic.db` (SQLite: `hourly` summaries and `conns` details) and `monitor.log`. Nothing leaves the machine.

### Uninstall

```sh
./uninstall.sh          # keep the traffic data
./uninstall.sh --purge  # delete the data too
```
