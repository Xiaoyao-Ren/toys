// S03「工坊：玻璃外皮拆下再装回」的时间表。
// 除 CARD 外，所有帧号都是三维渲染的帧号（1—960，与 Blender 的 frames/0001.png… 对应）。
// 合成帧 = CARD + 三维帧 - 1。

export const CARD = 96; // 章节卡 4 秒
export const SHOT = 960; // 三维镜头 40 秒

// Blender 里外皮动作的关键帧（build_scene.py）：北面 264 移出、846 装回；西面 288 移出、828 装回，每次 60 帧。
export const PEEL = { from: 264, to: 906 };

export const CAPTIONS: { from: number; to: number; text: string }[] = [
  { from: 12, to: 240, text: "工坊楼的外墙，几乎全是玻璃。" },
  { from: 250, to: 334, text: "如果把这层玻璃整片拿开——" },
  { from: 342, to: 520, text: "楼还站着。" },
  { from: 528, to: 700, text: "承重的是玻璃后面的柱子和楼板。" },
  { from: 706, to: 816, text: "楼板伸出柱子之外，玻璃在骨架外侧连成一整片。" },
  { from: 830, to: 960, text: "玻璃只是一层外皮，不承担楼的重量。" },
];

// 标注：锚点来自 anchors.json（Blender 相机逐帧投影）。
// y 是标签底边在画面中的固定高度（像素），标签横向跟着锚点走。
export type AnchorKey = "skin" | "column" | "slab";
export const LABELS: {
  key: AnchorKey;
  index: string;
  text: string;
  from: number;
  to: number;
  y: number;
  side: "left" | "right";
}[] = [
  { key: "skin", index: "01", text: "玻璃外皮", from: 150, to: 960, y: 214, side: "right" },
  { key: "column", index: "02", text: "柱", from: 400, to: 816, y: 284, side: "right" },
  { key: "slab", index: "03", text: "楼板（向外悬挑）", from: 440, to: 816, y: 196, side: "left" },
];
