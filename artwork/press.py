"""A small screen-print kit. Coordinates are 1920 x 1080 and render at 4K.

A scene is a handful of flat inks: a sky blend, a sun, misty layers and a black
foreground whose lit edges are scratched back in with a single rim color.
"""
import io
import os
import re
import subprocess
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

# SCALE=1 gives a quick 1080p draft.
S = int(os.environ.get("SCALE", 2))
W, H = 1920 * S, 1080 * S
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32) / S
COLS = np.arange(W, dtype=np.float32) / S


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(np.clip(v, 0, 1) * 255) for v in c)


def mix(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(stops, t):
    """Blend through [(position, color), ...]."""
    p = [s[0] for s in stops]
    c = np.array([rgb(s[1]) for s in stops])
    return np.stack([np.interp(t, p, c[:, i]) for i in range(3)], -1).astype(np.float32)


def svg(body, box=None):
    """Rasterize SVG markup. box is a pixel window (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box or (0, 0, W, H)
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{x1 - x0}" height="{y1 - y0}" '
           f'viewBox="{x0 / S} {y0 / S} {(x1 - x0) / S} {(y1 - y0) / S}">{body}</svg>')
    out = subprocess.run(["rsvg-convert", "--unlimited"], input=doc.encode(),
                         capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(out)).convert("RGBA"), np.float32) / 255


def bounds(d, pad=4):
    """Pixel window around path data made only of absolute coordinate pairs."""
    v = np.array(re.findall(r"-?\d+\.?\d*", d), float)
    x, y = v[0::2] * S, v[1::2] * S
    x0, x1 = np.clip([x.min() - pad, x.max() + pad], 0, W).astype(int)
    y0, y1 = np.clip([y.min() - pad, y.max() + pad], 0, H).astype(int)
    return (x0, y0, x1, y1) if x1 - x0 > 2 and y1 - y0 > 2 else None


def mask(d, box=None):
    return svg(f'<path d="{d}" fill="#fff"/>', box)[..., 3]


def over(base, layer, alpha=1.0):
    a = layer[..., 3:] * alpha
    base *= 1 - a
    base += layer[..., :3] * a


def tint(base, color, a):
    a = a[..., None]
    base *= 1 - a
    base += color * a


def noise(seed, sx, sy=None, octaves=4, angle=0, box=None):
    """Fractal noise in 0..1. sx and sy are feature sizes, angle turns the grain."""
    rng = np.random.default_rng(seed)
    sy = sy or sx
    bx, by, x1, y1 = box or (0, 0, W, H)
    w, h = x1 - bx, y1 - by
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0
    ca, sa = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    diag = np.hypot(W, H) * 1.5
    for o in range(octaves):
        cw, ch = max(1.2, sx * S / 2**o), max(1.2, sy * S / 2**o)
        g = rng.random((int(diag / ch) + 6, int(diag / cw) + 6)).astype(np.float32)
        ox, oy = g.shape[1] * .22, g.shape[0] * .45
        if not angle:
            ox = oy = 1.5
        im = Image.fromarray(g).transform(
            (w, h), Image.AFFINE,
            (ca / cw, sa / cw, ox + (ca * bx + sa * by) / cw,
             -sa / ch, ca / ch, oy + (ca * by - sa * bx) / ch), Image.BICUBIC)
        out += np.asarray(im) * amp
        total += amp
        amp *= .5
    return np.clip(out / total, 0, 1)


def blur(a, r):
    if r < 6:
        return nd.gaussian_filter(a, r * S)
    k = 4 * S
    small = np.asarray(Image.fromarray(a.astype(np.float32)).resize((W // k, H // k), Image.BOX))
    small = nd.gaussian_filter(small, r * S / k)
    return np.asarray(Image.fromarray(small).resize((W, H), Image.BICUBIC))


def cover(v, share):
    """Threshold that leaves the given share of v above it."""
    return np.quantile(v[::8, ::8], 1 - share)


# Paths

def spline(pts, step=10):
    p = np.array(pts, float)
    t = np.linspace(0, len(p) - 1, step * (len(p) - 1) + 1)
    i = np.clip(t.astype(int), 0, len(p) - 2)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    a, b, c, d, f = q[i], q[i + 1], q[i + 2], q[i + 3], (t - i)[:, None]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2
                 + (3 * b - a - 3 * c + d) * f**3)


def poly(pts):
    return "M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + "Z"


def curve(pts):
    """Closed Catmull-Rom path. A third value of 1 marks a hard corner."""
    q = [(p[0], p[1], len(p) > 2) for p in pts]
    n = len(q)
    d = f"M{q[0][0]:.2f},{q[0][1]:.2f}"
    for i in range(n):
        a, b, c, e = q[i - 1], q[i], q[(i + 1) % n], q[(i + 2) % n]
        t1 = (0, 0) if b[2] else ((c[0] - a[0]) / 6, (c[1] - a[1]) / 6)
        t2 = (0, 0) if c[2] else ((e[0] - b[0]) / 6, (e[1] - b[1]) / 6)
        d += (f"C{b[0] + t1[0]:.2f},{b[1] + t1[1]:.2f} {c[0] - t2[0]:.2f},{c[1] - t2[1]:.2f} "
              f"{c[0]:.2f},{c[1]:.2f}")
    return d + "Z"


def ribbon(xy, r):
    n = np.gradient(xy, axis=0)[:, ::-1] * (-1, 1)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6
    r = np.asarray(r)[:, None]
    return poly(np.vstack([xy + n * r, (xy - n * r)[::-1]]))


def stroke(pts, w, color, op=1, taper=True):
    xy = spline(pts)
    r = w / 2 * (np.sin(np.linspace(.12, np.pi - .06, len(xy))) ** .8 if taper else np.ones(len(xy)))
    return f'<path d="{ribbon(xy, r)}" fill="{color}" fill-opacity="{op}"/>'


def limb(pts):
    """Path around a smooth centerline whose points carry a radius: (x, y, r)."""
    v = spline(pts)
    xy, r = v[:, :2], np.maximum(v[:, 2], .3)
    cap = lambda p, q, rad: [p + rad * np.array([np.cos(a), np.sin(a)]) for a in
                             np.arctan2(*(p - q)[::-1]) + np.linspace(-np.pi / 2, np.pi / 2, 9)]
    n = np.gradient(xy, axis=0)[:, ::-1] * (-1, 1)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6
    side = r[:, None]
    end, start = cap(xy[-1], xy[-2], r[-1]), cap(xy[0], xy[1], r[0])
    return poly(np.vstack([xy - n * side * -1, end[::-1], (xy - n * side)[::-1], start[::-1]]))


# Sky

def sky(stops, seed=1, horizon=640):
    n = noise(seed, 240, 120, 4) - .5
    img = ramp(stops, np.clip((YY + n * 90) / horizon, 0, 1.4))
    return img


def sun(img, x, y, r, color, sky_tint=.0, seed=5, bands=.5):
    d = np.hypot(XX - x, YY - y)
    a = np.clip((r - d) * S + .5, 0, 1)
    c = rgb(color)
    tex = noise(seed, 46, 30, 5) - .5
    lines = smooth(.6, .72, noise(seed + 1, 150, 2.2, 3)) * smooth(-.1, .9, (YY - y) / r) * bands
    disc = c * (1 + tex * .16)[..., None]
    disc = mix(disc, img, (lines * .5)[..., None])
    img[:] = mix(img, disc, a[..., None])
    return a


def clouds(img, color, seed, share=.1, angle=-13, top=0, bottom=560, op=.85, size=1.0):
    """Dry-brush streaks: a broad mask broken up by grain along the stroke."""
    big = noise(seed, 560 * size, 130 * size, 2, angle)
    body = noise(seed + 1, 230 * size, 22 * size, 5, angle)
    dry = noise(seed + 2, 60, 2.4, 3, angle)
    v = big * .75 + body * .75 + (dry - .5) * .3
    v = v - .5 * (1 - smooth(top - 60, top + 40, YY) * smooth(bottom + 60, bottom - 60, YY))
    t = cover(v, share)
    a = smooth(t, t + .035, v)
    inner = smooth(t, t + .22, v)
    tint(img, rgb(color), a * op * (.72 + .28 * inner))


# Land

def _grid(seed, nz, nx, cell, octaves, ridged):
    rng = np.random.default_rng(seed)
    out, amp, tot, prev = np.zeros((nz, nx), np.float32), 1.0, 0, 1.0
    for o in range(octaves):
        c = cell / 2**o
        if c < 1.5:
            break
        g = rng.random((int(nz / c) + 5, int(nx / c) + 5)).astype(np.float32)
        v = np.asarray(Image.fromarray(g).transform((nx, nz), Image.AFFINE, (1 / c, 0, 1.5, 0, 1 / c, 1.5), Image.BICUBIC))
        if ridged:
            v = (1 - np.abs(2 * v - 1).clip(0, 1)) ** 2
            v = v * prev
            prev = np.clip(v * 1.8, .25, 1)
        out += v * amp
        tot += amp
        amp *= .52
    return out / tot


def mountains(img, seed, base, peaks, snow, shade, mist, light=(-.6, -.5), snowline=.35,
              share=.36, fade=.55, depth=300, tilt=.16, rough=1.0):
    """Ray-marched terrain, thresholded into two inks like carved snow.

    peaks holds (x, height, spread) in design units.
    """
    nx, nz = 1920, depth
    x = np.arange(nx, dtype=np.float32)
    z = np.arange(nz, dtype=np.float32)[:, None]
    q = np.random.default_rng(seed)
    env = np.full((nz, nx), 6, np.float32)
    for px, ph, sp in peaks:
        zc = nz * q.uniform(.45, .7)
        d = np.hypot((x - px) / sp, (z - zc) / (sp * .62))
        env = np.maximum(env, ph * np.clip(1 - d, 0, 1) ** 1.12)
    r = _grid(seed, nz, nx, 150, 7, True)
    w1, w2 = _grid(seed + 1, nz, nx, 70, 4, False) - .5, _grid(seed + 2, nz, nx, 70, 4, False) - .5
    zz, xx = np.mgrid[0:nz, 0:nx].astype(np.float32)
    r = nd.map_coordinates(r, [zz + w1 * 46, xx + w2 * 46], order=1, mode="reflect")
    r = .56 * nd.gaussian_filter(r, 8) / .9 + .44 * r
    env = nd.gaussian_filter(env, 5)
    h = env * (.3 + rough * 1.35 * r) + 12 * r
    gully = nd.gaussian_filter(h, 5) - nd.gaussian_filter(h, .8)
    gully /= gully.std() + 1e-6
    gz, gx = np.gradient(nd.gaussian_filter(h, .7))
    nrm = 1 / np.sqrt(1 + gx**2 + gz**2)
    lit = (gx * -light[0] + gz * .3 + .4) * nrm
    y = base - z * tilt - h
    env_y = np.minimum.accumulate(y, 0)
    X = COLS.clip(0, nx - 1.01)
    xi = X.astype(int)
    f = X - xi
    ey = env_y[:, xi] * (1 - f) + env_y[:, xi + 1] * f
    rows = np.arange(H, dtype=np.float32) / S
    idx = np.empty((H, W), np.int32)
    for c in range(W):
        idx[:, c] = np.searchsorted(-ey[:, c], -rows, side="left")
    hit = idx < nz
    top = ey[-1]
    a = np.clip((YY - top[None]) * S + .5, 0, 1) * (YY < base + 2)
    idx = idx.clip(0, nz - 1)
    ci = np.broadcast_to(xi, idx.shape)
    L = lit[idx, ci] + .16 * np.clip(gully, -2, 2)[idx, ci]
    alt = (h / max(p[1] for p in peaks))[idx, ci]
    L = nd.gaussian_filter(L, .5 * S)
    n = noise(seed + 9, 14, 7, 4, 35) - .5
    v = L + n * .34 + (alt - snowline) * .55
    t = np.quantile(v[(a > .5) & hit], 1 - share) if hit.any() else 0
    s = smooth(t - .015, t + .035, v)
    mid = smooth(t - .22, t - .02, v) * .22
    col = mix(rgb(shade), rgb(snow), np.clip(s + mid, 0, 1)[..., None])
    m = smooth(base - max(p[1] for p in peaks) * fade, base, YY)
    col = mix(col, rgb(mist), (m * .95)[..., None])
    img[:] = mix(img, col, a[..., None])
    tint(img, rgb(mist), smooth(base - 1, base + 2, YY) * .97)
    return top


def ridge(seed, y, amp, slope=0, scale=520, rough=.5, bend=None):
    """A ridge line as one height per pixel column."""
    q = np.random.default_rng(seed)
    out, a, tot = np.zeros(W, np.float32), 1.0, 0
    for o in range(6):
        k = max(4, int(1920 / scale * 2**o) + 3)
        out += a * (nd.gaussian_filter1d(np.interp(COLS, np.linspace(0, 1920, k), q.random(k)), 6 * S / (o + 1)) - .5)
        tot += a
        a *= rough
    r = y - amp * out / tot * 2 + slope * (COLS - 960)
    return r + (bend(COLS) if bend else 0)


def treeline(seed, height, gap, jitter=.6):
    """Conifer tops along a ridge, returned as height per pixel column."""
    q = np.random.default_rng(seed)
    out = np.zeros(W, np.float32)
    x = -10.0
    group = q.random(64)
    while x < 1930:
        g = np.interp(x / 1920 * 63, np.arange(64), group)
        h = height * (.22 + 1.3 * jitter * q.random() ** 2.4 + .55 * g)
        w = max(h * q.uniform(.15, .3), .8)
        a, b = max(int((x - w) * S), 0), min(int((x + w) * S) + 1, W)
        if b > a:
            t = 1 - np.abs(COLS[a:b] - x) / w
            # Boughs step outward down the trunk.
            k = 5
            steps = (np.floor(t * k) + .45 + .55 * ((t * k) % 1) ** .5) / k
            out[a:b] = np.maximum(out[a:b], h * np.clip(steps, 0, 1))
        x += gap * (.3 + 1.5 * q.random() ** 1.6)
    return out


def hill(img, r, seed, dark, mist, fade=120, tree=14, gap=5, rows=3, op=1.0, floor=None):
    """One misty layer. Trees stand along the ridge and again in rows below it."""
    d, m = rgb(dark), rgb(mist)
    drift = (noise(seed + 70, 260, 34, 4) - .5) * fade * .7
    for k in range(rows + 1):
        rr = r + (k * fade * .2 + (nd.gaussian_filter1d(np.random.default_rng(seed + k).random(W), 26 * S) - .5) * 160 * (k > 0))
        t = treeline(seed + 11 * k, tree * (1 - .1 * k), gap, .6) if tree else 0
        a = np.clip((YY - (rr - t)[None]) * S + .5, 0, 1) * op
        if floor is not None:
            a = a * np.clip((floor[None] - YY) * S + .5, 0, 1)
        f = smooth(0, fade, YY - r[None] + drift)[..., None]
        if k == 0:
            grain = (noise(seed + 71, 9, 4, 3) - .5)
            c = mix(d * (1 + grain * .3)[..., None], m, f * .96)
            img[:] = mix(img, c, a[..., None])
        else:
            tint(img, d, a * (.5 * (1 - f[..., 0]) ** 1.3))


def river(img, pts, color, shade, seed=3):
    """pts holds (x, y, half width) from far to near."""
    v = spline(pts, 24)
    q = np.random.default_rng(seed)
    wob = nd.gaussian_filter1d(q.normal(size=(len(v), 2)), 2, axis=0) * v[:, 2:3] * .5
    left = np.c_[v[:, 0] - v[:, 2] + wob[:, 0], v[:, 1]]
    right = np.c_[v[:, 0] + v[:, 2] + wob[:, 1], v[:, 1]]
    m = mask(poly(np.vstack([left, right[::-1]])))
    dep = smooth(v[0, 1], v[-1, 1], YY)
    n = noise(seed, 90, 2.6, 4)
    c = mix(rgb(color), rgb(shade), (smooth(.5, .68, n) * .55 * dep + dep * .25)[..., None])
    img[:] = mix(img, c, m[..., None])


def haze(img, color, y, spread, amount, seed=50):
    tint(img, rgb(color), np.exp(-((YY - y) / spread) ** 2) * amount * (.55 + .9 * noise(seed, 420, 40, 4)).clip(0, 1))


def pine(x, b, h, color, seed, lean=0, bare=.12, spread=.2):
    """A ragged conifer built from drooping boughs of short needle strokes."""
    q = np.random.default_rng(seed)
    o = [f'<path d="M{x - h * .014:.1f},{b} L{x + lean:.1f},{b - h:.1f} L{x + h * .014:.1f},{b}Z"/>']
    y = .02
    while y < 1 - bare:
        w = h * spread * (y ** .72) * q.uniform(.55, 1.2)
        cy, cx = b - h * (1 - y), x + lean * (1 - y)
        for s in (-1, 1):
            if q.random() < .08:
                continue
            L = w * q.uniform(.7, 1.1)
            dr = L * q.uniform(.12, .42)
            n = max(3, int(L / (h * .012)))
            top, bot = [], []
            for i in range(n + 1):
                t = i / n
                px, py = cx + s * L * t, cy + dr * t**1.5
                th = h * .011 * (1 - t) + h * .004
                top.append((px, py - th * q.uniform(.2, 1.3)))
                bot.append((px - s * L / n * q.uniform(0, .6), py + th * q.uniform(.8, 3.2)))
            o.append(f'<path d="{poly(top + bot[::-1])}"/>')
        y += q.uniform(.018, .042)
    return f'<g fill="{color}">{"".join(o)}</g>'


def old_pine(x, b, h, color, seed, side=1, first=.12, last=.75, reach=.4, trunk=.026):
    """A tall foreground pine: bare trunk, irregular limbs and ragged needle pads."""
    q = np.random.default_rng(seed)
    c = [(x, b, h * trunk), (x + side * h * .012, b - h * .5, h * trunk * .72), (x + side * h * .03, b - h, h * trunk * .3)]
    o = [f'<path d="{limb(c)}"/>']

    def pad(px, py, w):
        n = 15
        a = np.linspace(0, 2 * np.pi, n, endpoint=False) + q.normal(size=n) * .12
        r = q.uniform(.55, 1.25, n)
        flat = np.where(np.sin(a) > 0, .24, .42)
        o.append(f'<path d="{poly(np.c_[px + np.cos(a) * r * w, py + np.sin(a) * r * w * flat])}"/>')
        for _ in range(int(w * 1.1)):
            t = q.uniform(0, 2 * np.pi)
            sx, sy = px + np.cos(t) * w * .8, py + np.sin(t) * w * .28
            l = q.uniform(.25, .6) * w
            u = t + q.normal() * .5
            o.append(f'<path d="M{sx - 1.1:.1f},{sy:.1f}L{sx + np.cos(u) * l:.1f},{sy + np.sin(u) * l * .7:.1f}L{sx + 1.1:.1f},{sy + 1:.1f}Z"/>')

    y, k = first, 0
    while y < last:
        s = side if k % 3 else -side
        L = h * reach * q.uniform(.3, 1) * (.5 + .6 * np.sin(np.pi * min(1, (y - first) / (last - first) * .8 + .2)))
        cy, cx = b - h * (1 - y), x + side * h * .02 * (1 - y)
        ey = cy + L * q.uniform(.0, .34)
        pts = [(cx, cy, h * .0055), (cx + s * L * .3, mix(cy, ey, .1) - L * .05, h * .004),
               (cx + s * L * .65, mix(cy, ey, .55) - L * q.uniform(0, .06), h * .0028), (cx + s * L, ey, h * .001)]
        o.append(f'<path d="{limb(pts)}"/>')
        line = spline([p[:2] for p in pts], 14)
        t = q.uniform(.22, .38)
        while t < 1.02:
            px, py = line[min(int(t * (len(line) - 1)), len(line) - 1)]
            pad(px + q.normal() * 3, py - h * .004 + q.normal() * h * .004, h * q.uniform(.012, .026) * (1.15 - .5 * t))
            if q.random() < .4:
                l2 = h * q.uniform(.02, .05)
                ex, ey2 = px + s * l2, py + q.uniform(-.5, .7) * l2
                o.append(f'<path d="{limb([(px, py, h * .0016), ((px + ex) / 2, (py + ey2) / 2 - 2, h * .0012), (ex, ey2, h * .0008)])}"/>')
                pad(ex, ey2, h * q.uniform(.01, .018))
            t += q.uniform(.05, .12)
        y += q.uniform(.028, .07)
        k += 1
    return f'<g fill="{color}">{"".join(o)}</g>'


# Foreground ink

class Ink:
    """Black shapes whose lit edges are scratched back in with the rim color."""

    def __init__(self, img, ink, rim, light=(.75, -.6), glow=1.0):
        self.img, self.ink, self.rim = img, rgb(ink), rgb(rim)
        n = np.hypot(*light)
        self.l = (light[0] / n, light[1] / n)
        self.glow = glow

    def rock(self, pts, seed=1, angle=20, jag=7, reach=34, amount=1.0, lit=.42,
             cell=46, stretch=2.2):
        """A boulder or cliff. angle is the direction the strata run in degrees."""
        q = np.random.default_rng(seed)
        p = np.array([(a[0], a[1]) for a in pts], float)
        p = np.vstack([p, p[:1]])
        out = []
        for a, b in zip(p[:-1], p[1:]):
            n = max(2, int(np.hypot(*(b - a)) / 9))
            t = np.linspace(0, 1, n, endpoint=False)[:, None]
            seg = a + (b - a) * t
            j = nd.gaussian_filter1d(q.normal(size=(n, 2)), .8, axis=0) * jag
            j[0] = 0
            out.append(seg + j)
        d = poly(np.vstack(out))
        b = bounds(d)
        a = mask(d, b)
        box = np.s_[b[1]:b[3], b[0]:b[2]]
        dist = nd.distance_transform_edt(np.pad(a > .5, 1))[1:-1, 1:-1].astype(np.float32) / S
        lx, ly = self.l
        # Facets: stretched cells whose light-facing borders carry the scratches.
        gy, gx = np.mgrid[b[1] / S:b[3] / S:2, b[0] / S:b[2] / S:2].astype(np.float32)
        ca, sa = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        sh = gx.shape
        wa = nd.gaussian_filter(q.normal(size=sh), 9) * 9 * 34 + nd.gaussian_filter(q.normal(size=sh), 2) * 2 * 6
        wb = nd.gaussian_filter(q.normal(size=sh), 9) * 9 * 34 + nd.gaussian_filter(q.normal(size=sh), 2) * 2 * 6
        px, py = gx + wa, gy + wb
        u, v = (px * ca + py * sa) / (cell * stretch), (-px * sa + py * ca) / cell
        face = np.zeros(sh, np.float32)
        for lvl, (sc, wt) in enumerate(((1, 1.0), (.42, .6))):
            U, V = u / sc, v / sc
            m = int((np.ptp(U) + 2) * (np.ptp(V) + 2))
            cen = np.c_[q.uniform(U.min() - 1, U.max() + 1, m), q.uniform(V.min() - 1, V.max() + 1, m)]
            d2, idx = cKDTree(cen).query(np.c_[U.ravel(), V.ravel()], k=2)
            edge = (d2[:, 1] - d2[:, 0]).reshape(sh) * cell * sc
            c0 = cen[idx[:, 0]]
            du, dv = (U.ravel() - c0[:, 0]) * stretch, V.ravel() - c0[:, 1]
            dx, dy = du * ca - dv * sa, du * sa + dv * ca
            to = ((dx * lx + dy * ly) / (np.hypot(dx, dy) + 1e-3)).reshape(sh)
            up = q.random(m)[idx[:, 0]].reshape(sh)
            wide = (4 + 15 * up) * sc ** .5
            face += wt * np.exp(-edge / wide) * smooth(.1, .8, to) * (.35 + .8 * up)
        up2 = lambda z: np.asarray(Image.fromarray(z.astype(np.float32)).resize((a.shape[1], a.shape[0]), Image.BICUBIC))
        face = up2(face)
        t = np.clip(dist / reach, 0, 1)
        h = nd.gaussian_filter(reach * np.sqrt(1 - (1 - t) ** 2), 1.2 * S)
        ny, nx = np.gradient(h, 1 / S)
        lam = (-nx * lx - ny * ly) / np.sqrt(1 + nx**2 + ny**2)
        near = np.exp(-dist / reach) * np.clip(lam + .25, 0, 1)
        patch = smooth(.4, .66, noise(seed + 7, 150, 80, 3, angle, b))
        grain = noise(seed + 5, 24, 1.9, 4, angle, b) - .5
        fine = noise(seed + 6, 7, 1.3, 3, angle, b) - .5
        w = near * .95 + face * (.12 + .5 * patch + .6 * near)
        s = smooth(lit, lit + .09, w + grain * .75 + fine * .45) * np.clip(w * 2.2, 0, 1) * amount
        c = mix(self.ink, self.rim, np.clip(s * .95 + w * .05, 0, 1)[..., None] * self.glow)
        self.img[box] = mix(self.img[box], c, a[..., None])

    def part(self, d, seed=1, bulge=9, folds=0, fold_n=4, fold_angle=None, lit=.58, tone=.1,
             grain=.42, color=None, rim=None, amount=1.0, back=.12,
             etch=.26, etch_angle=74, es=1.0):
        """A clothed or solid form. back adds a little light from the viewer side."""
        b = bounds(d)
        if not b:
            return None
        a = mask(d, b)
        box = np.s_[b[1]:b[3], b[0]:b[2]]
        dist = nd.distance_transform_edt(np.pad(a > .5, 1))[1:-1, 1:-1].astype(np.float32) / S
        t = np.clip(dist / bulge, 0, 1)
        h = bulge * np.sqrt(1 - (1 - t) ** 2)
        if folds:
            if fold_angle is None:
                on = a > .5
                has = on.any(1)
                l = np.where(has, on.argmax(1), 0).astype(np.float32)
                r = np.where(has, a.shape[1] - on[:, ::-1].argmax(1), 1).astype(np.float32)
                l, r = nd.gaussian_filter1d(l, 9 * S), nd.gaussian_filter1d(r, 9 * S)
                u = (np.arange(a.shape[1])[None] - l[:, None]) / np.maximum(r - l, 6 * S)[:, None]
                v = np.linspace(0, 1, a.shape[0], dtype=np.float32)[:, None]
                q = np.random.default_rng(seed)
                f = 0
                for i in range(3):
                    p1, p2 = q.random(2) * 6.28
                    f = f + np.sin(6.283 * fold_n * (.6 + .5 * i) * u + p1 + 1.8 * np.sin(v * 4 + p2)) / (1 + i)
                h = h + folds * f * (.3 + .7 * v)
            else:
                f = noise(seed + 40, 90, 90 / fold_n, 3, fold_angle, b) - .5
                h = h + folds * 7 * f
        h = nd.gaussian_filter(h, 1.0 * S)
        gy, gx = np.gradient(h, 1 / S)
        nz = 1 / np.sqrt(1 + gx**2 + gy**2)
        lam = (-gx * self.l[0] - gy * self.l[1]) * nz + nz * back
        n = (noise(seed + 60, 11, 3, 3, 62, b) - .5) * .7 + (noise(seed + 61, 34, 15, 3, 70, b) - .5) * 1.3
        base = self.ink if color is None else rgb(color)
        hi = self.rim if rim is None else rgb(rim)
        s = smooth(lit, lit + .14, lam + n * grain) * amount
        half = smooth(-.05, lit + .1, lam + n * .3) * tone
        if etch:
            e = noise(seed + 80, 150 * es, 13 * es, 2, etch_angle, b)
            w = .007 + .012 * smooth(.35, .7, noise(seed + 81, 40 * es, 40 * es, 2, 0, b))
            line = np.maximum(np.exp(-((e - .47) / w) ** 2), np.exp(-((e - .6) / w) ** 2))
            line *= smooth(.36, .6, noise(seed + 82, 34 * es, 34 * es, 3, 0, b)) * (.3 + .7 * smooth(-.4, .5, lam))
            s = np.maximum(s, line * etch * amount * smooth(0, 3 * es, dist))
        c = mix(base, hi, np.clip(s * .92 + half, 0, 1)[..., None] * self.glow)
        self.img[box] = mix(self.img[box], c, a[..., None])
        return box, a

    def draw(self, body, op=1.0):
        over(self.img, svg(body), op)

    def grass(self, x0, x1, y, n, lo, hi, seed, wind=.25, lit=.35, heads=0, w=1.5):
        q = np.random.default_rng(seed)
        out = []
        clump = q.random(40)
        for _ in range(n):
            x = q.uniform(x0, x1)
            c = np.interp((x - x0) / (x1 - x0) * 39, np.arange(40), clump)
            hh = q.uniform(lo, hi) * (.3 + .9 * c)
            yy = (y(x) if callable(y) else y) + q.random() * 5
            b = q.normal(wind, .28) * hh
            ww = w * q.uniform(.5, 1.1)
            col = hexc(mix(self.ink, self.rim, q.uniform(.55, 1) if q.random() < lit else q.uniform(0, .1)))
            tx, ty = x + b, yy - hh
            out.append(f'<path d="M{x - ww:.1f},{yy:.1f}Q{x + b * .15:.1f},{yy - hh * .65:.1f} {tx:.1f},{ty:.1f}Q{x + b * .25 + ww:.1f},{yy - hh * .55:.1f} {x + ww:.1f},{yy:.1f}Z" fill="{col}"/>')
            if heads and q.random() < heads:
                for k in range(5):
                    out.append(f'<ellipse cx="{tx - b * .05 * k:.1f}" cy="{ty + hh * .035 * k:.1f}" rx="{1.1 + .3 * k:.1f}" ry="{2.4:.1f}" fill="{col}"/>')
        self.draw("".join(out))


class Fig:
    """Places a figure drawn in local units, feet at 0,0 and about 540 tall."""

    def __init__(self, ink, x, y, k=1.0, flip=1, **kw):
        self.i, self.x, self.y, self.k, self.f, self.kw, self.buf = ink, x, y, k, flip, kw, []
        self.cov = np.zeros((H, W), np.float32)

    def at(self, x, y):
        return self.x + x * self.k * self.f, self.y + y * self.k

    def flush(self):
        """Draw queued strokes. Highlights stay inside the figure."""
        while self.buf:
            clip = self.buf[0][1]
            n = next((i for i, v in enumerate(self.buf) if v[1] != clip), len(self.buf))
            run, self.buf = "".join(v[0] for v in self.buf[:n]), self.buf[n:]
            b = bounds("".join(re.findall(r' d="([^"]+)"', run)))
            if not b:
                continue
            box = np.s_[b[1]:b[3], b[0]:b[2]]
            lay = svg(run, b)
            a = lay[..., 3]
            if clip:
                a = a * self.cov[box]
            else:
                self.cov[box] = np.maximum(self.cov[box], a)
            if clip:
                a = a * (.12 + .66 * smooth(.36, .6, noise(77, 26, 9, 3, 60, b)))
            self.i.img[box] = mix(self.i.img[box], lay[..., :3], a[..., None])

    def _part(self, d, kw):
        self.flush()
        kw = {**self.kw, **kw}
        kw["bulge"] = kw.get("bulge", 10) * self.k
        kw["folds"] = kw.get("folds", 0) * self.k
        kw["es"] = kw.get("es", 1) * self.k
        if "etch_angle" in kw:
            kw["etch_angle"] *= self.f
        hit = self.i.part(d, **kw)
        if hit:
            self.cov[hit[0]] = np.maximum(self.cov[hit[0]], hit[1])

    def p(self, pts, **kw):
        self._part(curve([(*self.at(p[0], p[1]), *p[2:]) for p in pts]), kw)

    def l(self, pts, wob=0, **kw):
        """A limb. wob bunches the cloth along its length."""
        if wob:
            v = spline(pts, 7)
            q = np.random.default_rng(int(abs(pts[0][0] * 7 + pts[-1][1] * 3)))
            n = nd.gaussian_filter1d(q.normal(size=(len(v), 2)), 1.1, axis=0)
            v[1:-1, 2] *= 1 + wob * n[1:-1, 0]
            v[1:-1, 0] += wob * 9 * n[1:-1, 1]
            pts = v[::2] if len(v) % 2 else np.vstack([v[::2], v[-1:]])
        a, b = pts[0], pts[-1]
        kw.setdefault("etch_angle", (np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])) + 58))
        self._part(limb([(*self.at(p[0], p[1]), p[2] * self.k) for p in pts]), kw)

    def boot(self, x, y, s=1.0, tilt=0, **kw):
        """Side view, heel under x, sole on y."""
        c, n = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
        out = [(-12, -50), (13, -50), (14, -36), (20, -26), (34, -18), (47, -13), (53, -6), (51, 1, 1), (12, 1, 1), (6, -2, 1), (1, -2, 1), (0, 2, 1), (-18, 2, 1), (-18, -8), (-13, -22), (-11, -36)]
        self.p([(x + s * (p[0] * c - p[1] * n), y + s * (p[0] * n + p[1] * c), *p[2:]) for p in out], **{"bulge": 7, "tone": .18, "etch_angle": 20, **kw})
        self.s([(x + s * (a * c - b * n), y + s * (a * n + b * c)) for a, b in ((-16, -4), (14, -5), (50, -4))], 1.5 * s, .6)

    def s(self, pts, w=1.6, op=.8, c=None, taper=True):
        clip = c is None
        c = hexc(self.i.rim) if clip else hexc(self.i.ink) if c == 0 else c
        self.buf.append((stroke([self.at(*p) for p in pts], w * self.k, c, op, taper), clip))

    def ss(self, lines, w=1.6, op=.8, c=None):
        for p in lines:
            self.s(p, w, op, c)


def birds(pts, color):
    o = []
    for x, y, s in pts:
        o.append(f'<path d="M{x - s},{y - s * .28} C{x - s * .55},{y - s * .52} {x - s * .2},{y - s * .3} {x},{y} C{x + s * .15},{y - s * .4} {x + s * .55},{y - s * .62} {x + s},{y - s * .5} C{x + s * .6},{y - s * .36} {x + s * .3},{y - s * .12} {x + s * .12},{y + s * .14} L{x - s * .16},{y + s * .1} C{x - s * .4},{y - s * .16} {x - s * .7},{y - s * .28} {x - s},{y - s * .28}Z" fill="{color}"/>')
    return "".join(o)


def plume(img, pts, color, seed, op=.94, lite=None, side=(-.6, -.6)):
    """Smoke built from overlapping billows, breaking apart at the far end."""
    q = np.random.default_rng(seed)
    v = spline(pts, 9)
    out = []
    for i in range(len(v) - 1, -1, -1):
        x, y, r = v[i]
        t = i / len(v)
        for _ in range(3):
            if q.random() < (t - .5) * 1.5:
                continue
            s = r * q.uniform(.34, .68) * (1 - .45 * max(0, t - .55) / .45)
            a, b = x + q.normal() * r * .42, y + q.normal() * r * .42
            out.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{s:.1f}" fill="{lite or color}"/>'
                       f'<circle cx="{a - side[0] * s * .13:.1f}" cy="{b - side[1] * s * .13:.1f}" r="{s * .93:.1f}" fill="{color}"/>')
    lay = svg("".join(out))
    k = min(1, max(p[2] for p in pts) / 60)
    dx, dy = ((noise(seed + n, 46 * k + 4, None, 4) - .5) * 58 * k * S for n in (1, 2))
    rows, cols = np.mgrid[0:H, 0:W].astype(np.float32)
    lay = np.stack([nd.map_coordinates(lay[..., c], [rows + dy, cols + dx], order=1) for c in range(4)], -1)
    a = lay[..., 3] * op
    lit = smooth(.35, .62, noise(seed + 3, 24, 24, 3))[..., None]
    img[:] = mix(img, mix(rgb(color), lay[..., :3] / np.maximum(lay[..., 3:], .05), lit * .8).clip(0, 1), a[..., None])


def layer(img, body, dark, mist, y0, fade, seed=1, detail="", lite=None, edge=None, op=1.0, floor=None):
    """A silhouette that sinks into mist. detail is drawn inside it in a second ink.

    floor is a height below which the mist covers the full width.
    """
    a = svg(body)[..., 3] * op
    if floor:
        a = np.maximum(a, smooth(floor - 46, floor, YY + (noise(seed + 73, 220, 18, 3) - .5) * 40))
    f = smooth(0, 1, (YY - y0) / fade + (noise(seed + 70, 260, 34, 4) - .5) * .7)[..., None]
    c = mix(rgb(dark) * (1 + (noise(seed + 71, 9, 4, 3) - .5) * .3)[..., None], rgb(mist), f * .97)
    if detail:
        d = svg(detail)[..., 3] * (1 - f[..., 0]) * .9
        c = mix(c, rgb(lite), d[..., None])
    if edge:
        col, amt, dx, dy = edge
        rim = np.clip(a - np.roll(a, (int(dy * S), int(dx * S)), (0, 1)), 0, 1)
        m = int(4 * S)
        rim[:m] = rim[-m:] = rim[:, :m] = rim[:, -m:] = 0
        rim *= smooth(.3, .6, noise(seed + 72, 14, 14, 3)) * (1 - f[..., 0]) * amt
        c = mix(c, rgb(col), rim[..., None])
    img[:] = mix(img, c, a[..., None])


def sea(img, y, color, deep, light, lx, spread=60, seed=9, gain=1.0):
    """Open water with a broken light path under lx."""
    d = np.clip((YY - y) / (1080 - y), 0, 1)
    c = mix(rgb(color), rgb(deep), smooth(0, .8, d)[..., None])
    c = mix(c, rgb(deep), (smooth(.52, .7, noise(seed, 130, 3.2, 4)) * .5 * d ** .4)[..., None])
    w = spread * (1 + 2.2 * d)
    g = noise(seed + 1, 46, 2.3, 4) + .42 * np.exp(-((XX - lx) / w) ** 2) * (1 - .3 * d)
    s = smooth(.74, .8, g)
    c = mix(c, rgb(light), np.clip(s * gain, 0, 1)[..., None])
    img[:] = mix(img, c, np.clip((YY - y) * S + .5, 0, 1)[..., None])


def forest(r, seed, color, h, gap, x0=-10, x1=1930, sink=30):
    """Drawn pines standing along a ridge array."""
    q = np.random.default_rng(seed)
    out, x = [], x0
    while x < x1:
        y = float(np.interp(x, COLS, r))
        out.append(pine(x, y + sink, sink + h * (.35 + .95 * q.random() ** 1.7), color, int(q.integers(1e6)), q.normal() * 2, .06, q.uniform(.15, .23)))
        x += gap * (.35 + 1.5 * q.random() ** 1.4)
    return "".join(out)


def dust(seed, n, color, x=(0, 1920), y=(0, 1080), r=(.5, 2.2), slant=0, op=(.3, 1)):
    """Loose specks: snow, ash, stars or, with slant, driven rain."""
    q = np.random.default_rng(seed)
    o = []
    for _ in range(n):
        a, b, c = q.uniform(*x), q.uniform(*y), r[0] + (r[1] - r[0]) * q.random() ** 3
        k = q.uniform(*op)
        if slant:
            o.append(f'<path d="M{a:.1f},{b:.1f}l{slant * c:.1f},{c * 16:.1f}l.9,0l{-slant * c:.1f},{-c * 16:.1f}Z" fill="{color}" fill-opacity="{k:.2f}"/>')
        else:
            o.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{c:.2f}" fill="{color}" fill-opacity="{k:.2f}"/>')
    return "".join(o)


def finish(img, path, seed=1, grain=.055, vignette=.22):
    """Paper tooth, ink mottling and a dark edge, as on a pulled print."""
    q = np.random.default_rng(seed)
    d = np.hypot((XX - 960) / 1120, (YY - 540) / 760)
    img *= (1 - vignette * smooth(.6, 1.35, d))[..., None]
    fine = nd.gaussian_filter(q.normal(size=(H, W)).astype(np.float32), .55 * S)
    fine /= fine.std()
    weave = nd.gaussian_filter(q.normal(size=(H, W)).astype(np.float32), (.4 * S, 1.6 * S))
    weave /= weave.std()
    mott = noise(seed + 3, 5, 5, 2) - .5
    lum = img.mean(2)
    g = (fine * .6 + weave * .45) * grain * (.18 + .55 * np.sqrt(np.clip(lum, 0, 1))) + mott * .05 * lum
    img *= (1 + g / (lum + .12))[..., None].clip(.4, 1.8)
    speck = nd.gaussian_filter((q.random((H, W)) > .99985).astype(np.float32), .6 * S)
    img += (speck * 1.2 * .25)[..., None] * img.max()
    out = np.clip(img, 0, 1) * 255 + q.random((H, W, 1), np.float32)
    Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(path)
