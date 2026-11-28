import { Composition, Folder, Still } from "remotion";
import { Cover, coverDefaults } from "./film/Cover";
import { FILM_FRAMES, Film } from "./film/Film";
import { ROUGH_FRAMES, RoughCut } from "./film/RoughCut";
import { kitFontsReady } from "./kit";
import {
  DemoOverlayS03,
  DemoPlanH0d,
  DemoPostcard,
  DemoQuoteS00b,
  DemoTimelineS08c,
  DemoTitle,
} from "./kit/demo/KitDemos";
import { S03, S03Props } from "./s03/S03";
import { CARD, SHOT } from "./s03/timing";
import { FPS, H, W, fontsReady } from "./theme";

fontsReady.catch((e) => console.error("字体加载失败", e));
kitFontsReady.catch((e) => console.error("Jost Latin 加载失败", e));

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="S03"
        component={S03}
        durationInFrames={CARD + SHOT}
        fps={FPS}
        width={W}
        height={H}
        defaultProps={{ plate: "frames" } satisfies S03Props}
      />
      {/* 全片粗剪（动态分镜）：确认节奏和机位用，不是成片 */}
      <Composition id="RoughCut" component={RoughCut} durationInFrames={ROUGH_FRAMES} fps={FPS} width={W} height={H} />
      {/* 投稿封面（静帧）：16:9 给 B 站和 YouTube，4:3 和 3:4 竖版给 B 站 */}
      <Folder name="Cover">
        <Still id="Cover-16x9" component={Cover} width={1920} height={1080} defaultProps={coverDefaults} />
        <Still id="Cover-4x3" component={Cover} width={1440} height={1080} defaultProps={coverDefaults} />
        {/* 3:4 竖版：B 站竖屏封面 */}
        <Still id="Cover-3x4" component={Cover} width={1080} height={1440} defaultProps={coverDefaults} />
      </Folder>
      {/* 全片精剪：正式渲染帧 + 调色，字幕不垫底块 */}
      <Composition id="Film" component={Film} durationInFrames={FILM_FRAMES} fps={FPS} width={W} height={H} />
      {/* 组件库样张（2026-11-09 版式规范），不进成片 */}
      <Folder name="Kit">
        <Composition id="Kit-Title" component={DemoTitle} durationInFrames={5 * FPS} fps={FPS} width={W} height={H} />
        <Composition id="Kit-Overlay-S03" component={DemoOverlayS03} durationInFrames={4 * FPS} fps={FPS} width={W} height={H} />
        <Composition id="Kit-Plan-H0d" component={DemoPlanH0d} durationInFrames={5 * FPS} fps={FPS} width={W} height={H} />
        <Composition id="Kit-Postcard" component={DemoPostcard} durationInFrames={6 * FPS} fps={FPS} width={W} height={H} />
        <Composition id="Kit-Quote-S00b" component={DemoQuoteS00b} durationInFrames={7 * FPS} fps={FPS} width={W} height={H} />
        <Composition id="Kit-Timeline-S08c" component={DemoTimelineS08c} durationInFrames={7 * FPS} fps={FPS} width={W} height={H} />
      </Folder>
    </>
  );
};
