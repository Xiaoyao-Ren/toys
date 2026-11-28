// 粗剪里每个镜头的平面层：画面字、标注、老照片。一个镜头一个小组件，按镜头号查表。
// 文字取自分镜脚本的“画面文字”一栏；出现时刻用 at(镜头, 旁白里的几个字) 对到旁白上。
// 位置都是粗摆的；明信片和法古斯照片已换成原图（2026-11-25），标注还要描准。
import type React from "react";
import { useVideoConfig } from "remotion";
import {
  C,
  KeyLine,
  Label,
  PhotoPlate,
  Place,
  QuoteCard,
  Timeline,
  TitleCard,
} from "../kit";
import {
  BearingWall,
  BridgeTraffic,
  CrowdPress,
  Dispersal,
  FagusWorkshop,
  HeatSection,
  LightPath,
  PhotoCard,
  SpaceTypes,
} from "./graphics";
import {
  Band,
  BigNumber,
  Chip,
  FullPhoto,
  Thumb,
  Veil,
  Wall,
  at,
  film,
  photo,
  useAnchor,
  type Shot,
} from "./parts";

type Over = React.FC<{ readonly shot: Shot }>;

// 画面里不写来源和许可小字（2026-11-26 用户要求，署名全部放在简介里，见 资料与许可清单.md）。
const CREDIT = "";

// 一张照片铺满画面中间（H0a、H0c、H0e 共用的摆法）。
const BIG = { x: 390, y: 70, w: 1140 };

// ── 开场 ────────────────────────────────────────────────
const S00a: Over = () => {
  const { fps } = useVideoConfig();
  const gone = at("S00a", "放进今天的城市里") - 6;
  const cards = [
    { pic: "today-wall-2019", part: "白墙", author: "Michael Deutsch" },
    { pic: "today-roof-2020", part: "平屋顶", author: "Gunnar Klack" },
    { pic: "today-glass-2019", part: "一大面玻璃", author: "Leojng" },
  ];
  return (
    <>
      <Place name="地点" premountFor={fps} title="1926 · 德绍" sub="dessau" />
      {cards.map((c, i) => (
        <PhotoCard
          key={c.pic}
          src={photo(c.pic).src}
          x={1500}
          y={60 + i * 292}
          w={300}
          start={at("S00a", c.part) - 4}
          end={gone}
          author=""
          license=""
        />
      ))}
    </>
  );
};

const S00b: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <QuoteCard
        name="引文卡"
        from={at("S00b", "1938年")}
        durationInFrames={at("S00b", "这么普通的样子") - at("S00b", "1938年")}
        premountFor={fps}
        quote={"“二十年代\n建筑上\n最重要的一座”"}
        who={"—— 阿尔弗雷德·巴尔\n纽约现代艺术博物馆，1938"}
        x={840}
        y={110}
        cardW={960}
      />
      <Veil
        name="垫纸"
        from={at("S00b", "这么普通的样子")}
        premountFor={fps}
        strength={0.7}
      />
      <KeyLine
        name="重点句"
        from={at("S00b", "这么普通的样子")}
        premountFor={fps}
        text="这么普通的样子，凭什么？"
        x={120}
        y={420}
        size={136}
      />
    </>
  );
};

const S00c: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <TitleCard
      name="片名卡"
      premountFor={fps}
      big={"19\n26"}
      title="包豪斯校舍"
      sub="bauhaus dessau"
      tagline="拆开看它好在哪里"
      wipeAt={4}
    />
  );
};

// ── 老学校（只用照片）───────────────────────────────────
const H0a: Over = () => {
  const { fps } = useVideoConfig();
  const p = photo("pirna-1905");
  return (
    <PhotoPlate
      name="明信片"
      premountFor={fps}
      src={p.src}
      imgW={p.w}
      imgH={p.h}
      x={BIG.x}
      y={BIG.y}
      w={BIG.w}
      h={0}
      zoomFrom={1}
      zoomTo={1.06}
      focusX={0.5}
      focusY={0.5}
      moveSec={7}
      caption="皮尔纳实科中学 · 1905"
      credit={CREDIT}
      regions={[]}
    />
  );
};

const H0b: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <Wall
      name="明信片墙"
      premountFor={fps}
      everyFrames={10}
      credit={CREDIT}
      pics={[
        "pirna-1905",
        "wurzen-1903",
        "freiberg-1903",
        "bischofswerda-1903",
        "wittenberg-1911",
        "hartha-1913",
        "plauen-1905",
        "meissen-1907",
        "marienberg-1910",
      ]}
    />
  );
};

// H0c 在明信片上描的线（原图 1470×959 的像素坐标，对着照片目测）：
// 红 = 中轴线、中间突出的一段、正门；黄 = 窗套、檐口、山墙装饰；蓝 = 坡屋顶。
const pirnaRegions = (fps: number) => {
  const sec = (part: string, d = 0) => (at("H0c", part) + d) / fps;
  const poly = (pts: string, color: string, t: number, op = 0.55) => ({
    points: pts,
    color: hexA(color, op),
    at: t,
  });
  return [
    {
      points: "1131,95 1139,95 1139,775 1131,775",
      color: C.red,
      at: sec("左右对称"),
    },
    ...frameRegion([1000, 225, 1226, 772], 7, C.red, sec("中间突出一段")),
    ...frameRegion([1116, 628, 1172, 768], 6, C.red, sec("大门开在正中")),
    poly("625,440 795,440 795,552 625,552", C.yellow, sec("窗套")),
    poly("598,204 804,256 804,274 598,222", C.yellow, sec("檐口")),
    poly(
      "684,272 690,168 718,118 748,168 766,272",
      C.yellow,
      sec("山墙上都有装饰"),
    ),
    poly(
      "395,242 600,95 692,182 692,218 600,226 440,282",
      C.blue,
      sec("顶上"),
      0.45,
    ),
    poly(
      "800,266 1000,196 1100,214 1010,290 900,302 850,322",
      C.blue,
      sec("顶上", 6),
      0.45,
    ),
  ];
};

// 颜色加不透明度（PhotoPlate 的 regions 用正片叠底，半透明的色块像透明水彩，照片的线条透得出来）。
const hexA = (hex: string, a: number) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};

const H0c: Over = () => {
  const { fps } = useVideoConfig();
  const p = photo("pirna-1905");
  return (
    <>
      <PhotoPlate
        name="明信片"
        premountFor={fps}
        src={p.src}
        imgW={p.w}
        imgH={p.h}
        x={BIG.x}
        y={BIG.y}
        w={BIG.w}
        h={0}
        zoomFrom={1.06}
        zoomTo={1.22}
        focusX={0.5}
        focusY={0.55}
        moveSec={18}
        caption="皮尔纳实科中学 · 1905"
        credit={CREDIT}
        regions={pirnaRegions(fps)}
      />
      <Chip
        name="中轴线 · 对称"
        from={at("H0c", "左右对称")}
        premountFor={fps}
        text="中轴线 · 对称"
        shape="square"
        x={120}
        y={200}
      />
      <Chip
        name="中间突出"
        from={at("H0c", "中间突出一段")}
        premountFor={fps}
        text="中间突出"
        shape="square"
        x={120}
        y={272}
      />
      <Chip
        name="正门"
        from={at("H0c", "大门开在正中")}
        premountFor={fps}
        text="正门"
        shape="square"
        x={120}
        y={344}
      />
      <Chip
        name="装饰"
        from={at("H0c", "窗套")}
        premountFor={fps}
        text="装饰"
        shape="triangle"
        x={1560}
        y={200}
      />
      <Chip
        name="坡屋顶"
        from={at("H0c", "顶上")}
        premountFor={fps}
        text="坡屋顶"
        shape="circle"
        x={1560}
        y={272}
      />
      <Veil
        name="垫纸"
        from={at("H0c", "是高高的坡屋顶", 0.5)}
        premountFor={fps}
        strength={0.85}
      />
      <KeyLine
        name="重点句"
        from={at("H0c", "是高高的坡屋顶", 0.5)}
        premountFor={fps}
        text="先有一张体面的正面。"
        x={120}
        y={400}
        size={136}
      />
    </>
  );
};

// 普劳恩平面图（2400 像素宽）在画面上的位置。色块和标注点是目测的，正式镜头要逐间描准。
const PLAN = { x: 120, y: 110, w: 1280, k: 1280 / 2400 };
const onPlan = (ix: number, iy: number) =>
  [PLAN.x + ix * PLAN.k, PLAN.y + iy * PLAN.k] as const;

const H0d: Over = () => {
  const { fps } = useVideoConfig();
  const plan = photo("plauen-plan-1897");
  const upper = photo("plauen-upper-1897");
  const attic = photo("plauen-attic-1897");
  const [c1x, c1y] = onPlan(470, 866);
  const [c2x, c2y] = onPlan(1700, 772);
  const [c3x, c3y] = onPlan(346, 260);
  const tRoom = at("H0d", "教室") / fps;
  const tDining = at("H0d", "餐厅") / fps;
  const tCorridor = at("H0d", "沿着走廊排开") / fps;
  return (
    <>
      <PhotoPlate
        name="平面图"
        premountFor={fps}
        src={plan.src}
        imgW={plan.w}
        imgH={plan.h}
        x={PLAN.x}
        y={PLAN.y}
        w={PLAN.w}
        h={720}
        zoomFrom={1}
        zoomTo={1}
        focusX={0.5}
        focusY={0.29}
        moveSec={1}
        caption="普劳恩王家师范学校（德累斯顿，今文理中学）· 底层平面 · 1897"
        credit=""
        regions={[
          {
            points: "320,756 1040,756 1040,810 320,810",
            color: C.yellow,
            at: tCorridor,
          },
          {
            points: "1380,742 2020,742 2020,800 1380,800",
            color: C.yellow,
            at: tCorridor,
          },
          {
            points: "310,360 384,360 384,920 310,920",
            color: C.yellow,
            at: tCorridor,
          },
          {
            points: "2016,220 2090,220 2090,910 2016,910",
            color: C.yellow,
            at: tCorridor,
          },
          {
            points: "392,822 778,822 778,908 392,908",
            color: C.blue,
            at: tRoom,
          },
          {
            points: "1434,810 2016,810 2016,900 1434,900",
            color: C.blue,
            at: tRoom,
          },
          {
            points: "164,824 310,824 310,990 164,990",
            color: C.blue,
            at: tRoom,
          },
          {
            points: "2100,140 2254,140 2254,720 2100,720",
            color: C.blue,
            at: tRoom,
          },
          {
            points: "156,170 536,170 536,350 156,350",
            color: C.blue,
            at: tDining,
          },
        ]}
      />
      <Thumb
        name="明信片"
        from={8}
        durationInFrames={at("H0d", "礼堂") - 8}
        premountFor={fps}
        pic="plauen-1905"
        x={1440}
        y={110}
        w={360}
        caption="同一所学校 · 1905"
      />
      <Chip
        name="承重墙"
        from={at("H0d", "是厚厚的承重墙")}
        premountFor={fps}
        text="黑色粗线 = 承重墙"
        shape="square"
        x={1440}
        y={420}
      />
      <Label
        name="教室"
        from={at("H0d", "教室")}
        premountFor={fps}
        index="01"
        text="教室"
        ax={c1x}
        ay={c1y}
        by={PLAN.y + 1080 * PLAN.k}
        dx={60}
      />
      <Label
        name="餐厅"
        from={at("H0d", "餐厅")}
        premountFor={fps}
        index="02"
        text="餐厅"
        ax={c3x}
        ay={c3y}
        by={PLAN.y + 440 * PLAN.k}
        dx={220}
      />
      <PhotoPlate
        name="楼上平面"
        from={at("H0d", "礼堂")}
        premountFor={fps}
        src={upper.src}
        imgW={upper.w}
        imgH={upper.h}
        x={1440}
        y={110}
        w={360}
        h={0}
        zoomFrom={1}
        zoomTo={1}
        focusX={0.5}
        focusY={0.5}
        moveSec={1}
        caption="楼上 · 礼堂"
        credit=""
        regions={[
          {
            points: "1250,1050 1820,1050 1820,1290 1250,1290",
            color: C.blue,
            at: 0.25,
          },
        ]}
      />
      <PhotoPlate
        name="阁楼平面"
        from={at("H0d", "宿舍")}
        premountFor={fps}
        src={attic.src}
        imgW={attic.w}
        imgH={attic.h}
        x={1440}
        y={500}
        w={190}
        h={0}
        zoomFrom={1}
        zoomTo={1}
        focusX={0.5}
        focusY={0.5}
        moveSec={1}
        caption="阁楼 · 宿舍"
        credit=""
        regions={[
          { points: "145,93 315,93 315,590 145,590", color: C.blue, at: 0.25 },
          {
            points: "145,863 315,863 315,1338 145,1338",
            color: C.blue,
            at: 0.25,
          },
        ]}
      />
      <Label
        name="走廊"
        from={at("H0d", "沿着走廊排开")}
        premountFor={fps}
        index="03"
        text="走廊"
        ax={c2x}
        ay={c2y}
        by={PLAN.y + 500 * PLAN.k}
        dx={-50}
      />
    </>
  );
};

const H0e: Over = () => {
  const { fps } = useVideoConfig();
  const p = photo("hartha-1913");
  return (
    <PhotoPlate
      name="明信片"
      premountFor={fps}
      src={p.src}
      imgW={p.w}
      imgH={p.h}
      x={BIG.x}
      y={BIG.y}
      w={BIG.w}
      h={0}
      zoomFrom={1}
      zoomTo={1.12}
      focusX={0.5}
      focusY={0.5}
      moveSec={11}
      caption="哈尔塔 · 1913"
      credit={CREDIT}
      regions={[]}
    />
  );
};

// 法古斯工厂照片里的玻璃转角（原图 3155×2375 的像素坐标）：左、上、右、下。
const FAGUS_CORNER = [825, 900, 1120, 1738] as const;

// 红框：四条细长的色块拼成一个空心框（PhotoPlate 的 regions 只能画实心多边形）。
const frameRegion = (
  box: readonly [number, number, number, number],
  t: number,
  color: string,
  atSec: number,
) => {
  const [l, top, r, b] = box;
  const rect = (x0: number, y0: number, x1: number, y1: number) => ({
    points: `${x0},${y0} ${x1},${y0} ${x1},${y1} ${x0},${y1}`,
    color,
    at: atSec,
  });
  return [
    rect(l, top, r, top + t),
    rect(l, b - t, r, b),
    rect(l, top, l + t, b),
    rect(r - t, top, r, b),
  ];
};

const H0f: Over = () => {
  const { fps } = useVideoConfig();
  const cut = at("H0f", "明信片里1913年的新学校");
  const fagus = photo("fagus-1912");
  const a = photo("kamenz-1911");
  const b = photo("radeberg-1913");
  return (
    <>
      <PhotoPlate
        name="法古斯工厂照片"
        durationInFrames={cut}
        premountFor={fps}
        src={fagus.src}
        imgW={fagus.w}
        imgH={fagus.h}
        x={120}
        y={100}
        w={1000}
        h={0}
        zoomFrom={1}
        zoomTo={1.1}
        focusX={0.31}
        focusY={0.55}
        moveSec={cut / fps}
        caption="法古斯工厂 · 约 1912"
        credit=""
        regions={frameRegion(
          FAGUS_CORNER,
          22,
          C.red,
          (at("H0f", "转角已是整片玻璃") - 4) / fps,
        )}
      />
      <Chip
        name="法古斯工厂"
        from={at("H0f", "格罗皮乌斯1911年的法古斯工厂")}
        durationInFrames={cut - at("H0f", "格罗皮乌斯1911年的法古斯工厂")}
        premountFor={fps}
        text="法古斯工厂，1911 年起建"
        x={1280}
        y={700}
      />
      <PhotoPlate
        name="卡门茨"
        from={cut}
        premountFor={fps}
        src={a.src}
        imgW={a.w}
        imgH={a.h}
        x={120}
        y={170}
        w={810}
        h={0}
        zoomFrom={1}
        zoomTo={1.05}
        focusX={0.5}
        focusY={0.4}
        moveSec={8}
        caption={a.caption}
        credit=""
        regions={[]}
      />
      <PhotoPlate
        name="拉德贝格"
        from={cut}
        premountFor={fps}
        src={b.src}
        imgW={b.w}
        imgH={b.h}
        x={990}
        y={170}
        w={810}
        h={0}
        zoomFrom={1}
        zoomTo={1.05}
        focusX={0.5}
        focusY={0.4}
        moveSec={8}
        caption={b.caption}
        credit={CREDIT}
        regions={[]}
      />
      <Chip
        name="坡屋顶"
        from={at("H0f", "却仍是坡屋顶")}
        premountFor={fps}
        text="坡屋顶 · 厚墙 · 窗洞"
        shape="circle"
        x={120}
        y={96}
      />
    </>
  );
};

const H0g: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <Thumb
        name="明信片"
        premountFor={fps}
        pic="plauen-1905"
        x={1500}
        y={130}
        w={300}
        caption="普劳恩 · 1905"
      />
      <Thumb
        name="平面图"
        premountFor={fps}
        pic="plauen-plan-1897"
        x={1500}
        y={400}
        w={300}
        caption="平面图 · 1897"
      />
    </>
  );
};

// ── 一、体块 ────────────────────────────────────────────
const S01b: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <Thumb
      name="对照小图"
      from={at("S01b", "它没有一个对着大街的正面")}
      premountFor={fps}
      pic="pirna-1905"
      x={120}
      y={620}
      w={340}
      caption="老学校：一张正面"
    />
  );
};

const S01c: Over = ({ shot }) => {
  const { fps } = useVideoConfig();
  const [ax1, ay1] = useAnchor(shot, "workshop", [620, 560]);
  const [ax2, ay2] = useAnchor(shot, "technical_school", [1200, 420]);
  const [ax3, ay3] = useAnchor(shot, "administration_bridge", [960, 500]);
  const [ax4, ay4] = useAnchor(shot, "festive_area", [900, 640]);
  const [ax5, ay5] = useAnchor(shot, "studio_house", [1250, 700]);
  return (
    <>
      <Label
        name="工坊"
        from={at("S01c", "工坊")}
        premountFor={fps}
        index="01"
        text="工坊"
        ax={ax1}
        ay={ay1}
        by={S01C_BY[0]}
        dx={S01C_DX[0]}
      />
      <Label
        name="市立职业学校"
        from={at("S01c", "市立职业学校")}
        premountFor={fps}
        index="02"
        text="市立职业学校"
        ax={ax2}
        ay={ay2}
        by={S01C_BY[1]}
        dx={S01C_DX[1]}
      />
      <Label
        name="连桥"
        from={at("S01c", "连桥")}
        premountFor={fps}
        index="03"
        text="连桥"
        ax={ax3}
        ay={ay3}
        by={S01C_BY[2]}
        dx={S01C_DX[2]}
      />
      <Label
        name="礼堂 · 舞台 · 食堂"
        from={at("S01c", "礼堂")}
        premountFor={fps}
        index="04"
        text="礼堂 · 舞台 · 食堂"
        ax={ax4}
        ay={ay4}
        by={S01C_BY[3]}
        dx={S01C_DX[3]}
      />
      <Label
        name="工作室宿舍"
        from={at("S01c", "还有工作室宿舍")}
        premountFor={fps}
        index="05"
        text="工作室宿舍"
        ax={ax5}
        ay={ay5}
        by={S01C_BY[4]}
        dx={S01C_DX[4]}
      />
    </>
  );
};
// S01c 五条标注的高度和引线方向（负数向左）。按预演帧里五个体块的实际位置摆的：
// 工坊、礼堂在右上，连桥、宿舍在左上，职业学校在左下，引线互不交叉。
const S01C_BY = [200, 540, 300, 120, 110] as const;
const S01C_DX = [60, -190, -140, 60, -160] as const;

const S01d: Over = () => {
  const { fps } = useVideoConfig();
  const tKey = at("S01d", "里面不同");
  const tOld = at("S01d", "老学校习惯");
  return (
    <>
      <SpaceTypes
        tOpen={at("S01d", "工坊要开敞")}
        tRepeat={at("S01d", "教室要整齐重复")}
        tUnit={at("S01d", "宿舍要一间间小单元")}
      />
      <Chip
        name="开敞"
        from={at("S01d", "工坊要开敞")}
        premountFor={fps}
        text="开敞"
        shape="square"
        x={120}
        y={140}
      />
      <Chip
        name="重复"
        from={at("S01d", "教室要整齐重复")}
        premountFor={fps}
        text="重复"
        shape="triangle"
        x={120}
        y={212}
      />
      <Chip
        name="单元"
        from={at("S01d", "宿舍要一间间小单元")}
        premountFor={fps}
        text="单元"
        shape="circle"
        x={120}
        y={284}
      />
      <Thumb
        name="对照小图"
        from={tOld}
        durationInFrames={tKey - tOld}
        premountFor={fps}
        pic="plauen-plan-1897"
        x={120}
        y={520}
        w={440}
        caption="老学校：一个对称的外壳"
      />
      <Veil name="垫纸" from={tKey} premountFor={fps} strength={0.7} />
      <KeyLine
        name="重点句"
        from={tKey}
        premountFor={fps}
        text={"里面不同，\n外面也就不同。"}
        x={120}
        y={440}
        size={136}
      />
    </>
  );
};

// ── 二、连桥 ────────────────────────────────────────────
// S02c：v3 起不打“剖切示意”标签，没有平面层。
const S02e: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <BridgeTraffic tRoad={at("S02e", "分开")} tLink={at("S02e", "连接")} />
      <Veil
        name="垫纸"
        from={at("S02e", "连接本身")}
        premountFor={fps}
        strength={0.7}
      />
      <KeyLine
        name="重点句"
        from={at("S02e", "连接本身")}
        premountFor={fps}
        text={"连接本身，\n也成了能用的面积。"}
        x={120}
        y={400}
        size={136}
      />
    </>
  );
};

// ── 三、玻璃和骨架 ──────────────────────────────────────
const S03b: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <Thumb
        name="对照小图"
        from={at("S03b", "还记得平面图里那些黑色粗墙吗")}
        premountFor={fps}
        pic="plauen-plan-1897"
        x={120}
        y={520}
        w={440}
        caption="老学校的黑色粗墙"
      />
      <Chip
        name="承重"
        from={at("S03b", "扛楼板")}
        premountFor={fps}
        text="承重"
        shape="square"
        x={600}
        y={640}
      />
      <Chip
        name="分隔"
        from={at("S03b", "分室内外")}
        premountFor={fps}
        text="分隔"
        shape="triangle"
        x={600}
        y={712}
      />
      <Chip
        name="挡风雨"
        from={at("S03b", "挡风雨")}
        premountFor={fps}
        text="挡风雨"
        shape="circle"
        x={600}
        y={784}
      />
    </>
  );
};

const S03c: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <BearingWall
        tShow={at("S03c", "换成老式承重墙")}
        tFall={at("S03c", "拿掉就塌了")}
      />
      <KeyLine
        name="重点句"
        from={at("S03c", "把外面的玻璃整片移开", 0.7)}
        durationInFrames={
          at("S03c", "拿掉就塌了") - at("S03c", "把外面的玻璃整片移开", 0.7)
        }
        premountFor={fps}
        text="楼还站着。"
        x={120}
        y={160}
        size={136}
      />
    </>
  );
};

const S03d: Over = ({ shot }) => {
  const { fps } = useVideoConfig();
  const [cx, cy] = useAnchor(shot, "column", [870, 634]);
  const [sx, sy] = useAnchor(shot, "slab", [736, 737]);
  return (
    <>
      <Label
        name="柱"
        from={at("S03d", "柱子和楼板")}
        premountFor={fps}
        index="01"
        text="柱"
        ax={cx}
        ay={cy}
        by={250}
        dx={80}
      />
      <Label
        name="楼板"
        from={at("S03d", "楼板向外多伸出一截")}
        premountFor={fps}
        index="02"
        text="楼板（向外悬挑）"
        ax={sx}
        ay={sy}
        by={170}
        dx={-80}
      />
    </>
  );
};

const S03e: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <Chip
      name="玻璃外皮"
      from={at("S03e", "玻璃就挂在这圈骨架外面")}
      premountFor={fps}
      text="玻璃外皮"
      shape="square"
      x={1500}
      y={150}
    />
  );
};

// ── 四、借光 ────────────────────────────────────────────
const S04b: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <LightPath
        t1={at("S04b", "光先照进教室")}
        t2={at("S04b", "再穿过高窗")}
        t3={at("S04b", "走进走廊")}
      />
      <Veil
        name="垫纸"
        from={at("S04b", "走进走廊", 1) + 4}
        premountFor={fps}
        strength={0.7}
      />
      <KeyLine
        name="重点句"
        from={at("S04b", "走进走廊", 1) + 4}
        premountFor={fps}
        text="光走了第二段路。"
        x={120}
        y={400}
        size={136}
      />
    </>
  );
};

// ── 五、礼堂、舞台、食堂 ────────────────────────────────
const S05b: Over = ({ shot }) => {
  const { fps } = useVideoConfig();
  const [ax, ay] = useAnchor(shot, "auditorium", [520, 700]);
  const [bx, by] = useAnchor(shot, "stage", [1000, 560]);
  const [cx, cy] = useAnchor(shot, "canteen", [1400, 420]);
  const tOld = at("S05b", "前面那所师范学校");
  return (
    <>
      <Label
        name="礼堂"
        from={at("S05b", "礼堂")}
        premountFor={fps}
        index="01"
        text="礼堂"
        ax={ax}
        ay={ay}
        by={880}
        dx={-70}
      />
      <Label
        name="舞台"
        from={at("S05b", "舞台")}
        premountFor={fps}
        index="02"
        text="舞台"
        ax={bx}
        ay={by}
        by={150}
        dx={-70}
      />
      <Label
        name="食堂"
        from={at("S05b", "食堂排成一排")}
        premountFor={fps}
        index="03"
        text="食堂"
        ax={cx}
        ay={cy}
        by={150}
        dx={70}
      />
      <Thumb
        name="对照小图"
        from={tOld}
        durationInFrames={at("S05b", "这里") - tOld}
        premountFor={fps}
        pic="plauen-plan-1897"
        x={1380}
        y={540}
        w={420}
        caption="老师范学校：礼堂在楼上，餐厅在侧翼"
      />
    </>
  );
};

const S05c: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <Veil
        name="垫纸"
        from={at("S05c", "三间就连成一个大厅", 1) + 6}
        premountFor={fps}
        strength={0.7}
      />
      <KeyLine
        name="重点句"
        from={at("S05c", "三间就连成一个大厅", 1) + 6}
        premountFor={fps}
        text={"隔断一收，\n连成一片。"}
        x={120}
        y={380}
        size={136}
      />
    </>
  );
};

// S05e：v3 起不打“座椅排法示意”标签，没有平面层。

// ── 六、宿舍 ────────────────────────────────────────────
const S06b: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <Chip
      name="28 间"
      from={at("S06b", "一共28间")}
      premountFor={fps}
      text="4 层 × 7 间 = 28 间"
      shape="square"
      x={120}
      y={150}
    />
  );
};

// S06d：v3 起不打“柜门开向为推定示意”标签，没有平面层。

const S06g: Over = () => {
  const { fps } = useVideoConfig();
  const tIn = at("S06g", "想一个人待着");
  return (
    <>
      <Band
        name="衬块"
        from={tIn}
        premountFor={fps}
        x={80}
        y={110}
        w={1300}
        h={260}
      />
      <KeyLine
        name="重点句"
        from={tIn}
        premountFor={fps}
        text="关门独处，开门见人。"
        x={120}
        y={150}
        size={120}
      />
    </>
  );
};

// ── 七、材料和代价 ──────────────────────────────────────
// S07c：v3 起不打“材质类型有据 · 非核定色号”标签，没有平面层。

const S07d: Over = () => {
  const { fps } = useVideoConfig();
  const tHalf = at("S07d", "差不多一半是从玻璃走的");
  return (
    <>
      <HeatSection
        tIn={at("S07d", "这么多玻璃")}
        tOut={at("S07d", "冬天往外散热")}
        tSun={at("S07d", "夏天太阳直晒进来")}
        tSunOff={at("S07d", "2011年有人算过")}
        tHalf={tHalf}
      />
      <BigNumber
        name="数据卡"
        from={tHalf}
        premountFor={fps}
        big="约 1/2"
        line1="外表面散热 · 经由玻璃"
        line2="2011 年测算"
        x={120}
        y={250}
      />
    </>
  );
};

// S07e 在旁白 v3 里整段删掉了。

// ── 八、它为什么有名 ────────────────────────────────────
// 自绘线稿：左边法古斯工厂的转角，右边校舍工坊；红框分别圈出两处玻璃转角。
const S08b: Over = () => (
  <FagusWorkshop
    tIn={at("S08b", "大玻璃")}
    tCorner={at("S08b", "法古斯工厂十几年前就用过了") + 20}
    tRight={at("S08b", "把这些新做法凑到一起")}
  />
);

const S08c: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <CrowdPress
        tCrowd={at("S08c", "来了上千位客人")}
        tPress={at("S08c", "德国各大报纸")}
      />
      <Timeline
        name="时间线"
        premountFor={fps}
        y={520}
        x0={120}
        x1={1800}
        items={[
          {
            year: "1926.12.4",
            text: "开幕：上千位客人，德国各大报纸约一百名代表",
            at: at("S08c", "1926年12月4日开幕") / fps,
          },
          {
            year: "1930",
            text: "格罗皮乌斯《包豪斯德绍建筑》",
            at: at("S08c", "格罗皮乌斯写书介绍它") / fps,
          },
          {
            year: "1932",
            text: "纽约现代艺术博物馆“现代建筑：国际展”",
            at: at("S08c", "纽约的展览") / fps,
          },
        ]}
      />
    </>
  );
};

const S08d: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <Dispersal
        tStay={at("S08d", "楼留了下来")}
        tGo={at("S08d", "师生散到世界各地")}
      />
      <Timeline
        name="时间线"
        premountFor={fps}
        y={520}
        x0={120}
        x1={1800}
        items={[
          {
            year: "1931",
            text: "纳粹党传单要求拆除",
            at: at("S08d", "1931年") / fps,
          },
          {
            year: "1932",
            text: "学校被迫关闭、迁往柏林",
            at: at("S08d", "第二年") / fps,
          },
          {
            year: "1933",
            text: "解散",
            at: at("S08d", "师生散到世界各地") / fps,
          },
        ]}
      />
    </>
  );
};

const S08e: Over = () => {
  const { fps } = useVideoConfig();
  return (
    <>
      <Veil
        name="垫纸"
        from={at("S08e", "是因为我们站在一百年之后")}
        premountFor={fps}
        strength={0.7}
      />
      <KeyLine
        name="重点句"
        from={at("S08e", "是因为我们站在一百年之后")}
        premountFor={fps}
        text="我们站在一百年之后。"
        x={120}
        y={400}
        size={136}
      />
    </>
  );
};

// 片尾：人眼高度绕校舍半圈（三维）。最后一句念完约半秒，左下空地上出一行字；
// 停约 3 秒后整幅（连字）用 1 秒淡到纸色，纸色停到镜头结束。
const S08f: Over = () => {
  const { fps } = useVideoConfig();
  const tTitle = at("S08f", "记得绕着它走一圈", 1) + Math.round(0.5 * fps);
  const tFade = tTitle + 3 * fps;
  // 念“楼里还在办展览，宿舍的房间还能住人”时切到一张今天的照片，念完回到三维。
  const tPhoto = at("S08f", "楼里还在办展览") - Math.round(0.25 * fps);
  const tBack = at("S08f", "宿舍的房间还能住人", 1) + Math.round(0.25 * fps);
  const night = film.photos["bauhaus-2019-night"]; // 照片还没下载时不显示
  return (
    <>
      {night ? (
        <FullPhoto
          name="今天的校舍"
          from={tPhoto}
          durationInFrames={tBack - tPhoto}
          premountFor={fps}
          src={night.src}
          len={tBack - tPhoto}
          fade={0.4}
          zoomTo={1.05}
          focusY={0.28}
          caption="包豪斯校舍 · 2019"
          credit=""
        />
      ) : null}
      <Band
        name="衬块"
        from={tTitle}
        premountFor={fps}
        x={80}
        y={735}
        w={1520}
        h={220}
      />
      <KeyLine
        name="片名"
        from={tTitle}
        premountFor={fps}
        text="包豪斯校舍　1926—2026"
        x={120}
        y={765}
        size={120}
      />
      <Veil
        name="淡到纸色"
        from={tFade}
        premountFor={fps}
        strength={1}
        fade={1}
      />
    </>
  );
};

export const OVERLAYS: Readonly<Record<string, Over>> = {
  S00a,
  S00b,
  S00c,
  H0a,
  H0b,
  H0c,
  H0d,
  H0e,
  H0f,
  H0g,
  S01b,
  S01c,
  S01d,
  S02e,
  S03b,
  S03c,
  S03d,
  S03e,
  S04b,
  S05b,
  S05c,
  S06b,
  S06g,
  S07d,
  S08b,
  S08c,
  S08d,
  S08e,
  S08f,
};

// 顶栏里提醒“这个镜头哪些东西是占位”的一句话。
export const NOTES: Readonly<Record<string, string>> = {
  H0d: "底层色块是目测",
};
