// 从一个合成里抽若干帧出静帧，只打包一次。用来快速检查粗剪的版面。
// 用法：node scripts/stills.mjs <合成名> <输出文件夹> <缩放> <帧号,帧号,...>
import path from "node:path";
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";

const [id, outDir, scale, list] = process.argv.slice(2);
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const composition = await selectComposition({ serveUrl, id });
for (const f of list.split(",").map(Number)) {
  const output = path.join(outDir, `${String(f).padStart(5, "0")}.jpg`);
  await renderStill({ composition, serveUrl, output, frame: f, scale: Number(scale), imageFormat: "jpeg", jpegQuality: 85 });
  console.log(output);
}
process.exit(0);
