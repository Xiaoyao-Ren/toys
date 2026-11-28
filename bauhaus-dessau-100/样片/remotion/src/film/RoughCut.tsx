// 全片粗剪（动态分镜）：预演画面 + 旁白 + 字幕 + 粗摆的画面字。只用来确认节奏和机位，不是成片。
// 数据来自 data/film.json（动画方案/脚本/make_rough.py 生成）。改了配音、时间表或预演后，先重跑那个脚本。
// 顶上一条黑色信息栏只在粗剪里有：镜头号、镜头内时间、全片时间、占位提醒。
import type React from "react";
import {
  AbsoluteFill,
  Html5Audio,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { C, Paper, Subtitle, TEXT, W } from "../kit";
import { NOTES, OVERLAYS } from "./overlays";
import { Previs, film, type Shot } from "./parts";

export const ROUGH_FRAMES = film.total;

const clock = (frames: number, fps: number): string => {
  const s = Math.floor(frames / fps);
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
};

// 一个镜头：纸底，三维镜头垫预演帧，再叠这个镜头的平面层。
const ShotLayer: React.FC<{ readonly shot: Shot }> = ({ shot }) => {
  const Overlay = OVERLAYS[shot.id];
  return (
    <Paper>
      {shot.mode.includes("3D") ? <Previs shot={shot} /> : null}
      {Overlay ? <Overlay shot={shot} /> : null}
    </Paper>
  );
};

// 字幕：按全片帧号找当前这一条，硬切。
const SubtitleTrack: React.FC = () => {
  const frame = useCurrentFrame();
  const cue = film.cues.find((c) => frame >= c.from && frame < c.to);
  return cue ? <Subtitle text={cue.text} plate /> : null;
};

// 顶栏：粗剪专用的信息条。
const InfoBar: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const shot =
    film.shots.find((s) => frame >= s.from && frame < s.from + s.frames) ??
    film.shots[film.shots.length - 1];
  const inShot = ((frame - shot.from) / fps).toFixed(1);
  const length = (shot.frames / fps).toFixed(1);
  const note = NOTES[shot.id];
  const noPrevis = shot.mode.includes("3D") && shot.plates.length === 0;
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        width: W,
        height: 44,
        boxSizing: "border-box",
        padding: "0 24px",
        display: "flex",
        alignItems: "center",
        gap: 28,
        backgroundColor: C.ink,
        color: C.paper,
        fontFamily: TEXT,
        fontSize: 25,
        fontWeight: 500,
        whiteSpace: "nowrap",
        fontVariantNumeric: "tabular-nums",
      }}
    >
      <span style={{ color: C.yellow }}>粗剪 v2</span>
      <span>
        {shot.id} · {shot.title}
      </span>
      <span>{shot.mode}</span>
      <span>
        镜头 {inShot} / {length} 秒
      </span>
      <span>
        全片 {clock(frame, fps)} / {clock(film.total, fps)}
      </span>
      {shot.mode.includes("3D") && !noPrevis ? (
        <span>预演每秒 4 张</span>
      ) : null}
      {note || noPrevis ? (
        <span style={{ marginLeft: "auto", color: C.yellow }}>
          占位：{noPrevis ? "三维预演还没出" : note}
        </span>
      ) : null}
    </div>
  );
};

export const RoughCut: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: C.paper }}>
      {/* 40 个镜头由 film.json 的时间表统一排布，所以用循环；要单独调某个镜头，改 overlays.tsx 里它的组件。 */}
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
      <InfoBar />
      <Html5Audio name="旁白" src={staticFile("film/vo_mix.wav")} />
    </AbsoluteFill>
  );
};
