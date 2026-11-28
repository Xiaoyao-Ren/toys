// 老照片、老图纸：平放在纸色工作台上，不加阴影、不调色；可慢推（Ken Burns）。
// 下方左边是说明（地点 · 年份），右边是来源和许可，都是注释级。
// regions 是叠在图上的色块（坐标用原图像素，points 写法同 SVG polygon），用正片叠底，
// 所以图上的黑线和字母能透出来；at 是出现时刻（秒）。
import type React from "react";
import {
  Img,
  Interactive,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
  type InteractivitySchema,
} from "remotion";
import { C, CLAMP, EASE_IN_OUT, SIZE, TEXT, WEIGHT } from "./tokens";

export type Region = { readonly points: string; readonly color: string; readonly at: number };

type PhotoPlateProps = {
  readonly src: string; // public/ 下的路径
  readonly imgW: number; // 原图像素
  readonly imgH: number;
  readonly x: number; // 画面上的窗口
  readonly y: number;
  readonly w: number;
  readonly h: number; // 0 = 按原图比例
  readonly zoomFrom: number;
  readonly zoomTo: number;
  readonly focusX: number; // 推近的中心（0—1，相对原图）
  readonly focusY: number;
  readonly moveSec: number; // 推近用时（秒）
  readonly caption: string;
  readonly credit: string;
  readonly regions: readonly Region[];
};

const PhotoPlateInner: React.FC<PhotoPlateProps> = ({
  src,
  imgW,
  imgH,
  x,
  y,
  w,
  h,
  zoomFrom,
  zoomTo,
  focusX,
  focusY,
  moveSec,
  caption,
  credit,
  regions,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const imgHpx = (w * imgH) / imgW;
  const winH = h > 0 ? h : imgHpx;
  // 图比窗口高时，让推近中心落在窗口中间。
  const offsetY = Math.min(0, Math.max(winH - imgHpx, winH / 2 - focusY * imgHpx));

  return (
    <>
      <div style={{ position: "absolute", left: x, top: y, width: w, height: winH, overflow: "hidden" }}>
        <div
          style={{
            position: "absolute",
            left: 0,
            top: offsetY,
            width: w,
            height: imgHpx,
            transformOrigin: `${focusX * 100}% ${focusY * 100}%`,
            scale: interpolate(frame, [0, moveSec * fps], [zoomFrom, zoomTo], {
              ...CLAMP,
              easing: EASE_IN_OUT,
              output: "perceptual-scale",
            }),
          }}
        >
          <Img src={staticFile(src)} style={{ position: "absolute", width: w, height: imgHpx }} />
          <svg
            viewBox={`0 0 ${imgW} ${imgH}`}
            width={w}
            height={imgHpx}
            style={{ position: "absolute", left: 0, top: 0, mixBlendMode: "multiply" }}
          >
            {regions.map((r, i) => (
              <polygon
                key={i}
                points={r.points}
                fill={r.color}
                opacity={interpolate(frame, [r.at * fps, r.at * fps + 0.3 * fps], [0, 1], CLAMP)}
              />
            ))}
          </svg>
        </div>
      </div>
      <div
        style={{
          position: "absolute",
          left: x,
          top: y + winH + 18,
          width: w,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 40,
          fontFamily: TEXT,
          fontSize: SIZE.note,
          color: C.ink,
          whiteSpace: "nowrap",
        }}
      >
        <div style={{ fontWeight: WEIGHT.note }}>{caption}</div>
        <div style={{ fontWeight: WEIGHT.plain }}>{credit}</div>
      </div>
    </>
  );
};

export const PhotoPlate = Interactive.create({
  Component: PhotoPlateInner,
  componentName: "PhotoPlate",
  schema: {
    caption: { type: "string", default: "地点 · 年份", description: "说明" },
    credit: { type: "string", default: "public domain", description: "来源与许可" },
    zoomFrom: { type: "number", default: 1, min: 1, step: 0.01, hiddenFromList: false, description: "起始缩放" },
    zoomTo: { type: "number", default: 1.08, min: 1, step: 0.01, hiddenFromList: false, description: "结束缩放" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});
