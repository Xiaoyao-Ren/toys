#!/bin/zsh
# 逐个镜头跑预演（Workbench，首中尾三帧），最后拼总览。用法：tools/previs_all.sh [镜头编号 ...]
cd "$(dirname "$0")/.."
BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
ids=("$@")
if [ ${#ids} -eq 0 ]; then ids=($(python3 -c "import json;print(' '.join(s['id'] for s in json.load(open('shots.json'))['shots']))")); fi
mkdir -p previs
for id in $ids; do
  echo "== $id"
  "$BL" -b --factory-startup --python blender/shot.py -- --shot $id --mode previs 2>&1 | grep -E "\[shot\]|Error|Traceback" >> previs/log.txt
  tail -3 previs/log.txt
done
python3 tools/contact_sheet.py
