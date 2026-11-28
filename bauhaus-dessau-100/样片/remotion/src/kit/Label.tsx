// 标注：实心黑底、纸色字，前面一个红色方块编号；3 像素墨色引线，先竖后横（直角折线）。
// ax/ay 是被标注的点（像素）；by 是标注条中线的高度；dx 是引线水平段长度，正数标注在右，负数在左。
// 锚点随三维镜头移动时，调用处逐帧传入新的 ax/ay 即可。
import type React from "react";
import { Interactive, interpolate, useCurrentFrame, useVideoConfig, type InteractivitySchema } from "remotion";
import { C, CLAMP, EASE_OUT, LEADER, SIZE, TEXT, WEIGHT } from "./tokens";

type LabelProps = {
  readonly index: string;
  readonly text: string;
  readonly ax: number;
  readonly ay: number;
  readonly by: number;
  readonly dx: number;
};

const BOX_H = 56;
const DOT = 14;

const LabelInner: React.FC<LabelProps> = ({ index, text, ax, ay, by, dx }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const vLen = Math.abs(by - ay);
  const hLen = Math.abs(dx);
  const total = vLen + hLen;
  // 引线 0.5 秒画完，标注条随后 0.3 秒展开。
  const drawn = interpolate(frame, [0, 0.5 * fps], [0, total], { ...CLAMP, easing: EASE_OUT });
  const open = interpolate(frame, [0.4 * fps, 0.7 * fps], [0, 1], { ...CLAMP, easing: EASE_OUT });
  const right = dx >= 0;
  const attachX = ax + dx;

  return (
    <>
      <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        <polyline
          points={`${ax},${ay} ${ax},${by} ${attachX},${by}`}
          fill="none"
          stroke={C.ink}
          strokeWidth={LEADER}
          strokeLinejoin="miter"
          strokeDasharray={`${total} ${total}`}
          strokeDashoffset={total - drawn}
        />
        <rect
          x={ax - DOT / 2}
          y={ay - DOT / 2}
          width={DOT}
          height={DOT}
          fill={C.ink}
          opacity={interpolate(frame, [0, 0.15 * fps], [0, 1], CLAMP)}
        />
      </svg>
      <div
        style={{
          position: "absolute",
          left: attachX,
          top: by,
          translate: right ? "0px -50%" : "-100% -50%",
          display: "flex",
          height: BOX_H,
          whiteSpace: "nowrap",
          clipPath: right ? `inset(0 ${(1 - open) * 100}% 0 0)` : `inset(0 0 0 ${(1 - open) * 100}%)`,
        }}
      >
        <div
          style={{
            width: BOX_H,
            height: BOX_H,
            backgroundColor: C.red,
            color: C.paper,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontFamily: TEXT,
            fontWeight: 700,
            fontSize: SIZE.note - 2,
          }}
        >
          {index}
        </div>
        <div
          style={{
            height: BOX_H,
            padding: "0 22px",
            backgroundColor: C.ink,
            color: C.paper,
            display: "flex",
            alignItems: "center",
            fontFamily: TEXT,
            fontWeight: WEIGHT.note,
            fontSize: SIZE.note,
          }}
        >
          {text}
        </div>
      </div>
    </>
  );
};

const labelSchema = {
  index: { type: "string", default: "01", description: "编号" },
  text: { type: "string", default: "玻璃外皮", description: "标注文字" },
  ax: { type: "number", default: 960, step: 1, hiddenFromList: false, description: "锚点 x" },
  ay: { type: "number", default: 600, step: 1, hiddenFromList: false, description: "锚点 y" },
  by: { type: "number", default: 300, step: 1, hiddenFromList: false, description: "标注条高度" },
  dx: { type: "number", default: 80, step: 1, hiddenFromList: false, description: "引线水平段（负数向左）" },
} as const satisfies InteractivitySchema;

export const Label = Interactive.create({
  Component: LabelInner,
  componentName: "Label",
  schema: labelSchema,
  layout: "absolute-fill",
});
