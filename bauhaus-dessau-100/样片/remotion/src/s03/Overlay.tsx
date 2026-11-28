// 三维画面上的 2D 层：标题栏、引线标注、字幕、确定性标签。
// 本 Sequence 从三维第 1 帧开始，所以 useCurrentFrame() + 1 就是三维帧号。
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { C, CJK, H, LATIN, W } from "../theme";
import anchors from "./anchors.json";
import { AnchorKey, CAPTIONS, LABELS, PEEL, SHOT } from "./timing";

type Anchor = [number, number, boolean];
const FRAMES = anchors.frames as Record<AnchorKey, Anchor>[];

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
// 在 [from, to] 区间内淡入淡出；to 等于镜头结尾时不淡出。
const fade = (f: number, from: number, to: number, fadeIn = 8, fadeOut = 6) =>
  interpolate(f, [from, from + fadeIn], [0, 1], clamp) *
  (to >= SHOT ? 1 : interpolate(f, [to - fadeOut, to], [1, 0], clamp));

const chip: React.CSSProperties = {
  backgroundColor: "rgba(239, 235, 225, 0.94)",
  color: C.ink,
  whiteSpace: "nowrap",
};

const Header: React.FC<{ f: number }> = ({ f }) => {
  const o = interpolate(f, [6, 20], [0, 1], clamp);
  const peel = fade(f, PEEL.from, PEEL.to, 10, 10);
  return (
    <>
      <div style={{ position: "absolute", left: 120, top: 58, display: "flex", alignItems: "center", gap: 16, opacity: o }}>
        <div style={{ width: 22, height: 22, backgroundColor: C.red }} />
        <div style={{ fontFamily: LATIN, fontWeight: 700, fontSize: 30, color: C.ink }}>03</div>
        <div style={{ fontFamily: CJK, fontWeight: 700, fontSize: 30, color: C.ink }}>工坊</div>
        <div style={{ width: 2, height: 26, backgroundColor: C.ink, opacity: 0.4 }} />
        <div style={{ fontFamily: LATIN, fontWeight: 500, fontSize: 18, letterSpacing: "0.2em", color: C.ink, opacity: 0.55 }}>
          WERKSTATTFLÜGEL
        </div>
        <div
          style={{
            ...chip,
            marginLeft: 12,
            border: `2px solid ${C.ink}`,
            padding: "3px 12px",
            fontFamily: CJK,
            fontWeight: 500,
            fontSize: 20,
            opacity: peel,
          }}
        >
          拆解示意
        </div>
      </div>
      <div
        style={{
          position: "absolute",
          right: 120,
          top: 64,
          fontFamily: LATIN,
          fontWeight: 500,
          fontSize: 20,
          letterSpacing: "0.24em",
          color: C.ink,
          opacity: 0.55 * o,
        }}
      >
        BAUHAUS DESSAU · 1926
      </div>
    </>
  );
};

const Labels: React.FC<{ f: number }> = ({ f }) => {
  const row = FRAMES[Math.min(SHOT, Math.max(1, f)) - 1];
  return (
    <>
      {LABELS.map((l) => {
        const [ax, ay, inFront] = row[l.key];
        const o = fade(f, l.from, l.to, 16, 10);
        if (!inFront || o <= 0) return null;
        const x = ax * W;
        const y = ay * H;
        const t = f - l.from;
        const draw = interpolate(t, [0, 14], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
        const dot = interpolate(t, [0, 6], [0, 1], { ...clamp, easing: Easing.out(Easing.back(2)) });
        const text = interpolate(t, [10, 18], [0, 1], clamp);
        const out = interpolate(f, [l.to - 10, l.to], [1, 0], clamp);
        const lineEnd = y + (l.y - y) * draw;
        return (
          <div key={l.key} style={{ opacity: l.to >= SHOT ? 1 : out }}>
            <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
              <line x1={x} y1={y} x2={x} y2={lineEnd} stroke={C.ink} strokeWidth={2} />
              <circle cx={x} cy={y} r={9 * dot} fill={C.red} stroke={C.paper} strokeWidth={3} />
            </svg>
            <div
              style={{
                ...chip,
                position: "absolute",
                top: l.y - 50,
                height: 50,
                boxSizing: "border-box",
                ...(l.side === "right" ? { left: x - 1 } : { right: W - x - 1 }),
                border: `2px solid ${C.ink}`,
                padding: "0 16px",
                display: "flex",
                alignItems: "center",
                gap: 12,
                opacity: text,
                translate: `0px ${(1 - text) * 8}px`,
              }}
            >
              <span style={{ fontFamily: LATIN, fontWeight: 700, fontSize: 20, color: C.red }}>{l.index}</span>
              <span style={{ fontFamily: CJK, fontWeight: 500, fontSize: 28 }}>{l.text}</span>
            </div>
          </div>
        );
      })}
    </>
  );
};

const Caption: React.FC<{ f: number }> = ({ f }) => {
  const c = CAPTIONS.find((c) => f >= c.from && f <= c.to);
  if (!c) return null;
  const o = fade(f, c.from, c.to);
  return (
    <div
      style={{
        ...chip,
        position: "absolute",
        left: 120,
        bottom: 84,
        padding: "12px 24px 14px 22px",
        borderLeft: `8px solid ${C.red}`,
        fontFamily: CJK,
        fontWeight: 500,
        fontSize: 44,
        lineHeight: 1.3,
        opacity: o,
        translate: `0px ${(1 - o) * 10}px`,
      }}
    >
      {c.text}
    </div>
  );
};

// 确定性标签：这一镜头用的是 1926 年状态的研究重建，部分细节是推定的。
const CertaintyTag: React.FC<{ f: number }> = ({ f }) => (
  <div
    style={{
      ...chip,
      position: "absolute",
      right: 120,
      bottom: 92,
      padding: "6px 14px",
      display: "flex",
      alignItems: "center",
      gap: 10,
      fontFamily: CJK,
      fontWeight: 400,
      fontSize: 21,
      opacity: 0.85 * interpolate(f, [10, 24], [0, 1], clamp),
    }}
  >
    <div style={{ width: 11, height: 11, border: `2px solid ${C.ink}` }} />
    1926 空间关系重建 · 部分细节推定
  </div>
);

export const Overlay: React.FC = () => {
  const f = useCurrentFrame() + 1;
  return (
    <AbsoluteFill>
      <Header f={f} />
      <Labels f={f} />
      <Caption f={f} />
      <CertaintyTag f={f} />
    </AbsoluteFill>
  );
};
