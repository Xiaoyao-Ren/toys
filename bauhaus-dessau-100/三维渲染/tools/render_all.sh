#!/usr/bin/env bash
# 云端正式渲染：逐个镜头（含各层底片）出 Cycles 帧，再算标注锚点。已存在的帧自动跳过，断了重跑即可。
# 用法：
#   tools/render_all.sh                 # 全部镜头
#   tools/render_all.sh S03d S04b       # 只渲这几个
#   BLENDER=/opt/blender/blender tools/render_all.sh
#   CUDA_VISIBLE_DEVICES=1 tools/render_all.sh S05b   # 一台机器多张卡时，每张卡开一个进程、分不同镜头
set -euo pipefail
cd "$(dirname "$0")/.."
BL=${BLENDER:-blender}
if [ $# -eq 0 ]; then
  set -- $(python3 -c "import json;print(' '.join(s['id'] for s in json.load(open('shots.json'))['shots']))")
fi
mkdir -p renders
for id in "$@"; do
  echo "== $id $(date '+%H:%M:%S')" | tee -a renders/log.txt
  "$BL" -b --factory-startup --python blender/shot.py -- --shot "$id" --mode render 2>&1 \
    | grep -E "\[shot\]|Error|Traceback" | tee -a renders/log.txt
  "$BL" -b --factory-startup --python blender/shot.py -- --shot "$id" --mode anchors 2>&1 \
    | grep -E "\[shot\]|Error|Traceback" | tee -a renders/log.txt
done
echo "== 完成 $(date '+%H:%M:%S')" | tee -a renders/log.txt
