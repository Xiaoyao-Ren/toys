"""无人值守生成旁白：看着 make_vo_local.py 跑完全片，出错自己恢复，最后核对并拼试听音轨。

  caffeinate -i python3 动画方案/脚本/vo_supervisor.py            # 默认 0.6B、MPS 内存上限 3.5 GB（整个进程约 4 GB）
  touch 动画方案/配音/v1_0.6B/STOP                                  # 想暂停：放一个 STOP 文件，当前这段写完就停
  rm 动画方案/配音/v1_0.6B/STOP                                     # 删掉再运行上面的命令即可继续

做的事：
- 生成进程崩溃（非 0 退出）：等 20 秒重启，接着没生成的段落做。
- 卡死：15 分钟没有新段落写出，就结束它重启。
- 同一段连续失败 3 次：记到 跳过.txt（附原因），先做后面的，最后在 进度.txt 里列出来。
- 内存不够（MPS out of memory）：上限按 3.5 → 3.8 → 4.5 GB 逐级放宽再跑，并记一笔；不会取消上限（整个进程不超过约 5 GB）。
  （0.6B 模型本身就占 GPU 约 2.9 GB：主模型 1.8 GB + 声码器 0.7 GB，所以上限不能再低。）
- 每 15 秒记录生成进程的内存占用（footprint），写进 进度.txt。
- 全部生成完：本机语音识别逐字核对（asr_local.py），再跑 check_vo.py 拼试听音轨、写 核对.md。
- caffeinate -i 防止电脑空闲睡眠；合上盖子仍会睡，醒来后会接着跑。
"""
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_vo import segments  # noqa: E402

PLAN = HERE.parent
ROOT = PLAN.parent
SIZE = "0.6B"
OUT = PLAN / "配音" / f"v1_{SIZE}"
LOG = OUT / "生成日志.txt"
STATUS = OUT / "进度.txt"
SKIP = OUT / "跳过.txt"
TTS_PY = Path.home() / ".local/share/mamba/envs/tts/bin/python"
ASR_PY = Path.home() / ".local/share/mamba/envs/asr/bin/python"
HANG = 15 * 60
child = None
events = []


def note(msg):
    line = f"{time.strftime('%m-%d %H:%M:%S')} {msg}"
    events.append(line)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[守护] {line}\n")
    print(f"[守护] {line}", flush=True)


def skipped():
    return {l.split()[0] for l in SKIP.read_text(encoding="utf-8").splitlines() if l.strip()} if SKIP.exists() else set()


def remaining():
    sk = skipped()
    return [s["id"] for s in segments() if not (OUT / f"{s['id']}.wav").exists() and s["id"] not in sk]


def footprint(pid):
    try:
        out = subprocess.run(["footprint", "-p", str(pid)], capture_output=True, text=True, timeout=20).stdout
        m = re.search(r"Footprint:\s*([\d.]+)\s*(KB|MB|GB)", out)
        if m:
            v = float(m.group(1))
            return v / 1e6 if m.group(2) == "KB" else v / 1e3 if m.group(2) == "MB" else v
    except Exception:  # noqa: BLE001
        pass
    return None


def write_status(state, cap, peak, last_fp):
    total = len(segments())
    done = sum(1 for s in segments() if (OUT / f"{s['id']}.wav").exists())
    sk = skipped()
    lines = [f"更新时间 {time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"状态：{state}",
             f"已生成 {done} / {total} 段" + (f"；跳过 {len(sk)} 段：{'、'.join(sorted(sk))}" if sk else ""),
             f"MPS 内存上限：{'—' if cap is None else '不限' if cap == 0 else f'{cap} GB'}；生成进程内存 当前 {last_fp or 0:.2f} GB，最高 {peak:.2f} GB",
             "", "最近事件："] + events[-15:]
    STATUS.write_text("\n".join(lines) + "\n", encoding="utf-8")


def stop_child(*_):
    if child and child.poll() is None:
        child.terminate()
        try:
            child.wait(30)
        except subprocess.TimeoutExpired:
            child.kill()


def on_term(*_):
    note("收到结束信号（侧边栏结束或手动结束），停下生成进程后退出")
    stop_child()
    sys.exit(144)


def run_generation():
    global child
    caps, tries, peak = [3.5, 3.8, 4.5], {}, 0.0  # 你同意的上限：整个进程不超过 5 GB
    cap = caps.pop(0)
    while True:
        if (OUT / "STOP").exists():
            note("看到 STOP 文件，暂停；删掉它再运行守护脚本即可继续")
            write_status("已暂停（STOP 文件）", cap, peak, 0)
            return False
        rest = remaining()
        if not rest:
            return True
        nxt = rest[0]
        note(f"启动生成进程：剩 {len(rest)} 段，从 {nxt} 开始，内存上限 {'不限' if cap == 0 else cap}")
        mark = LOG.stat().st_size if LOG.exists() else 0
        with open(LOG, "ab") as lf:
            child = subprocess.Popen([str(TTS_PY), "-u", str(HERE / "make_vo_local.py"), "--size", SIZE, "--mem-cap", str(cap)],
                                     cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        last_count, last_change, fp = len(rest), time.time(), None
        while child.poll() is None:
            time.sleep(15)
            fp = footprint(child.pid)
            if fp:
                peak = max(peak, fp)
            n = len(remaining())
            if n != last_count:
                last_count, last_change = n, time.time()
            elif time.time() - last_change > HANG:
                note(f"卡死：{HANG // 60} 分钟没有新段落，结束生成进程重启")
                stop_child()
                break
            write_status(f"生成中（下一段 {remaining()[0] if remaining() else '—'}）", cap, peak, fp)
        rc = child.returncode
        tail = LOG.read_bytes()[mark:].decode("utf-8", "replace")
        if rc == 0:
            continue  # 正常结束：要么全做完，要么看到 STOP，循环开头会处理
        cur = remaining()
        if cur and cur[0] == nxt:
            tries[nxt] = tries.get(nxt, 0) + 1
        if re.search(r"out of memory", tail, re.I) and caps:
            cap = caps.pop(0)
            tries.pop(nxt, None)  # 内存不够不算这一段的错
            note(f"内存上限下不够用，放宽到 {'不限' if cap == 0 else f'{cap} GB'} 继续")
        err = (re.findall(r"^\w*Error.*$", tail, re.M) or [f"退出码 {rc}"])[-1][:200]
        note(f"生成进程异常退出（退出码 {rc}）：{err}")
        if cur and tries.get(cur[0], 0) >= 3:
            with open(SKIP, "a", encoding="utf-8") as f:
                f.write(f"{cur[0]} 连续失败 3 次：{err}\n")
            note(f"{cur[0]} 连续失败 3 次，先跳过，记入 跳过.txt")
        time.sleep(20)


def finish():
    note("全部生成完，开始本机语音识别核对")
    for k in range(2):
        r = subprocess.run([str(ASR_PY), "-u", str(HERE / "asr_local.py"), OUT.name], cwd=ROOT,
                           stdout=open(LOG, "ab"), stderr=subprocess.STDOUT)
        if r.returncode == 0:
            break
        note(f"语音识别失败（退出码 {r.returncode}），{'重试' if k == 0 else '跳过识别，只拼音轨'}")
    r = subprocess.run([sys.executable, "-u", str(HERE / "check_vo.py"), OUT.name], cwd=ROOT,
                       stdout=open(LOG, "ab"), stderr=subprocess.STDOUT)
    note("试听音轨和 核对.md 已生成" if r.returncode == 0 else f"拼音轨失败（退出码 {r.returncode}），见日志")
    return r.returncode == 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)
    signal.signal(signal.SIGHUP, on_term)
    OUT.mkdir(parents=True, exist_ok=True)
    note("守护脚本启动")
    if run_generation():
        ok = finish()
        write_status("完成" if ok else "生成完，拼音轨出错", None, 0, 0)
        sys.exit(0 if ok else 3)
    sys.exit(0)
