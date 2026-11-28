// 组件库的样张：每个场景用片中真实文字，供目视检查版式。不进成片。
import type React from "react";
import { Img, staticFile, useVideoConfig } from "remotion";
import {
  KeyLine,
  Label,
  Paper,
  PhotoPlate,
  Place,
  QuoteCard,
  Subtitle,
  Tag,
  Timeline,
  TitleCard,
  WarmGrade,
} from "..";
import { C } from "../tokens";

// 片名卡（S00c）。
export const DemoTitle: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <TitleCard
      name="片名卡"
      premountFor={fps}
      big={"19\n26"}
      title="包豪斯校舍"
      sub="bauhaus dessau"
      tagline="拆开看它好在哪里"
      wipeAt={0}
    />
  );
};

// 三维画面上的平面层：用 S03 的测试帧（第 700 帧）垫底，锚点取自 anchors.json 同一帧。
export const DemoOverlayS03: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <Paper>
      <WarmGrade>
        <Img src={staticFile("s03test/0700.png")} style={{ position: "absolute", width: 1920, height: 1080 }} />
      </WarmGrade>
      <Place name="地点小标签" premountFor={fps} title="工坊" sub="werkstattflügel" />
      <Tag name="确定性标签" premountFor={fps} text="拆解示意" corner="tr" />
      <Label name="标注 01" from={0.3 * fps} premountFor={fps} index="01" text="玻璃外皮" ax={1454} ay={581} by={250} dx={80} />
      <Label name="标注 02" from={0.8 * fps} premountFor={fps} index="02" text="柱" ax={870} ay={634} by={340} dx={80} />
      <Label name="标注 03" from={1.3 * fps} premountFor={fps} index="03" text="楼板（向外悬挑）" ax={736} ay={737} by={250} dx={-80} />
      <Subtitle plate name="字幕" premountFor={fps} text="承重的是玻璃后面的柱子和楼板。" />
    </Paper>
  );
};

// 老图纸：普劳恩师范学校 1897 年底层平面（2400 像素缩小版）。色块坐标是目测的，正式镜头要逐间描准。
const PLAN = { x: 120, y: 150, w: 1680, k: 1680 / 2400 };
const onPlan = (ix: number, iy: number) => [PLAN.x + ix * PLAN.k, PLAN.y + iy * PLAN.k] as const;

export const DemoPlanH0d: React.FC = () => {
  const { fps } = useVideoConfig();
  const [c1x, c1y] = onPlan(470, 866);
  const [c2x, c2y] = onPlan(1700, 772);
  const [c3x, c3y] = onPlan(346, 260);
  return (
    <Paper>
      <PhotoPlate
        name="平面图"
        premountFor={fps}
        src="kit/plauen-grundriss-02.jpg"
        imgW={2400}
        imgH={1742}
        x={PLAN.x}
        y={PLAN.y}
        w={PLAN.w}
        h={760}
        zoomFrom={1}
        zoomTo={1}
        focusX={0.5}
        focusY={0.3}
        moveSec={1}
        caption="普劳恩王家师范学校 · 底层平面 · 1897"
        credit="public domain"
        regions={[
          { points: "320,756 1040,756 1040,810 320,810", color: C.yellow, at: 1.5 },
          { points: "1380,742 2020,742 2020,800 1380,800", color: C.yellow, at: 1.5 },
          { points: "310,360 384,360 384,920 310,920", color: C.yellow, at: 1.5 },
          { points: "2016,220 2090,220 2090,910 2016,910", color: C.yellow, at: 1.5 },
          { points: "392,822 778,822 778,908 392,908", color: C.blue, at: 0.5 },
          { points: "1434,810 2016,810 2016,900 1434,900", color: C.blue, at: 0.5 },
          { points: "164,824 310,824 310,990 164,990", color: C.blue, at: 0.5 },
          { points: "2100,140 2254,140 2254,720 2100,720", color: C.blue, at: 0.5 },
          { points: "156,170 536,170 536,350 156,350", color: C.blue, at: 2.5 },
        ]}
      />
      <Label name="教室" from={0.7 * fps} premountFor={fps} index="01" text="教室" ax={c1x} ay={c1y} by={PLAN.y + 520 * PLAN.k} dx={60} />
      <Label name="走廊" from={1.7 * fps} premountFor={fps} index="02" text="走廊" ax={c2x} ay={c2y} by={PLAN.y + 500 * PLAN.k} dx={-60} />
      <Label name="餐厅" from={2.7 * fps} premountFor={fps} index="03" text="餐厅" ax={c3x} ay={c3y} by={PLAN.y + 420 * PLAN.k} dx={300} />
    </Paper>
  );
};

// 老照片：明信片慢推，配字幕。
export const DemoPostcard: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <Paper>
      <PhotoPlate
        name="明信片"
        premountFor={fps}
        src="kit/plauen-1905-1.jpg"
        imgW={1600}
        imgH={1024}
        x={370}
        y={96}
        w={1180}
        h={0}
        zoomFrom={1}
        zoomTo={1.12}
        focusX={0.5}
        focusY={0.45}
        moveSec={6}
        caption="普劳恩王家师范学校 · 1905"
        credit="明信片 · public domain"
        regions={[]}
      />
      <Subtitle plate name="字幕" premountFor={fps} text="教室、餐厅、礼堂、宿舍，全装在这一栋对称的大楼里。" />
    </Paper>
  );
};

// 开场 S00b：引文卡，之后换成重点句。左边垫 S03 测试帧代替三维楼。
export const DemoQuoteS00b: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <Paper>
      <WarmGrade>
        <Img
          src={staticFile("s03test/0120.png")}
          style={{ position: "absolute", width: 1920, height: 1080, translate: "-420px 0px" }}
        />
      </WarmGrade>
      <QuoteCard
        name="引文卡"
        durationInFrames={4 * fps}
        premountFor={fps}
        quote={"“二十年代\n建筑上\n最重要的一座”"}
        who={"—— 阿尔弗雷德·巴尔\n纽约现代艺术博物馆，1938"}
        x={840}
        y={150}
        cardW={960}
      />
      <KeyLine name="重点句" from={4 * fps} premountFor={fps} text="这么普通的样子，凭什么？" x={120} y={420} size={136} />
    </Paper>
  );
};

// 结尾 S08c：平面时间线。
export const DemoTimelineS08c: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <Paper>
      <Timeline
        name="时间线"
        premountFor={fps}
        y={520}
        x0={120}
        x1={1800}
        items={[
          { year: "1926.12", text: "开幕：上千位客人，德国各大报纸约一百名代表", at: 0.5 },
          { year: "1930", text: "格罗皮乌斯《包豪斯德绍建筑》", at: 2.5 },
          { year: "1932", text: "纽约现代艺术博物馆“现代建筑：国际展”", at: 4.5 },
        ]}
      />
      <Subtitle plate name="字幕" premountFor={fps} text="格罗皮乌斯的书、纽约的展览，把它带到了各地。" />
    </Paper>
  );
};
