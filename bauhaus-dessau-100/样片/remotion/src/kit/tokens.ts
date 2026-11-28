// 版式规范（2026-11-09 定稿，见 动画方案/动画方案_v2.md 3.5）。
// 组件库里的字号、颜色、边距、缓动都从这里取，不在组件里另写数值。
import { loadFont } from "@remotion/fonts";
import { Easing, staticFile } from "remotion";
import { C } from "../theme";

export { C, FPS, H, W } from "../theme";

// 字号只分四级。
export const SIZE = {
  hero: 470, // 特大：片名卡上的“19 / 26”这类个别大数字（成片不出章节号）
  title: 136, // 标题：片名、重点句、引文（120—150）
  sub: 48, // 字幕、副标题、时间线年份（46—48）
  note: 32, // 注释：标注、地点小标签、确定性标签、图片说明（30—32，不低于 28）
} as const;

export const WEIGHT = { hero: 800, title: 700, sub: 500, note: 500, plain: 400 } as const;

// 安全边距：左右 120，上 60，字幕底边离下沿 80。
export const MARGIN = { x: 120, top: 60, bottom: 80 } as const;

// 标注引线粗细。
export const LEADER = 3;

// 建筑调色“微暖 B 档”：线性空间增益。只用于三维画面，不用于平面图形和老照片。
export const WARM_B = { r: 1.04, g: 1.0, b: 0.92 } as const;

// 混排字体：“Jost Latin” 只接管基本拉丁字母、数字和德文字母（U+0020—00FF），
// 汉字、中文标点、弯引号、破折号都落到思源黑体，所以中文里夹年份也能用同一个字体栈。
export const TEXT = '"Jost Latin", "Noto Sans SC", sans-serif';
const LATIN_RANGE = "U+0020-007E, U+00A0-00FF";
export const kitFontsReady = Promise.all(
  [400, 500, 700, 800].map((weight) =>
    loadFont({
      family: "Jost Latin",
      weight: String(weight),
      url: staticFile(`fonts/Jost-${weight}.woff2`),
      unicodeRange: LATIN_RANGE,
    }),
  ),
);

export const CLAMP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const EASE_OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const EASE_IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);

// 基本形和颜色沿用康定斯基问卷的配对：红方、黄三角、蓝圆（给原理图、时间线等平面图形用）。
export type Shape = "square" | "triangle" | "circle";
export const SHAPE_COLOR: Record<Shape, string> = {
  square: C.red,
  triangle: C.yellow,
  circle: C.blue,
};
// 压在色块上的字：红、蓝底用纸色，黄底用墨色。
export const ON_SHAPE: Record<Shape, string> = {
  square: C.paper,
  triangle: C.ink,
  circle: C.paper,
};
