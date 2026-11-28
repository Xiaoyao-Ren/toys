// 三维底片：Blender 渲出的透明背景 PNG 序列，叠在纸色背景上。
import { useState } from "react";
import { Img, getRemotionEnvironment, staticFile, useCurrentFrame } from "remotion";
import { H, W } from "../theme";
import { SHOT } from "./timing";

export type PlateMode = "frames" | "test";

// 渲染没跑完时，可以用 test/ 里的 4 张测试帧预览版式（取最近的一张）。
const TEST_FRAMES = [120, 400, 700, 900];
const nearest = (f: number) =>
  TEST_FRAMES.reduce((a, b) => (Math.abs(b - f) < Math.abs(a - f) ? b : a));
const pad = (n: number) => String(n).padStart(4, "0");

// lead：这个 Sequence 比三维第 1 帧提前多少帧挂载（提前的部分停在第 1 帧，垫在章节卡转场下面）。
export const Plate: React.FC<{ mode: PlateMode; lead: number }> = ({ mode, lead }) => {
  const f3d = Math.min(SHOT, Math.max(1, useCurrentFrame() - lead + 1));
  const src = mode === "test" ? `s03test/${pad(nearest(f3d))}.png` : `s03/${pad(f3d)}.png`;
  // Studio 预览时缺帧（还在渲染）就空着；正式渲染缺帧会直接报错，避免漏帧。
  const [missing, setMissing] = useState<string | null>(null);
  const isStudio = getRemotionEnvironment().isStudio;
  if (missing === src) return null;
  return (
    <Img
      src={staticFile(src)}
      style={{ position: "absolute", width: W, height: H }}
      onImageError={isStudio ? () => setMissing(src) : undefined}
      maxRetries={isStudio ? 0 : 2}
    />
  );
};
