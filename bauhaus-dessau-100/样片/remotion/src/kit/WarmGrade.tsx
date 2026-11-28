// 三维画面的“微暖 B 档”调色，也提供纸色底。
// 只包三维底片，不包平面图形层和老照片。
import type React from "react";
import { AbsoluteFill } from "remotion";
import { C, WARM_B } from "./tokens";

const FILTER_ID = "kit-warm-b";

export const WarmGrade: React.FC<{ readonly children: React.ReactNode }> = ({ children }) => {
  const m = `${WARM_B.r} 0 0 0 0  0 ${WARM_B.g} 0 0 0  0 0 ${WARM_B.b} 0 0  0 0 0 1 0`;
  return (
    <AbsoluteFill>
      <svg width={0} height={0} style={{ position: "absolute" }} aria-hidden>
        <filter id={FILTER_ID} colorInterpolationFilters="linearRGB">
          <feColorMatrix type="matrix" values={m} />
        </filter>
      </svg>
      <AbsoluteFill style={{ filter: `url(#${FILTER_ID})` }}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};

export const Paper: React.FC<{ readonly children?: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ backgroundColor: C.paper }}>{children}</AbsoluteFill>
);
