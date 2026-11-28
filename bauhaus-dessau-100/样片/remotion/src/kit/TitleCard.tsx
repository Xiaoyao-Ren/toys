// 片名卡（S00c）：一个做大的红方被画面左上角裁掉，特大字的“19 / 26”分两行压在方里；右侧是片名、外文小字和副标题。
// 成片不出章节卡（2026-11-09 决定），特大字号只用在这里这类个别大数字上。
// wipeAt > 0 时，从那一刻起一条墨色竖条从左到右擦除，露出下层画面。
import type React from "react";
import {
  AbsoluteFill,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
  type InteractivitySchema,
} from "remotion";
import { C, CLAMP, EASE_IN_OUT, EASE_OUT, SIZE, TEXT, WEIGHT } from "./tokens";

type TitleCardProps = {
  readonly big: string; // 方里的大字，\n 换行
  readonly title: string;
  readonly sub: string;
  readonly tagline: string;
  readonly wipeAt: number;
};

const BAND = 56;
const COL_X = 1100;
// 大字每个字格的宽度（按字号的比例）。
const DIGIT = "0.6em";

const TitleCardInner: React.FC<TitleCardProps> = ({ big, title, sub, tagline, wipeAt }) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();

  const wipe =
    wipeAt > 0
      ? interpolate(frame, [wipeAt * fps, wipeAt * fps + 0.8 * fps], [0, 1], { ...CLAMP, easing: EASE_IN_OUT })
      : 0;
  const bandLeft = wipe * (width + BAND) - BAND;

  return (
    <>
      <AbsoluteFill style={{ backgroundColor: C.paper, clipPath: `inset(0 0 0 ${Math.max(0, bandLeft + BAND)}px)` }}>
        <div
          style={{
            position: "absolute",
            left: -160,
            top: -120,
            width: 1000,
            height: 1000,
            backgroundColor: C.red,
            translate: interpolate(frame, [0, 0.75 * fps], ["-320px -320px", "0px 0px"], { ...CLAMP, easing: EASE_OUT }),
          }}
        />
        <div
          style={{
            position: "absolute",
            left: 70,
            top: 40,
            fontFamily: TEXT,
            fontWeight: WEIGHT.hero,
            fontSize: SIZE.hero,
            lineHeight: 0.84,
            color: C.paper,
            opacity: interpolate(frame, [0.3 * fps, 0.8 * fps], [0, 1], CLAMP),
            translate: interpolate(frame, [0.3 * fps, 0.9 * fps], ["0px 60px", "0px 0px"], { ...CLAMP, easing: EASE_OUT }),
          }}
        >
          {/* 每个字放进等宽的格子、居中，上下两行的数字才能一列列对齐（“1”比别的数字窄，直接排会往右缩）。 */}
          {big.split("\n").map((line) => (
            <div key={line}>
              {[...line].map((ch, i) => (
                <span key={i} style={{ display: "inline-block", width: DIGIT, textAlign: "center" }}>
                  {ch}
                </span>
              ))}
            </div>
          ))}
        </div>

        <div style={{ position: "absolute", left: COL_X, top: 340, width: 1920 - COL_X - 120 }}>
          <div
            style={{
              fontFamily: TEXT,
              fontWeight: WEIGHT.title,
              fontSize: SIZE.title,
              lineHeight: 1.15,
              color: C.ink,
              opacity: interpolate(frame, [0.6 * fps, 1.1 * fps], [0, 1], CLAMP),
              translate: interpolate(frame, [0.6 * fps, 1.2 * fps], ["0px 40px", "0px 0px"], { ...CLAMP, easing: EASE_OUT }),
            }}
          >
            {title}
          </div>
          <div
            style={{
              marginTop: 12,
              fontFamily: TEXT,
              fontWeight: WEIGHT.plain,
              fontSize: SIZE.note,
              color: C.ink,
              opacity: interpolate(frame, [0.8 * fps, 1.2 * fps], [0, 1], CLAMP),
            }}
          >
            {sub}
          </div>
          <div
            style={{
              marginTop: 72,
              width: interpolate(frame, [1.0 * fps, 1.5 * fps], [0, 96], { ...CLAMP, easing: EASE_OUT }),
              height: 10,
              backgroundColor: C.ink,
            }}
          />
          <div
            style={{
              marginTop: 28,
              fontFamily: TEXT,
              fontWeight: WEIGHT.sub,
              fontSize: SIZE.sub,
              lineHeight: 1.35,
              color: C.ink,
              whiteSpace: "pre-line",
              textWrap: "balance",
              opacity: interpolate(frame, [1.2 * fps, 1.7 * fps], [0, 1], CLAMP),
              translate: interpolate(frame, [1.2 * fps, 1.8 * fps], ["0px 24px", "0px 0px"], { ...CLAMP, easing: EASE_OUT }),
            }}
          >
            {tagline}
          </div>
        </div>
      </AbsoluteFill>
      {wipe > 0 && wipe < 1 ? (
        <div style={{ position: "absolute", left: bandLeft, top: 0, width: BAND, height: "100%", backgroundColor: C.ink }} />
      ) : null}
    </>
  );
};

export const TitleCard = Interactive.create({
  Component: TitleCardInner,
  componentName: "TitleCard",
  schema: {
    big: { type: "string", default: "19\n26", description: "方里的大字（\\n 换行）" },
    title: { type: "string", default: "包豪斯校舍", description: "片名" },
    sub: { type: "string", default: "bauhaus dessau", description: "外文小字（默认小写）" },
    tagline: { type: "string", default: "拆开看它好在哪里", description: "副标题" },
    wipeAt: { type: "number", default: 0, min: 0, step: 0.1, hiddenFromList: false, description: "擦除开始（秒，0 为不擦）" },
  } as const satisfies InteractivitySchema,
  layout: "absolute-fill",
});
