// 全片精剪：三维镜头换成正式渲染的逐帧画面（Cycles，加“微暖 B 档”调色），字幕去掉纸色底块，没有粗剪的信息栏。
// 数据和粗剪一样来自 data/film.json（动画方案/脚本/make_rough.py 生成）：
// 每个三维镜头的 renders 是各层底片的起止帧，render_anchors 是正式渲染算的逐帧标注锚点。
// 帧文件不复制进工程，public/film/renders 是指向 三维渲染/renders 的链接。
// 平面层（画面字、标注、占位）和粗剪共用 overlays.tsx，还没做的占位镜头这里照样显示占位框。
import type React from "react";
import { useState } from "react";
import {
  AbsoluteFill,
  Html5Audio,
  Img,
  Sequence,
  getRemotionEnvironment,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { C, CLAMP, H, Paper, Subtitle, W, WarmGrade } from "../kit";
import { OVERLAYS } from "./overlays";
import { Slate, film, type Shot } from "./parts";

export const FILM_FRAMES = film.total;

const pad = (n: number) => String(n).padStart(4, "0");

// 一层底片的一帧。Studio 里缺帧（还在渲染）就空着；导出时缺帧直接报错，免得漏帧。
const Frame: React.FC<{ readonly src: string; readonly opacity: number }> = ({
  src,
  opacity,
}) => {
  const [missing, setMissing] = useState<string | null>(null);
  const isStudio = getRemotionEnvironment().isStudio;
  if (missing === src) return null;
  return (
    <Img
      src={src}
      style={{ position: "absolute", width: W, height: H, opacity }}
      onImageError={isStudio ? () => setMissing(src) : undefined}
      maxRetries={isStudio ? 0 : 2}
    />
  );
};

// 三维镜头的底：正式渲染帧。多层底片按各自的帧范围叠化，叠化区间就是前后两层重叠的那几帧；
// 最后一层在止帧之后停在止帧。
const Render: React.FC<{ readonly shot: Shot }> = ({ shot }) => {
  const fr = Math.max(0, useCurrentFrame()) + 1; // Blender 的帧号从 1 开始
  if (shot.renders.length === 0) {
    return (
      <Slate kind="正式渲染还没出" title={shot.title} text={shot.picture} />
    );
  }
  return (
    <WarmGrade>
      {shot.renders.map((p, i) => {
        const prev = shot.renders[i - 1];
        const next = shot.renders[i + 1];
        if (fr < p.lo || (next && fr > p.hi)) return null;
        const n = Math.min(p.hi, Math.max(p.lo, fr));
        return (
          <Frame
            key={p.tag}
            src={staticFile(`film/renders/${p.tag}/${pad(n)}.png`)}
            opacity={
              prev && prev.hi > p.lo
                ? interpolate(fr, [p.lo, prev.hi], [0, 1], CLAMP)
                : 1
            }
          />
        );
      })}
    </WarmGrade>
  );
};

// 一个镜头：纸底，三维镜头垫正式渲染帧，再叠平面层。标注锚点换成正式渲染算的逐帧锚点。
const ShotLayer: React.FC<{ readonly shot: Shot }> = ({ shot }) => {
  const Overlay = OVERLAYS[shot.id];
  const final: Shot = shot.render_anchors
    ? { ...shot, anchors: shot.render_anchors }
    : shot;
  return (
    <Paper>
      {shot.mode.includes("3D") ? <Render shot={shot} /> : null}
      {Overlay ? <Overlay shot={final} /> : null}
    </Paper>
  );
};

// 字幕：按全片帧号找当前这一条，硬切；成片不垫纸色底块。
const SubtitleTrack: React.FC = () => {
  const frame = useCurrentFrame();
  const cue = film.cues.find((c) => frame >= c.from && frame < c.to);
  return cue ? <Subtitle text={cue.text} plate={false} /> : null;
};

export const Film: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: C.paper }}>
      {/* 镜头由 film.json 的时间表统一排布，所以用循环；要单独调某个镜头，改 overlays.tsx 里它的组件。 */}
      {film.shots.map((shot) => (
        <Sequence
          key={shot.id}
          name={`${shot.id} ${shot.title}`}
          from={shot.from}
          durationInFrames={shot.frames}
          premountFor={fps}
        >
          <ShotLayer shot={shot} />
        </Sequence>
      ))}
      <SubtitleTrack />
      <Html5Audio name="旁白" src={staticFile("film/vo_mix.wav")} />
      {/* 配乐已按旁白压低（动画方案/脚本/make_music.py），这里原样放 */}
      <Html5Audio name="配乐" src={staticFile("film/music.wav")} />
    </AbsoluteFill>
  );
};
