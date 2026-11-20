"""高度还原: closed-loop painting (after Hertzmann 1998, "Painterly rendering with curved brush strokes").

Each layer uses a smaller brush. Before a layer, the simulated canvas is compared with a blurred
reference; strokes are only placed where the difference is still large, starting at the worst
pixel of each grid cell and following the colour contours. Every mark is still a real curved
brushstroke with a minimum width, so the result approaches the original without copying pixels.
"""
import math, time
from common import *

RNG = np.random.default_rng(1889)
ref = reference()
GROUND = np.array([0xe9, 0xdf, 0xc3]) / 255
canvas = np.ones((H, W, 3), np.float32) * GROUND

# radius, blur of the reference, error threshold, max control points, kind
LAYERS = [
    (11.0, 7.0, 0.00, 10, 1, '大笔铺色'),
    (6.5, 4.0, 0.040, 10, 0, '中笔定形'),
    (4.0, 2.4, 0.042, 9, 0, '小笔塑造'),
    (2.6, 1.6, 0.046, 8, 0, '细笔刻画'),
    (1.7, 1.0, 0.046, 7, 0, '勾勒细节'),
    (1.15, .6, 0.055, 6, 0, '最后提亮'),
]


def profile(u, kind):
    """Same pressure profile as the browser renderer (without its small wobble)."""
    u = np.clip(u, 0, 1)
    if kind == 1:
        return (.82 + .18 * np.minimum(1, u / .08)) * (1 - .12 * u)
    return np.minimum(1, u / .12) ** .6 * np.minimum(1, (1 - u) / .3) ** .45 * .7 + .3


def raster(pts, r, color, kind=0, alpha=.95):
    """Rasterise a round-capped polyline whose width follows the brush profile."""
    P = np.array(pts, np.float32)
    seg = np.hypot(*(P[1:] - P[:-1]).T) if len(P) > 1 else np.zeros(0)
    total = float(seg.sum()) or 1e-6
    if total < r * 1.2:  # renderer paints these as a round dab
        P = P[:1] if len(P) == 1 else P.mean(0, keepdims=True)
    x0, y0 = max(0, int(P[:, 0].min() - r - 1)), max(0, int(P[:, 1].min() - r - 1))
    x1, y1 = min(W, int(P[:, 0].max() + r + 2)), min(H, int(P[:, 1].max() + r + 2))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + .5
    if len(P) == 1:
        cov = np.clip(r - np.hypot(xx - P[0, 0], yy - P[0, 1]) + .5, 0, 1)
    else:
        cov = np.zeros(xx.shape, np.float32)
        start = 0.0
        for a, b, L in zip(P[:-1], P[1:], seg):
            ab = b - a
            t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / (float(ab @ ab) or 1e-6), 0, 1)
            d = np.hypot(xx - a[0] - t * ab[0], yy - a[1] - t * ab[1])
            rr = r * profile((start + t * L) / total, kind)
            cov = np.maximum(cov, np.clip(rr - d + .5, 0, 1))
            start += L
    cov = cov[..., None] * alpha
    region = canvas[y0:y1, x0:x1]
    region += (np.asarray(color, np.float32) - region) * cov


stages, strokes = [], []
t0 = time.time()
for R, sigma, T, maxpts, kind, name in LAYERS:
    refb = blur(ref, sigma)
    th, coh = orientation(refb, 1.0, max(2.5, R * 1.2))
    tx, ty = np.cos(th), np.sin(th)
    diff = np.sqrt(((canvas - refb) ** 2).sum(-1))
    step = max(2, int(round(R)))
    layer = []
    for cy in range(0, H, step):
        for cx in range(0, W, step):
            cell = diff[cy:cy + step, cx:cx + step]
            if cell.mean() <= T:
                continue
            iy, ix = np.unravel_index(int(cell.argmax()), cell.shape)
            x, y = cx + ix + .5, cy + iy + .5
            color = refb[int(y), int(x)]
            pts = [(x, y)]
            dx = dy = 0.0
            for i in range(maxpts):
                xi, yi = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, H - 1))
                if i >= 2 and np.abs(refb[yi, xi] - canvas[yi, xi]).sum() < np.abs(refb[yi, xi] - color).sum():
                    break
                nx, ny = float(tx[yi, xi]), float(ty[yi, xi])
                if dx * nx + dy * ny < 0:
                    nx, ny = -nx, -ny
                if i:
                    nx, ny = .6 * nx + .4 * dx, .6 * ny + .4 * dy
                    n = math.hypot(nx, ny) or 1
                    nx, ny = nx / n, ny / n
                x, y = x + R * nx, y + R * ny
                if not (0 <= x < W and 0 <= y < H):
                    break
                dx, dy = nx, ny
                pts.append((x, y))
            layer.append((jitter(color, RNG, .012, .015, .004), 2 * R, kind, pts))
    order = RNG.permutation(len(layer))
    layer = [layer[i] for i in order]
    for c, w, k, pts in layer:
        raster(pts, w / 2, c, k)
    stages.append([len(strokes), f'{name} · 笔宽 {2 * R:g}'])
    strokes.extend(layer)
    err = np.sqrt(((canvas - ref) ** 2).sum(-1)).mean()
    print(f'{name} R={R} strokes={len(layer)} total={len(strokes)} meanerr={err:.4f} t={time.time() - t0:.0f}s', flush=True)

save_png(BUILD / 'fit_sim.png', canvas)
meta = {'relief': .45, 'facts': [
    ['参考方式', '每一层都拿画布和<b>模糊后的原作</b>比，哪里差得多就在哪里下笔'],
    ['误差检查', '<b>有</b>。一共 6 层，每层先算误差再落笔，误差小的地方不再补'],
    ['笔宽', f'<b>{2 * LAYERS[-1][0]:g}–{2 * LAYERS[0][0]:g}</b> px（画布宽 560），从大笔到细笔'],
    ['局限', '最细的笔仍有 2.3 px 宽，原作上的龟裂和画布纹理画不出来'],
]}
print('strokes', pack(strokes, stages, meta, BUILD / 'fit.json'))
