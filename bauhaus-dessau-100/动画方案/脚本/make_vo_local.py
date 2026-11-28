"""本机生成旁白（和 make_vo.py 同一模型、同一参考声音，不依赖在线演示的免费额度）。

  ~/.local/share/mamba/envs/tts/bin/python 动画方案/脚本/make_vo_local.py                 # 0.6B，全部，已存在的跳过
  ~/.local/share/mamba/envs/tts/bin/python 动画方案/脚本/make_vo_local.py --size 1.7B     # 1.7B（8 GB 内存的本机很慢，留给云端）
  ~/.local/share/mamba/envs/tts/bin/python 动画方案/脚本/make_vo_local.py S03b --force
  # Mac mini（M4 24 GB，2026-11-24 起）：v3 重配的段落，1.7B，MPS 内存上限 16 GB
  ~/.local/share/mamba/envs/tts/bin/python 动画方案/脚本/make_vo_local.py --size 1.7B --mem-cap 16 \
      --src 旁白_配音用_v3.txt --out v3_1.7B_重配 H0e S02c ...

- 模型：Qwen/Qwen3-TTS-12Hz-<0.6B|1.7B>-Base（Apache-2.0），声音克隆，参考声音 = 试听 01 号前 13.45 秒。
  本机（M3 8 GB）实测：1.7B 放在 GPU 上占约 4.7 GB，系统不停换页，10 秒音频要 5 分钟以上；
  0.6B 放得下，先用它出试听版。定稿可以在云端显卡上用 --size 1.7B 重生成。
- 参考声音的特征只算一次，所有段落共用，保证音色一致。
- 每段固定随机种子（1926 + 段落序号），重跑同一段结果可复现；想换一种读法就加 --seed 别的数。
- 苹果芯片用 MPS（bfloat16）；有 CUDA 用 CUDA；都没有用 CPU。输出 配音/v1_<大小>/<镜头>.wav。
"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_vo  # noqa: E402
from make_vo import PLAN, REF, REF_TEXT, segments  # noqa: E402


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


SIZE = arg("--size", "0.6B")
MODEL = f"Qwen/Qwen3-TTS-12Hz-{SIZE}-Base"
# --src 换旁白稿（相对 动画方案/），--out 换输出文件夹（相对 动画方案/配音/）。
# 种子按稿子里的段落序号算，所以用全片稿（例如 旁白_配音用_v3.txt）再点名要配的段，种子才和全片一致。
if "--src" in sys.argv:
    make_vo.SRC = PLAN / arg("--src")
OUT = PLAN / "配音" / arg("--out", f"v1_{SIZE}")


def load():
    if torch.cuda.is_available():
        return Qwen3TTSModel.from_pretrained(MODEL, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"), "cuda"
    if torch.backends.mps.is_available():
        try:
            return Qwen3TTSModel.from_pretrained(MODEL, device_map="mps", dtype=torch.bfloat16, attn_implementation="sdpa"), "mps"
        except Exception as e:  # noqa: BLE001
            print(f"[vo] MPS 载入失败，改用 CPU：{str(e)[:200]}", flush=True)
    return Qwen3TTSModel.from_pretrained(MODEL, device_map="cpu", dtype=torch.float32, attn_implementation="sdpa"), "cpu"


def main(argv):
    force = "--force" in argv
    seed_base = 1926
    if "--seed" in argv:
        seed_base = int(argv[argv.index("--seed") + 1])
    skip = {argv[argv.index(k) + 1] for k in ("--seed", "--size", "--mem-cap", "--src", "--out") if k in argv}
    only = [a for a in argv if not a.startswith("--") and a not in skip]
    segs = segments()
    todo = [(i, s) for i, s in enumerate(segs) if (not only or s["id"] in only)
            and (force or not (OUT / f"{s['id']}.wav").exists())]
    print(f"[vo] {MODEL}，要生成 {len(todo)} 段", flush=True)
    if not todo:
        return
    # 内存上限：macOS 不执行 ulimit，只能在 PyTorch 里给 GPU（MPS）内存设硬上限；模型和计算都在 MPS 上。
    # 默认 3.5 GB（0.6B 模型本身约 2.9 GB），加上 Python 本身约 0.4 GB，整个进程约 4 GB。--mem-cap 0 表示不限。
    # 载入时有约 4.2 GB 的瞬时峰值（权重先按高精度读进来再转换），载入完稳定在约 3.1 GB；
    # 所以上限在载入、清缓存之后再加，管住的是整个生成过程。
    cap = float(argv[argv.index("--mem-cap") + 1]) if "--mem-cap" in argv else 3.5
    t0 = time.time()
    model, dev = load()
    prompt = model.create_voice_clone_prompt(ref_audio=str(REF), ref_text=REF_TEXT, x_vector_only_mode=False)
    if dev == "mps":
        torch.mps.empty_cache()
        if cap > 0:
            frac = min(1.0, cap * 1e9 / torch.mps.recommended_max_memory())
            torch.mps.set_per_process_memory_fraction(frac)
            print(f"[vo] MPS 内存上限 {cap} GB（比例 {frac:.2f}）", flush=True)
    print(f"[vo] 模型载入（{dev}）{time.time() - t0:.0f}s {mem()}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for i, s in todo:
        if (OUT / "STOP").exists():
            print("[vo] 看到 STOP 文件，暂停", flush=True)
            return
        if s["id"] in skipped():
            continue
        t1 = time.time()
        best = None
        # 无人值守时防坏段：语速明显不对（念漏、拖长、重复）就换种子重来，最多 3 次，取最接近正常语速的一条
        for k in range(3):
            seed = seed_base + i + 1000 * k
            torch.manual_seed(seed)
            np.random.seed(seed)
            wavs, sr = model.generate_voice_clone(text=s["text"], language="Chinese", voice_clone_prompt=prompt)
            d = len(wavs[0]) / sr
            per = d / max(1, len(s["text"]))
            score = abs(per - 0.21)
            if best is None or score < best[0]:
                best = (score, wavs[0], sr, d, seed)
            if 0.13 <= per <= 0.32:
                break
            print(f"[vo] {s['id']} 语速异常（{per:.2f} 秒/字），换种子重来", flush=True)
        _, w, sr, d, seed = best
        tmp = OUT / f".{s['id']}.tmp.wav"
        sf.write(tmp, w, sr)
        os.replace(tmp, OUT / f"{s['id']}.wav")  # 写完再改名，中途被杀不会留下半截文件
        if dev == "mps":
            torch.mps.empty_cache()
        print(f"[vo] {s['id']} {len(s['text'])} 字 → {d:.1f}s 音频，用时 {time.time() - t1:.0f}s，种子 {seed} {mem()}", flush=True)


def mem():
    if torch.cuda.is_available():  # Windows/Linux 显卡：没有 resource 模块，只报显存
        return f"[显存 {torch.cuda.memory_allocated() / 1e9:.2f} GB，峰值 {torch.cuda.max_memory_allocated() / 1e9:.2f} GB]"
    import resource
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9  # macOS 单位是字节
    gpu = torch.mps.driver_allocated_memory() / 1e9 if torch.backends.mps.is_available() else 0
    return f"[内存 GPU {gpu:.2f} GB，进程峰值 {rss:.2f} GB]"


def skipped():
    p = OUT / "跳过.txt"
    return {line.split()[0] for line in p.read_text(encoding="utf-8").splitlines() if line.strip()} if p.exists() else set()


if __name__ == "__main__":
    main(sys.argv[1:])
