// 文字类组件：字幕、重点句、确定性标签、地点小标签。
import type React from "react";
import { Interactive, interpolate, useCurrentFrame, useVideoConfig, type InteractivitySchema } from "remotion";
import { C, CLAMP, EASE_OUT, MARGIN, SIZE, TEXT, WEIGHT } from "./tokens";

// ── 字幕：46—48 号、500 字重，底边离下沿 80。硬切，不淡入淡出。
// plate 为 true 时字压在实心纸色块上（粗剪用：灰模预演颜色深，不垫看不清）。
// 成片用 false（2026-11-10 定）：纸色块盖在模型上像一块浮着的纸，很突兀；改成没有底色，
// 只在字边描一圈很淡的纸色光晕，保证压到模型深色处时还认得出字。
type SubtitleProps = { readonly text: string; readonly plate: boolean };

const SubtitleInner: React.FC<SubtitleProps> = ({ text, plate }) => (
  <div
    style={{
      position: "absolute",
      left: 0,
      right: 0,
      bottom: MARGIN.bottom,
      display: "flex",
      justifyContent: "center",
    }}
  >
    <div
      style={{
        maxWidth: 1500,
        padding: "6px 22px",
        backgroundColor: plate ? C.paper : undefined,
        textShadow: plate ? undefined : `0 0 6px ${C.paper}, 0 0 14px ${C.paper}`,
        color: C.ink,
        fontFamily: TEXT,
        fontWeight: WEIGHT.sub,
        fontSize: SIZE.sub,
        lineHeight: 1.35,
        textAlign: "center",
      }}
    >
      {text}
    </div>
  </div>
);

export const Subtitle = Interactive.create({
  Component: SubtitleInner,
  componentName: "Subtitle",
  schema: {
    text: { type: "string", default: "字幕", description: "字幕" },
    plate: { type: "boolean", default: true, description: "纸色底块（成片关掉）" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 重点句：标题级（默认 136）、700 字重；文字上浮出现，下方一条红色粗线从左向右长出。
// 文字里的 \n 会换行。
type KeyLineProps = {
  readonly text: string;
  readonly x: number;
  readonly y: number;
  readonly size: number;
};

const KeyLineInner: React.FC<KeyLineProps> = ({ text, x, y, size }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: x, top: y, display: "inline-block" }}>
      <div
        style={{
          fontFamily: TEXT,
          fontWeight: WEIGHT.title,
          fontSize: Math.min(150, Math.max(120, size)),
          lineHeight: 1.18,
          color: C.ink,
          whiteSpace: "pre-line",
          opacity: interpolate(frame, [0, 0.4 * fps], [0, 1], CLAMP),
          translate: interpolate(frame, [0, 0.6 * fps], ["0px 48px", "0px 0px"], { ...CLAMP, easing: EASE_OUT }),
        }}
      >
        {text}
      </div>
      <div
        style={{
          marginTop: 18,
          height: 16,
          backgroundColor: C.red,
          width: interpolate(frame, [0.4 * fps, 1.0 * fps], [0, 100], { ...CLAMP, easing: EASE_OUT }) + "%",
        }}
      />
    </div>
  );
};

export const KeyLine = Interactive.create({
  Component: KeyLineInner,
  componentName: "KeyLine",
  schema: {
    text: { type: "string", default: "楼还站着。", description: "重点句" },
    x: { type: "number", default: 120, step: 1, hiddenFromList: false, description: "左" },
    y: { type: "number", default: 380, step: 1, hiddenFromList: false, description: "上" },
    size: { type: "number", default: 136, min: 120, max: 150, step: 1, hiddenFromList: false, description: "字号（120—150）" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 确定性标签：注释级，实心黑底纸色字，前面一个黄色小方块（与红色编号的标注区分开）。
// 默认放右上角；corner 可改到其他角。
type Corner = "tl" | "tr" | "bl" | "br";
type TagProps = { readonly text: string; readonly corner: Corner };

const TagInner: React.FC<TagProps> = ({ text, corner }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pos: React.CSSProperties = {
    tl: { left: MARGIN.x, top: MARGIN.top },
    tr: { right: MARGIN.x, top: MARGIN.top },
    bl: { left: MARGIN.x, bottom: MARGIN.bottom + 96 },
    br: { right: MARGIN.x, bottom: MARGIN.bottom + 96 },
  }[corner];
  return (
    <div
      style={{
        position: "absolute",
        ...pos,
        display: "flex",
        alignItems: "center",
        gap: 14,
        height: 52,
        padding: "0 20px 0 16px",
        backgroundColor: C.ink,
        color: C.paper,
        fontFamily: TEXT,
        fontWeight: WEIGHT.note,
        fontSize: SIZE.note,
        whiteSpace: "nowrap",
        opacity: interpolate(frame, [0, 0.3 * fps], [0, 1], CLAMP),
      }}
    >
      <div style={{ width: 16, height: 16, backgroundColor: C.yellow }} />
      {text}
    </div>
  );
};

export const Tag = Interactive.create({
  Component: TagInner,
  componentName: "Tag",
  schema: {
    text: { type: "string", default: "示意", description: "确定性标签" },
    corner: { type: "enum", default: "tr", description: "角", variants: { tl: {}, tr: {}, bl: {}, br: {} } },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 地点小标签：左上角，红色小方块 + 地名 + 外文小字，注释级（30—32），靠字重分层。
// 成片不出章节卡、不出章节号（2026-11-09 决定），这里只说“画面在楼的哪一部分”，需要时才放。
type PlaceProps = { readonly title: string; readonly sub: string };

const PlaceInner: React.FC<PlaceProps> = ({ title, sub }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: MARGIN.x,
        top: MARGIN.top,
        height: 52,
        display: "flex",
        alignItems: "center",
        gap: 16,
        fontFamily: TEXT,
        fontSize: SIZE.note,
        color: C.ink,
        whiteSpace: "nowrap",
        opacity: interpolate(frame, [0, 0.4 * fps], [0, 1], CLAMP),
      }}
    >
      <div style={{ width: 24, height: 24, backgroundColor: C.red }} />
      <div style={{ fontWeight: WEIGHT.title }}>{title}</div>
      {sub ? <div style={{ fontWeight: WEIGHT.plain, marginLeft: 8 }}>{sub}</div> : null}
    </div>
  );
};

export const Place = Interactive.create({
  Component: PlaceInner,
  componentName: "Place",
  schema: {
    title: { type: "string", default: "工坊", description: "地点" },
    sub: { type: "string", default: "werkstattflügel", description: "外文小字（默认小写，可留空）" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});
