// 批量出封面（2026-11-27）：打包一次，按下面的清单逐张出 16:9 封面，存到 精剪/封面候选/。
// 用法：node scripts/make_covers.mjs [只出这几张的名字…]
//       node scripts/make_covers.mjs --final   把定稿（FINAL）和备选（OUTPUTS）出成 精剪/封面_16x9、封面_4x3 等（png + jpg）
// 每张：底图（public 下的路径）、裁切位置、放大、字放哪个角、字的颜色、字后暗角强度。见 src/film/Cover.tsx。
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";

const COVERS = {
  // 现状照片（Commons，CC BY-SA，署名写在简介）
  "照片1_塔楼蓝天": { src: "film/cover/photo-ecke2.jpg", pos: "55% 40%", pos43: "51% 40%", zoom: 1, corner: "tl", tone: "ink", shade: 0, panel: "paper" },
  "照片2_夕照": { src: "film/cover/photo-sunset.jpg", pos: "58% 50%", zoom: 1, corner: "tl", tone: "ink", shade: 0, panel: "paper" },
  "照片3_夜景玻璃": { src: "film/cover/photo-night-glass.jpg", pos: "45% 45%", pos43: "24% 45%", pos34: "30% 50%", zoom: 1, corner: "tl", tone: "paper", shade: 0, panel: "night" },
  "照片4_玻璃转角": { src: "film/cover/photo-glass-corner.jpg", pos: "62% 45%", zoom: 1, corner: "tl", tone: "ink", shade: 0, panel: "paper" },
  "照片5_夜景塔楼": { src: "film/cover/photo-night-tower.jpg", pos: "62% 55%", zoom: 1, corner: "tl", tone: "paper", shade: 0, panel: "night" },
  "照片6_夜景塔楼整幅": { src: "film/cover/photo-night-tower.jpg", pos: "75% 40%", zoom: 1, corner: "tl", tone: "paper", shade: 0.3, panel: "none" },
  // 模型渲染（专门为封面渲染：S07c 那套真实材质、真实天空，2880×1620，见 三维渲染/README.md 的“封面”一节）
  "模型A_夕阳玻璃转角": { src: "film/cover/model-A.png", pos: "50% 50%", zoom: 1, corner: "tr", tone: "ink", shade: 0.35, panel: "none" },
  "模型B_蓝调玻璃转角": { src: "film/cover/model-B.png", pos: "50% 50%", zoom: 1, corner: "tr", tone: "paper", shade: 0.3, panel: "none" },
  "模型C_斜俯全楼": { src: "film/cover/model-C.png", pos: "62% 50%", zoom: 1, corner: "tl", tone: "ink", shade: 0, panel: "paper" },
  "模型D_夕阳塔楼": { src: "film/cover/model-D.png", pos: "42% 50%", zoom: 1, corner: "tl", tone: "ink", shade: 0, panel: "paper" },
  "模型E_蓝调塔楼": { src: "film/cover/model-E.png", pos: "42% 50%", zoom: 1, corner: "tl", tone: "paper", shade: 0, panel: "night" },
};

// 2026-11-27 用户从 11 张候选里选定照片 1（Gunnar Klack 摄，CC BY-SA 4.0，署名写在简介）
const FINAL = "照片1_塔楼蓝天";
// 定稿和备选：[候选名, 精剪/ 下的文件名前缀, 出哪几种尺寸]。照片 3 是用户要的备选（同日先要了 4:3 版，又要了 3:4 竖版）
const SIZES = { "16x9": "Cover-16x9", "4x3": "Cover-4x3", "3x4": "Cover-3x4" };
const OUTPUTS = [
  [FINAL, "封面", ["16x9", "4x3"]],
  ["照片3_夜景玻璃", "封面备选_照片3", ["16x9", "4x3", "3x4"]],
];

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const out = path.resolve(root, "../../精剪/封面候选");
fs.mkdirSync(out, { recursive: true });
const only = process.argv.slice(2);
const serveUrl = await bundle({ entryPoint: path.join(root, "src/index.ts"), publicDir: path.join(root, "public") });
if (only[0] === "--final") {
  const dir = path.resolve(root, "../../精剪");
  const sizesOnly = only.slice(1); // 例：--final 3x4 只出竖版
  for (const [cover, prefix, sizes] of OUTPUTS) {
    const props = COVERS[cover];
    for (const size of sizes) {
      if (sizesOnly.length && !sizesOnly.includes(size)) continue;
      const id = SIZES[size];
      const name = `${prefix}_${size}`;
      const composition = await selectComposition({ serveUrl, id, inputProps: props });
      await renderStill({ serveUrl, composition, inputProps: props, output: path.join(dir, `${name}.png`), imageFormat: "png" });
      await renderStill({ serveUrl, composition, inputProps: props, output: path.join(dir, `${name}.jpg`), imageFormat: "jpeg", jpegQuality: 92 });
      console.log("出好", name);
    }
  }
  process.exit(0);
}
for (const [name, props] of Object.entries(COVERS)) {
  if (only.length && !only.some((o) => name.startsWith(o))) continue;
  if (!fs.existsSync(path.join(root, "public", props.src))) {
    console.log("跳过（底图还没有）", name);
    continue;
  }
  const composition = await selectComposition({ serveUrl, id: "Cover-16x9", inputProps: props });
  await renderStill({ serveUrl, composition, inputProps: props, output: path.join(out, `${name}.png`), imageFormat: "png" });
  console.log("出好", name);
}
