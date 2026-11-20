"""Shared helpers: image IO without Pillow, blur, orientation fields, stroke packing."""
import json, struct, zlib, math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
BUILD = HERE / 'build'
W, H = 560, 710  # painting coordinate space (reference 1400x1775 / 2.5)


def load_bmp(path):
    b = Path(path).read_bytes()
    off = struct.unpack_from('<I', b, 10)[0]
    w, h = struct.unpack_from('<ii', b, 18)
    bpp = struct.unpack_from('<H', b, 28)[0] // 8
    row = (w * bpp + 3) // 4 * 4
    a = np.frombuffer(b, np.uint8, count=row * abs(h), offset=off).reshape(abs(h), row)
    a = a[:, :w * bpp].reshape(abs(h), w, bpp)[:, :, [2, 1, 0]]
    if h > 0:
        a = a[::-1]
    return a.astype(np.float32) / 255.0


def save_png(path, img):
    img = np.clip(np.asarray(img) * 255 + .5, 0, 255).astype(np.uint8)
    if img.ndim == 2:
        img = np.stack([img] * 3, -1)
    h, w, _ = img.shape
    raw = b''.join(b'\x00' + img[y].tobytes() for y in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def reference():
    return load_bmp(BUILD / 'ref560.bmp')


def blur(img, s):
    if s <= 0:
        return img.copy()
    if img.ndim == 3:
        return np.stack([ndi.gaussian_filter(img[..., c], s, mode='nearest') for c in range(img.shape[2])], -1)
    return ndi.gaussian_filter(img, s, mode='nearest')


def luminance(img):
    return img[..., 0] * .299 + img[..., 1] * .587 + img[..., 2] * .114


def orientation(img, sigma_grad=1.5, sigma_tensor=6):
    """Edge-tangent angle field from the smoothed structure tensor."""
    L = ndi.gaussian_filter(luminance(img), sigma_grad)
    gx, gy = ndi.sobel(L, 1), ndi.sobel(L, 0)
    jxx = ndi.gaussian_filter(gx * gx, sigma_tensor)
    jyy = ndi.gaussian_filter(gy * gy, sigma_tensor)
    jxy = ndi.gaussian_filter(gx * gy, sigma_tensor)
    theta = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2  # tangent = perpendicular to gradient
    lam1 = 0.5 * (jxx + jyy + np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2))
    lam2 = 0.5 * (jxx + jyy - np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2))
    coherence = (lam1 - lam2) / (lam1 + lam2 + 1e-6)
    return theta, coherence


def sample(img, x, y):
    xi = int(min(max(round(x), 0), img.shape[1] - 1))
    yi = int(min(max(round(y), 0), img.shape[0] - 1))
    return img[yi, xi]


def hexcolor(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return '%02x%02x%02x' % tuple(int(v * 255 + .5) for v in c[:3])


def pack(strokes, stages, meta, path):
    """strokes: list of (rgb, width, kind, [(x,y),...]). Coordinates kept to 0.1 px."""
    out = []
    for rgb, w, kind, pts in strokes:
        flat = []
        for x, y in pts:
            flat += [round(float(x), 1), round(float(y), 1)]
        out.append([hexcolor(rgb), round(float(w), 2), int(kind)] + flat)
    data = {'W': W, 'H': H, 'stages': stages, 'meta': meta, 'strokes': out}
    Path(path).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    return len(out)


def rgb2hsv(c):
    import colorsys
    return colorsys.rgb_to_hsv(*[float(v) for v in c[:3]])


def hsv2rgb(h, s, v):
    import colorsys
    return np.array(colorsys.hsv_to_rgb(h % 1.0, min(max(s, 0), 1), min(max(v, 0), 1)))


def jitter(c, rng, dv=.05, ds=.05, dh=.012):
    h, s, v = rgb2hsv(c)
    return hsv2rgb(h + rng.normal(0, dh), s + rng.normal(0, ds), v + rng.normal(0, dv))
