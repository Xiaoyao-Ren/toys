// 引文卡：左上角一个红色方块压住卡角；引文用标题级（120）、700 字重；出处用注释级。
// 卡底是实心纸色（不透明），压在三维画面上时能挡住后面的楼。引文里的 \n 会换行。
import type React from "react";
import { Interactive, interpolate, useCurrentFrame, useVideoConfig, type InteractivitySchema } from "remotion";
import { C, CLAMP, EASE_OUT, SIZE, TEXT, WEIGHT } from "./tokens";

type QuoteCardProps = {
  readonly quote: string;
  readonly who: string;
  readonly x: number;
  readonly y: number;
  readonly cardW: number;
};

const QuoteCardInner: React.FC<QuoteCardProps> = ({ quote, who, x, y, cardW }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: x, top: y, width: cardW }}>
      <div
        style={{
          backgroundColor: C.paper,
          padding: "72px 64px 56px 64px",
          clipPath: `inset(0 ${interpolate(frame, [0, 0.5 * fps], [100, 0], { ...CLAMP, easing: EASE_OUT })}% 0 0)`,
        }}
      >
        <div
          style={{
            fontFamily: TEXT,
            fontWeight: WEIGHT.title,
            fontSize: 120,
            lineHeight: 1.2,
            color: C.ink,
            whiteSpace: "pre-line",
            // 开头的中文左引号是全角，悬挂到版心外，让第一个字和下面几行对齐。
            textIndent: quote.startsWith("“") ? "-1em" : 0,
            opacity: interpolate(frame, [0.3 * fps, 0.8 * fps], [0, 1], CLAMP),
            translate: interpolate(frame, [0.3 * fps, 0.9 * fps], ["0px 36px", "0px 0px"], { ...CLAMP, easing: EASE_OUT }),
          }}
        >
          {quote}
        </div>
        <div
          style={{
            marginTop: 40,
            fontFamily: TEXT,
            fontWeight: WEIGHT.note,
            fontSize: SIZE.note,
            lineHeight: 1.45,
            color: C.ink,
            whiteSpace: "pre-line",
            opacity: interpolate(frame, [0.8 * fps, 1.2 * fps], [0, 1], CLAMP),
          }}
        >
          {who}
        </div>
      </div>
      <div
        style={{
          position: "absolute",
          left: -24,
          top: -24,
          width: 88,
          height: 88,
          backgroundColor: C.red,
          scale: interpolate(frame, [0, 0.35 * fps], [0, 1], { ...CLAMP, easing: EASE_OUT, output: "perceptual-scale" }),
          transformOrigin: "0% 0%",
        }}
      />
    </div>
  );
};

export const QuoteCard = Interactive.create({
  Component: QuoteCardInner,
  componentName: "QuoteCard",
  schema: {
    quote: { type: "string", default: "“引文”", description: "引文" },
    who: { type: "string", default: "—— 出处", description: "出处" },
    x: { type: "number", default: 1000, step: 1, hiddenFromList: false, description: "左" },
    y: { type: "number", default: 200, step: 1, hiddenFromList: false, description: "上" },
    cardW: { type: "number", default: 800, step: 1, hiddenFromList: false, description: "宽" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});
