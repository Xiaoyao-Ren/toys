# Remotion 工程

包豪斯校舍片子的合成工程：三维渲染帧、照片、标注、字幕、旁白和配乐都在这里合到一起。整体说明见上两级的 [README](../../README.md)。

| 合成 | 内容 |
|---|---|
| `Film` | 成片，`src/film/Film.tsx` |
| `RoughCut` | 粗剪（动态分镜），用预演帧 |
| `Cover-16x9`、`Cover-4x3`、`Cover-3x4` | 封面，`src/film/Cover.tsx` |
| `S03` | 最早的工坊外皮样片（帧没有收进仓库） |
| `Kit/*` | 通用组件的演示 |

数据在 `src/film/data/film.json`，由 `动画方案/脚本/make_rough.py` 生成，不要手改。暖色调色在 `src/kit/WarmGrade.tsx`，Blender 里不调色。

```sh
npm i
npm run dev                                # Remotion Studio
npx remotion render Film out/film.mp4      # 需要 public/film/renders 里的帧，以及 vo_mix.wav、music.wav
node scripts/make_covers.mjs --final       # 出封面到 ../../精剪/
```

`public/film/renders` 是指向 `../../../../三维渲染/renders` 的链接。`public/film/vo_mix.wav`、`music.wav` 没有收进仓库：配乐用 `动画方案/脚本/make_music.py` 生成，旁白用 `make_vo_local.py` 生成。
