"""真实作画: an open-loop painting plan.

The reference is used only for layout (region map, flower positions) and for colour picked
from a heavily blurred copy. No stroke is ever checked against the reference, there is no
error minimisation, and every stroke has a minimum width, so photographic detail (cracks,
canvas texture, exact edges) cannot be copied. Strokes are laid down layer by layer in the
order a painter would work.
"""
import math
from common import *
from segment import regions, VASE, table_y

RNG = np.random.default_rng(1888)
ref = reference()
R = regions(ref)
C_WALL, C_MID, C_FINE = blur(ref, 6), blur(ref, 3.5), blur(ref, 3)
C_UNDER = blur(ref, 12)
theta, coh = orientation(ref, 1.5, 4)

# Flower heads, placed by eye on the reference (560-px space).
BALLS = [(325, 90, 60), (198, 128, 60), (240, 192, 56), (506, 216, 48), (284, 404, 68), (346, 372, 60), (256, 464, 52)]
OPEN = [(86, 198, 34, 76), (322, 242, 30, 82), (449, 327, 16, 62)]  # x, y, disk radius, petal radius
YY, XX = np.mgrid[0:H, 0:W]


def vivid(c, k=1.18):
    h, s_, v = rgb2hsv(c)
    return hsv2rgb(h, s_ * k, v * 1.02)


# flower parts that hang in front of the jug
OVER_JUG = [(256, 464, 54), (392, 516, 66), (440, 500, 40), (188, 470, 22), (205, 448, 26)]
OVER = np.zeros((H, W), bool)
for cx, cy, r in OVER_JUG:
    OVER |= (XX - cx) ** 2 + (YY - cy) ** 2 < r * r
FRONT = R['bouquet'] & (~R['vase'] | OVER)


def in_ball(x, y, k=1.0):
    for cx, cy, r in BALLS:
        if (x - cx) ** 2 + (y - cy) ** 2 < (r * k) ** 2:
            return (cx, cy, r)
    return None


def in_disk(x, y, k=1.0):
    for cx, cy, rd, rp in OPEN:
        if (x - cx) ** 2 + (y - cy) ** 2 < (rd * k) ** 2:
            return (cx, cy, rd, rp)
    return None


def near_open(x, y):
    for cx, cy, rd, rp in OPEN:
        if (x - cx) ** 2 + (y - cy) ** 2 < (rp * 1.15) ** 2:
            return (cx, cy, rd, rp)
    return None


def field_angle(x, y):
    xi, yi = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, H - 1))
    return float(theta[yi, xi])


def trace(x, y, angle_fn, length, mask=None, step=2.0, npts=None):
    """Follow a direction field from (x, y), keeping a consistent heading."""
    pts = [(x, y)]
    a0 = angle_fn(x, y)
    dx, dy = math.cos(a0), math.sin(a0)
    if RNG.random() < .5:
        dx, dy = -dx, -dy
    travelled = 0.0
    while travelled < length:
        a = angle_fn(x, y)
        nx, ny = math.cos(a), math.sin(a)
        if nx * dx + ny * dy < 0:
            nx, ny = -nx, -ny
        dx, dy = .65 * dx + .35 * nx, .65 * dy + .35 * ny
        n = math.hypot(dx, dy) or 1
        dx, dy = dx / n, dy / n
        x2, y2 = x + dx * step, y + dy * step
        if not (0 <= x2 < W and 0 <= y2 < H):
            break
        if mask is not None and not mask[int(y2), int(x2)]:
            break
        x, y = x2, y2
        travelled += step
        pts.append((x, y))
    k = max(1, len(pts) // (npts or 5))
    out = pts[::k]
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


def straight(x, y, a, length, curve=0.0):
    pts = []
    for t in np.linspace(-.5, .5, 4):
        px = x + math.cos(a) * length * t - math.sin(a) * curve * (t * t * 4 - 1)
        py = y + math.sin(a) * length * t + math.cos(a) * curve * (t * t * 4 - 1)
        pts.append((px, py))
    return pts


def jittered_grid(mask, sx, sy=None, keep=1.0):
    sy = sy or sx
    pts = []
    for gy in np.arange(sy / 2, H, sy):
        for gx in np.arange(sx / 2, W, sx):
            x, y = gx + RNG.uniform(-.5, .5) * sx, gy + RNG.uniform(-.5, .5) * sy
            if 0 <= x < W and 0 <= y < H and mask[int(y), int(x)] and RNG.random() < keep:
                pts.append((x, y))
    return pts


def work_order(items, tile=90):
    """Painters move across the canvas in patches: sort by tile (serpentine), random inside a tile."""
    def key(it):
        x, y = it[3][0]
        ty, tx = int(y // tile), int(x // tile)
        tx = tx if ty % 2 == 0 else 99 - tx
        return (ty, tx, RNG.random())
    return sorted(items, key=key)


stages, strokes = [], []


def stage(name, items, order=True):
    stages.append([len(strokes), name])
    strokes.extend(work_order(items) if order else items)


# 1. 薄涂打底 — thin, broad, warm imprimatura following the big masses.
items = []
for x, y in jittered_grid(np.ones((H, W), bool), 15):
    c = C_UNDER[int(y), int(x)] * .93 + np.array([.03, .0, -.04])
    if R['table'][int(y), int(x)]:
        a = RNG.normal(0, .08)
    elif R['bouquet'][int(y), int(x)]:
        a = field_angle(x, y)
    else:
        a = RNG.choice([.6, -.6, 1.1, -1.1]) + RNG.normal(0, .15)
    items.append((jitter(c, RNG, .02, .03, .005), RNG.uniform(15, 21), 1, straight(x, y, a, RNG.uniform(26, 40), RNG.normal(0, 2))))
stage('薄涂打底', items)

# 2. 墙面 — Van Gogh's wall: short loaded strokes hatched in changing directions, patch by patch.
items = []
patch_angle = {}
for x, y in jittered_grid(R['wall'] | (R['bouquet'] & ~R['vase'] & ~R['table']), 6.6):
    if not R['wall'][int(y), int(x)] and RNG.random() < .75:
        continue  # a few wall strokes run under the flower edges, as in a real painting
    key = (int(x // 26), int(y // 26))
    if key not in patch_angle:
        patch_angle[key] = RNG.choice([.5, -.5, 1.05, -1.05, .15, 1.45]) + RNG.normal(0, .12)
    a = patch_angle[key] + RNG.normal(0, .12)
    c = jitter(vivid(C_WALL[int(y), int(x)], 1.12), RNG, .02, .03, .006)
    if RNG.random() < .07:
        c = c * .65 + np.array([.99, .96, .74]) * .35  # lighter, whiter touches
    items.append((c, RNG.uniform(6.0, 8.2), 4, straight(x, y, a, RNG.uniform(13, 23), RNG.normal(0, 1.4))))
stage('墙面', items)

# 3. 桌面 — long horizontal drags of ochre.
items = []
mask = R['table'] & ~R['vase']
for x, y in jittered_grid(mask, 15, 5.2):
    c = jitter(vivid(C_WALL[int(y), int(x)], 1.1), RNG, .025, .03, .006)
    a0 = RNG.normal(0, .09)
    items.append((c, RNG.uniform(6, 9), 4, trace(x, y, lambda px, py, a0=a0: a0, RNG.uniform(14, 40), mask, 2.5)))
stage('桌面', items)

# 4. 花瓶 — strokes wrap around the jug body.
items = []
vx = 290.0
for x, y in jittered_grid(R['vase'], 9, 4.6):
    rel = (x - vx) / 105
    a = math.atan(rel * (.25 if y > 520 else .18) * (1 if y > 500 else -1)) + RNG.normal(0, .06)
    c = jitter(vivid(C_FINE[int(y), int(x)], 1.1 if y < 576 else .85), RNG, .03, .03, .006)
    items.append((c, RNG.uniform(4.6, 6.0), 0, straight(x, y, a, RNG.uniform(12, 20), 1.6 if y > 500 else -1.2)))
stage('花瓶', items)

# 5. 茎与叶 — green masses follow their own grain.
items = []
gmask = ndi.binary_dilation(R['green'], iterations=2) & FRONT
for x, y in jittered_grid(gmask, 4.2):
    c = jitter(vivid(C_FINE[int(y), int(x)], 1.2), RNG, .04, .05, .01)
    items.append((c, RNG.uniform(3.4, 4.8), 0, trace(x, y, field_angle, RNG.uniform(10, 18), gmask, 2)))
# stems from the jug mouth: long single pulls
for path in [[(272, 340), (271, 300), (268, 262), (265, 240)], [(282, 338), (286, 300), (292, 268)],
             [(152, 412), (140, 432), (150, 456), (147, 486), (134, 503)], [(330, 160), (328, 130), (327, 112)],
             [(440, 262), (470, 250), (494, 238)], [(140, 230), (165, 260), (190, 288)]]:
    c = jitter(sample(C_FINE, *path[len(path) // 2]) * .9 + np.array([0, .04, 0]), RNG, .03, .03, .005)
    items.append((c, 4.6, 0, path))
stage('茎与叶', items)

# 6. 花瓣 — radial pulls from each open head; elsewhere petals follow the image grain.
items = []
pmask = FRONT & ~gmask
for x, y in jittered_grid(pmask, 4.4):
    if in_ball(x, y, .82) or in_disk(x, y, 1.0):
        continue
    b = in_ball(x, y, 1.18)
    o = near_open(x, y)
    if b:
        cx, cy, r = b
        fn = lambda px, py, cx=cx, cy=cy: math.atan2(py - cy, px - cx) + .25
        L, w = RNG.uniform(6, 11), RNG.uniform(3.2, 4.2)
    elif o:
        cx, cy, rd, rp = o
        fn = lambda px, py, cx=cx, cy=cy: math.atan2(py - cy, px - cx) + .12
        L, w = RNG.uniform(10, 20), RNG.uniform(3.8, 5.2)
    else:
        fn, L, w = field_angle, RNG.uniform(9, 18), RNG.uniform(3.6, 5.0)
    c = jitter(vivid(C_FINE[int(y), int(x)]), RNG, .045, .05, .01)
    items.append((c, w, 0, trace(x, y, fn, L, ndi.binary_dilation(pmask, iterations=2), 2)))
stage('花瓣', items)

# 7. 花盘与花籽 — thick dabs packed into the seed heads, curling around the centre.
items = []
for cx, cy, r in BALLS:
    m = ((XX - cx) ** 2 + (YY - cy) ** 2 < (r * .86) ** 2)
    for x, y in jittered_grid(m, 3.7):
        a = math.atan2(y - cy, x - cx) + math.pi / 2 + RNG.normal(0, .7)
        c = jitter(vivid(C_FINE[int(y), int(x)], 1.25), RNG, .07, .05, .012)
        items.append((c, RNG.uniform(3.0, 4.2), 2, straight(x, y, a, RNG.uniform(3.5, 6.5), RNG.normal(0, .8))))
for cx, cy, rd, rp in OPEN:
    m = ((XX - cx) ** 2 + (YY - cy) ** 2 < rd ** 2)
    for x, y in jittered_grid(m, 3.2):
        a = math.atan2(y - cy, x - cx) + math.pi / 2 + RNG.normal(0, .35)
        c = jitter(vivid(C_FINE[int(y), int(x)], 1.2), RNG, .06, .05, .01)
        items.append((c, RNG.uniform(2.8, 3.8), 2, straight(x, y, a, RNG.uniform(3, 6), RNG.normal(0, .6))))
stage('花盘与花籽', items)

# 8. 轮廓、提亮与签名
items = []
# light catching the upper-left of each seed head
for cx, cy, r in BALLS:
    for _ in range(int(r * .9)):
        ang, rad = RNG.uniform(math.pi * 1.0, math.pi * 1.6), r * math.sqrt(RNG.uniform(.05, .6))
        x, y = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad
        c = C_FINE[int(y), int(x)] * .55 + np.array([.93, .74, .32]) * .45
        items.append((jitter(c, RNG, .04, .04, .01), RNG.uniform(2.4, 3.2), 2, straight(x, y, RNG.uniform(0, 6.28), RNG.uniform(3, 5))))
# dark accents in the open centres
for cx, cy, rd, rp in OPEN:
    for _ in range(int(rd * 1.6)):
        ang, rad = RNG.uniform(0, 6.283), rd * RNG.uniform(.45, 1.0)
        x, y = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad
        c = C_FINE[int(y), int(x)] * .5
        items.append((jitter(c, RNG, .03, .03, .01), RNG.uniform(1.8, 2.6), 2, straight(x, y, ang + math.pi / 2, RNG.uniform(3, 6))))
# drawing the petal and jug edges with a darker, thinner brush
edge = FRONT & ~ndi.binary_erosion(FRONT, iterations=1)
for x, y in jittered_grid(edge, 7, keep=.55):
    c = C_FINE[int(y), int(x)] * .72
    items.append((jitter(c, RNG, .03, .03, .01), RNG.uniform(1.6, 2.4), 3, trace(x, y, field_angle, RNG.uniform(6, 12), None, 1.5)))
# the jug's own outline, drawn in a darker orange, and its white glint
poly = VASE + [VASE[0]]
for (x0, y0), (x1, y1) in zip(poly[:-1], poly[1:]):
    if min(y0, y1) < 515 or abs(y1 - y0) < 1 and y0 < 600:
        continue
    for k in range(1):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        c = vivid(sample(C_FINE, mx + (4 if mx < 290 else -4), my), 1.2) * .8
        items.append((jitter(c, RNG, .03, .03, .01), 3.0, 0, [(x0 + RNG.normal(0, .6), y0), (mx + RNG.normal(0, .8), my), (x1, y1 + RNG.normal(0, .6))]))
for _ in range(6):
    items.append((np.array([.97, .96, .9]), RNG.uniform(2.5, 3.5), 2, straight(341 + RNG.normal(0, 2), 537 + RNG.normal(0, 3), 1.4 + RNG.normal(0, .3), RNG.uniform(4, 7))))
stage('轮廓与提亮', items)

items = []
# blue table edge, either side of the jug
for x0, x1 in [(0, 196), (386, 560)]:
    for k in range(3):
        xs = np.linspace(x0, x1, 7)
        items.append((np.array([.17, .40, .58]) + RNG.normal(0, .03, 3), 2.1, 3,
                      [(x, table_y(x) + RNG.normal(0, .3) + k * .5) for x in xs]))
# blue band on the jug
xs = np.linspace(207, 380, 9)
items.append((np.array([.20, .38, .62]), 2.0, 3, [(x, 580 + 9 * ((x - 293) / 87) ** 2 * -1 + 6) for x in xs]))
xs = np.linspace(232, 352, 7)
items.append((np.array([.22, .40, .62]), 1.8, 3, [(x, 657 + 4 * ((x - 292) / 60) ** 2 - 4) for x in xs]))
# signature, written by hand in ultramarine
GLYPHS = [
    [(-.5, -1.3), (-.1, -1.65), (.45, 0), (1.15, -1.75)],
    [(1.55, -.9), (1.5, 0)], [(1.62, -1.4), (1.64, -1.3)],
    [(2.05, -.9), (2.05, 0)], [(2.05, -.6), (2.45, -1.0), (2.85, -.6), (2.85, 0)],
    [(4.05, -.8), (3.55, -1.0), (3.25, -.5), (3.45, 0), (3.95, -.1)],
    [(4.35, -.4), (4.95, -.6), (4.65, -1.0), (4.25, -.6), (4.45, 0), (4.95, -.1)],
    [(5.35, -.9), (5.35, 0)], [(5.35, -.6), (5.75, -1.0), (6.15, -.6), (6.15, 0)],
    [(6.95, -1.8), (6.8, -.2), (7.15, .05), (7.55, -.2)], [(6.45, -1.0), (7.45, -1.05)],
]
ox, oy, A, U = 202.0, 552.0, math.radians(17), 7.6
for g in GLYPHS:
    pts = [(ox + (u * math.cos(A) - v * math.sin(A)) * U, oy + (u * math.sin(A) + v * math.cos(A)) * U) for u, v in g]
    items.append((np.array([.16, .33, .63]), 2.0, 3, pts))
stage('签名与蓝线', items, order=False)

meta = {'facts': [
    ['参考方式', '只取构图和大色块：颜色从<b>模糊 3–12 px</b> 的参考图上取'],
    ['误差检查', '<b>无</b>。每一笔落下后不再和原作比对'],
    ['笔宽', '<b>1.6–21</b> px（画布宽 560）'],
    ['工序', '打底 → 墙面 → 桌面 → 花瓶 → 茎叶 → 花瓣 → 花籽 → 轮廓提亮 → 签名'],
]}
n = pack(strokes, stages, meta, BUILD / 'real.json')
print('strokes', n, [(s[1], s[0]) for s in stages])
