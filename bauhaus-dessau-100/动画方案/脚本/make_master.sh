#!/bin/zsh
# 出成片（2026-11-27）：用原始旁白和配乐重新混音，整体响度提到约 -14 LUFS、真峰值压在 -1 dB 以内，
# 再和 Remotion 导出的画面合在一起（画面直接复制，不重新压缩）。
#
# 为什么不用 Remotion 导出的声音：Remotion 把两条声音混在一起时整体压低了约 2.7 dB（实测 -18.6 LUFS），
# B 站、YouTube 常见的视频在 -14 LUFS 左右，平台只会把太响的调小、不会把太小的调大。
#
# 用法（在项目根目录跑）：
#   动画方案/脚本/make_master.sh 精剪/精剪_v5_20261126.mp4 精剪/成片_20261127.mp4
# 改了配乐或旁白：先重跑 make_rough.py、make_music.py，用 Remotion 重新导出画面，再跑这个。
# 增益 1.9 dB 是按 2026-11-27 的混音量出来的；声音改了以后看脚本最后打印的 I（响度），不在 -14 左右就改 GAIN。
set -e
FF=~/.local/share/mamba/envs/music/bin/ffmpeg
P=样片/remotion/public/film
VIDEO=${1:?画面来源 mp4}
OUT=${2:?输出 mp4}
GAIN=${GAIN:-1.9}
TMP=$(mktemp -d)
$FF -hide_banner -v error -y -i $P/vo_mix.wav -i $P/music.wav -filter_complex \
  "[0:a]aresample=48000:filter_size=64:cutoff=0.97,pan=stereo|c0=c0|c1=c0[v];[v][1:a]amix=inputs=2:normalize=0:duration=longest[m]" \
  -map "[m]" -c:a pcm_s24le $TMP/mix_raw.wav
# 先升到 192 kHz 再限幅，近似按真峰值压；限到 0.82（约 -1.7 dB）
$FF -hide_banner -v error -y -i $TMP/mix_raw.wav \
  -af "volume=${GAIN}dB,aresample=192000,alimiter=limit=0.82:attack=3:release=60:level=disabled,aresample=48000" \
  -c:a pcm_s24le $TMP/mix_final.wav
$FF -hide_banner -v error -y -i $VIDEO -i $TMP/mix_final.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 \
  -movflags +faststart -shortest $OUT
$FF -hide_banner -nostats -i $OUT -vn -af ebur128=peak=true -f null - 2>&1 | grep -A15 Summary | grep -E "I:|Peak:"
rm -rf $TMP
