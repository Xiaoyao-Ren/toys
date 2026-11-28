"""本机语音识别（Qwen3-ASR-0.6B，Apache-2.0），给 check_vo.py 提供逐字核对用的识别结果。

  ~/.local/share/mamba/envs/asr/bin/python 动画方案/脚本/asr_local.py v1_0.6B

只识别 配音/<文件夹>/asr.json 里还没有结果的段落，结果写回 asr.json；之后 check_vo.py 直接读，不再调用在线演示。
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")

import torch  # noqa: E402
from qwen_asr import Qwen3ASRModel  # noqa: E402

V = Path(__file__).resolve().parent.parent / "配音" / (sys.argv[1] if len(sys.argv) > 1 else "v1_0.6B")
cache_p = V / "asr.json"
cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
todo = [p for p in sorted(V.glob("*.wav")) if not cache.get(p.stem)]
print(f"[asr] {len(todo)} 段", flush=True)
if todo:
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    model = Qwen3ASRModel.from_pretrained("Qwen/Qwen3-ASR-0.6B", dtype=torch.bfloat16 if dev == "mps" else torch.float32,
                                          device_map=dev, max_inference_batch_size=4, max_new_tokens=256)
    for p in todo:
        r = model.transcribe(audio=str(p), language="Chinese")
        cache[p.stem] = r[0].text
        cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[asr] {p.stem} {r[0].text}", flush=True)
