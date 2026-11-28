// 平面时间线：一条 3 像素墨线从左往右长，每到一个节点放一个方块，年份在线上（字幕级、700），说明在线下（注释级）。
// 最新出现的节点方块是红色，之前的是墨色。at 是该节点出现时刻（秒）。
import type React from "react";
import { Interactive, interpolate, useCurrentFrame, useVideoConfig, type InteractivitySchema } from "remotion";
import { C, CLAMP, EASE_OUT, LEADER, SIZE, TEXT, WEIGHT } from "./tokens";

export type TimelineItem = { readonly year: string; readonly text: string; readonly at: number };

type TimelineProps = {
  readonly items: readonly TimelineItem[];
  readonly y: number;
  readonly x0: number;
  readonly x1: number;
};

const TICK = 28;
const GROW = 0.5; // 每段线长出来用的秒数

const TimelineInner: React.FC<TimelineProps> = ({ items, y, x0, x1 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const step = (x1 - x0) / items.length;
  const t = frame / fps;

  // 线：第 i 段从节点 i-1（或起点）长到节点 i，在节点出现前 GROW 秒开始；最后一段长到终点。
  let lineEnd = x0;
  items.forEach((it, i) => {
    const from = i === 0 ? x0 : x0 + (i - 1) * step;
    const to = x0 + i * step;
    const p = interpolate(t, [it.at - GROW, it.at], [0, 1], { ...CLAMP, easing: EASE_OUT });
    if (p > 0) lineEnd = from + (to - from) * p;
  });
  const last = items[items.length - 1];
  const tail = interpolate(t, [last.at, last.at + GROW], [0, 1], { ...CLAMP, easing: EASE_OUT });
  if (tail > 0) lineEnd = x0 + (items.length - 1) * step + (x1 - (x0 + (items.length - 1) * step)) * tail;

  const latest = items.reduce((acc, it, i) => (t >= it.at ? i : acc), -1);

  return (
    <>
      <div style={{ position: "absolute", left: x0, top: y - LEADER / 2, width: lineEnd - x0, height: LEADER, backgroundColor: C.ink }} />
      {items.map((it, i) => {
        const x = x0 + i * step;
        const o = interpolate(t, [it.at, it.at + 0.3], [0, 1], CLAMP);
        if (o <= 0) return null;
        return (
          <div key={i}>
            <div
              style={{
                position: "absolute",
                left: x,
                top: y - TICK / 2,
                width: TICK,
                height: TICK,
                backgroundColor: i === latest ? C.red : C.ink,
                scale: interpolate(t, [it.at, it.at + 0.25], [0, 1], { ...CLAMP, easing: EASE_OUT, output: "perceptual-scale" }),
              }}
            />
            <div
              style={{
                position: "absolute",
                left: x,
                bottom: 1080 - y + 34,
                fontFamily: TEXT,
                fontWeight: WEIGHT.title,
                fontSize: SIZE.sub,
                color: C.ink,
                whiteSpace: "nowrap",
                opacity: o,
                translate: interpolate(t, [it.at, it.at + 0.4], ["0px 16px", "0px 0px"], { ...CLAMP, easing: EASE_OUT }),
              }}
            >
              {it.year}
            </div>
            <div
              style={{
                position: "absolute",
                left: x,
                top: y + 40,
                width: step - 56,
                fontFamily: TEXT,
                fontWeight: WEIGHT.note,
                fontSize: SIZE.note,
                lineHeight: 1.45,
                color: C.ink,
                opacity: o,
              }}
            >
              {it.text}
            </div>
          </div>
        );
      })}
    </>
  );
};

export const Timeline = Interactive.create({
  Component: TimelineInner,
  componentName: "Timeline",
  schema: {
    y: { type: "number", default: 520, step: 1, hiddenFromList: false, description: "线的高度" },
    x0: { type: "number", default: 120, step: 1, hiddenFromList: false, description: "起点" },
    x1: { type: "number", default: 1800, step: 1, hiddenFromList: false, description: "终点" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});
