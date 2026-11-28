// S03 样片：章节卡 4 秒 + 三维镜头 40 秒（S03b 推近、S03c 拆外皮、S03d 环绕、S03e 装回）。
import { AbsoluteFill, Sequence } from "remotion";
import { C } from "../theme";
import { ChapterCard, WIPE } from "./ChapterCard";
import { Overlay } from "./Overlay";
import { Plate, PlateMode } from "./Plate";
import { CARD } from "./timing";

export type S03Props = { plate: PlateMode };

const LEAD = CARD - WIPE.from; // 三维底片在擦除开始时就要垫在下面

export const S03: React.FC<S03Props> = ({ plate }) => (
  <AbsoluteFill style={{ backgroundColor: C.paper }}>
    <Sequence from={CARD - LEAD} premountFor={24} name="三维底片">
      <Plate mode={plate} lead={LEAD} />
    </Sequence>
    <Sequence from={CARD} name="2D 叠加层">
      <Overlay />
    </Sequence>
    <Sequence durationInFrames={WIPE.to} name="章节卡">
      <ChapterCard />
    </Sequence>
  </AbsoluteFill>
);
