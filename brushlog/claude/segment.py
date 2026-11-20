"""Rough region map of the reference: wall, table, vase, bouquet. Used only to decide where each layer goes."""
from common import *
import colorsys

def poly_mask(pts, w=W, h=H):
    from matplotlib.path import Path as MP
    yy, xx = np.mgrid[0:h, 0:w]
    return MP(pts).contains_points(np.c_[xx.ravel() + .5, yy.ravel() + .5]).reshape(h, w)

# Vase silhouette, traced by eye from the reference (reference px / 2.5).
VASE = [(x / 2.5, y / 2.5) for x, y in [(520, 1150), (505, 1230), (485, 1320), (482, 1400), (500, 1480), (545, 1570),
        (600, 1630), (650, 1652), (820, 1652), (880, 1625), (930, 1560), (962, 1470), (968, 1380), (955, 1290),
        (925, 1210), (905, 1150)]]

def table_y(x):
    return 567 + 8 * x / 560

def regions(ref):
    b = blur(ref, 2.5)
    hsv = np.array([colorsys.rgb_to_hsv(*c) for c in b.reshape(-1, 3)]).reshape(H, W, 3)
    h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    yy, xx = np.mgrid[0:H, 0:W]
    table = yy > table_y(xx) + 1.5
    vase = poly_mask(VASE)
    wallish = (s < .5) & (v > .74) & (h > 30) & (h < 62)
    bouquet = ~wallish & ~table
    bouquet = ndi.binary_opening(bouquet, iterations=1)
    bouquet = ndi.binary_closing(bouquet, iterations=2)
    green = bouquet & (h > 62) & (s > .25)
    return dict(table=table, vase=vase, bouquet=bouquet, green=green, wall=~bouquet & ~table & ~vase, hsv=hsv)

if __name__ == '__main__':
    ref = reference()
    R = regions(ref)
    img = np.zeros((H, W, 3), np.float32) + .9
    img[R['wall']] = (.95, .92, .7)
    img[R['table']] = (.7, .55, .2)
    img[R['vase']] = (.9, .6, .3)
    img[R['bouquet'] & ~R['vase']] = (.6, .35, .1)
    img[R['bouquet'] & R['vase']] = (.45, .2, .05)
    img[R['green']] = (.3, .6, .3)
    save_png(BUILD / 'regions.png', np.concatenate([img, ref], 1))
