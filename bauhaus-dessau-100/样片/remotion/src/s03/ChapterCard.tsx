// 章节卡：03 工坊。结尾用红色竖条从左到右擦除，露出下面的三维画面。
// 三个基本形沿用包豪斯课堂里康定斯基问卷的配对（红方、黄三角、蓝圆），只作装饰。
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, CJK, LATIN, W } from "../theme";

export const WIPE = { from: 84, to: 104 };
const BAND = 56;

const rise = (f: number, start: number, dist = 40) => {
  const t = interpolate(f, [start, start + 14], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  return { opacity: t, translate: `0px ${(1 - t) * dist}px` };
};

export const ChapterCard: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = (delay: number) => spring({ frame: f - delay, fps, config: { damping: 14, stiffness: 120 } });

  const p = interpolate(f, [WIPE.from, WIPE.to], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.65, 0, 0.35, 1),
  });
  const bandLeft = p * (W + BAND) - BAND;
  const ruleH = interpolate(f, [4, 26], [0, 780], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ backgroundColor: C.paper, clipPath: `inset(0 0 0 ${bandLeft + BAND}px)` }}>
        {/* 红方 */}
        <div
          style={{
            position: "absolute",
            left: 128,
            top: 150,
            width: 150,
            height: 150,
            backgroundColor: C.red,
            scale: String(pop(0)),
            transformOrigin: "0% 100%",
          }}
        />
        {/* 章节号 */}
        <div
          style={{
            position: "absolute",
            left: 104,
            top: 268,
            fontFamily: LATIN,
            fontWeight: 800,
            fontSize: 470,
            lineHeight: 1,
            letterSpacing: "-0.04em",
            color: C.ink,
            ...rise(f, 3, 60),
          }}
        >
          03
        </div>
        {/* 蓝圆 */}
        <div
          style={{
            position: "absolute",
            left: 600,
            top: 700,
            width: 210,
            height: 210,
            borderRadius: "50%",
            backgroundColor: C.blue,
            scale: String(pop(9)),
          }}
        />
        {/* 黄三角 */}
        <svg
          width={150}
          height={130}
          style={{ position: "absolute", left: 1660, top: 132, rotate: `${(1 - pop(14)) * -90}deg`, scale: String(pop(14)) }}
        >
          <polygon points="75,0 150,130 0,130" fill={C.yellow} />
        </svg>
        {/* 分隔竖线 */}
        <div style={{ position: "absolute", left: 900, top: 150, width: 3, height: ruleH, backgroundColor: C.ink }} />

        <div style={{ position: "absolute", left: 980, top: 300, width: 820 }}>
          <div style={{ fontFamily: CJK, fontWeight: 500, fontSize: 30, color: C.ink, ...rise(f, 14, 20) }}>
            第三章
          </div>
          <div
            style={{
              fontFamily: CJK,
              fontWeight: 700,
              fontSize: 156,
              lineHeight: 1.15,
              color: C.ink,
              ...rise(f, 18),
            }}
          >
            工坊
          </div>
          <div
            style={{
              fontFamily: LATIN,
              fontWeight: 500,
              fontSize: 26,
              letterSpacing: "0.2em",
              color: "rgba(21, 21, 21, 0.6)",
              marginTop: 6,
              ...rise(f, 24, 20),
            }}
          >
            WERKSTATTFLÜGEL · DESSAU 1926
          </div>
          <div
            style={{
              marginTop: 70,
              paddingLeft: 26,
              borderLeft: `8px solid ${C.red}`,
              fontFamily: CJK,
              fontWeight: 500,
              fontSize: 54,
              lineHeight: 1.35,
              color: C.ink,
              ...rise(f, 34, 24),
            }}
          >
            玻璃拿掉，楼为什么还站着？
          </div>
        </div>
      </AbsoluteFill>
      {p > 0 && p < 1 ? (
        <div style={{ position: "absolute", left: bandLeft, top: 0, width: BAND, height: "100%", backgroundColor: C.red }} />
      ) : null}
    </AbsoluteFill>
  );
};
