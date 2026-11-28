// 成片的平面图形（2026-11-25 起替换粗剪的占位框）：箭头、热损失剖面、法古斯与工坊线稿、
// 开幕人群和报纸、师生散向各地。全部自绘，只用纸色、墨色和三原色。
// 时间都用镜头内帧号（和 overlays.tsx 里的 at() 一样），组件直接放在镜头的平面层里。
import type React from "react";
import {
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  C,
  CLAMP,
  EASE_IN_OUT,
  EASE_OUT,
  H,
  SIZE,
  TEXT,
  W,
  WEIGHT,
} from "../kit";

type Pt = readonly [number, number];

const fullSvg = {
  position: "absolute",
  left: 0,
  top: 0,
  overflow: "visible",
} as const;

// ── 箭头：沿折线画出来，到头再出箭尖。dimAt 之后整根变淡到 dimTo。
export const Arrow: React.FC<{
  readonly pts: readonly Pt[];
  readonly start: number;
  readonly draw: number; // 画完用几帧
  readonly color: string;
  readonly width: number;
  readonly head?: number;
  readonly outline?: boolean;
  readonly dimAt?: number;
  readonly dimTo?: number;
}> = ({
  pts,
  start,
  draw,
  color,
  width,
  head = width * 2.6,
  outline = false,
  dimAt,
  dimTo = 0.25,
}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [start, start + draw], [0, 1], {
    ...CLAMP,
    easing: EASE_OUT,
  });
  if (p <= 0) return null;
  const segs = pts
    .slice(1)
    .map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]));
  const total = segs.reduce((a, b) => a + b, 0);
  let left = Math.max(0, p * total - head * 0.9);
  const line: Pt[] = [pts[0]];
  let dir: Pt = [1, 0];
  for (let i = 0; i < segs.length; i++) {
    const [a, b] = [pts[i], pts[i + 1]];
    dir = [(b[0] - a[0]) / segs[i], (b[1] - a[1]) / segs[i]];
    if (left <= segs[i]) {
      line.push([a[0] + dir[0] * left, a[1] + dir[1] * left]);
      break;
    }
    line.push(b);
    left -= segs[i];
  }
  const end = line[line.length - 1];
  const tip: Pt = [end[0] + dir[0] * head, end[1] + dir[1] * head];
  const n: Pt = [-dir[1], dir[0]];
  const tri = `${tip[0]},${tip[1]} ${end[0] + n[0] * head * 0.62},${end[1] + n[1] * head * 0.62} ${end[0] - n[0] * head * 0.62},${end[1] - n[1] * head * 0.62}`;
  const poly = line.map((q) => `${q[0]},${q[1]}`).join(" ");
  const opacity =
    dimAt === undefined
      ? 1
      : interpolate(frame, [dimAt, dimAt + 10], [1, dimTo], CLAMP);
  return (
    <svg width={W} height={H} style={{ ...fullSvg, opacity }}>
      {outline ? (
        <>
          <polyline
            points={poly}
            fill="none"
            stroke={C.ink}
            strokeWidth={width + 5}
            strokeLinejoin="round"
          />
          <polygon
            points={tri}
            fill={C.ink}
            stroke={C.ink}
            strokeWidth={5}
            strokeLinejoin="round"
          />
        </>
      ) : null}
      <polyline
        points={poly}
        fill="none"
        stroke={color}
        strokeWidth={width}
        strokeLinejoin="round"
      />
      <polygon points={tri} fill={color} />
    </svg>
  );
};

// ── 一组线段逐条画出（线稿用）。每条线按顺序错开开始，总共 span 帧画完。
type Seg = { readonly d: string; readonly w: number; readonly fill?: string };

const Strokes: React.FC<{
  readonly segs: readonly Seg[];
  readonly start: number;
  readonly span: number;
  readonly color?: string;
}> = ({ segs, start, span, color = C.ink }) => {
  const frame = useCurrentFrame();
  return (
    <svg width={W} height={H} style={fullSvg}>
      {segs.map((s, i) => {
        const t0 = start + (i / Math.max(1, segs.length)) * span * 0.7;
        const p = interpolate(frame, [t0, t0 + span * 0.3], [0, 1], {
          ...CLAMP,
          easing: EASE_OUT,
        });
        if (s.fill) {
          return <path key={i} d={s.d} fill={s.fill} opacity={p} />;
        }
        return (
          <path
            key={i}
            d={s.d}
            fill="none"
            stroke={color}
            strokeWidth={s.w}
            pathLength={1}
            strokeDasharray="1 1"
            strokeDashoffset={1 - p}
          />
        );
      })}
    </svg>
  );
};

const Note: React.FC<{
  readonly text: string;
  readonly x: number;
  readonly y: number;
  readonly start: number;
  readonly bold?: boolean;
}> = ({ text, x, y, start, bold = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        fontFamily: TEXT,
        fontSize: SIZE.note,
        fontWeight: bold ? WEIGHT.title : WEIGHT.note,
        color: C.ink,
        whiteSpace: "nowrap",
        opacity: interpolate(frame, [start, start + 0.4 * fps], [0, 1], CLAMP),
      }}
    >
      {text}
    </div>
  );
};

// ══ S04b：光走两段路。外窗进教室 → 柜子上方的高窗 → 走廊。坐标按 S04b 剖面底片（机位不动）量的。
export const LightPath: React.FC<{
  readonly t1: number;
  readonly t2: number;
  readonly t3: number;
}> = ({ t1, t2, t3 }) => (
  <>
    <Arrow
      pts={[
        [1900, 215],
        [1590, 395],
        [1160, 470],
      ]}
      start={t1}
      draw={22}
      color={C.yellow}
      width={14}
      outline
    />
    <Arrow
      pts={[
        [1120, 440],
        [770, 405],
        [600, 415],
      ]}
      start={t2}
      draw={20}
      color={C.yellow}
      width={14}
      outline
    />
    <Arrow
      pts={[
        [575, 430],
        [520, 560],
        [470, 690],
      ]}
      start={t3}
      draw={16}
      color={C.yellow}
      width={14}
      outline
    />
  </>
);

// ══ S07d：热量从外表面散出去。工坊翼的横剖面（两侧是玻璃幕墙），冬天红箭头向外，
// 夏天黄箭头从右上斜照进来；说到“一半是从玻璃走的”时，墙和屋顶的箭头变淡，只留玻璃的。
const HX0 = 1240;
const HX1 = 1640;
const HROOF = 300;
const HSLAB = 690; // 一层楼面，下面是勒脚
const HGROUND = 780;

export const HeatSection: React.FC<{
  readonly tIn: number;
  readonly tOut: number;
  readonly tSun: number;
  readonly tSunOff: number;
  readonly tHalf: number;
}> = ({ tIn, tOut, tSun, tSunOff, tHalf }) => {
  const frame = useCurrentFrame();
  const floors = [430, 560];
  const segs: Seg[] = [
    { d: `M ${HX0 - 120} ${HGROUND} H ${HX1 + 120}`, w: 3 },
    { d: `M ${HX0} ${HSLAB} V ${HGROUND} H ${HX1} V ${HSLAB}`, w: 6 },
    { d: `M ${HX0 - 6} ${HROOF} H ${HX1 + 6}`, w: 14 },
    ...floors.map((y) => ({ d: `M ${HX0 + 8} ${y} H ${HX1 - 8}`, w: 5 })),
    { d: `M ${HX0 + 8} ${HSLAB} H ${HX1 - 8}`, w: 5 },
    { d: `M ${HX0 + 50} ${HROOF} V ${HSLAB}`, w: 4 },
    { d: `M ${HX1 - 50} ${HROOF} V ${HSLAB}`, w: 4 },
  ];
  const glassOpacity = interpolate(frame, [tIn, tIn + 12], [0, 1], CLAMP);
  const out = (pts: readonly Pt[], i: number, glass: boolean) => (
    <Arrow
      key={`${glass ? "g" : "w"}${i}`}
      pts={pts}
      start={tOut + i * 3}
      draw={14}
      color={C.red}
      width={9}
      dimAt={glass ? undefined : tHalf}
      dimTo={0.2}
    />
  );
  const glassArrows: Pt[][] = [
    [
      [HX0 - 8, 365],
      [HX0 - 110, 365],
    ],
    [
      [HX0 - 8, 495],
      [HX0 - 110, 495],
    ],
    [
      [HX0 - 8, 625],
      [HX0 - 110, 625],
    ],
    [
      [HX1 + 8, 365],
      [HX1 + 110, 365],
    ],
    [
      [HX1 + 8, 495],
      [HX1 + 110, 495],
    ],
    [
      [HX1 + 8, 625],
      [HX1 + 110, 625],
    ],
  ];
  const wallArrows: Pt[][] = [
    [
      [1320, HROOF - 12],
      [1320, HROOF - 110],
    ],
    [
      [1440, HROOF - 12],
      [1440, HROOF - 110],
    ],
    [
      [1560, HROOF - 12],
      [1560, HROOF - 110],
    ],
    [
      [HX0 - 8, 735],
      [HX0 - 90, 735],
    ],
    [
      [HX1 + 8, 735],
      [HX1 + 90, 735],
    ],
  ];
  const sun = interpolate(
    frame,
    [tSun, tSun + 8, tSunOff, tSunOff + 10],
    [0, 1, 1, 0],
    CLAMP,
  );
  return (
    <>
      <svg width={W} height={H} style={{ ...fullSvg, opacity: glassOpacity }}>
        {/* 两侧玻璃幕墙：淡蓝的窄条 */}
        <rect
          x={HX0 - 5}
          y={HROOF}
          width={10}
          height={HSLAB - HROOF}
          fill={C.blue}
          opacity={0.35}
        />
        <rect
          x={HX1 - 5}
          y={HROOF}
          width={10}
          height={HSLAB - HROOF}
          fill={C.blue}
          opacity={0.35}
        />
      </svg>
      <Strokes segs={segs} start={tIn} span={20} />
      {glassArrows.map((a, i) => out(a, i, true))}
      {wallArrows.map((a, i) => out(a, i + 6, false))}
      <div style={{ position: "absolute", inset: 0, opacity: sun }}>
        <Arrow
          pts={[
            [1840, 160],
            [HX1 + 14, 380],
          ]}
          start={tSun}
          draw={10}
          color={C.yellow}
          width={10}
          outline
        />
        <Arrow
          pts={[
            [1860, 290],
            [HX1 + 14, 510],
          ]}
          start={tSun + 4}
          draw={10}
          color={C.yellow}
          width={10}
          outline
        />
      </div>
      <Note text="玻璃" x={HX0 - 60} y={HSLAB + 100} start={tIn + 10} />
      <Note text="玻璃" x={HX1 - 20} y={HSLAB + 100} start={tIn + 10} />
    </>
  );
};

// ══ S08b：两张自绘线稿并排。左：法古斯工厂的转角（砖墩之间是玻璃，转角上没有墩子）；
// 右：校舍工坊（玻璃幕墙整片包过转角）。轴测，单位米。
const iso =
  (cx: number, cy: number, s: number) =>
  (u: number, v: number, h: number): Pt => [
    cx + (v - u) * 0.866 * s,
    cy - (u + v) * 0.5 * s - h * s,
  ];
const ln = (a: Pt, b: Pt) =>
  `M ${a[0].toFixed(1)} ${a[1].toFixed(1)} L ${b[0].toFixed(1)} ${b[1].toFixed(1)}`;
const quad = (a: Pt, b: Pt, c: Pt, d: Pt) =>
  `M ${a[0].toFixed(1)} ${a[1].toFixed(1)} L ${b[0].toFixed(1)} ${b[1].toFixed(1)} L ${c[0].toFixed(1)} ${c[1].toFixed(1)} L ${d[0].toFixed(1)} ${d[1].toFixed(1)} Z`;

const boxOutline = (
  P: ReturnType<typeof iso>,
  L1: number,
  L2: number,
  Ht: number,
): Seg[] => [
  { d: `${ln(P(L1, 0, 0), P(0, 0, 0))} ${ln(P(0, 0, 0), P(0, L2, 0))}`, w: 4 },
  {
    d: `${ln(P(L1, 0, 0), P(L1, 0, Ht))} ${ln(P(0, L2, 0), P(0, L2, Ht))}`,
    w: 4,
  },
  {
    d: `${ln(P(L1, 0, Ht), P(0, 0, Ht))} ${ln(P(0, 0, Ht), P(0, L2, Ht))}`,
    w: 4,
  },
  {
    d: `${ln(P(L1, 0, Ht), P(L1, L2, Ht))} ${ln(P(L1, L2, Ht), P(0, L2, Ht))}`,
    w: 3,
  },
];

const fagusSegs = (P: ReturnType<typeof iso>): Seg[] => {
  const [L1, L2, Ht] = [18, 12, 13];
  const segs: Seg[] = boxOutline(P, L1, L2, Ht);
  for (const h of [1, 4.6, 8.4, 12])
    segs.push({
      d: `${ln(P(L1, 0, h), P(0, 0, h))} ${ln(P(0, 0, h), P(0, L2, h))}`,
      w: 2,
    });
  const piersU = [3.4, 7.0, 10.6, 14.2, 17.4];
  const piersV = [3.4, 7.0, 10.6];
  for (let u = 1.15; u < L1; u += 1.15)
    if (!piersU.some((q) => Math.abs(q - u) < 0.7))
      segs.push({ d: ln(P(u, 0, 1), P(u, 0, 12)), w: 1.4 });
  for (let v = 1.15; v < L2; v += 1.15)
    if (!piersV.some((q) => Math.abs(q - v) < 0.7))
      segs.push({ d: ln(P(0, v, 1), P(0, v, 12)), w: 1.4 });
  // 砖墩：涂实的窄条
  for (const u of piersU)
    segs.push({
      d: quad(
        P(u - 0.35, 0, 0),
        P(u + 0.35, 0, 0),
        P(u + 0.35, 0, Ht),
        P(u - 0.35, 0, Ht),
      ),
      w: 0,
      fill: C.ink,
    });
  for (const v of piersV)
    segs.push({
      d: quad(
        P(0, v - 0.35, 0),
        P(0, v + 0.35, 0),
        P(0, v + 0.35, Ht),
        P(0, v - 0.35, Ht),
      ),
      w: 0,
      fill: C.ink,
    });
  return segs;
};

const workshopSegs = (P: ReturnType<typeof iso>): Seg[] => {
  const [L1, L2, Ht] = [20, 12, 16];
  const segs: Seg[] = boxOutline(P, L1, L2, Ht);
  for (const h of [2.8, 15])
    segs.push({
      d: `${ln(P(L1, 0, h), P(0, 0, h))} ${ln(P(0, 0, h), P(0, L2, h))}`,
      w: 3,
    });
  for (const h of [4.4, 6.6, 8.6, 10.6, 12.8])
    segs.push({
      d: `${ln(P(L1, 0, h), P(0, 0, h))} ${ln(P(0, 0, h), P(0, L2, h))}`,
      w: 1.4,
    });
  for (let u = 1; u < L1; u += 1)
    segs.push({ d: ln(P(u, 0, 2.8), P(u, 0, 15)), w: 1.2 });
  for (let v = 1; v < L2; v += 1)
    segs.push({ d: ln(P(0, v, 2.8), P(0, v, 15)), w: 1.2 });
  // 勒脚：退进去的一条暗带
  segs.push({
    d: quad(P(L1, 0, 0.2), P(0, 0, 0.2), P(0, 0, 2.4), P(L1, 0, 2.4)),
    w: 0,
    fill: "rgba(21,21,21,0.18)",
  });
  segs.push({
    d: quad(P(0, 0, 0.2), P(0, L2, 0.2), P(0, L2, 2.4), P(0, 0, 2.4)),
    w: 0,
    fill: "rgba(21,21,21,0.18)",
  });
  return segs;
};

export const FagusWorkshop: React.FC<{
  readonly tIn: number;
  readonly tCorner: number;
  readonly tRight: number;
}> = ({ tIn, tCorner, tRight }) => {
  const frame = useCurrentFrame();
  const F = iso(560, 760, 17);
  const B = iso(1380, 780, 16);
  const corner = (
    P: ReturnType<typeof iso>,
    a: number,
    h0: number,
    h1: number,
  ) =>
    `${quad(P(a, 0, h0), P(0, 0, h0), P(0, 0, h1), P(a, 0, h1))} ${quad(P(0, 0, h0), P(0, a, h0), P(0, a, h1), P(0, 0, h1))}`;
  const red = (t: number) => interpolate(frame, [t, t + 8], [0, 1], CLAMP);
  return (
    <>
      <Strokes segs={fagusSegs(F)} start={tIn} span={30} />
      <Strokes segs={workshopSegs(B)} start={tRight} span={30} />
      <svg width={W} height={H} style={fullSvg}>
        <path
          d={corner(F, 3.0, 1, 12)}
          fill="none"
          stroke={C.red}
          strokeWidth={6}
          strokeLinejoin="round"
          opacity={red(tCorner)}
        />
        <path
          d={corner(B, 3.0, 2.8, 15)}
          fill="none"
          stroke={C.red}
          strokeWidth={6}
          strokeLinejoin="round"
          opacity={red(tRight + 30)}
        />
      </svg>
      <Note
        text="法古斯工厂 · 1911 年起建"
        x={300}
        y={800}
        start={tIn + 10}
        bold
      />
      <Note
        text="包豪斯校舍工坊 · 1926"
        x={1120}
        y={820}
        start={tRight + 10}
        bold
      />
    </>
  );
};

// ══ S08c：开幕来了上千位客人（1000 个小点）、德国各大报纸约一百名代表（一叠报纸）。
const hash = (i: number) => {
  const x = Math.sin(i * 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

// 位置在时间线年份上方（时间线的年份字在 y≈360 一带）
const CROWD = { x: 130, y: 110 } as const;
const PRESS = { x: 560, y: 100 } as const;

export const CrowdPress: React.FC<{
  readonly tCrowd: number;
  readonly tPress: number;
}> = ({ tCrowd, tPress }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cols = 40;
  const [CX0, CY0] = [CROWD.x, CROWD.y];
  const dots = Array.from({ length: 1000 }, (_, i) => i);
  return (
    <>
      <svg width={W} height={H} style={fullSvg}>
        {dots.map((i) => {
          const t = tCrowd + hash(i) * 1.2 * fps;
          const o = interpolate(frame, [t, t + 4], [0, 1], CLAMP);
          return o > 0 ? (
            <circle
              key={i}
              cx={CX0 + (i % cols) * 8}
              cy={CY0 + Math.floor(i / cols) * 8}
              r={2.6}
              fill={C.ink}
              opacity={o}
            />
          ) : null;
        })}
        {[0, 1, 2].map((k) => {
          const t = tPress + k * 5;
          const o = interpolate(frame, [t, t + 8], [0, 1], CLAMP);
          const dy = interpolate(frame, [t, t + 10], [30, 0], {
            ...CLAMP,
            easing: EASE_OUT,
          });
          const x = PRESS.x + k * 30;
          const y = PRESS.y + k * 22 + dy;
          return (
            <g key={k} opacity={o}>
              <rect
                x={x}
                y={y}
                width={120}
                height={150}
                fill={C.paper}
                stroke={C.ink}
                strokeWidth={3}
              />
              <rect x={x + 12} y={y + 14} width={96} height={14} fill={C.ink} />
              {[0, 1, 2].map((c) =>
                [0, 1, 2, 3, 4, 5].map((r) => (
                  <rect
                    key={`${c}${r}`}
                    x={x + 12 + c * 33}
                    y={y + 42 + r * 17}
                    width={27}
                    height={5}
                    fill={C.ink}
                    opacity={0.55}
                  />
                )),
              )}
            </g>
          );
        })}
      </svg>
      <Note
        text="1000+"
        x={CX0 + 40 * 8 + 16}
        y={CY0 + 200 - 40}
        start={tCrowd + 10}
        bold
      />
    </>
  );
};

// ══ S08d：楼留了下来（红方块），师生散到世界各地（从红方块向外的细箭头）。
export const Dispersal: React.FC<{
  readonly tStay: number;
  readonly tGo: number;
}> = ({ tStay, tGo }) => {
  const frame = useCurrentFrame();
  const [ox, oy] = [1440, 280];
  const o = interpolate(frame, [tStay, tStay + 8], [0, 1], CLAMP);
  const s = interpolate(frame, [tStay, tStay + 12], [0.4, 1], {
    ...CLAMP,
    easing: EASE_IN_OUT,
  });
  const dirs = [-160, -130, -95, -60, -25, 10, 160, 195];
  return (
    <>
      <svg width={W} height={H} style={fullSvg}>
        <rect
          x={ox - 22}
          y={oy - 22}
          width={44}
          height={44}
          fill={C.red}
          opacity={o}
          style={{ scale: s, transformOrigin: `${ox}px ${oy}px` }}
        />
      </svg>
      {dirs.map((deg, i) => {
        const r = (deg * Math.PI) / 180;
        const len = 210 + hash(i + 7) * 120;
        return (
          <Arrow
            key={i}
            pts={[
              [ox + Math.cos(r) * 40, oy + Math.sin(r) * 40],
              [ox + Math.cos(r) * len, oy + Math.sin(r) * len * 0.62],
            ]}
            start={tGo + i * 3}
            draw={18}
            color={C.ink}
            width={3}
            head={12}
          />
        );
      })}
      <Note text="德绍" x={ox - 26} y={oy + 34} start={tStay + 6} bold />
    </>
  );
};

// ══ S01d：正上方俯视，三种空间类型叠在楼上。坐标从三维模型投影到 S01d 画面算的（机位不动）。
// 工坊整块红（开敞）、职业学校一排同样大小的黄格子（重复）、宿舍一格格蓝色小方块（单元）。
export const SpaceTypes: React.FC<{
  readonly tOpen: number;
  readonly tRepeat: number;
  readonly tUnit: number;
}> = ({ tOpen, tRepeat, tUnit }) => {
  const frame = useCurrentFrame();
  const op = (t: number, i = 0) =>
    interpolate(frame, [t + i * 2, t + i * 2 + 8], [0, 0.62], CLAMP);
  const school = { x0: 632, x1: 975, y0: 114, y1: 274 };
  const cellsX = 6;
  const cw = (school.x1 - school.x0) / cellsX;
  const dorm = { x0: 1184, y0: 521, cols: 3, rows: 5, w: 102, h: 166 };
  return (
    <svg width={W} height={H} style={{ ...fullSvg, mixBlendMode: "multiply" }}>
      <polygon
        points="690,516 908,516 908,660 830,660 830,928 690,928"
        fill={C.red}
        opacity={op(tOpen)}
      />
      {Array.from({ length: cellsX }, (_, i) => (
        <rect
          key={i}
          x={school.x0 + i * cw + 5}
          y={school.y0 + 6}
          width={cw - 10}
          height={school.y1 - school.y0 - 12}
          fill={C.yellow}
          opacity={op(tRepeat, i)}
        />
      ))}
      {Array.from({ length: dorm.cols * dorm.rows }, (_, i) => {
        const c = i % dorm.cols;
        const r = Math.floor(i / dorm.cols);
        const cwd = dorm.w / dorm.cols;
        const chd = dorm.h / dorm.rows;
        return (
          <rect
            key={i}
            x={dorm.x0 + c * cwd + 4}
            y={dorm.y0 + r * chd + 4}
            width={cwd - 8}
            height={chd - 8}
            fill={C.blue}
            opacity={op(tUnit, i * 0.5)}
          />
        );
      })}
    </svg>
  );
};

// ══ S02e：连桥正上方。路在地面上横穿（墨色虚线箭头，从桥下过），楼上靠连桥连起来（红箭头沿桥身）。
export const BridgeTraffic: React.FC<{
  readonly tRoad: number;
  readonly tLink: number;
}> = ({ tRoad, tLink }) => {
  const frame = useCurrentFrame();
  const dash = interpolate(frame, [tRoad, tRoad + 30], [0, 1], {
    ...CLAMP,
    easing: EASE_OUT,
  });
  return (
    <>
      <svg width={W} height={H} style={fullSvg}>
        <line
          x1={60}
          y1={445}
          x2={60 + dash * 1760}
          y2={445}
          stroke={C.ink}
          strokeWidth={6}
          strokeDasharray="28 18"
        />
        {dash > 0.98 ? (
          <polygon points="1846,445 1814,427 1814,463" fill={C.ink} />
        ) : null}
      </svg>
      <Arrow
        pts={[
          [1020, 890],
          [1020, 60],
        ]}
        start={tLink}
        draw={24}
        color={C.red}
        width={16}
      />
      <Note text="路：地面照样通行" x={120} y={470} start={tRoad + 10} bold />
      <Note text="连桥：楼上连起来" x={1050} y={110} start={tLink + 12} bold />
    </>
  );
};

// ══ S03c：老式承重墙的对照小图（画面上方正中的空白处，左上角是重点句“楼还站着。”）。两道厚墙托着楼板；说到“拿掉就塌了”，
// 右边那道墙淡出，楼板绕左端往下掉。
export const BearingWall: React.FC<{
  readonly tShow: number;
  readonly tFall: number;
}> = ({ tShow, tFall }) => {
  const frame = useCurrentFrame();
  const show = interpolate(frame, [tShow, tShow + 8], [0, 1], CLAMP);
  const gone = interpolate(frame, [tFall, tFall + 6], [1, 0], CLAMP);
  const tilt = interpolate(frame, [tFall + 4, tFall + 16], [0, 14], {
    ...CLAMP,
    easing: Easing.in(Easing.quad),
  });
  const [x0, x1, top, ground] = [800, 1130, 120, 250];
  return (
    <>
      <svg width={W} height={H} style={{ ...fullSvg, opacity: show }}>
        <line
          x1={x0 - 30}
          y1={ground}
          x2={x1 + 30}
          y2={ground}
          stroke={C.ink}
          strokeWidth={3}
        />
        <rect
          x={x0}
          y={top + 14}
          width={38}
          height={ground - top - 14}
          fill={C.ink}
        />
        <rect
          x={x1 - 38}
          y={top + 14}
          width={38}
          height={ground - top - 14}
          fill={C.ink}
          opacity={gone}
        />
        <rect
          x={x0 - 8}
          y={top}
          width={x1 - x0 + 16}
          height={14}
          fill={C.ink}
          style={{
            rotate: `${tilt}deg`,
            transformOrigin: `${x0 + 19}px ${top + 14}px`,
          }}
        />
      </svg>
      <Note
        text="老式承重墙"
        x={x0 - 8}
        y={ground + 12}
        start={tShow + 4}
        bold
      />
    </>
  );
};

// ══ S00a：三张现状小照片（2026-11-26 加）。旁白念到“白墙、平屋顶、一大面玻璃”时依次从右边滑进来，
// 叠在画面最右一列（只压周边的方盒子楼，不挡校舍）；念到“放进今天的城市里”时一起淡出。
// 每张下面一条纸色带写署名：作者一行，许可一行（CC BY-SA 必须署名）。
export const PhotoCard: React.FC<{
  readonly src: string;
  readonly x: number;
  readonly y: number;
  readonly w: number;
  readonly start: number;
  readonly end: number;
  readonly author: string;
  readonly license: string;
}> = ({ src, x, y, w, start, end, author, license }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const inP = interpolate(frame, [start, start + 0.4 * fps], [0, 1], {
    ...CLAMP,
    easing: EASE_OUT,
  });
  const out = interpolate(frame, [end, end + 0.4 * fps], [1, 0], CLAMP);
  if (inP <= 0 || out <= 0) return null;
  const h = Math.round((w * 2) / 3);
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        width: w,
        padding: 8,
        backgroundColor: C.paper,
        opacity: inP * out,
        translate: `${(1 - inP) * 80}px 0px`,
        fontFamily: TEXT,
        color: C.ink,
      }}
    >
      <Img
        src={staticFile(src)}
        style={{ display: "block", width: w, height: h, objectFit: "cover" }}
      />
      {/* 署名不在画面里写（2026-11-26 用户要求，署名放简介）；author、license 留空就不显示 */}
      {author ? (
        <div
          style={{
            marginTop: 6,
            fontSize: SIZE.note - 4,
            fontWeight: WEIGHT.note,
            lineHeight: 1.15,
            whiteSpace: "nowrap",
          }}
        >
          {author}
        </div>
      ) : null}
      {license ? (
        <div
          style={{
            fontSize: SIZE.note - 4,
            fontWeight: WEIGHT.plain,
            lineHeight: 1.15,
          }}
        >
          {license}
        </div>
      ) : null}
    </div>
  );
};
