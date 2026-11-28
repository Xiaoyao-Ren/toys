// 粗剪（全片动态分镜）用的数据和零件。成片的正式组件在 src/kit，这里的东西只给粗剪占位。
// 数据全部来自 data/film.json（由 动画方案/脚本/make_rough.py 生成），不要手改那个文件。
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
import {
  C,
  CLAMP,
  EASE_OUT,
  H,
  MARGIN,
  SHAPE_COLOR,
  SIZE,
  TEXT,
  W,
  WEIGHT,
  type Shape,
} from "../kit";
import raw from "./data/film.json";

export type Clause = {
  readonly text: string;
  readonly from: number;
  readonly to: number;
};
export type Plate = {
  readonly tag: string;
  readonly lo: number;
  readonly hi: number;
  readonly frames: readonly number[];
};
export type Anchors = {
  readonly frames: readonly number[];
  // 每个锚点一列，和 frames 一一对应：[横向 0—1, 纵向 0—1（从上往下）, 是否在镜头前方]
  readonly pts: Readonly<
    Record<string, readonly (readonly [number, number, boolean | number])[]>
  >;
};
export type Shot = {
  readonly id: string;
  readonly title: string;
  readonly mode: string;
  readonly from: number;
  readonly frames: number;
  readonly picture: string;
  readonly screen: string;
  readonly clauses: readonly Clause[];
  readonly plates: readonly Plate[];
  readonly anchors?: Anchors;
  // 正式渲染（精剪用）：各层底片的起止帧，和逐帧锚点。
  readonly renders: readonly {
    readonly tag: string;
    readonly lo: number;
    readonly hi: number;
  }[];
  readonly render_anchors?: Anchors;
};
export type Photo = {
  readonly src: string;
  readonly w: number;
  readonly h: number;
  readonly caption: string;
};
export type Film = {
  readonly fps: number;
  readonly total: number;
  readonly shots: readonly Shot[];
  readonly cues: readonly Clause[];
  readonly photos: Readonly<Record<string, Photo>>;
};

export const film = raw as unknown as Film;

// 旁白念到某几个字的时刻（镜头内帧号）。part 是那一小句里的几个字；
// pos 是这小句里的位置（0 = 开头，1 = 结尾），用来对准小句中间的某个词。
// 找不到会直接报错，免得改了台词以后画面字悄悄错位。
export const at = (id: string, part: string, pos = 0): number => {
  const shot = film.shots.find((s) => s.id === id);
  const clause = shot?.clauses.find((c) => c.text.includes(part));
  if (!clause) throw new Error(`film.json 的 ${id} 里找不到旁白“${part}”`);
  return Math.round(clause.from + (clause.to - clause.from) * pos);
};

export const photo = (name: string): Photo => {
  const p = film.photos[name];
  if (!p) throw new Error(`film.json 里没有照片 ${name}`);
  return p;
};

// 步进预演每 6 帧一张：取不晚于当前帧的最后一张，停住不动。
const heldIndex = (frames: readonly number[], fr: number): number => {
  let lo = 0;
  let hi = frames.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (frames[mid] <= fr) lo = mid;
    else hi = mid - 1;
  }
  return lo;
};

// ── 三维镜头的底：预演帧。多层底片按各自的帧范围叠化。还没有预演帧的镜头显示占位说明。
export const Previs: React.FC<{ readonly shot: Shot }> = ({ shot }) => {
  const fr = Math.max(0, useCurrentFrame()) + 1; // Blender 的帧号从 1 开始
  if (shot.plates.length === 0) {
    return (
      <Slate kind="三维预演还没出" title={shot.title} text={shot.picture} />
    );
  }
  return (
    <>
      {shot.plates.map((p, i) => {
        const prev = shot.plates[i - 1];
        const next = shot.plates[i + 1];
        if (fr < p.lo || (next && fr > p.hi)) return null;
        const n = p.frames[heldIndex(p.frames, fr)];
        return (
          <Img
            key={p.tag}
            src={staticFile(
              `film/previs/${p.tag}/${String(n).padStart(4, "0")}.jpg`,
            )}
            style={{
              position: "absolute",
              width: W,
              height: H,
              opacity:
                prev && prev.hi > p.lo
                  ? interpolate(fr, [p.lo, prev.hi], [0, 1], CLAMP)
                  : 1,
            }}
          />
        );
      })}
    </>
  );
};

// 标注锚点在画面上的位置（像素）。和预演帧同步，每 6 帧跳一次。没有锚点数据时用 fallback。
export const useAnchor = (
  shot: Shot,
  key: string,
  fallback: readonly [number, number],
): readonly [number, number] => {
  const fr = Math.max(0, useCurrentFrame()) + 1;
  const list = shot.anchors?.pts[key];
  if (!shot.anchors || !list) return fallback;
  const p = list[heldIndex(shot.anchors.frames, fr)];
  return [p[0] * W, p[1] * H];
};

// ── 占位说明：这个画面还没有，先写明要放什么。
type SlateProps = {
  readonly kind: string;
  readonly title: string;
  readonly text: string;
};

const SlateInner: React.FC<SlateProps> = ({ kind, title, text }) => (
  <div
    style={{
      position: "absolute",
      left: MARGIN.x,
      top: 150,
      width: W - 2 * MARGIN.x,
      height: 700,
      border: `3px dashed ${C.ink}`,
      boxSizing: "border-box",
      padding: "56px 64px",
      fontFamily: TEXT,
      color: C.ink,
    }}
  >
    <div
      style={{
        display: "inline-block",
        padding: "6px 18px",
        backgroundColor: C.ink,
        color: C.paper,
        fontSize: SIZE.note,
        fontWeight: WEIGHT.note,
      }}
    >
      占位 · {kind}
    </div>
    <div
      style={{
        marginTop: 36,
        fontSize: 72,
        fontWeight: WEIGHT.title,
        lineHeight: 1.2,
      }}
    >
      {title}
    </div>
    <div
      style={{
        marginTop: 28,
        maxWidth: 1400,
        fontSize: 36,
        fontWeight: WEIGHT.plain,
        lineHeight: 1.6,
      }}
    >
      {text}
    </div>
  </div>
);

export const Slate = Interactive.create({
  Component: SlateInner,
  componentName: "Slate",
  schema: {
    kind: { type: "string", default: "待做", description: "缺的是什么" },
    title: { type: "string", default: "镜头名", description: "镜头名" },
    text: { type: "string", default: "画面说明", description: "画面说明" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 小标签：没有引线的标注字。位置是粗摆的，正式镜头换成带引线的 Label。
// shape 不为空时，前面加一个基本形（红方、黄三角、蓝圆）。
type ChipProps = {
  readonly text: string;
  readonly x: number;
  readonly y: number;
  readonly shape?: Shape;
};

const ChipInner: React.FC<ChipProps> = ({ text, x, y, shape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        height: 56,
        padding: "0 22px 0 18px",
        display: "flex",
        alignItems: "center",
        gap: 14,
        backgroundColor: C.ink,
        color: C.paper,
        fontFamily: TEXT,
        fontSize: SIZE.note,
        fontWeight: WEIGHT.note,
        whiteSpace: "nowrap",
        opacity: interpolate(frame, [0, 0.3 * fps], [0, 1], CLAMP),
        translate: interpolate(frame, [0, 0.4 * fps], ["0px 14px", "0px 0px"], {
          ...CLAMP,
          easing: EASE_OUT,
        }),
      }}
    >
      {shape ? (
        <div
          style={{
            width: 22,
            height: 22,
            backgroundColor: SHAPE_COLOR[shape],
            borderRadius: shape === "circle" ? "50%" : 0,
            clipPath:
              shape === "triangle"
                ? "polygon(50% 0, 100% 100%, 0 100%)"
                : undefined,
          }}
        />
      ) : null}
      {text}
    </div>
  );
};

export const Chip = Interactive.create({
  Component: ChipInner,
  componentName: "Chip",
  schema: {
    text: { type: "string", default: "标注", description: "文字" },
    x: {
      type: "number",
      default: 120,
      step: 1,
      hiddenFromList: false,
      description: "左",
    },
    y: {
      type: "number",
      default: 200,
      step: 1,
      hiddenFromList: false,
      description: "上",
    },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 角落小图：一张照片或图纸缩小放在角上作对照，下面一行说明。
type ThumbProps = {
  readonly pic: string; // film.json 里 photos 的名字
  readonly x: number;
  readonly y: number;
  readonly w: number;
  readonly caption: string; // 留空则用照片自带的说明
};

const ThumbInner: React.FC<ThumbProps> = ({ pic, x, y, w, caption }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = photo(pic);
  const h = (w * p.h) / p.w;
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        opacity: interpolate(frame, [0, 0.3 * fps], [0, 1], CLAMP),
        translate: interpolate(frame, [0, 0.5 * fps], ["0px 24px", "0px 0px"], {
          ...CLAMP,
          easing: EASE_OUT,
        }),
      }}
    >
      <Img
        src={staticFile(p.src)}
        style={{
          display: "block",
          width: w,
          height: h,
          outline: `3px solid ${C.ink}`,
          backgroundColor: C.paper,
        }}
      />
      <div
        style={{
          marginTop: 12,
          width: w,
          fontFamily: TEXT,
          fontSize: 28,
          fontWeight: WEIGHT.note,
          lineHeight: 1.3,
          color: C.ink,
          backgroundColor: C.paper,
        }}
      >
        {caption || p.caption}
      </div>
    </div>
  );
};

export const Thumb = Interactive.create({
  Component: ThumbInner,
  componentName: "Thumb",
  schema: {
    caption: {
      type: "string",
      default: "",
      description: "说明（留空用照片自带的）",
    },
    x: {
      type: "number",
      default: 120,
      step: 1,
      hiddenFromList: false,
      description: "左",
    },
    y: {
      type: "number",
      default: 600,
      step: 1,
      hiddenFromList: false,
      description: "上",
    },
    w: {
      type: "number",
      default: 360,
      step: 1,
      hiddenFromList: false,
      description: "宽",
    },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 明信片墙（H0b）：照片一张张落下，排成三行三列。
type WallProps = {
  readonly pics: readonly string[];
  readonly credit: string;
  readonly everyFrames: number;
};

const WALL = { x: 170, y: 64, cardH: 212, pitchX: 560, pitchY: 282 };

const WallInner: React.FC<WallProps> = ({ pics, credit, everyFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      {pics.map((name, i) => {
        const p = photo(name);
        const t0 = i * everyFrames;
        const w = (WALL.cardH * p.w) / p.h;
        return (
          <div
            key={name}
            style={{
              position: "absolute",
              left: WALL.x + (i % 3) * WALL.pitchX + (460 - w) / 2,
              top: WALL.y + Math.floor(i / 3) * WALL.pitchY,
              opacity: interpolate(frame, [t0, t0 + 0.25 * fps], [0, 1], CLAMP),
              translate: interpolate(
                frame,
                [t0, t0 + 0.5 * fps],
                ["0px -40px", "0px 0px"],
                { ...CLAMP, easing: EASE_OUT },
              ),
              rotate: `${((i * 37) % 5) - 2}deg`,
            }}
          >
            <Img
              src={staticFile(p.src)}
              style={{ display: "block", width: w, height: WALL.cardH }}
            />
            <div
              style={{
                marginTop: 8,
                fontFamily: TEXT,
                fontSize: 28,
                fontWeight: WEIGHT.note,
                color: C.ink,
              }}
            >
              {p.caption}
            </div>
          </div>
        );
      })}
      <div
        style={{
          position: "absolute",
          right: MARGIN.x,
          top: 890,
          fontFamily: TEXT,
          fontSize: 28,
          fontWeight: WEIGHT.plain,
          color: C.ink,
        }}
      >
        {credit}
      </div>
    </>
  );
};

export const Wall = Interactive.create({
  Component: WallInner,
  componentName: "Wall",
  schema: {
    credit: {
      type: "string",
      default: "",
      description: "来源与许可",
    },
    everyFrames: {
      type: "number",
      default: 8,
      min: 1,
      step: 1,
      hiddenFromList: false,
      description: "每隔几帧落一张",
    },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 数据卡（S07d）：一个大数字加两行说明。
type BigNumberProps = {
  readonly big: string;
  readonly line1: string;
  readonly line2: string;
  readonly x: number;
  readonly y: number;
};

const BigNumberInner: React.FC<BigNumberProps> = ({
  big,
  line1,
  line2,
  x,
  y,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        fontFamily: TEXT,
        color: C.ink,
        opacity: interpolate(frame, [0, 0.4 * fps], [0, 1], CLAMP),
        translate: interpolate(frame, [0, 0.6 * fps], ["0px 40px", "0px 0px"], {
          ...CLAMP,
          easing: EASE_OUT,
        }),
      }}
    >
      <div style={{ width: 96, height: 16, backgroundColor: C.red }} />
      <div
        style={{
          fontSize: 300,
          fontWeight: WEIGHT.hero,
          lineHeight: 1.1,
          whiteSpace: "nowrap",
        }}
      >
        {big}
      </div>
      <div style={{ fontSize: SIZE.sub, fontWeight: WEIGHT.title }}>
        {line1}
      </div>
      <div
        style={{ marginTop: 8, fontSize: SIZE.note, fontWeight: WEIGHT.plain }}
      >
        {line2}
      </div>
    </div>
  );
};

export const BigNumber = Interactive.create({
  Component: BigNumberInner,
  componentName: "BigNumber",
  schema: {
    big: { type: "string", default: "约 1/2", description: "大数字" },
    line1: { type: "string", default: "说明", description: "第一行" },
    line2: { type: "string", default: "出处", description: "第二行" },
    x: {
      type: "number",
      default: 120,
      step: 1,
      hiddenFromList: false,
      description: "左",
    },
    y: {
      type: "number",
      default: 200,
      step: 1,
      hiddenFromList: false,
      description: "上",
    },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 压在照片上的纸色薄层：重点句要压在照片上时，先垫这一层，字才看得清。
// fade 是淡入用几秒（默认 0.4）；片尾 S08f 用它整幅淡到纸色。
const VeilInner: React.FC<{
  readonly strength: number;
  readonly fade?: number;
}> = ({ strength, fade = 0.4 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        backgroundColor: C.paper,
        opacity: interpolate(frame, [0, fade * fps], [0, strength], CLAMP),
      }}
    />
  );
};

export const Veil = Interactive.create({
  Component: VeilInner,
  componentName: "Veil",
  schema: {
    strength: {
      type: "number",
      default: 0.85,
      min: 0,
      max: 1,
      step: 0.05,
      hiddenFromList: false,
      description: "不透明度",
    },
    fade: {
      type: "number",
      default: 0.4,
      min: 0.1,
      max: 3,
      step: 0.1,
      hiddenFromList: false,
      description: "淡入秒数",
    },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 纸色衬块：重点句压在三维画面上、又不想把整幅画面盖淡时，只在字后面垫一块纸色。
type BandProps = {
  readonly x: number;
  readonly y: number;
  readonly w: number;
  readonly h: number;
};

const BandInner: React.FC<BandProps> = ({ x, y, w, h }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        width: w,
        height: h,
        backgroundColor: C.paper,
        opacity: interpolate(frame, [0, 0.3 * fps], [0, 1], CLAMP),
      }}
    />
  );
};

export const Band = Interactive.create({
  Component: BandInner,
  componentName: "Band",
  schema: {
    x: {
      type: "number",
      default: 80,
      step: 1,
      hiddenFromList: false,
      description: "左",
    },
    y: {
      type: "number",
      default: 120,
      step: 1,
      hiddenFromList: false,
      description: "上",
    },
    w: {
      type: "number",
      default: 1300,
      step: 1,
      hiddenFromList: false,
      description: "宽",
    },
    h: {
      type: "number",
      default: 240,
      step: 1,
      hiddenFromList: false,
      description: "高",
    },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 整页照片：纸色整页盖在三维画面上，中间一张照片（左右留安全边距，下方留出说明行和字幕的位置），
// 整页淡入、照片慢推、整页淡出。len 是整段长度（帧），淡出在最后 fade 秒。
// 照片按窗口比例裁切，focusY 是纵向裁切位置（0 = 顶，1 = 底），也是推近的中心。
// 说明和署名在照片下方一行（CC BY-SA 的照片必须署名），版式同 PhotoPlate。
type FullPhotoProps = {
  readonly src: string;
  readonly len: number;
  readonly fade: number;
  readonly zoomTo: number;
  readonly focusY: number;
  readonly caption: string;
  readonly credit: string;
};

const PHOTO_WIN = { x: MARGIN.x, y: 48, w: W - 2 * MARGIN.x, h: 816 } as const;

const FullPhotoInner: React.FC<FullPhotoProps> = ({
  src,
  len,
  fade,
  zoomTo,
  focusY,
  caption,
  credit,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        backgroundColor: C.paper,
        opacity: interpolate(
          frame,
          [0, fade * fps, len - fade * fps, len],
          [0, 1, 1, 0],
          CLAMP,
        ),
      }}
    >
      <div
        style={{
          position: "absolute",
          left: PHOTO_WIN.x,
          top: PHOTO_WIN.y,
          width: PHOTO_WIN.w,
          height: PHOTO_WIN.h,
          overflow: "hidden",
        }}
      >
        <Img
          src={staticFile(src)}
          style={{
            position: "absolute",
            width: PHOTO_WIN.w,
            height: PHOTO_WIN.h,
            objectFit: "cover",
            objectPosition: `50% ${focusY * 100}%`,
            transformOrigin: `50% ${focusY * 100}%`,
            scale: interpolate(frame, [0, len], [1, zoomTo], {
              ...CLAMP,
              output: "perceptual-scale",
            }),
          }}
        />
      </div>
      <div
        style={{
          position: "absolute",
          left: PHOTO_WIN.x,
          top: PHOTO_WIN.y + PHOTO_WIN.h + 18,
          width: PHOTO_WIN.w,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          fontFamily: TEXT,
          fontSize: SIZE.note,
          color: C.ink,
          whiteSpace: "nowrap",
        }}
      >
        <div style={{ fontWeight: WEIGHT.note }}>{caption}</div>
        <div style={{ fontWeight: WEIGHT.plain }}>{credit}</div>
      </div>
    </div>
  );
};

export const FullPhoto = Interactive.create({
  Component: FullPhotoInner,
  componentName: "FullPhoto",
  schema: {
    fade: {
      type: "number",
      default: 0.4,
      min: 0.1,
      max: 2,
      step: 0.1,
      hiddenFromList: false,
      description: "淡入淡出秒数",
    },
    zoomTo: {
      type: "number",
      default: 1.05,
      min: 1,
      max: 1.3,
      step: 0.01,
      hiddenFromList: false,
      description: "结束缩放",
    },
    focusY: {
      type: "number",
      default: 0.5,
      min: 0,
      max: 1,
      step: 0.01,
      hiddenFromList: false,
      description: "纵向裁切位置",
    },
    caption: { type: "string", default: "地点 · 年份", description: "说明" },
    credit: { type: "string", default: "署名 · 许可", description: "署名" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});

// ── 片尾（S08f）：几行居左的字，逐行出现。
type CreditsProps = {
  readonly lines: readonly string[];
  readonly everyFrames: number;
};

const CreditsInner: React.FC<CreditsProps> = ({ lines, everyFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: MARGIN.x,
        top: 300,
        fontFamily: TEXT,
        color: C.ink,
      }}
    >
      <div
        style={{
          width: 96,
          height: 16,
          backgroundColor: C.red,
          marginBottom: 40,
        }}
      />
      {lines.map((line, i) => (
        <div
          key={i}
          style={{
            fontSize: i === 0 ? 72 : SIZE.sub,
            fontWeight: i === 0 ? WEIGHT.title : WEIGHT.sub,
            lineHeight: 1.6,
            opacity: interpolate(
              frame,
              [i * everyFrames, i * everyFrames + 0.4 * fps],
              [0, 1],
              CLAMP,
            ),
          }}
        >
          {line}
        </div>
      ))}
    </div>
  );
};

export const Credits = Interactive.create({
  Component: CreditsInner,
  componentName: "Credits",
  schema: {
    everyFrames: {
      type: "number",
      default: 24,
      min: 1,
      step: 1,
      hiddenFromList: false,
      description: "每行间隔（帧）",
    },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});
