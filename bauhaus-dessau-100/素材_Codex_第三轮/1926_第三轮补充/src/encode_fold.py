"""Encode actual Blender frames using free FFmpeg (pip install imageio-ffmpeg)."""
from pathlib import Path
import subprocess,imageio_ffmpeg
P=Path(__file__).resolve().parents[1]/'previews'
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-framerate','12','-i',str(P/'fold_frames/%03d.png'),'-vf','tpad=start_duration=0.6:stop_duration=1:stop_mode=clone,fps=24','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',str(P/'连续折叠_机构示意.mp4')],check=True)
