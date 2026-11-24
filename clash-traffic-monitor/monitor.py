#!/usr/bin/env python3
"""Clash 流量监测

只读访问 Clash Verge 的 mihomo 内核（只发 GET /connections 请求，不修改任何 Clash 设置），
每秒统计一次每条连接新增的流量，按「应用 / 进程 / 域名 / 节点 / 小时」记入本地 SQLite，
并在 http://127.0.0.1:9277 提供中文网页界面。

只用 Python 标准库，macOS 自带的 /usr/bin/python3 即可运行。
"""
import http.client
import json
import logging
import logging.handlers
import os
import re
import signal
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOME = os.path.expanduser("~")
DATA_DIR = os.environ.get(
    "CTM_DATA_DIR", os.path.join(HOME, "Library/Application Support/ClashTrafficMonitor")
)
DB_PATH = os.path.join(DATA_DIR, "traffic.db")
LOG_PATH = os.path.join(DATA_DIR, "monitor.log")
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
WEB_PORT = int(os.environ.get("CTM_PORT", "9277"))
VERGE_DIR = os.path.join(HOME, "Library/Application Support/io.github.clash-verge-rev.clash-verge-rev")

POLL_SECONDS = 1.0        # 轮询间隔
FLUSH_SECONDS = 5.0       # 写库间隔
CONN_KEEP_DAYS = 90       # 单条连接明细保留天数（按小时汇总的数据永久保留）

UNATTRIBUTED = "未归属"
LOCAL_PREFIXES = ("127.", "198.18.", "::1", "fdfe:dcba:9876::")

log = logging.getLogger("ctm")


# ---------------------------------------------------------------------------
# 访问 mihomo 内核（只读）
# ---------------------------------------------------------------------------

class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, sock_path, timeout=5):
        super().__init__("localhost", timeout=timeout)
        self._sock_path = sock_path

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(self._sock_path)
        self.sock = s


def _read_yaml_value(text, key):
    m = re.search(r"^%s:[ \t]*['\"]?([^'\"\n#]*)" % re.escape(key), text, re.M)
    return m.group(1).strip() if m else ""


def candidate_endpoints():
    """按优先级列出可能的内核控制接口。只读取配置文件，不修改。"""
    uid = os.getuid()
    eps = [("unix", "/var/run/clash-verge-service/users/%d/verge-mihomo.sock" % uid, "")]
    tcp, secret = [], ""
    for name in ("config.yaml", "clash-verge.yaml"):
        try:
            with open(os.path.join(VERGE_DIR, name), encoding="utf-8") as f:
                text = f.read()
        except OSError:
            continue
        sock = _read_yaml_value(text, "external-controller-unix")
        if sock:
            eps.append(("unix", sock, ""))
        ctl = _read_yaml_value(text, "external-controller")
        if ctl:
            tcp.append(ctl)
        secret = secret or _read_yaml_value(text, "secret")
    eps.append(("unix", "/tmp/verge/verge-mihomo.sock", ""))
    for ctl in tcp:
        eps.append(("tcp", ctl, secret))
    seen, out = set(), []
    for ep in eps:
        if ep[:2] not in seen:
            seen.add(ep[:2])
            out.append(ep)
    return out


class Mihomo:
    def __init__(self):
        self.endpoint = None

    @staticmethod
    def _open(ep):
        kind, addr, secret = ep
        if kind == "unix":
            if not os.path.exists(addr):
                raise FileNotFoundError(addr)
            return UnixHTTPConnection(addr), {}
        host, _, port = addr.rpartition(":")
        if host in ("", "0.0.0.0", "[::]"):
            host = "127.0.0.1"
        headers = {"Authorization": "Bearer " + secret} if secret else {}
        return http.client.HTTPConnection(host, int(port), timeout=5), headers

    def get(self, path):
        """只发 GET 请求。"""
        eps = [self.endpoint] if self.endpoint else candidate_endpoints()
        last = "找不到 Clash 内核"
        for ep in eps:
            try:
                conn, headers = self._open(ep)
                conn.request("GET", path, headers=headers)
                resp = conn.getresponse()
                body = resp.read()
                conn.close()
                if resp.status == 200:
                    self.endpoint = ep
                    return json.loads(body)
                last = "HTTP %d" % resp.status
            except Exception as e:  # noqa: BLE001
                last = "%s: %s" % (type(e).__name__, e)
        self.endpoint = None
        raise ConnectionError(last)


# ---------------------------------------------------------------------------
# 进程识别：Clash 没给出进程名时，用 lsof 按本地端口反查
# ---------------------------------------------------------------------------

class ProcResolver:
    def __init__(self):
        self.ports = {}   # (proto, port) -> [(local_host, pid)]
        self.paths = {}   # pid -> executable path
        self.stamp = 0.0

    def refresh(self):
        now = time.time()
        if now - self.stamp < 0.5:
            return
        self.stamp = now
        try:
            out = subprocess.run(
                ["/usr/sbin/lsof", "-nP", "-i", "-F", "pPn"],
                capture_output=True, text=True, timeout=5,
            ).stdout
            ps = subprocess.run(
                ["/bin/ps", "-axo", "pid=,comm="], capture_output=True, text=True, timeout=5
            ).stdout
        except Exception as e:  # noqa: BLE001
            log.warning("lsof/ps 失败: %s", e)
            return
        ports, pid, proto = {}, None, ""
        for line in out.splitlines():
            if not line:
                continue
            tag, val = line[0], line[1:]
            if tag == "p":
                pid = int(val)
            elif tag == "P":
                proto = val.lower()
            elif tag == "n" and pid is not None:
                local = val.split("->", 1)[0]
                host, _, port = local.rpartition(":")
                if port.isdigit():
                    ports.setdefault((proto, port), []).append((host.strip("[]"), pid))
        paths = {}
        for line in ps.splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2 and parts[0].isdigit():
                paths[int(parts[0])] = parts[1]
        self.ports, self.paths = ports, paths

    def lookup(self, proto, port, src_ip):
        cands = self.ports.get((proto, str(port))) or []
        if not cands:
            return None
        best = next((p for h, p in cands if h == src_ip), cands[0][1])
        return self.paths.get(best, "")


def app_of(path, process):
    """把进程归到所属 App：路径里第一个 xxx.app 就是 App 名。"""
    if path:
        m = re.search(r"/([^/]+)\.app(/|$)", path)
        if m:
            return m.group(1)
        return os.path.basename(path)
    return process


def parse_time(s):
    try:
        s = s.replace("Z", "+00:00")
        s = re.sub(r"\.(\d+)", lambda m: "." + m.group(1)[:6].ljust(6, "0"), s)
        return datetime.fromisoformat(s).timestamp()
    except Exception:  # noqa: BLE001
        return time.time()


# ---------------------------------------------------------------------------
# 数据库
# ---------------------------------------------------------------------------

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS conns(
  id TEXT PRIMARY KEY, start REAL, last_seen REAL, closed INTEGER DEFAULT 0,
  network TEXT, inbound TEXT, src TEXT,
  app TEXT, process TEXT, path TEXT,
  host TEXT, dst TEXT, port TEXT,
  rule TEXT, payload TEXT, node TEXT, grp TEXT, chains TEXT,
  up INTEGER DEFAULT 0, down INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS conns_start ON conns(start);
CREATE INDEX IF NOT EXISTS conns_app ON conns(app, start);
CREATE INDEX IF NOT EXISTS conns_host ON conns(host, start);
CREATE TABLE IF NOT EXISTS hourly(
  hour INTEGER, app TEXT, process TEXT, host TEXT, node TEXT,
  up INTEGER DEFAULT 0, down INTEGER DEFAULT 0,
  PRIMARY KEY(hour, app, process, host, node)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS hourly_app ON hourly(app, hour);
CREATE INDEX IF NOT EXISTS hourly_host ON hourly(host, hour);
"""


def open_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
    db.executescript(SCHEMA)
    return db


# ---------------------------------------------------------------------------
# 采集
# ---------------------------------------------------------------------------

class Collector:
    def __init__(self):
        self.api = Mihomo()
        self.resolver = ProcResolver()
        self.db = open_db()
        self.prev = {}        # id -> (up, down) 上次看到的累计字节
        self.info = {}        # id -> 连接描述
        self.retry = {}       # id -> 剩余重试识别次数
        self.g_prev = None    # 内核全局累计 (up, down)
        self.g_time = None
        self.balance = [0, 0]
        self.buf = {}         # (hour, app, process, host, node) -> [up, down]
        self.dirty = set()
        self.closed = set()
        self.last_flush = time.time()
        self.last_prune = 0.0
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.live = {"ok": False, "error": "启动中", "speed": [0, 0], "conns": [],
                     "total": [0, 0], "since": time.time(), "endpoint": ""}

    # -- 连接描述 ----------------------------------------------------------
    def describe(self, c):
        m = c.get("metadata") or {}
        chains = c.get("chains") or []
        process = m.get("process") or ""
        path = m.get("processPath") or ""
        src = m.get("sourceIP") or ""
        info = {
            "id": c["id"], "start": parse_time(c.get("start", "")),
            "network": m.get("network", ""), "inbound": m.get("type", ""),
            "src": src, "sport": m.get("sourcePort", ""),
            "process": process, "path": path,
            "host": m.get("host") or m.get("sniffHost") or m.get("remoteDestination")
                    or m.get("destinationIP") or "",
            "dst": m.get("remoteDestination") or m.get("destinationIP") or "",
            "port": m.get("destinationPort", ""),
            "rule": c.get("rule", ""), "payload": c.get("rulePayload", ""),
            "node": chains[0] if chains else "", "grp": chains[-1] if chains else "",
            "chains": " → ".join(reversed(chains)),
        }
        self.label(info)
        return info

    @staticmethod
    def is_local(ip):
        return (not ip) or ip.startswith(LOCAL_PREFIXES)

    def label(self, info):
        if info["process"] or info["path"]:
            info["app"] = app_of(info["path"], info["process"])
        elif not self.is_local(info["src"]):
            info["app"] = "局域网设备 " + info["src"]
        elif info["inbound"] == "Tun":
            info["app"] = "系统进程（未识别）"
        else:
            info["app"] = "未识别进程"

    def try_resolve(self, info):
        if info["process"] or info["path"] or not self.is_local(info["src"]) or not info["sport"]:
            return False
        self.resolver.refresh()
        path = self.resolver.lookup(info["network"], info["sport"], info["src"])
        if not path:
            return False
        info["path"] = path
        info["process"] = os.path.basename(path)
        self.label(info)
        return True

    def preload_prev(self, ids):
        """采集器重启时，从数据库取回已记过的字节数，避免重复计入。"""
        rows = []
        ids = list(ids)
        for i in range(0, len(ids), 500):
            chunk = ids[i:i + 500]
            q = "SELECT id, up, down FROM conns WHERE id IN (%s)" % ",".join("?" * len(chunk))
            rows += self.db.execute(q, chunk).fetchall()
        return {r[0]: (r[1], r[2]) for r in rows}

    # -- 一次轮询 ----------------------------------------------------------
    def step(self):
        data = self.api.get("/connections")
        now = time.time()
        conns = data.get("connections") or []
        hour = int(now // 3600 * 3600)

        new = [c for c in conns if c["id"] not in self.info]
        new_ids = {c["id"] for c in new}
        known = self.preload_prev(new_ids) if new else {}
        for c in new:
            info = self.describe(c)
            self.info[c["id"]] = info
            self.prev[c["id"]] = known.get(c["id"], (0, 0))
            self.dirty.add(c["id"])
            if not info["process"] and not info["path"]:
                if not self.try_resolve(info):
                    self.retry[c["id"]] = 3

        for cid in list(self.retry):
            info = self.info.get(cid)
            if info is None:
                self.retry.pop(cid, None)
                continue
            if cid in new_ids:
                continue
            if self.try_resolve(info) or self.retry[cid] <= 1:
                self.retry.pop(cid, None)
                self.dirty.add(cid)
            else:
                self.retry[cid] -= 1

        seen, sum_u, sum_d, live_conns = set(), 0, 0, []
        dt = (now - self.g_time) if self.g_time else POLL_SECONDS
        dt = max(dt, 0.2)
        with self.lock:
            for c in conns:
                cid = c["id"]
                seen.add(cid)
                info = self.info[cid]
                up, down = int(c.get("upload", 0)), int(c.get("download", 0))
                pu, pd = self.prev.get(cid, (0, 0))
                du, dd = max(0, up - pu), max(0, down - pd)
                self.prev[cid] = (up, down)
                info["up"], info["down"], info["last_seen"] = up, down, now
                if du or dd:
                    key = (hour, info["app"], info["process"], info["host"], info["node"])
                    b = self.buf.setdefault(key, [0, 0])
                    b[0] += du
                    b[1] += dd
                    self.dirty.add(cid)
                sum_u += du
                sum_d += dd
                live_conns.append({
                    "app": info["app"], "process": info["process"], "host": info["host"],
                    "port": info["port"], "node": info["node"], "chains": info["chains"],
                    "rule": info["rule"], "payload": info["payload"], "network": info["network"],
                    "start": info["start"], "up": up, "down": down,
                    "su": du / dt, "sd": dd / dt,
                })

            for cid in list(self.info):
                if cid not in seen:
                    self.closed.add(cid)
                    self.dirty.add(cid)

            gu, gd = int(data.get("uploadTotal", 0)), int(data.get("downloadTotal", 0))
            speed = [0, 0]
            if self.g_prev and gu >= self.g_prev[0] and gd >= self.g_prev[1]:
                gdu, gdd = gu - self.g_prev[0], gd - self.g_prev[1]
                speed = [gdu / dt, gdd / dt]
                # 内核总量里有、但没落到任何连接上的流量（极短连接、关闭前最后一点）
                self.balance[0] += gdu - sum_u
                self.balance[1] += gdd - sum_d
                xu, xd = max(0, self.balance[0]), max(0, self.balance[1])
                if xu or xd:
                    key = (hour, UNATTRIBUTED, "", "（短连接 / 统计间隙）", "")
                    b = self.buf.setdefault(key, [0, 0])
                    b[0] += xu
                    b[1] += xd
                    self.balance = [min(0, self.balance[0]), min(0, self.balance[1])]
            else:
                self.balance = [0, 0]
            self.g_prev, self.g_time = (gu, gd), now

            live_conns.sort(key=lambda x: -(x["su"] + x["sd"]))
            self.live.update({"ok": True, "error": "", "speed": speed, "conns": live_conns,
                              "total": [gu, gd], "count": len(conns),
                              "endpoint": "%s %s" % (self.api.endpoint[0], self.api.endpoint[1])})

    # -- 写库 --------------------------------------------------------------
    def flush(self):
        with self.lock:
            buf, self.buf = self.buf, {}
            dirty, self.dirty = self.dirty, set()
            closed, self.closed = self.closed, set()
            rows = []
            for cid in dirty:
                i = self.info.get(cid)
                if i is None:
                    continue
                rows.append((cid, i["start"], i.get("last_seen", i["start"]), 1 if cid in closed else 0,
                             i["network"], i["inbound"], i["src"], i["app"], i["process"], i["path"],
                             i["host"], i["dst"], i["port"], i["rule"], i["payload"], i["node"],
                             i["grp"], i["chains"], i.get("up", 0), i.get("down", 0)))
            for cid in closed:
                self.info.pop(cid, None)
                self.prev.pop(cid, None)
                self.retry.pop(cid, None)
        try:
            with self.db:
                self.db.executemany(
                    "INSERT INTO hourly(hour,app,process,host,node,up,down) VALUES(?,?,?,?,?,?,?) "
                    "ON CONFLICT(hour,app,process,host,node) DO UPDATE SET "
                    "up=up+excluded.up, down=down+excluded.down",
                    [k + tuple(v) for k, v in buf.items()])
                self.db.executemany(
                    "INSERT INTO conns VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(id) DO UPDATE SET last_seen=excluded.last_seen, closed=excluded.closed, "
                    "app=excluded.app, process=excluded.process, path=excluded.path, "
                    "up=excluded.up, down=excluded.down", rows)
        except sqlite3.Error as e:
            log.error("写库失败: %s", e)
        self.last_flush = time.time()

    def prune(self):
        cutoff = time.time() - CONN_KEEP_DAYS * 86400
        with self.db:
            n = self.db.execute("DELETE FROM conns WHERE start < ?", (cutoff,)).rowcount
        if n:
            log.info("清理了 %d 条 %d 天前的连接明细", n, CONN_KEEP_DAYS)
        self.last_prune = time.time()

    def run(self):
        log.info("采集器启动，数据库：%s", DB_PATH)
        fails = 0
        while not self.stop.is_set():
            t0 = time.time()
            try:
                self.step()
                if fails:
                    log.info("已重新连上 Clash 内核：%s", self.live["endpoint"])
                fails = 0
            except Exception as e:  # noqa: BLE001
                fails += 1
                with self.lock:
                    self.live.update({"ok": False, "error": str(e), "speed": [0, 0], "conns": []})
                    for cid in list(self.info):
                        self.closed.add(cid)
                        self.dirty.add(cid)
                    self.g_prev = None
                if fails == 1:
                    log.warning("连不上 Clash 内核（会自动重试）：%s", e)
            if time.time() - self.last_flush >= FLUSH_SECONDS:
                self.flush()
            if time.time() - self.last_prune > 86400:
                self.prune()
            wait = POLL_SECONDS if fails == 0 else min(10, 2 * fails)
            self.stop.wait(max(0.05, wait - (time.time() - t0)))
        self.flush()
        log.info("采集器已停止")


# ---------------------------------------------------------------------------
# 网页 / API
# ---------------------------------------------------------------------------

COLLECTOR = None


def q_range(qs):
    now = time.time()
    try:
        frm = float(qs.get("from", ["0"])[0])
        to = float(qs.get("to", [str(now + 3600)])[0])
    except ValueError:
        frm, to = 0, now + 3600
    return int(frm // 3600 * 3600), to, frm


def rows_to(cur, keys):
    return [dict(zip(keys, r)) for r in cur.fetchall()]


def api_overview(db, qs):
    h0, to, frm = q_range(qs)
    w = "hour>=? AND hour<?"
    a = (h0, to)
    tot = db.execute("SELECT COALESCE(SUM(up),0), COALESCE(SUM(down),0) FROM hourly WHERE " + w, a).fetchone()
    direct = db.execute("SELECT COALESCE(SUM(up),0), COALESCE(SUM(down),0) FROM hourly WHERE %s AND node='DIRECT'" % w, a).fetchone()
    proxy = db.execute("SELECT COALESCE(SUM(up),0), COALESCE(SUM(down),0) FROM hourly WHERE %s AND node NOT IN ('DIRECT','REJECT','REJECT-DROP','')" % w, a).fetchone()
    counts = dict(db.execute("SELECT app, COUNT(*) FROM conns WHERE start>=? AND start<? GROUP BY app", (frm, to)).fetchall())
    apps = rows_to(db.execute(
        "SELECT app, SUM(up), SUM(down), COUNT(DISTINCT host) FROM hourly WHERE %s "
        "GROUP BY app ORDER BY SUM(up)+SUM(down) DESC LIMIT 300" % w, a), ["name", "up", "down", "hosts"])
    for x in apps:
        x["conns"] = counts.get(x["name"], 0)
    hosts = rows_to(db.execute(
        "SELECT host, SUM(up), SUM(down), COUNT(DISTINCT app), GROUP_CONCAT(DISTINCT node) FROM hourly "
        "WHERE %s GROUP BY host ORDER BY SUM(up)+SUM(down) DESC LIMIT 300" % w, a),
        ["name", "up", "down", "apps", "nodes"])
    nodes = rows_to(db.execute(
        "SELECT node, SUM(up), SUM(down) FROM hourly WHERE %s AND app!=? GROUP BY node "
        "ORDER BY SUM(up)+SUM(down) DESC" % w, a + (UNATTRIBUTED,)), ["name", "up", "down"])
    first = db.execute("SELECT MIN(hour) FROM hourly").fetchone()[0]
    return {"total": tot, "direct": direct, "proxy": proxy, "apps": apps, "hosts": hosts,
            "nodes": nodes, "conns": sum(counts.values()), "first": first}


def api_trend(db, qs):
    h0, to, _ = q_range(qs)
    where, args = "hour>=? AND hour<?", [h0, to]
    for field in ("app", "host"):
        if qs.get(field):
            where += " AND %s=?" % field
            args.append(qs[field][0])
    if qs.get("bucket", ["hour"])[0] == "day":
        cur = db.execute("SELECT date(hour,'unixepoch','localtime') d, SUM(up), SUM(down) FROM hourly "
                         "WHERE %s GROUP BY d ORDER BY d" % where, args)
    else:
        cur = db.execute("SELECT hour, SUM(up), SUM(down) FROM hourly WHERE %s GROUP BY hour ORDER BY hour" % where, args)
    return {"points": cur.fetchall()}


CONN_COLS = ["id", "start", "last_seen", "closed", "network", "inbound", "src", "app", "process",
             "path", "host", "dst", "port", "rule", "payload", "node", "grp", "chains", "up", "down"]


def api_detail(db, qs):
    h0, to, frm = q_range(qs)
    kind = qs.get("kind", ["app"])[0]
    name = qs.get("name", [""])[0]
    field = "host" if kind == "host" else "app"
    w = "hour>=? AND hour<? AND %s=?" % field
    a = (h0, to, name)
    out = {"kind": kind, "name": name}
    out["total"] = db.execute("SELECT COALESCE(SUM(up),0), COALESCE(SUM(down),0) FROM hourly WHERE " + w, a).fetchone()
    other = "app" if field == "host" else "host"
    out["others"] = rows_to(db.execute(
        "SELECT %s, SUM(up), SUM(down), GROUP_CONCAT(DISTINCT node) FROM hourly WHERE %s GROUP BY %s "
        "ORDER BY SUM(up)+SUM(down) DESC LIMIT 300" % (other, w, other), a), ["name", "up", "down", "nodes"])
    out["nodes"] = rows_to(db.execute(
        "SELECT node, SUM(up), SUM(down) FROM hourly WHERE %s GROUP BY node ORDER BY SUM(up)+SUM(down) DESC" % w, a),
        ["name", "up", "down"])
    out["processes"] = rows_to(db.execute(
        "SELECT process, SUM(up), SUM(down) FROM hourly WHERE %s GROUP BY process ORDER BY SUM(up)+SUM(down) DESC" % w, a),
        ["name", "up", "down"])
    path = db.execute("SELECT path FROM conns WHERE %s=? AND path!='' ORDER BY start DESC LIMIT 1" % field, (name,)).fetchone()
    out["path"] = path[0] if path else ""
    out["conns"] = rows_to(db.execute(
        "SELECT %s FROM conns WHERE %s=? AND start>=? AND start<? ORDER BY start DESC LIMIT 300"
        % (",".join(CONN_COLS), field), (name, frm, to)), CONN_COLS)
    return out


def api_conns(db, qs):
    _, to, frm = q_range(qs)
    where, args = "start>=? AND start<?", [frm, to]
    q = qs.get("q", [""])[0].strip()
    if q:
        like = "%" + q + "%"
        where += " AND (host LIKE ? OR app LIKE ? OR process LIKE ? OR dst LIKE ? OR node LIKE ? OR rule LIKE ? OR payload LIKE ?)"
        args += [like] * 7
    order = "up+down DESC" if qs.get("order", [""])[0] == "traffic" else "start DESC"
    try:
        limit = max(1, min(1000, int(qs.get("limit", ["300"])[0])))
    except ValueError:
        limit = 300
    cur = db.execute("SELECT %s FROM conns WHERE %s ORDER BY %s LIMIT %d" % (",".join(CONN_COLS), where, order, limit), args)
    total = db.execute("SELECT COUNT(*) FROM conns WHERE " + where, args).fetchone()[0]
    return {"rows": rows_to(cur, CONN_COLS), "total": total}


def api_live(_db, _qs):
    c = COLLECTOR
    with c.lock:
        live = dict(c.live)
        live["conns"] = live.get("conns", [])[:400]
    try:
        live["db_size"] = os.path.getsize(DB_PATH)
    except OSError:
        live["db_size"] = 0
    return live


ROUTES = {"/api/overview": api_overview, "/api/trend": api_trend, "/api/detail": api_detail,
          "/api/conns": api_conns, "/api/live": api_live}
STATIC = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
          ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ROUTES:
            db = sqlite3.connect(DB_PATH, timeout=10)
            try:
                data = ROUTES[u.path](db, parse_qs(u.query))
                self.send(200, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            except Exception as e:  # noqa: BLE001
                log.exception("API 出错")
                self.send(500, json.dumps({"error": str(e)}).encode(), "application/json")
            finally:
                db.close()
            return
        name = "index.html" if u.path in ("/", "") else u.path.lstrip("/")
        full = os.path.realpath(os.path.join(WEB_DIR, name))
        ext = os.path.splitext(full)[1]
        if not full.startswith(os.path.realpath(WEB_DIR) + os.sep) or ext not in STATIC or not os.path.isfile(full):
            self.send(404, "未找到".encode(), "text/plain; charset=utf-8")
            return
        with open(full, "rb") as f:
            self.send(200, f.read(), STATIC[ext])


def main():
    global COLLECTOR
    os.makedirs(DATA_DIR, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    if sys.stderr.isatty():
        log.addHandler(logging.StreamHandler())
    log.setLevel(logging.INFO)

    COLLECTOR = Collector()
    server = ThreadingHTTPServer(("127.0.0.1", WEB_PORT), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log.info("网页界面：http://127.0.0.1:%d", WEB_PORT)

    def on_signal(*_):
        COLLECTOR.stop.set()

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    COLLECTOR.run()
    server.shutdown()


if __name__ == "__main__":
    main()
