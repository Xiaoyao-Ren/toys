// 全片共用的颜色、字体和时间常数。
// 三原色只用在 2D 图形层；三维画面保持白模。
import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const C = {
  paper: "#efebe1",
  ink: "#151515",
  red: "#c9302c",
  yellow: "#efbc2b",
  blue: "#1d4e9e",
};

export const LATIN = '"Jost", "Noto Sans SC", sans-serif';
export const CJK = '"Noto Sans SC", sans-serif';

export const W = 1920;
export const H = 1080;
export const FPS = 24;

// 字体（均为 SIL OFL，来自 @fontsource，许可证见 public/fonts/）。
// Noto Sans SC 用的是“简体中文”子集，生僻字可能缺字，加新文字后要目视检查。
const FACES: [string, string, number][] = [
  ["Jost", "Jost", 400],
  ["Jost", "Jost", 500],
  ["Jost", "Jost", 700],
  ["Jost", "Jost", 800],
  ["Noto Sans SC", "NotoSansSC", 400],
  ["Noto Sans SC", "NotoSansSC", 500],
  ["Noto Sans SC", "NotoSansSC", 700],
];
export const fontsReady = Promise.all(
  FACES.map(([family, file, weight]) =>
    loadFont({
      family,
      weight: String(weight),
      url: staticFile(`fonts/${file}-${weight}.woff2`),
    }),
  ),
);
