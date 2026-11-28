// 投稿封面（2026-11-27 第二版）：整幅一张图（现状照片或专门为封面渲染的模型图），上面一组字：
// “包豪斯校舍”“100 周年”“1926—2026”。不写引子，不写署名（署名在简介）。
// 字的颜色跟底图走：深色天空用纸色字，浅色天空用墨色字；“100”一律用红色。
// 每一版用 --props 传底图和排法，见 动画方案/脚本/make_covers.mjs。
import type React from "react";
import { AbsoluteFill, Img, staticFile, useVideoConfig } from "remotion";
import { C, TEXT, WEIGHT } from "../kit";

export type CoverProps = {
  readonly src: string; // public/ 下的底图
  readonly pos: string; // object-position，决定裁哪一块
  readonly zoom: number; // 底图放大倍数（以 pos 为中心）
  readonly corner: "tl" | "tr" | "bl" | "br"; // 字放在哪个角
  readonly tone: "ink" | "paper"; // 字的颜色
  readonly shade: number; // 字后面一层渐变暗角的强度（0 = 没有），让字在亮处也看得清
  readonly panel: "none" | "paper" | "night"; // 左边一条纯色竖板放字，照片放右边（楼整栋露出来）
  readonly pos43?: string; // 4:3 版的裁切位置（画面窄，楼要重新对准）；不填就用 pos
  readonly pos34?: string; // 3:4 竖版的裁切位置；不填就用 pos
};

export const coverDefaults: CoverProps = {
  src: "film/cover/photo-ecke2.jpg",
  pos: "50% 50%",
  zoom: 1,
  corner: "tl",
  tone: "ink",
  shade: 0,
  panel: "none",
};

const NIGHT = "#0d2160";
const PANEL_W = 850;
// 4:3（1440 宽）：竖板收窄、字整体缩小，给照片留 820 宽
const PANEL_W_43 = 620;
const TEXT_43 = 0.72;
// 3:4 竖版（1080×1440）：纯色板放在上面一条，照片在下面，字比横版大一点
// 板和照片天空的蓝不完全一样，接缝处加一小段渐变（不能太长，楼顶离接缝只有四五十像素）
const BAND_34 = 620;
const TEXT_34 = 1.05;
const SEAM_34 = 44;

// 一组字：包豪斯校舍 / 100 周年 / 1926—2026。big = 叠在整幅图上时用的大号，panel 里用小一号。
const Title: React.FC<{
  readonly color: string;
  readonly glow: string | null;
  readonly align: "flex-start" | "flex-end";
  readonly big: boolean;
  readonly s: number; // 整组字的缩放（4:3 版用）
}> = ({ color, glow, align, big, s }) => (
  <div
    style={{
      display: "flex",
      flexDirection: "column",
      alignItems: align,
      fontFamily: TEXT,
      color,
      textShadow: glow ? `0 0 18px ${glow}, 0 0 40px ${glow}` : undefined,
      lineHeight: 1,
    }}
  >
    <div
      style={{
        fontSize: (big ? 132 : 118) * s,
        fontWeight: WEIGHT.title,
        letterSpacing: 4 * s,
      }}
    >
      包豪斯校舍
    </div>
    <div
      style={{
        display: "flex",
        alignItems: "baseline",
        gap: 18 * s,
        marginTop: 10 * s,
      }}
    >
      <span
        style={{
          fontSize: (big ? 300 : 250) * s,
          fontWeight: WEIGHT.hero,
          color: C.red,
          letterSpacing: -6 * s,
        }}
      >
        100
      </span>
      <span style={{ fontSize: (big ? 132 : 112) * s, fontWeight: WEIGHT.title }}>
        周年
      </span>
    </div>
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: 20 * s,
        marginTop: 14 * s,
        fontSize: (big ? 64 : 58) * s,
        fontWeight: WEIGHT.title,
      }}
    >
      <div style={{ width: 34 * s, height: 34 * s, backgroundColor: C.red }} />
      1926—2026
    </div>
  </div>
);

export const Cover: React.FC<CoverProps> = ({
  src,
  pos,
  zoom,
  corner,
  tone,
  shade,
  panel,
  pos43,
  pos34,
}) => {
  const { width, height } = useVideoConfig();
  const tall = height > width; // 3:4 竖版
  const narrow = !tall && width < 1600; // 4:3 版
  const s = tall ? TEXT_34 : narrow ? TEXT_43 : 1;
  const crop = tall && pos34 ? pos34 : narrow && pos43 ? pos43 : pos;
  if (panel !== "none") {
    const panelW = narrow ? PANEL_W_43 : PANEL_W;
    const bg = panel === "night" ? NIGHT : C.paper;
    return (
      <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
        <div
          style={{
            position: "absolute",
            left: tall ? 0 : panelW,
            top: tall ? BAND_34 : 0,
            right: 0,
            bottom: 0,
            overflow: "hidden",
          }}
        >
          <Img
            src={staticFile(src)}
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              objectFit: "cover",
              objectPosition: crop,
              scale: zoom,
              transformOrigin: crop,
            }}
          />
          {tall ? (
            <div
              style={{
                position: "absolute",
                left: 0,
                right: 0,
                top: 0,
                height: SEAM_34,
                background: `linear-gradient(${bg}, ${bg}00)`,
              }}
            />
          ) : null}
        </div>
        <div
          style={{
            position: "absolute",
            left: tall ? 84 : narrow ? 66 : 96,
            top: 0,
            bottom: tall ? 1440 - BAND_34 : 0,
            display: "flex",
            alignItems: "center",
          }}
        >
          <Title
            color={panel === "night" ? C.paper : C.ink}
            glow={null}
            align="flex-start"
            big={false}
            s={s}
          />
        </div>
      </AbsoluteFill>
    );
  }
  const ink = tone === "ink" ? C.ink : C.paper;
  const right = corner === "tr" || corner === "br";
  const bottom = corner === "bl" || corner === "br";
  const glow =
    tone === "ink" ? "rgba(239,235,225,0.55)" : "rgba(10,14,30,0.45)";
  const shadeColor = tone === "ink" ? "239,235,225" : "8,12,28";
  return (
    <AbsoluteFill style={{ backgroundColor: C.paper, overflow: "hidden" }}>
      <Img
        src={staticFile(src)}
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          objectFit: "cover",
          objectPosition: crop,
          scale: zoom,
          transformOrigin: crop,
        }}
      />
      {shade > 0 ? (
        <AbsoluteFill
          style={{
            background: `radial-gradient(ellipse 70% 75% at ${right ? "100%" : "0%"} ${bottom ? "100%" : "0%"}, rgba(${shadeColor},${shade}) 0%, rgba(${shadeColor},0) 70%)`,
          }}
        />
      ) : null}
      <div
        style={{
          position: "absolute",
          [right ? "right" : "left"]: 100 * s,
          [bottom ? "bottom" : "top"]: (bottom ? 90 : 80) * s,
        }}
      >
        <Title
          color={ink}
          glow={glow}
          align={right ? "flex-end" : "flex-start"}
          big
          s={s}
        />
      </div>
    </AbsoluteFill>
  );
};
