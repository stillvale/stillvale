"""One screen-print per game. Usage: python3 scenes.py NAME OUTPUT"""
import sys
import figures as cast
from press import *


def blocks(seed, base, lo, hi, wlo, whi, x0=-20, x1=1940, ruin=.0, gap=.2, win=(7, 11), keep=.6, spire=0):
    """City masses as (outline, windows) markup."""
    q = np.random.default_rng(seed)
    out, wins, x = [], [], x0
    while x < x1:
        w = q.uniform(wlo, whi)
        h = lo + (hi - lo) * q.random() ** 1.6
        top = base - h
        n = max(3, int(w / 9))
        ys = np.full(n + 1, top)
        if ruin and q.random() < .8:
            k = np.cumsum(q.normal(size=n + 1)) * h * ruin * .09
            ys = np.round((top + np.abs(k - k.min())) / 6) * 6
        xs = np.linspace(x, x + w, n + 1)
        p = [(x, base)]
        for i in range(n):
            p += [(xs[i], ys[i]), (xs[i + 1], ys[i])]
        p.append((x + w, base))
        out.append(f'<path d="{poly(p)}"/>')
        if q.random() < .35:
            ax = x + w * q.uniform(.2, .8)
            out.append(f'<path d="M{ax - 1},{top + 20}V{top - h * q.uniform(.08, .22)}h2V{top + 20}Z"/>')
        if spire and q.random() < spire:
            out.append(f'<path d="M{x + w * .2},{top}L{x + w / 2},{top - w * 1.5}L{x + w * .8},{top}Z"/>')
        cw, ch = win
        for r in np.arange(top + ch, base - ch, ch):
            for c in np.arange(x + cw * .7, x + w - cw * .8, cw):
                i = min(int((c - x) / w * n), n - 1)
                if r > ys[i] + ch * .6 and q.random() < keep:
                    wins.append(f"M{c:.1f},{r:.1f}h{cw * .5:.1f}v{ch * .55:.1f}h{-cw * .5:.1f}Z")
        x += w * (1 + gap * q.uniform(-.6, 1))
    return "".join(out), f'<path d="{"".join(wins)}"/>'


def tower(x, base, w, h, lean, seed, floors=26, cols=7):
    """A leaning high-rise with a sheared top and open floors."""
    q = np.random.default_rng(seed)
    top = [(-w / 2 + w * i / 8, -h + abs(q.normal()) * h * .05 + (i / 8) * h * .06) for i in range(9)]
    p = [(-w / 2, 40)] + [c for i in range(8) for c in (top[i], (top[i + 1][0], top[i][1]))] + [(w / 2, 40)]
    wins = []
    for r in range(1, floors):
        for c in range(cols):
            if q.random() < .82:
                a, b = -w / 2 + w * (c + .2) / cols, -h * r / floors
                if b - h / floors * .6 > top[min(int((c + .5) / cols * 8), 7)][1]:
                    wins.append(f"M{a:.1f},{b:.1f}h{w * .6 / cols:.1f}v{-h / floors * .5:.1f}h{-w * .6 / cols:.1f}Z")
    t = f'<g transform="translate({x},{base}) rotate({lean})">'
    rebar = "".join(f'<path d="M{a - .8},{b}l{q.normal() * 4:.1f},{-q.uniform(6, 22):.1f}l1.6,0L{a + .8},{b}Z"/>' for a, b in top)
    return t + f'<path d="{poly(p)}"/>{rebar}</g>', t + f'<path d="{"".join(wins)}"/></g>'


def leaf(x, y, s, a, color, q):
    """A maple leaf caught at some angle of its fall."""
    p = []
    lobes = ((-125, .5), (-62, .86), (0, 1.08), (62, .86), (125, .5))
    for k, (t, r) in enumerate(lobes):
        r *= q.uniform(.85, 1.1)
        for dt, m in ((-15, .52), (-9, .6), (0, 1), (9, .6), (15, .52)):
            p.append((r * m * np.cos(np.radians(t + dt)), r * m * np.sin(np.radians(t + dt))))
        if k < 4:
            p.append((.24 * np.cos(np.radians(t + 31)), .24 * np.sin(np.radians(t + 31))))
    p += [(-.18, .05), (-.75, .09), (-.75, .03), (-.18, -.05)]
    p = np.array(p) * (1, q.uniform(.3, 1))
    a = np.radians(a)
    p = p @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) * s * 1.25 + (x, y)
    return f'<path d="{poly(p)}" fill="{color}"/>'


def vines(q, pts, lo, hi, color, lite, share=.12):
    """Hanging ivy from anchor points."""
    o = []
    for x, y in pts:
        n = int(q.uniform(lo, hi) / 5)
        for i in range(n):
            x += q.normal() * 1.6
            y += 5
            for _ in range(2):
                s = q.uniform(2.6, 6.5) * (1 - .4 * i / n)
                o.append(f'<ellipse transform="translate({x + q.normal() * 5:.1f},{y:.1f}) rotate({q.uniform(0, 180):.0f})" rx="{s:.1f}" ry="{s * .55:.1f}" fill="{lite if q.random() < share else color}"/>')
    return "".join(o)


def no_way_back():
    """The Last of Us: two survivors above a drowned city."""
    ink, rim = "#07100b", "#e3dc8a"
    img = sky([(0, "#03100e"), (.26, "#08302a"), (.52, "#17594a"), (.76, "#5b8c50"), (.95, "#b4b85a"), (1.15, "#d3c96c")], 4, 670)
    clouds(img, "#2f7a5c", 41, .10, -12, 0, 470)
    clouds(img, "#a3b25a", 52, .05, -5, 430, 620, .6, .7)
    sun(img, 1190, 420, 196, "#f4ecae")
    a, w = blocks(3, 760, 60, 210, 26, 60, ruin=.5, win=(6, 9))
    layer(img, a, "#6f8f4e", "#a9b25c", 560, 190, 3, w, "#8fa557", floor=752)
    t1, d1 = tower(1130, 770, 92, 455, 7, 5)
    t2, d2 = tower(1306, 770, 104, 400, -13, 8, 22, 8)
    layer(img, t2, "#3f6b46", "#93a657", 500, 300, 5, d2, "#86a055", ("#f0e6a0", .8, 2, 1))
    layer(img, t1, "#315c40", "#93a657", 480, 320, 6, d1, "#86a055", ("#f0e6a0", .8, 2, 1))
    a, w = blocks(17, 800, 70, 270, 44, 100, ruin=.8, win=(9, 13), x1=1000)
    b, v = blocks(23, 800, 60, 250, 50, 110, ruin=.8, win=(9, 13), x0=1420)
    layer(img, a + b, "#2c553c", "#86a055", 560, 260, 8, w + v, "#4f7a49", ("#e3dc8a", .6, 2, 1))
    sea(img, 792, "#a3b25e", "#3a6a48", "#f3ebab", 1190, 96, 31)
    haze(img, "#b7bd68", 790, 26, .7)
    # Broken overpass crossing the water.
    q = np.random.default_rng(3)
    deck = [(884, 762), (902, 752), (980, 760), (1050, 768), (1072, 790), (1042, 786), (1024, 800), (980, 788), (912, 782), (896, 790), (900, 774)]
    deck2 = [(1930, 716), (1560, 752), (1424, 772), (1398, 768), (1410, 790), (1440, 800), (1470, 788), (1930, 752)]
    body = f'<path d="{poly(deck)}"/><path d="{poly(deck2)}"/>'
    for x, t, b, k in ((968, 780, 905, 15), (1560, 770, 900, 15), (1760, 760, 935, 18)):
        body += f'<path d="M{x - k * 1.8},{t}H{x + k * 1.8}L{x + k},{t + 26}V{b}H{x - k}V{t + 26}Z"/>'
    body += "".join(f'<path d="{limb([(x, y, 1.3), (x + dx * .5, y + 6, 1.1), (x + dx, y + dy, .6)])}"/>' for x, y, dx, dy in ((1050, 778, 26, 22), (1040, 786, 22, 34), (1404, 776, -24, 20), (1412, 788, -18, 32)))
    # A bus and cars left on the deck.
    body += '<path d="M1500,756 l4,-34 q2,-5 8,-5 l96,-9 q7,0 8,6 l3,30Z"/><path d="M1690,739 l10,-14 22,-12 34,-3 18,11 22,4 4,12Z"/><path d="M936,757 l7,-13 16,-2 13,-10 28,3 11,11 14,5 0,12Z"/>'
    body += "".join(f'<path d="M{x},{y}v-52q0,-10 12,-11l20,0v3l-19,1q-9,1 -9,8v51Z"/>' for x, y in ((1030, 766), (1840, 728)))
    body += vines(q, [(q.uniform(906, 1040), 782) for _ in range(9)] + [(x, np.interp(x, [1470, 1930], [786, 750])) for x in q.uniform(1450, 1900, 26)], 14, 90, "#000", "#000")
    glass = '<path d="M1512,728l80,-8l1,15l-82,8ZM1599,719l8,0l1,14l-8,1ZM1706,725l18,-10l16,-1l0,11l-34,3ZM1746,714l12,0l12,9l-24,2ZM972,735l12,1l0,8l-20,-1ZM988,737l9,1l8,8l-17,-1Z"/>'
    layer(img, body, "#173528", "#4f7c49", 800, 260, 12, glass, "#a9b25c", ("#efe59c", .9, 2, 1))
    hill(img, ridge(31, 896, 22, bend=lambda x: np.maximum(0, 1920 - x) * .055), 31, "#1c3d2c", "#5f8548", 150, 15, 7, 3)
    hill(img, ridge(33, 944, 26, bend=lambda x: np.maximum(0, 1800 - x) * .1), 33, "#122a20", "#476f42", 170, 20, 8, 3)
    haze(img, "#7d9b52", 960, 60, .35, 61)
    I = Ink(img, ink, rim, (.8, -.55))
    I.draw(forest(ridge(35, 1050, 20, bend=lambda x: np.maximum(0, 1500 - x) * .16), 35, "#0a1a13", 80, 15, 1180))
    # Slab, rebar and the overgrown edge.
    I.draw("".join(f'<path d="{limb(p)}" fill="{ink}"/>' for p in (
        [(752, 868, 2.4), (800, 896, 2), (806, 944, 1.2)], [(740, 890, 2.4), (770, 924, 2), (764, 962, 1.2)])))
    I.rock([(-20, 778), (300, 776), (560, 772), (770, 776), (786, 790), (764, 812), (772, 838), (742, 858), (752, 890), (716, 906), (620, 900), (420, 915), (-20, 930)], 4, 4, 4, 26, cell=40, stretch=3.4)
    I.rock([(-20, 905), (240, 900), (500, 898), (700, 902), (744, 940), (700, 990), (730, 1100), (-20, 1100)], 6, 78, 6, 30, cell=48, stretch=2)
    I.rock([(-20, 1000), (120, 965), (300, 1000), (430, 1050), (520, 1100), (-20, 1100)], 8, 24, 7, 40)
    I.rock([(560, 1100), (640, 1040), (740, 1034), (850, 1070), (900, 1100)], 9, 14, 6, 34)
    cast.teen_sitting(cast_at(I, 744, 777, .84))
    cast.survivor(cast_at(I, 470, 779, .88))
    I.grass(-10, 400, 780, 300, 10, 58, 5, .2, .3)
    I.grass(540, 800, 778, 60, 5, 18, 6, .2, .3)
    I.grass(-10, 520, lambda x: 975 + x * .18, 420, 30, 120, 7, .2, .3, .06)
    q = np.random.default_rng(8)
    I.draw(vines(q, [(q.uniform(-10, 690), q.uniform(786, 800)) for _ in range(26)], 20, 120, ink, "#a9ad62"))
    I.draw(old_pine(70, 800, 900, ink, 11, 1, .3, .97, .36, .022))
    I.draw(birds([(1090, 344, 17), (1148, 316, 14), (1196, 350, 13), (1250, 322, 11), (1516, 300, 13), (1562, 280, 11)], "#0c2a22"))
    return img


def cast_at(ink, x, y, k, flip=1, **kw):
    return Fig(ink, x, y, k, flip, **kw)


def wind_in_the_reeds():
    """Ghost of Tsushima: a drawn sword under a red sun."""
    ink, rim, red = "#130b0f", "#ffd9a0", "#c9281c"
    img = sky([(0, "#1a1420"), (.2, "#3d2530"), (.45, "#84493f"), (.7, "#cf8a5c"), (.92, "#efc588"), (1.1, "#f6ddab")], 6, 690)
    clouds(img, "#a75f49", 77, .09, 11, 0, 430)
    clouds(img, "#f3cf95", 71, .06, 4, 330, 640, .7, .8)
    sun(img, 700, 440, 226, "#d5291b", bands=.9)
    mountains(img, 12, 706, [(330, 120, 420), (90, 90, 300), (1160, 170, 520), (1500, 110, 380), (800, 60, 320), (1800, 120, 380)], "#f1c78d", "#91584d", "#dba072", light=(.6, -.5), share=.24, fade=.8)
    haze(img, "#f3d6a0", 696, 26, .7)
    sea(img, 706, "#dda574", "#8f5147", "#f04a30", 700, 90, 9)
    # Headland with a pagoda.
    q = np.random.default_rng(4)
    pg = "M1246,712 "
    body = '<path d="M900,722 C1000,716 1060,680 1130,664 C1190,652 1290,650 1360,664 C1500,690 1700,650 1940,640 V770 C1500,764 1200,742 900,722Z"/>'
    x, y, w = 1236, 662, 62
    for i in range(5):
        body += f'<path d="M{x - w * .34},{y}V{y - 22}H{x + w * .34}V{y}Z"/>'
        body += f'<path d="M{x - w * .72},{y - 18}Q{x - w * .4},{y - 23} {x - w * .26},{y - 34}H{x + w * .26}Q{x + w * .4},{y - 23} {x + w * .72},{y - 18}Q{x},{y - 24} {x - w * .72},{y - 18}Z"/>'
        y -= 30
        w *= .86
    body += f'<path d="M{x - 1.6},{y}V{y - 44}h3.2V{y}Z"/>'
    layer(img, body, "#7a4440", "#cf9069", 640, 120, 14, edge=("#ffe0ad", .9, -2, 1))
    r = ridge(40, 676, 10, bend=lambda x: np.where(x < 1000, 60, 0) + np.abs(x - 1500) * .02)
    layer(img, forest(r, 41, "#000", 40, 9, 1010, 1930, 20), "#6b3a3a", "#c98a66", 650, 110, 15)
    # Gate standing in the shallows.
    g = '<path d="M336,560 Q470,580 604,560 L610,580 Q470,598 330,580Z"/><path d="M352,590H588V600H352Z"/><path d="M356,632H584V646H356Z"/><path d="M462,598H478V634H462Z"/>'
    g += '<path d="M386,584 L402,584 L394,804 H372Z"/><path d="M538,584 L554,584 L568,804 H546Z"/>'
    layer(img, g, "#4a2329", "#9a5a4c", 720, 190, 16, edge=("#ff8a5a", .9, -2, 1))
    for x0, x1 in ((372, 394), (546, 568)):
        m = np.clip(1 - np.abs(XX - (x0 + x1) / 2 + (noise(18, 40, 3, 3) - .5) * 26) / 11, 0, 1) * smooth(800, 806, YY) * smooth(900, 806, YY)
        tint(img, rgb("#4a2329"), np.clip(m * 2, 0, 1) * .7)
    hill(img, ridge(44, 838, 26, bend=lambda x: np.maximum(0, 900 - x) * .16 - np.maximum(0, x - 1300) * .12), 44, "#5e3034", "#a96450", 120, 0, 6, 2)
    haze(img, "#e0a878", 838, 30, .45, 62)
    I = Ink(img, ink, rim, (-.82, -.5))
    I.rock([(1940, 836), (1700, 842), (1420, 850), (1180, 862), (1080, 876), (1040, 910), (1056, 960), (1000, 1010), (980, 1100), (1940, 1100)], 21, -58, 7, 34, cell=50, stretch=2.2)
    I.rock([(1940, 960), (1700, 940), (1480, 985), (1250, 1035), (1080, 1060), (960, 1100), (1940, 1100)], 23, -14, 6, 40)
    # Pampas grass behind, then the figure, then grass in front.
    I.grass(1090, 1930, lambda x: 868 - (x - 1090) * .03, 520, 20, 120, 31, -.4, .4, .22)
    cast.ronin(cast_at(I, 1400, 862, .92, -1), sash=red)
    I.grass(1500, 1930, lambda x: 880 - (x - 1100) * .02, 420, 40, 190, 33, -.45, .45, .3)
    I.grass(1060, 1330, 878, 200, 14, 60, 36, -.4, .4, .2)
    I.grass(980, 1930, lambda x: 1090 - (x - 980) * .07, 560, 40, 150, 34, -.4, .35, .2)
    I.grass(-10, 760, lambda x: 1090, 520, 40, 190, 35, -.3, .16, .25)
    # Maple reaching in from the corner.
    b = "".join(f'<path d="{limb(p)}" fill="{ink}"/>' for p in (
        [(1960, 40, 26), (1800, 96, 17), (1640, 90, 11), (1500, 128, 7), (1370, 120, 3), (1290, 146, 1)],
        [(1800, 96, 10), (1720, 170, 7), (1600, 206, 4), (1500, 250, 1.4)], [(1640, 90, 7), (1560, 40, 5), (1440, 30, 3), (1350, 54, 1)],
        [(1720, 170, 5), (1700, 250, 3.4), (1640, 312, 1.4)], [(1960, 200, 14), (1860, 240, 8), (1780, 320, 4), (1740, 400, 1.4)]))
    I.draw(b)
    q = np.random.default_rng(12)
    lv = []
    for (x0, y0, x1, y1), n in (((1960, 40, 1290, 140), 330), ((1800, 96, 1490, 256), 170), ((1640, 90, 1340, 50), 130), ((1720, 170, 1630, 320), 90), ((1960, 200, 1730, 410), 150)):
        for _ in range(n):
            t = q.random() ** .8
            x, y = x0 + (x1 - x0) * t + q.normal() * 26, y0 + (y1 - y0) * t + q.normal() * 20
            c = hexc(mix(rgb("#6d1216"), rgb("#ef4a26"), q.random() ** 1.3))
            lv.append(leaf(x, y, q.uniform(8, 19), q.uniform(0, 360), c if q.random() < .86 else ink, q))
    for _ in range(54):
        t = q.random()
        lv.append(leaf(1500 - 1400 * t + q.normal() * 60, 250 + 520 * t ** 1.4 + q.normal() * 110, q.uniform(5, 13), q.uniform(0, 360), hexc(mix(rgb("#a51d18"), rgb("#ef4a26"), q.random())), q))
    I.draw("".join(lv))
    I.draw(birds([(420, 250, 14), (470, 226, 11), (516, 250, 10), (560, 214, 8)], "#2a1820"))
    return img


def west_of_sundown():
    """Red Dead Redemption: a drifter above the river."""
    ink, rim = "#120a08", "#f98f40"
    img = sky([(0, "#3a0204"), (.25, "#7d0204"), (.5, "#b30b08"), (.72, "#dd3310"), (.92, "#f5752a"), (1.1, "#fb9a3a")], 1, 650)
    clouds(img, "#ee4a1c", 21, .10, 13, 0, 560)
    clouds(img, "#f98a35", 31, .05, 5, 440, 600, .6, .7)
    sun(img, 760, 500, 214, "#fdc45f")
    mountains(img, 5, 706, [(760, 150, 330), (1080, 95, 260), (480, 125, 280), (280, 100, 260), (110, 120, 260), (1320, 80, 260), (1600, 100, 300), (1850, 80, 240), (930, 100, 200)], "#fdb45e", "#83251a", "#d8512f", light=(.6, -.5))
    hill(img, ridge(3, 700, 14), 3, "#a93a22", "#d0552f", 70, 5, 4, 2)
    river(img, [(700, 728, 12), (840, 742, 16), (800, 764, 26), (610, 792, 40), (680, 832, 60), (880, 880, 86), (740, 950, 130), (420, 1060, 230)], "#fdb050", "#b8431f")
    hill(img, ridge(6, 780, 16, bend=lambda x: np.maximum(0, 1010 - x) * .45), 6, "#8a2c1c", "#c04a2c", 100, 9, 5, 3)
    hill(img, ridge(8, 776, 22, bend=lambda x: np.maximum(0, x - 330) * .4), 8, "#7a261a", "#b84329", 130, 12, 6, 3)
    hill(img, ridge(9, 880, 22, bend=lambda x: np.maximum(0, x - 420) * .42), 9, "#5a1c14", "#a23a22", 140, 17, 7, 3)
    haze(img, "#c9502d", 900, 60, .3, 63)
    I = Ink(img, ink, rim, (-.8, -.58))
    I.draw(forest(ridge(12, 1040, 18, bend=lambda x: np.maximum(0, x - 500) * .06), 12, "#1c0c09", 120, 17, -10, 1180, 60))
    I.draw(old_pine(1870, 1000, 1080, ink, 4, -1, .1, .86, .36) + old_pine(1800, 900, 640, ink, 7, -1, .05, .9, .26, .016))
    I.rock([(1940, 758), (1700, 756), (1480, 748), (1290, 752), (1200, 764), (1172, 800), (1180, 850), (1140, 900), (1150, 980), (1100, 1040), (1090, 1100), (1940, 1100)], 2, -72, 6, 36, cell=52, stretch=2.4)
    I.rock([(1940, 870), (1780, 830), (1600, 880), (1440, 940), (1260, 1010), (1130, 1050), (1010, 1100), (1940, 1100)], 7, -22, 6, 44)
    I.rock([(1940, 980), (1800, 925), (1660, 1000), (1580, 1100), (1940, 1100)], 9, -28, 6, 40)
    I.rock([(1500, 1100), (1420, 1040), (1280, 1050), (1120, 1100)], 11, -14, 5, 36)
    cast.rider(cast_at(I, 1500, 756, .74, -1))
    I.grass(1200, 1930, 762, 300, 8, 30, 3, -.25, .4)
    I.grass(1560, 1930, lambda x: np.interp(x, [1560, 1660, 1780, 1930], [935, 905, 850, 880]), 460, 20, 90, 4, -.35, .5, .1)
    I.draw(birds([(330, 400, 17), (392, 432, 13), (440, 404, 13)], "#160a08"))
    return img


def medina(seed, x0, x1, base, lo, hi, dome=.2):
    """Stacked coastal houses with arches, domes and cypress."""
    q = np.random.default_rng(seed)
    out, det, x = [], [], x0
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    while x < x1:
        w = q.uniform(20, 46)
        h = (lo + (hi - lo) * max(0, 1 - ((x - mid) / half) ** 2)) * q.uniform(.6, 1.08)
        y = base - h
        out.append(f'<path d="M{x},{base + 14}V{y}H{x + w}V{base + 14}Z"/>')
        k = q.random()
        if k < dome:
            out.append(f'<path d="M{x + 3},{y}C{x + 3},{y - w * .7} {x + w - 3},{y - w * .7} {x + w - 3},{y}Z"/><path d="M{x + w / 2 - 1},{y - w * .5}v-14h2v14Z"/>')
        elif k < .62:
            out.append(f'<path d="M{x - 3},{y}L{x + w / 2},{y - w * .26}L{x + w + 3},{y}Z"/>')
        if q.random() < .3:
            c = x + w * q.uniform(.1, .9)
            t = q.uniform(34, 62)
            out.append(f'<path d="M{c - 5},{y + 14}Q{c - 6},{y - t * .4} {c},{y - t + 14}Q{c + 6},{y - t * .4} {c + 5},{y + 14}Z"/>')
        for r in np.arange(y + 8, base, 17):
            for c in np.arange(x + 5, x + w - 6, 11):
                if q.random() < .55:
                    det.append(f"M{c:.1f},{r + 8:.1f}v-5q2,-4 4,0v5Z")
        x += w * q.uniform(.7, 1.05)
    return "".join(out), f'<path d="{"".join(det)}"/>'


def isle(seed, x, y, w, depth):
    """The torn underside of a floating island."""
    q = np.random.default_rng(seed)
    n = 90
    xs = np.linspace(x - w / 2, x + w / 2, n)
    e = np.sqrt(np.clip(1 - ((xs - x) / (w / 2)) ** 2, 0, 1))
    r = sum(np.interp(xs, np.linspace(xs[0], xs[-1], k), q.random(k)) * m for k, m in ((6, .5), (13, .34), (30, .22), (90, .1)))
    ys = y + depth * e * (.1 + 1.05 * r)
    p = [(x - w / 2, y - 4)] + [(a, b) for a, b in zip(xs, ys)] + [(x + w / 2, y - 4)]
    o = f'<path d="{poly(p)}"/>'
    for _ in range(9):
        a, b, s = x + q.normal() * w * .32, y + depth * q.uniform(.8, 1.5), q.uniform(4, 15)
        o += f'<path d="{poly([(a - s, b - s * .4), (a + s * .9, b - s * .6), (a + s * .6, b + s * .5), (a, b + s * 1.3), (a - s * .7, b + s * .4)])}"/>'
    return o


def cut_the_wire():
    """Valorant: an agent, thrown blades and a floating city."""
    ink, rim = "#061019", "#ff9c86"
    img = sky([(0, "#030d17"), (.24, "#062838"), (.5, "#0c5563"), (.74, "#2c9a97"), (.94, "#8fd3b6"), (1.12, "#d7e6bd")], 8, 690)
    clouds(img, "#157480", 91, .10, -14, 0, 470)
    clouds(img, "#a7dcbd", 96, .045, -4, 440, 660, .6, .7)
    sun(img, 1200, 440, 210, "#ff564f", bands=.9)
    mountains(img, 33, 716, [(250, 80, 340), (620, 60, 300), (1500, 110, 380), (1800, 140, 380), (1000, 40, 260)], "#c8e4c0", "#3f9a96", "#8accb2", share=.2, fade=.9)
    sea(img, 712, "#6fc0ac", "#0f5d69", "#ff7a68", 1200, 90, 19)
    haze(img, "#c5e4bd", 712, 22, .6)
    a, d = medina(5, 1330, 1960, 742, 30, 110)
    layer(img, a + '<path d="M1300,752 Q1600,722 1960,730 V780 Q1600,772 1300,752Z"/>', "#2b7f82", "#79c3ac", 700, 110, 21, d, "#69b7a6", ("#ffc2a8", .8, 2, 1))
    # The city hangs in front of the sun.
    a, d = medina(9, 960, 1420, 500, 40, 128, .28)
    camp = '<path d="M1168,500V300H1206V500Z"/><path d="M1162,304V290H1212V304Z"/><path d="M1170,290V250H1204V290Z"/><path d="M1164,252L1187,200L1210,252Z"/><path d="M1186,206V178H1188V206Z"/>'
    camd = '<path d="M1176,286v-20q5,-9 10,0v20ZM1190,286v-20q5,-9 10,0v20ZM1183,330h8v16h-8ZM1183,370h8v16h-8ZM1183,410h8v16h-8Z"/>'
    arch = "".join(f'<path d="M{1412 + i * 40},516V478H{1452 + i * 40}V516H{1445 + i * 40}V500a13,14 0 0 0 -26,0V516Z"/>' for i in range(5))
    layer(img, isle(4, 1190, 508, 520, 190) + a + camp + arch, "#0c3b4a", "#1f7b80", 520, 300, 23, d + camd, "#ff8a72", ("#ffb79c", 1, 2, 2))
    a, d = medina(14, 1600, 1760, 384, 14, 52, .3)
    layer(img, isle(8, 1680, 388, 190, 92) + a, "#175563", "#3a9995", 400, 200, 25, d, "#ff9a80", ("#ffb79c", .8, 2, 1))
    layer(img, isle(12, 812, 250, 96, 56) + isle(16, 936, 306, 50, 30), "#0a2f3e", "#2c8088", 330, 200, 27, edge=("#ffb79c", .8, 2, 1))
    I = Ink(img, ink, rim, (.82, -.5))
    # Near floating ruin.
    I.rock([(-20, 838), (200, 834), (420, 838), (640, 842), (700, 850), (706, 872), (668, 900), (676, 940), (610, 970), (600, 1020), (520, 1050), (500, 1100), (-20, 1100)], 31, 74, 6, 34, cell=48, stretch=2.4)
    I.rock([(-20, 950), (160, 916), (340, 960), (470, 1030), (540, 1100), (-20, 1100)], 33, 26, 6, 40)
    for p, sd in (([(770, 884), (838, 878), (852, 900), (816, 930), (786, 918)], 41), ([(888, 938), (930, 934), (934, 952), (908, 974)], 43), ([(742, 986), (800, 980), (806, 1010), (770, 1040)], 45), ([(1810, 760), (1880, 752), (1890, 786), (1850, 824), (1822, 800)], 47)):
        I.rock(p, sd, 20, 3, 14, cell=20)
    # Broken colonnade.
    I.draw(f'<g fill="{ink}"><path d="M96,840V210H160V840Z"/><path d="M78,212V186H178V212Z"/><path d="M-20,190V130H236L214,160L228,190Z"/><path d="M-20,134V112H262L246,134Z"/><path d="M262,840V560L276,548L286,566L300,540L318,560V840Z"/><path d="M84,840V818H172V840ZM250,840V820H330V840Z"/></g>')
    for x in (104, 116, 128, 140, 152):
        I.draw(stroke([(x + 4, 216), (x + 4, 500), (x + 4, 814)], 1.6 + (x > 130) * 1.4, rim, .18 + .6 * (x > 145)))
    for x in (282, 298, 312):
        I.draw(stroke([(x, 575), (x, 700), (x, 816)], 1.5 + (x > 300) * 1.6, rim, .2 + .55 * (x > 300)))
    I.draw(stroke([(-20, 131), (120, 131), (258, 131)], 2.4, rim, .6) + stroke([(80, 209), (130, 209), (177, 209)], 2, rim, .7))
    q = np.random.default_rng(5)
    I.draw(vines(q, [(q.uniform(-10, 232), 188) for _ in range(26)], 30, 170, ink, "#b45a5a") + vines(q, [(q.uniform(0, 690), 846) for _ in range(34)], 16, 90, ink, "#c4665f"))
    # Raised block under the leading foot.
    I.rock([(548, 846), (550, 768), (660, 764), (668, 846)], 35, 4, 3, 20, cell=34)
    cast.agent(cast_at(I, 520, 842, .9))
    I.grass(-10, 480, 842, 160, 6, 34, 51, .2, .35)
    I.draw(birds([(860, 196, 13), (906, 176, 11), (946, 200, 10), (1500, 250, 9)], "#04202e"))
    return img


def castle(spec):
    """Round towers from (x, base, width, height, roof). A roof of 0 gives battlements."""
    q = np.random.default_rng(17)
    o, w = [], []
    for x, b, wd, h, rf in spec:
        y, v = b - h, wd * .12
        o.append(f'<path d="M{x - wd / 2},{b}L{x - wd * .46},{y}H{x + wd * .46}L{x + wd / 2},{b}Z"/><path d="M{x - wd / 2},{y + wd * .3}L{x - wd / 2 - v},{y + wd * .1}V{y - wd * .12}H{x + wd / 2 + v}V{y + wd * .1}L{x + wd / 2},{y + wd * .3}Z"/>')
        if rf:
            o.append(f'<path d="M{x - wd / 2 - v - 2},{y - wd * .1}Q{x - wd * .13},{y - rf * .45} {x},{y - rf}Q{x + wd * .13},{y - rf * .45} {x + wd / 2 + v + 2},{y - wd * .1}Z"/><path d="M{x - .8},{y - rf + 4}V{y - rf - wd * .35 - 4}h1.6V{y - rf + 4}Z"/>')
        else:
            n = max(3, int(wd / 7))
            s = (wd + 2 * v) / (2 * n - 1)
            o += [f'<rect x="{x - wd / 2 - v + 2 * i * s:.1f}" y="{y - wd * .12 - s:.1f}" width="{s:.1f}" height="{s * 1.2:.1f}"/>' for i in range(n)]
        m = max(1, int(wd / 13))
        for r in np.arange(y + wd * .5 + 5, b - 8, 17):
            for i in range(m):
                if q.random() < .42:
                    c = x + (i - (m - 1) / 2) * wd * .66 / max(m - 1, 1)
                    w.append(f"M{c - 1.7:.1f},{r + 7:.1f}v-6q1.7,-4 3.4,0v6Z")
    return "".join(o), f'<path d="{"".join(w)}"/>'


def arches(x0, x1, y, deck, step, drop):
    """A viaduct with round openings."""
    o, x = f'<path d="M{x0},{y}H{x1}V{y + deck}H{x0}Z"/>', x0
    while x < x1:
        r = step * .36
        o += f'<path d="M{x},{y + deck - 1}H{x + step}V{y + drop}H{x + step - (step / 2 - r)}V{y + deck + r + 3}a{r},{r} 0 0 0 {-2 * r},0V{y + drop}H{x}Z"/>'
        x += step
    return o


def drift(img, pts, lite, dark, seed):
    """A bank of snow with wind-cut shading."""
    a = mask(curve(pts))
    y0 = min(p[1] for p in pts)
    n = noise(seed, 170, 9, 4, -4)
    t = smooth(y0, y0 + 120, YY + (n - .5) * 130)
    c = mix(rgb(lite), rgb(dark), np.clip(t * .9 + smooth(.55, .62, n) * .3, 0, 1)[..., None])
    img[:] = mix(img, c, a[..., None])


def the_ninth_stair():
    """Hogwarts Legacy: birds of light sent across the lake to a castle."""
    ink, rim, gold = "#0a0618", "#ffd49a", "#ffd987"
    img = sky([(0, "#0a061d"), (.24, "#1d1149"), (.5, "#43297f"), (.74, "#8858a4"), (.94, "#d394ac"), (1.12, "#f3c4a0")], 11, 690)
    over(img, svg(dust(3, 420, "#f6e7ff", y=(0, 420), r=(.4, 1.9), op=(.2, .9))))
    clouds(img, "#5a3a98", 111, .09, -12, 0, 460)
    clouds(img, "#e2a5b3", 116, .045, -4, 440, 650, .6, .7)
    sun(img, 1240, 400, 212, "#fdf0c2", bands=.4)
    mountains(img, 44, 706, [(200, 110, 340), (560, 80, 320), (900, 60, 280), (1600, 150, 420), (1860, 170, 360)], "#eab8bd", "#66478f", "#b583b2", share=.24, fade=.85)
    sea(img, 712, "#b07fae", "#2b1a5a", "#ffe3a6", 1240, 90, 29)
    haze(img, "#e0a6b4", 712, 20, .6)
    spec = [(1130, 690, 26, 170, 70), (1178, 690, 32, 240, 96), (1296, 690, 30, 226, 90), (1352, 690, 24, 160, 64), (1238, 690, 58, 300, 140), (1212, 500, 14, 70, 44), (1268, 480, 13, 58, 42),
            (1090, 700, 36, 120, 0), (1398, 700, 38, 150, 78), (1152, 706, 40, 176, 84), (1326, 706, 30, 150, 74), (1048, 706, 24, 80, 46), (1446, 706, 28, 88, 50)]
    c, w = castle(spec)
    hall = '<path d="M1060,712V612H1180L1190,590H1290L1300,612H1430V712Z"/>'
    win = "".join(f'<path d="M{1196 + i * 13},{690}v-44q3.6,-9 7.2,0v44Z"/>' for i in range(7)) + "".join(f'<path d="M{x},{690}v-22q2.6,-6 5.2,0v22Z"/>' for x in (*range(1072, 1140, 13), *range(1346, 1426, 13)))
    q = np.random.default_rng(7)
    xs = np.linspace(990, 1500, 70)
    crag = [(a, 716 - 40 * min(1, (a - 985) / 60, (1510 - a) / 70) + q.normal() * 5) for a in xs] + [(1510, 724), (980, 724)]
    layer(img, f'<path d="{poly(crag)}"/>' + arches(1490, 1960, 662, 9, 42, 66), "#3a2570", "#8a5ea2", 600, 220, 71, edge=("#ffe2b0", .9, -2, 1))
    layer(img, hall + c + f'<path d="{poly(crag)}"/>', "#1f1350", "#6c479a", 610, 260, 72, w + win, "#ffd67c", ("#ffe7bd", 1, 2, 1))
    train = '<path d="M1640,661v-15h30v-7h10v7h16l6,-8h7l2,8h12v15Z"/>' + "".join(f'<path d="M{1728 + i * 34},661v-17h31v17Z"/>' for i in range(5))
    layer(img, train, "#1f1350", "#1f1350", 900, 200, 73, "".join(f'<path d="M{1732 + i * 34 + k * 9},654v-6h6v6Z"/>' for i in range(5) for k in range(3)), "#ffd67c")
    plume(img, [(1706, 636, 5), (1740, 616, 10), (1800, 600, 17), (1880, 594, 24), (1990, 580, 34)], "#d6a3b8", 74, .9, "#f7dcd0")
    hill(img, ridge(51, 842, 26, bend=lambda x: np.maximum(0, x - 760) * .05 + np.maximum(0, 1500 - x) * .1), 51, "#23164f", "#5a3d8e", 150, 18, 7, 3)
    haze(img, "#8d62a8", 850, 40, .3, 64)
    I = Ink(img, ink, rim, (.82, -.5))
    I.draw(forest(ridge(55, 1030, 22, bend=lambda x: np.maximum(0, 1700 - x) * .1), 55, "#0e0826", 120, 17, 860, 1930, 60))
    I.rock([(-20, 802), (220, 800), (470, 804), (640, 808), (664, 830), (650, 866), (664, 910), (616, 960), (600, 1030), (560, 1100), (-20, 1100)], 61, 76, 6, 34, cell=48, stretch=2.3)
    I.rock([(-20, 930), (130, 890), (300, 930), (440, 1010), (540, 1100), (-20, 1100)], 63, 26, 6, 42)
    # The stair goes on without its ground.
    for x, y, w_, sd in ((742, 772, 92, 65), (858, 726, 80, 66), (962, 678, 66, 67), (1050, 632, 50, 68)):
        I.rock([(x - w_ / 2, y - 8), (x + w_ / 2, y - 10), (x + w_ * .46, y + 9), (x + w_ * .2, y + 16), (x + w_ * .02, y + 34 * w_ / 90), (x - w_ * .28, y + 15), (x - w_ * .48, y + 8)], sd, 8, 2.5, 14, cell=18)
    # Ruined arch.
    I.draw(f'<path d="M-20,-20H150C118,60 108,150 112,240L118,803H30L34,300C34,240 10,200 -20,190Z" fill="{ink}"/>')
    I.rock([(28, 803), (34, 560), (30, 320), (72, 300), (112, 312), (118, 560), (122, 803)], 69, 88, 4, 18, cell=30, stretch=1.6)
    q = np.random.default_rng(6)
    I.draw(vines(q, [(q.uniform(10, 140), q.uniform(20, 260)) for _ in range(20)] + [(q.uniform(0, 650), 810) for _ in range(30)], 20, 130, ink, "#a97a86"))
    X, Y, K = 440, 806, .9
    cast.student(cast_at(I, X, Y, K), gold)
    I.grass(120, 640, 806, 220, 6, 34, 67, .2, .35)
    I.grass(-10, 430, lambda x: 905 + max(0, x - 130) * .2, 300, 20, 90, 68, .25, .3, .06)
    # Birds of light on one long curve.
    P = [np.array(p, float) for p in ((X + 240 * K, Y - 543 * K), (800, 190), (1010, 150), (1130, 330))]
    at = lambda t: (1 - t) ** 3 * P[0] + 3 * t * (1 - t) ** 2 * P[1] + 3 * t * t * (1 - t) * P[2] + t**3 * P[3]
    b, o = np.random.default_rng(77), []
    for t in .8 * b.random(380) ** 1.1:
        x, y = at(t) + b.normal(size=2) * (2 + 15 * t)
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{b.uniform(.5, 2.1) * (1.15 - .5 * t):.2f}" fill="{gold}" fill-opacity="{b.uniform(.35, 1):.2f}"/>')
    for t, s, f in ((.14, 38, -.1), (.3, 33, .5), (.46, 28, -.5), (.62, 23, .2), (.77, 19, -.35)):
        x, y = at(t) + b.normal(size=2) * 5
        d = at(min(t + .02, 1)) - at(t)
        o.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate({np.degrees(np.arctan2(d[1], d[0])):.0f}) scale({s},{s})"><path d="M1,.02L.62,-.12L-.1,-.05L-.95,.2L-.1,.2Z" fill="#fff3cf"/><path d="M.3,-.04L{-.25 - f * .3:.2f},{-1.05 + abs(f) * .5:.2f}L-.42,.02Z" fill="#fffbea"/><path d="M.05,-.02L{-.62 - f * .2:.2f},{-.78 + abs(f) * .4:.2f}L-.42,.02Z" fill="#ffb84e"/><path d="M.2,.1L{-.1 - f * .2:.2f},{.62 - abs(f) * .3:.2f}L-.36,.12Z" fill="#f09a3e"/></g>')
    lay = svg("".join(o))
    img += rgb("#ff9d3c") * (np.clip(blur(lay[..., 3], 9), 0, 1) * .55)[..., None]
    over(img, lay)
    r = np.hypot(XX - P[0][0], YY - P[0][1])
    img += rgb("#ffc766") * (np.exp(-r / 16) * .9 + np.exp(-r / 80) * .28)[..., None]
    return img


def oath_of_winter():
    """League of Legends: a winged knight before a mountain citadel."""
    ink, rim = "#050b1a", "#d9f3ff"
    img = sky([(0, "#030a20"), (.24, "#08245a"), (.5, "#1857a0"), (.74, "#4f9ed0"), (.94, "#a9dbea"), (1.12, "#e2f3ef")], 14, 690)
    clouds(img, "#2f74b8", 121, .10, 12, 0, 470)
    clouds(img, "#d5eff2", 126, .05, 4, 440, 660, .6, .7)
    sun(img, 660, 400, 214, "#fbfeff", bands=.7)
    mountains(img, 61, 720, [(660, 230, 480), (260, 170, 420), (60, 210, 360), (1060, 170, 420), (1420, 220, 460), (1800, 260, 480)], "#eefaff", "#3b78b0", "#9fd2e6", light=(.6, -.5), share=.46, fade=.7, snowline=.2)
    # Citadel grown out of the central peak.
    spec = [(560, 690, 34, 200, 110), (610, 690, 44, 290, 150), (716, 690, 42, 270, 140), (764, 690, 32, 180, 100), (662, 690, 78, 370, 210), (628, 420, 18, 80, 70), (698, 400, 18, 70, 66), (512, 700, 40, 120, 0), (812, 700, 40, 130, 0)]
    c, w = castle(spec)
    q = np.random.default_rng(5)
    xs = np.linspace(320, 1010, 130)
    crag = [(a, b + q.normal() * 5) for a, b in zip(xs, np.interp(xs, [320, 400, 450, 520, 800, 870, 930, 1010], [812, 758, 700, 646, 646, 696, 762, 812]))]
    spikes = "".join(f'<path d="M{x - 9},{y}L{x + d},{y - h}L{x + 9},{y}Z"/>' for x, y, d, h in ((478, 690, -16, 90), (850, 690, 18, 96), (540, 640, -8, 60), (788, 640, 10, 66)))
    layer(img, arches(-20, 470, 672, 13, 66, 150), "#2b679f", "#7dbcd9", 660, 170, 81, edge=("#f4fcff", .9, 2, 1))
    layer(img, c + spikes + f'<path d="{poly(crag)}"/>', "#103465", "#5fa6cc", 560, 270, 82, w, "#fff3c4", ("#f4fcff", 1, -2, 1))
    haze(img, "#cfeaf0", 752, 40, .7, 65)
    hill(img, ridge(71, 800, 30, bend=lambda x: np.maximum(0, x - 500) * .07), 71, "#1d4f86", "#73b4d3", 130, 14, 7, 3)
    hill(img, ridge(73, 880, 30, bend=lambda x: np.maximum(0, x - 300) * .1), 73, "#0f3263", "#3f82b4", 150, 22, 8, 3)
    haze(img, "#8cc4dd", 930, 44, .35, 66)
    I = Ink(img, ink, rim, (-.82, -.5))
    I.draw(forest(ridge(75, 1040, 20, bend=lambda x: np.maximum(0, x - 500) * .08), 75, "#071833", 150, 20, -10, 1100, 60))
    I.rock([(1940, 822), (1680, 826), (1440, 832), (1240, 836), (1150, 842), (1126, 866), (1140, 910), (1090, 950), (1100, 1010), (1050, 1050), (1040, 1100), (1940, 1100)], 83, -74, 7, 36, cell=54, stretch=2.4)
    drift(img, [(1140, 846), (1200, 830), (1320, 826), (1480, 818), (1700, 806), (1960, 796, 1), (1960, 900, 1), (1760, 876), (1560, 884), (1400, 862), (1240, 858)], "#eefaff", "#4d8fc0", 84)
    I.rock([(1940, 960), (1760, 930), (1560, 975), (1360, 1030), (1200, 1060), (1080, 1100), (1940, 1100)], 85, -18, 6, 42)
    drift(img, [(1960, 950, 1), (1780, 924), (1600, 958), (1440, 1000), (1560, 1000), (1720, 972), (1960, 1000, 1)], "#dff3fb", "#3b7cb0", 86)
    # Standard planted in the ridge.
    I.draw(f'<path d="{limb([(1760, 860, 4), (1752, 560, 3.6), (1746, 250, 2.6)])}" fill="{ink}"/><path d="M1746,226l9,24l-9,12l-9,-12Z" fill="{ink}"/><path d="{limb([(1690, 282, 2.4), (1750, 276, 3), (1806, 282, 2.4)])}" fill="{ink}"/>')
    f = Fig(I, 1750, 286, 1)
    f.p([(-52, 0, 1), (50, 0, 1), (66, 90), (98, 180), (120, 270), (84, 250, 1), (70, 330), (34, 268, 1), (6, 310), (-18, 220), (-40, 110)], bulge=16, folds=3.4, fold_n=3, tone=.16, seed=88)
    f.p([(4, 60, 1), (26, 96, 1), (12, 150, 1), (-14, 96, 1)], bulge=5, tone=.5, etch=0)
    f.flush()
    over(img, svg(dust(9, 620, "#f4fcff", r=(.7, 3.6), op=(.35, .95))))
    cast.knight(cast_at(I, 1410, 842, .94, -1))
    drift(img, [(1230, 852), (1290, 838), (1360, 844), (1440, 836), (1540, 848), (1500, 862), (1380, 866), (1280, 866)], "#eefaff", "#6aa8d0", 87)
    I.draw(birds([(330, 330, 15), (384, 304, 12), (430, 334, 11)], "#061a3c"))
    return img


def heli(x, y, s, tilt=6):
    """A troop helicopter in profile, nose to the left."""
    return (f'<g transform="translate({x},{y}) rotate({tilt}) scale({s})"><path d="M-58,4Q-56,-14 -34,-19L18,-20Q34,-18 40,-9L118,-16L128,-40H138L134,-10L128,-4L46,6Q30,18 -10,18H-40Q-56,16 -58,4Z"/>'
            '<path d="M-10,-20h16v-8h-16Z"/><path d="M-104,-30L-2,-33L104,-29V-27L-2,-29L-104,-28Z"/><path d="M-36,18l-5,9h34l-4,-9h-3l3,6h-24l3,-6ZM112,-18l3,12h3l-3,-12Z"/><circle cx="133" cy="-36" r="15" fill-opacity=".4"/></g>')


def radio_silence():
    """Modern Warfare: an operator above a burning port."""
    ink, rim = "#0f0a06", "#ffd27a"
    img = sky([(0, "#0d0907"), (.24, "#33200f"), (.5, "#7d501b"), (.74, "#c4872f"), (.94, "#e9bd5c"), (1.12, "#f3d98a")], 17, 690)
    clouds(img, "#a5691f", 131, .09, -10, 0, 440)
    clouds(img, "#f2d184", 136, .045, -3, 440, 660, .6, .7)
    sun(img, 1160, 430, 206, "#fdf1bd", bands=.7)
    mountains(img, 71, 716, [(300, 60, 420), (800, 50, 420), (1500, 80, 460), (1850, 90, 380)], "#f3d58a", "#ab7430", "#dba94e", share=.12, fade=.9, rough=.7)
    a, w = blocks(41, 752, 26, 110, 22, 60, ruin=.35, win=(7, 10))
    layer(img, a, "#9a6627", "#dcaa50", 640, 130, 91, w, "#c8923c", floor=752)
    # Smoke leans across the sun from three fires.
    plume(img, [(1420, 730, 12), (1404, 660, 26), (1350, 580, 40), (1262, 500, 58), (1130, 420, 72), (940, 350, 86), (700, 300, 96)], "#3b240f", 92, .95, "#8a5a22", (-.7, .5))
    plume(img, [(1700, 720, 12), (1690, 640, 26), (1650, 540, 42), (1580, 430, 60), (1470, 320, 74), (1320, 230, 80)], "#50320f", 93, .92, "#9a6727", (-.7, .5))
    a, w = blocks(47, 800, 50, 190, 40, 96, ruin=.6, win=(9, 13), x0=700)
    tank = '<path d="M930,800L944,640H950L940,800ZM1020,800L1006,640H1000L1010,800Z"/><path d="M920,644V590Q975,560 1030,590V644Q975,664 920,644Z"/><path d="M938,720H1012V725H938Z"/>'
    cr = '<path d="M1560,800V520H1572V800Z"/><path d="M1440,528L1562,498L1720,520V526L1562,510L1440,534Z"/><path d="M1563,500L1568,462L1574,500Z"/><path d="M1568,464L1712,520L1568,470L1446,528Z"/><path d="M1470,530V590H1473V530ZM1462,590H1482V602H1462Z"/>'
    minaret = '<path d="M1296,800V560H1326V800Z"/><path d="M1290,564V550H1332V564ZM1300,550V520H1322V550ZM1298,522Q1311,486 1324,522Z"/>'
    layer(img, a + tank + cr + minaret, "#4b2d10", "#b67d32", 640, 210, 94, w, "#8f5c20", ("#ffe09a", .9, 2, 1), floor=802)
    for x, y in ((1420, 738), (1700, 728)):
        r = np.hypot((XX - x) / 1.6, YY - y)
        img += rgb("#ff8a2a") * (np.exp(-(r / 34) ** 2) * .55)[..., None]
    hill(img, ridge(81, 842, 22, bend=lambda x: np.maximum(0, x - 1100) * .02), 81, "#3a220d", "#8f5d25", 120, 0, 6, 1)
    a, w = blocks(53, 930, 30, 120, 60, 150, ruin=.9, win=(12, 16), x0=760, gap=.5)
    layer(img, a, "#24150a", "#6e451b", 850, 190, 95, w, "#4b2e12", ("#ffcf78", .7, 2, 1), floor=932)
    I = Ink(img, ink, rim, (.82, -.5))
    a, w = blocks(59, 1110, 20, 120, 80, 190, ruin=.9, win=(15, 20), x0=690, gap=.4)
    layer(img, a, "#1a0f07", "#4a2d12", 980, 200, 96, w, "#5e3b15", ("#ffcf78", .8, 2, 1))
    # Pylons carry cable out of the frame.
    py = ""
    for x, b, h in ((1800, 1110, 650), (1290, 1010, 380)):
        k = h / 560
        py += "".join(f'<path d="{limb([(x + a * k, b, 3.4 * k), (x + c * k, b - h, 2.2 * k)])}"/>' for a, c in ((-52, -8), (52, 8)))
        for t in np.linspace(.08, .92, 8):
            u, v = 52 - 44 * t, 52 - 44 * (t + .1)
            py += f'<path d="{limb([(x - u * k, b - h * t, 1.6 * k), (x + v * k, b - h * (t + .1), 1.6 * k)])}"/><path d="{limb([(x + u * k, b - h * t, 1.6 * k), (x - v * k, b - h * (t + .1), 1.6 * k)])}"/>'
        for t, l in ((.72, 86), (.86, 68), (.98, 46)):
            py += f'<path d="{poly([(x - l * k, b - h * t), (x, b - h * t - 13 * k), (x + l * k, b - h * t), (x, b - h * t + 3 * k)])}"/>'
    for t, l1 in ((.72, 86), (.86, 68), (.98, 46)):
        for s in (-1, 1):
            p, q_ = (1290 + s * l1 * .68, 1010 - 380 * t), (1800 + s * l1 * 1.16, 1110 - 650 * t)
            py += stroke([p, ((p[0] + q_[0]) / 2, (p[1] + q_[1]) / 2 + 46), q_], 1.6, "#1b1008", 1, False) + stroke([q_, (1900, q_[1] + 26), (1990, q_[1] + 30)], 2, "#1b1008", 1, False)
    I.draw(f'<g fill="#1b1008">{py}</g>')
    I.draw(f'<g fill="{ink}">{heli(1010, 236, .86, 7)}{heli(1240, 168, .62, 6)}{heli(1392, 262, .5, 7)}</g>')
    # Collapsed rooftop.
    I.draw("".join(f'<path d="{limb(p)}" fill="{ink}"/>' for p in ([(690, 838, 2.6), (736, 822, 2.2), (772, 836, 1.3)], [(690, 856, 2.6), (740, 860, 2.2), (764, 894, 1.3)], [(680, 880, 2.6), (716, 902, 2.2), (716, 944, 1.2)], [(120, 640, 3), (128, 560, 2.4), (112, 500, 1.4)], [(170, 650, 3), (182, 590, 2.4), (204, 552, 1.4)])))
    I.rock([(-20, 610), (80, 628), (130, 640), (196, 650), (236, 720), (246, 830), (-20, 830)], 101, 84, 6, 26, cell=40, stretch=1.6)
    I.rock([(-20, 824), (260, 822), (520, 826), (690, 830), (706, 850), (690, 874), (700, 900), (650, 920), (420, 924), (-20, 930)], 102, 3, 4, 26, cell=40, stretch=3.2)
    I.rock([(-20, 915), (260, 912), (560, 912), (640, 930), (620, 980), (650, 1040), (640, 1100), (-20, 1100)], 103, 82, 6, 32, cell=50, stretch=1.8)
    I.rock([(-20, 1010), (90, 960), (240, 990), (380, 1050), (470, 1100), (-20, 1100)], 104, 24, 7, 36)
    for x, y, w_, a_, sd in ((560, 818, 100, 6, 105), (632, 822, 84, -5, 106), (596, 788, 96, 2, 107)):
        I.rock([(x - w_ / 2, y - 2), (x - w_ * .42, y - 15), (x, y - 19), (x + w_ * .42, y - 14), (x + w_ / 2, y), (x + w_ * .4, y + 13), (x, y + 16), (x - w_ * .42, y + 13)], sd, a_, 1.6, 13, cell=30)
    cast.operator(cast_at(I, 410, 827, .93))
    I.grass(-10, 330, 826, 90, 6, 30, 108, .2, .3)
    over(img, svg(dust(12, 260, "#ffb347", y=(120, 1000), r=(.6, 2.3), op=(.4, 1))))
    return img


def ashen_orbit():
    """Elden Ring: a wanderer under a black sun."""
    ink, rim = "#0b0804", "#ffdc74"
    img = sky([(0, "#0a0703"), (.24, "#2b1d07"), (.5, "#6b4a0e"), (.74, "#b3841c"), (.94, "#e3b942"), (1.12, "#f4db7c")], 20, 690)
    cx, cy, R = 720, 372, 168
    d = np.hypot(XX - cx, YY - cy)
    ang = np.arctan2(YY - cy, XX - cx)
    q = np.random.default_rng(3)
    ray = sum(a * np.sin(ang * k + p) for k, a, p in zip((7, 13, 23, 41, 67), (.5, .4, .35, .3, .25), q.random(5) * 6.28))
    cor = np.exp(-np.maximum(d - R, 0) / (54 + 22 * ray)) * (d > R - 2)
    clouds(img, "#8f6614", 141, .09, 12, 0, 450)
    clouds(img, "#f0cf69", 146, .05, 4, 430, 660, .6, .7)
    tint(img, rgb("#ffe48a"), np.clip(smooth(.12, .9, cor), 0, 1) * .95)
    tint(img, rgb("#fff6cf"), smooth(R + 7, R + 2, d) * .95)
    tint(img, rgb("#0c0905"), np.clip((R - d) * S + .5, 0, 1))
    mountains(img, 81, 716, [(200, 130, 380), (520, 80, 340), (980, 100, 380), (1400, 150, 420), (1780, 180, 420)], "#f6d878", "#80590f", "#d0a130", light=(.6, -.5), share=.2, fade=.85)
    # Ruined citadel under the ring.
    spec = [(600, 740, 40, 170, 0), (660, 740, 52, 250, 130), (790, 740, 50, 226, 120), (850, 740, 36, 150, 0), (722, 740, 84, 300, 0), (690, 446, 20, 50, 60), (752, 452, 20, 70, 74), (540, 744, 34, 90, 0), (920, 744, 38, 104, 60)]
    c, w = castle(spec)
    xs = np.linspace(330, 1160, 150)
    crag = [(a, b + q.normal() * 4) for a, b in zip(xs, np.interp(xs, [330, 430, 500, 570, 930, 1000, 1070, 1160], [842, 790, 738, 716, 716, 744, 790, 842]))]
    layer(img, arches(910, 1500, 690, 11, 58, 130) + arches(-20, 540, 706, 11, 58, 120), "#7a540f", "#c4942a", 690, 130, 111, edge=("#fff0ae", .8, -2, 1))
    layer(img, c + f'<path d="{poly(crag)}"/>', "#2e1f07", "#a0741c", 600, 260, 112, w, "#f2c850", ("#fff0ae", 1, -2, 1))
    haze(img, "#e6bd4c", 772, 34, .6, 68)
    hill(img, ridge(91, 822, 26, bend=lambda x: np.maximum(0, x - 700) * .03), 91, "#4f370c", "#b08423", 120, 11, 9, 3)
    hill(img, ridge(93, 890, 28, bend=lambda x: np.maximum(0, x - 260) * .08), 93, "#2c1e07", "#7c5914", 150, 16, 10, 3)
    haze(img, "#c0922a", 940, 40, .3, 69)
    I = Ink(img, ink, rim, (-.82, -.5))
    # A field of abandoned blades.
    q = np.random.default_rng(16)
    for _ in range(26):
        x, t = q.uniform(20, 1060), q.random()
        y, s, a = 940 + 120 * t, .5 + .75 * t, q.normal() * 13
        I.draw(f'<g transform="translate({x:.0f},{y:.0f}) rotate({a:.0f}) scale({s:.2f})" fill="{hexc(mix(rgb("#2c1e07"), rgb(ink), t))}"><path d="M-4,20L-5,-70H5L4,20Z"/><path d="M-22,-70H22V-77H-22ZM-3,-77H3V-104H-3Z"/><circle cx="0" cy="-107" r="5.4"/><path d="M-5,-68L-3.4,-68L-3,20L-4,20Z" fill="{rim}" fill-opacity="{.35 + .5 * t:.2f}"/></g>')
    I.grass(-10, 1120, lambda x: 1090, 760, 20, 110, 117, -.3, .22, .1)
    I.rock([(1940, 826), (1700, 830), (1440, 836), (1230, 842), (1140, 852), (1120, 880), (1136, 930), (1080, 970), (1090, 1030), (1040, 1100), (1940, 1100)], 113, -74, 7, 36, cell=54, stretch=2.3)
    I.rock([(1940, 950), (1760, 916), (1580, 960), (1380, 1020), (1200, 1056), (1080, 1100), (1940, 1100)], 115, -20, 6, 42)
    # Dead tree.
    I.draw("".join(f'<path d="{limb(p)}" fill="{ink}"/>' for p in ([(1850, 860, 34), (1836, 640, 24), (1856, 430, 17), (1836, 240, 9), (1860, 90, 3)], [(1842, 560, 15), (1760, 440, 10), (1690, 390, 6), (1640, 300, 2)], [(1690, 390, 5), (1630, 384, 3), (1580, 350, 1)],
        [(1760, 440, 6), (1740, 350, 4), (1756, 270, 1)], [(1850, 400, 11), (1920, 300, 8), (1960, 220, 5)], [(1842, 280, 7), (1780, 200, 4), (1764, 110, 1)], [(1780, 200, 3), (1720, 178, 2), (1690, 130, .8)], [(1846, 700, 12), (1910, 610, 9), (1960, 580, 7)])))
    over(img, svg(dust(14, 420, "#ffe487", r=(.7, 3.1), op=(.4, 1))))
    cast.wanderer(cast_at(I, 1430, 842, .93, -1))
    I.grass(1130, 1930, 846, 420, 8, 54, 118, -.3, .4, .1)
    I.grass(1480, 1930, lambda x: 940, 260, 30, 110, 119, -.3, .4, .12)
    I.draw(birds([(420, 220, 14), (470, 196, 11), (980, 250, 12), (1030, 226, 10)], "#1a1204"))
    return img


def after_hours():
    """Cyberpunk 2077: a mercenary off the clock, high above the city."""
    ink, rim, neon = "#0b0418", "#ff9f7a", "#3df5e8"
    img = sky([(0, "#0b0220"), (.22, "#2d0849"), (.46, "#7a0f68"), (.7, "#dc2c68"), (.92, "#ff7d4a"), (1.12, "#ffc04f")], 23, 720)
    clouds(img, "#a01d78", 151, .09, -9, 0, 470)
    clouds(img, "#ffa257", 156, .05, -3, 440, 690, .6, .7)
    sun(img, 1190, 430, 226, "#ffe45e", bands=.3)
    # Slats across the lower sun.
    d = np.hypot(XX - 1190, YY - 430)
    t = (YY - 430) / 226
    slat = (np.sin((YY - 430) * .24) > (1.05 - 1.25 * t)) * (t > .05) * (d < 226)
    tint(img, rgb("#ff6a52"), slat.astype(np.float32) * .9)
    a, w = blocks(61, 860, 120, 330, 30, 76, win=(6, 8), keep=.45, spire=.12)
    layer(img, a, "#b3265f", "#ff8450", 560, 330, 121, w, "#ff9a5c", floor=850)
    a, w = blocks(67, 960, 200, 520, 56, 130, win=(8, 10), keep=.5, x0=620, gap=.35, spire=.08)
    arc = '<path d="M1500,960V360H1530L1560,320H1660L1690,360H1716V960Z"/><path d="M1480,470H1736V492H1480ZM1480,640H1736V662H1480Z"/><path d="M1600,322V220H1606V322ZM1616,322V256H1620V322Z"/>'
    layer(img, a + arc, "#4d0f58", "#c22a68", 600, 420, 122, w + "".join(f'<path d="M{1512 + i * 17},{y}h9v7h-9Z"/>' for i in range(11) for y in range(380, 940, 15) if (i * 7 + y) % 5 > 1), "#ff9ac0", ("#ffd07a", .9, -2, 1), floor=940)
    haze(img, "#ff7a55", 880, 90, .4, 70)
    a, w = blocks(73, 1110, 130, 420, 80, 170, win=(11, 13), keep=.42, x0=700, gap=.4)
    layer(img, a, "#1b0730", "#6b1558", 820, 420, 123, w, "#ffcf5e", (neon, .7, -2, 1))
    # Signs are abstract blocks, not words.
    q, s1 = np.random.default_rng(9), []
    for x, y, w_, h, c in ((1008, 640, 26, 190, neon), (1316, 720, 30, 230, "#ff4fa0"), (1756, 700, 34, 250, neon), (1518, 520, 178, 36, "#ffe45e"), (905, 800, 24, 150, "#ffe45e")):
        s1.append(f'<path d="M{x},{y}h{w_}v{h}h{-w_}Z" fill="#160524"/><path d="M{x},{y}h{w_}v{h}h{-w_}ZM{x + 2.6},{y + 2.6}v{h - 5.2}h{w_ - 5.2}v{-h + 5.2}Z" fill-rule="evenodd" fill="{c}"/>')
        n = max(w_, h) // 17
        for i in range(int(n)):
            for _ in range(3):
                a_, b_ = (x + q.uniform(5, w_ - 14), y + 6 + i * 17 + q.uniform(0, 9)) if h > w_ else (x + 7 + i * 17 + q.uniform(0, 6), y + q.uniform(6, h - 11))
                s1.append(f'<rect x="{a_:.1f}" y="{b_:.1f}" width="{q.uniform(3, 9):.1f}" height="{q.uniform(2, 5):.1f}" fill="{c}"/>')
    lay = svg("".join(s1))
    img += np.stack([nd.gaussian_filter((lay[..., i] * lay[..., 3])[::4, ::4], 5 * S / 2).repeat(4, 0).repeat(4, 1)[:H, :W] for i in range(3)], -1) * .4
    over(img, lay)
    # Traffic.
    tr = "".join(stroke([(x, y), (x + l * .5, y - l * .02), (x + l, y - l * .05)], w_, c, .95) for x, y, l, w_, c in (
        (840, 520, 150, 3, "#fff1c0"), (1010, 506, 90, 2.4, "#fff1c0"), (1420, 566, 170, 3, "#ff4fa0"), (1620, 596, 120, 2.4, "#ff4fa0"), (760, 690, 170, 3.4, neon), (1180, 820, 150, 3, "#fff1c0"), (1390, 840, 100, 2.6, "#fff1c0")))
    over(img, svg(tr))
    I = Ink(img, ink, rim, (.82, -.5))
    # Rooftop.
    I.draw(f'<path d="M-20,792H566V812H556V1100H-20Z" fill="{ink}"/><path d="M-20,792H566V796H-20Z" fill="{rim}"/><path d="M556,812V1100H552V812Z" fill="{rim}" fill-opacity=".8"/>')
    I.draw("".join(f'<path d="M{x},{y}h44v58h-44Z" fill="{c}" fill-opacity="{o}"/>' for x, y, c, o in ((40, 860, "#ffcf5e", .9), (116, 860, "#2a0d3e", 1), (192, 860, "#2a0d3e", 1), (268, 860, neon, .85), (344, 860, "#2a0d3e", 1), (420, 860, "#2a0d3e", 1), (40, 970, "#2a0d3e", 1), (116, 970, "#2a0d3e", 1), (192, 970, "#ffcf5e", .9), (268, 970, "#2a0d3e", 1), (344, 970, "#ff4fa0", .85), (420, 970, "#ffcf5e", .9))))
    I.draw(f'<g fill="{ink}"><path d="M20,792V640H150V792Z"/><path d="M10,642V628H160V642Z"/><path d="M196,792V716H262V792Z"/><path d="M80,630V420H85V630ZM56,470H109V474H56ZM64,510H101V514H64Z"/><path d="M226,716L222,664H228L232,716Z"/><path d="M190,676Q198,620 254,610Q262,664 212,690Z"/></g>')
    I.draw("".join(f'<path d="M34,{y}H136V{y + 4}H34Z" fill="{rim}" fill-opacity=".45"/>' for y in range(660, 780, 14)) + stroke([(252, 612), (258, 650), (214, 689)], 2.4, rim, .9) + f'<path d="M147,640H150V792H147ZM259,716H262V792H259Z" fill="{rim}" fill-opacity=".9"/>')
    X, Y, K = 452, 792, 1.22
    cast.merc(cast_at(I, X, Y, K), neon)
    glow = np.zeros((H, W), np.float32)
    for x, y, r in ((X + 74 * K, Y - 132 * K, 60), (X + 26 * K, Y - 246 * K, 26)):
        glow += np.exp(-(np.hypot(XX - x, YY - y) / r) ** 2)
    img += rgb(neon) * (glow * .16)[..., None]
    over(img, svg(dust(21, 520, "#ffd9e6", r=(.7, 2.6), slant=-4, op=(.08, .3))))
    return img


def frostbound():
    """God of War: a father, a son and something old in the fjord."""
    ink, rim, red = "#080d14", "#e9f5f6", "#cf3a2a"
    img = sky([(0, "#07101b"), (.24, "#17293d"), (.5, "#3f6078"), (.74, "#82a7b3"), (.94, "#c5d9d6"), (1.12, "#eef0e2")], 26, 690)
    clouds(img, "#567c92", 161, .10, -12, 0, 470)
    clouds(img, "#e9efe4", 166, .05, -4, 430, 660, .6, .7)
    sun(img, 1230, 400, 200, "#fdf7e2", bands=.7)
    mountains(img, 91, 722, [(700, 200, 420), (380, 260, 420), (960, 90, 260), (1500, 150, 360), (1720, 270, 520), (1920, 330, 480)], "#f4faf6", "#4c6c80", "#b4cdcf", share=.42, fade=.8, snowline=.25)
    haze(img, "#dfe8e0", 722, 24, .7)
    sea(img, 718, "#a9c4c6", "#2b4558", "#fff8df", 1230, 90, 39)
    # The serpent.
    ser, spk = "", []
    coils = ([(1010, 760, 26), (1030, 640, 31), (1090, 560, 34), (1160, 600, 35), (1190, 700, 32), (1200, 770, 28)], [(1290, 775, 30), (1300, 660, 40), (1360, 560, 46), (1440, 590, 48), (1480, 690, 44), (1492, 790, 38)],
             [(1600, 800, 44), (1610, 660, 54), (1590, 520, 56), (1530, 400, 52), (1450, 330, 46), (1372, 316, 40)])
    for co in coils:
        ser += f'<path d="{limb(co)}"/>'
        v = spline(co, 7)
        n = np.gradient(v[:, :2], axis=0)
        for (x, y, r), (a, b) in zip(v[2:-2], n[2:-2]):
            l = np.hypot(a, b)
            nx, ny = b / l, -a / l
            ser += f'<path d="{poly([(x + nx * r * .9 - a / l * 9, y + ny * r * .9 - b / l * 9), (x + nx * (r + 24) - a / l * 12, y + ny * (r + 24) - b / l * 12), (x + nx * r * .9 + a / l * 9, y + ny * r * .9 + b / l * 9)])}"/>'
            for k in (-.5, -.1, .3):
                spk.append(stroke([(x + nx * r * k - a / l * 7, y + ny * r * k - b / l * 7), (x + nx * r * (k + .12), y + ny * r * (k + .12)), (x + nx * r * k + a / l * 7, y + ny * r * k + b / l * 7)], 2, "#fff"))
    head = '<path d="M1420,268C1376,258 1330,276 1290,304L1236,330L1218,350L1262,356L1310,362L1330,372L1282,378L1250,394L1300,408C1350,414 1400,396 1436,368Z"/><path d="M1400,270L1440,214L1430,274ZM1372,268L1396,206L1402,270ZM1344,276L1356,226L1372,270ZM1300,410L1290,446L1324,412ZM1346,410L1346,452L1370,404Z"/>'
    ser = '<clipPath id="w"><path d="M0,0H1920V774H0Z"/></clipPath><g clip-path="url(#w)">' + ser + '</g>'
    layer(img, ser + head, "#33536a", "#7f9fab", 600, 330, 131, "".join(spk) + '<path d="M1322,308l24,-7l-8,13Z"/>', "#8fb0ba", ("#fbfcf0", 1, -2, 1))
    for x in (1010, 1198, 1290, 1490, 1604):
        m = np.exp(-((XX - x) / 62) ** 2 - ((YY - 776) / 8) ** 2) * (.7 + noise(133, 40, 6, 3))
        tint(img, rgb("#f3f7ee"), np.clip(m, 0, 1) * .9)
    # Longship for scale.
    ship = '<path d="M820,770C826,744 816,730 806,722C826,726 836,742 842,756H962C968,742 978,726 998,722C988,730 978,744 984,770C930,784 870,784 820,770Z"/><path d="M898,758V650H903V758Z"/><path d="M856,664Q901,650 946,664Q940,700 946,736Q901,724 856,736Q862,700 856,664Z"/>'
    layer(img, ship, "#1f3546", "#1f3546", 900, 200, 134, '<path d="M868,663L872,735L884,732L880,660ZM892,658L894,729L908,729L910,658ZM922,660L918,732L930,735L934,663Z"/>', red)
    hill(img, ridge(101, 900, 22, bend=lambda x: np.maximum(0, 1920 - x) * .06), 101, "#1c3041", "#5b7d8f", 130, 18, 8, 3)
    I = Ink(img, ink, rim, (.82, -.5))
    I.draw(forest(ridge(103, 1056, 18, bend=lambda x: np.maximum(0, 1760 - x) * .1), 103, "#0c1621", 130, 18, 960, 1930, 60))
    I.draw(old_pine(60, 860, 980, ink, 15, 1, .3, .97, .3, .024))
    I.rock([(-20, 824), (240, 822), (520, 826), (760, 830), (830, 838), (846, 862), (816, 900), (830, 950), (770, 985), (760, 1040), (700, 1100), (-20, 1100)], 141, 74, 7, 36, cell=54, stretch=2.3)
    drift(img, [(-40, 806, 1), (200, 812), (420, 818), (640, 822), (800, 832), (846, 846), (760, 852), (560, 866), (380, 852), (180, 878), (-40, 870, 1)], "#f4faf6", "#7196a8", 142)
    I.rock([(-20, 950), (150, 916), (330, 960), (470, 1030), (560, 1100), (-20, 1100)], 143, 26, 6, 42)
    drift(img, [(-40, 940, 1), (150, 908), (300, 940), (420, 990), (280, 966), (140, 940), (-40, 976, 1)], "#e8f2f0", "#5d8397", 144)
    over(img, svg(dust(19, 560, "#fbfdf6", r=(.7, 3.4), op=(.35, .95))))
    cast.archer_boy(cast_at(I, 636, 832, .72), red)
    cast.jarl(cast_at(I, 398, 830, .98), red)
    drift(img, [(300, 836), (360, 826), (440, 832), (520, 828), (620, 830), (700, 838), (620, 848), (460, 850)], "#f4faf6", "#8fb0bd", 145)
    I.draw(birds([(700, 250, 14), (752, 226, 11), (800, 254, 10)], "#13212e"))
    return img


def midnight_sentinel():
    """Batman: a caped figure over a gothic city."""
    ink, rim = "#05070d", "#f6dd86"
    img = sky([(0, "#04060c"), (.24, "#0c1626"), (.5, "#1e3450"), (.74, "#456583"), (.94, "#8aa2ad"), (1.12, "#c3c6ac")], 29, 720)
    clouds(img, "#2a4664", 171, .11, 11, 0, 480)
    clouds(img, "#a3b3b0", 176, .05, 4, 430, 690, .6, .7)
    # Searchlights.
    for x, a, w_ in ((980, -24, 5.5), (300, 15, 4.5)):
        t = np.degrees(np.arctan2(XX - x, 900 - YY))
        tint(img, rgb("#c9cfb0"), smooth(w_, w_ * .4, np.abs(t - a)) * smooth(-60, 700, YY) * .34)
    sun(img, 700, 400, 222, "#f8e28c", bands=.4)
    a, w = blocks(81, 860, 90, 330, 24, 62, win=(6, 9), keep=.4, spire=.55)
    layer(img, a, "#3f5d7a", "#8ba1aa", 560, 300, 151, w, "#e9d27c", floor=850)
    c, w2 = castle([(610, 940, 60, 420, 150), (690, 940, 92, 470, 230), (772, 940, 60, 430, 160), (560, 940, 40, 300, 100), (826, 940, 40, 310, 110), (655, 480, 18, 60, 60), (728, 480, 18, 60, 60)])
    a, w = blocks(87, 960, 150, 400, 44, 100, win=(8, 11), keep=.42, spire=.6, x1=560)
    b, v = blocks(89, 960, 150, 420, 44, 100, win=(8, 11), keep=.42, spire=.6, x0=850)
    layer(img, a + b + c, "#13233a", "#5b7890", 600, 440, 152, w + v + w2, "#f3d36c", ("#f8e6a0", .9, -2, 1), floor=950)
    haze(img, "#8ea3aa", 880, 80, .4, 71)
    a, w = blocks(97, 1110, 90, 330, 70, 150, win=(11, 14), keep=.36, spire=.6)
    layer(img, a, "#080e1a", "#2c435c", 850, 380, 153, w, "#f3d36c", ("#f8e6a0", .7, -2, 1))
    I = Ink(img, ink, rim, (-.82, -.5))
    # Tower with a stone beast under the ledge.
    I.draw(f'<path d="M1500,1100V700H1940V1100Z" fill="{ink}"/>')
    I.rock([(1500, 1100), (1504, 900), (1500, 700), (1700, 700), (1940, 700), (1940, 1100)], 161, 88, 3, 24, cell=46, stretch=1.4)
    for x in (1560, 1680, 1800):
        I.draw(f'<path d="M{x},1100V830Q{x + 38},740 {x + 76},830V1100Z" fill="#02030700"/><path d="M{x},1100V830Q{x + 38},740 {x + 76},830V1100H{x + 66}V834Q{x + 38},764 {x + 10},834V1100Z" fill="{rim}" fill-opacity=".26"/><path d="M{x + 12},1100V838Q{x + 38},772 {x + 64},838V1100Z" fill="#010205"/>')
    I.rock([(1190, 664), (1420, 660), (1700, 656), (1940, 652), (1940, 706), (1700, 712), (1480, 716), (1300, 712), (1206, 700)], 163, -2, 3, 20, cell=34, stretch=3)
    f = Fig(I, 1500, 712, 1, -1)
    f.p([(-20, 0, 1), (250, 0, 1), (330, 10), (372, 30), (392, 58), (420, 70, 1), (398, 92), (412, 112, 1), (380, 118), (350, 112), (318, 136), (260, 150), (214, 176), (150, 196), (70, 250), (-20, 330, 1)], bulge=30, tone=.16, folds=2, fold_n=4, fold_angle=-20, seed=165)
    f.p([(330, 14), (318, -22), (292, -48, 1), (344, -26), (356, 24)], bulge=7, tone=.22, etch=0)
    f.p([(180, 30), (120, -4), (40, -2), (0, 40), (40, 60), (70, 110, 1), (96, 74), (130, 120, 1), (150, 78), (184, 108, 1), (190, 60)], bulge=11, tone=.24, folds=2, fold_n=4, seed=166)
    f.ss([[(366, 46), (378, 42), (388, 50)], [(350, 96), (380, 90), (404, 90)], [(300, 40), (310, 80), (296, 120)], [(256, 40), (262, 90), (244, 140)]], 3.4, .85)
    f.ss([[(176, 40), (110, 20), (30, 40)], [(180, 54), (120, 50), (72, 100)], [(184, 60), (150, 74), (130, 112)]], 2.4, .7)
    f.flush()
    # Finial and roofline behind the figure.
    I.draw(f'<path d="M1812,656L1822,470L1838,380L1854,470L1864,656Z" fill="{ink}"/><path d="M1838,392V330M1838,330" /><path d="M1834,392V300H1842V392Z" fill="{ink}"/><path d="M1820,346H1856V353H1820Z" fill="{ink}"/>' + stroke([(1814, 650), (1824, 480), (1837, 390)], 2.6, rim, .85))
    cast.vigilante(cast_at(I, 1400, 662, 1.12, -1))
    I.draw(birds([(430, 250, 15), (480, 222, 12), (524, 256, 11), (930, 214, 12), (972, 240, 10), (900, 262, 9)], "#070d18"))
    over(img, svg(dust(23, 640, "#dfe6da", r=(.7, 2.6), slant=3.4, op=(.08, .3))))
    return img


def palm(x, y, h, lean, q, color, n=11):
    """A coconut palm with split fronds."""
    tx, ty = x + lean, y - h
    o = f'<path d="{limb([(x, y, h * .022), (x + lean * .3, y - h * .5, h * .015), (tx, ty, h * .012)])}"/>'
    for a in np.linspace(-200, 20, n) + q.normal(size=n) * 7:
        L = h * q.uniform(.34, .48)
        r = np.radians(a)
        p = spline([(tx, ty), (tx + np.cos(r) * L * .5, ty + np.sin(r) * L * .42), (tx + np.cos(r) * L, ty + np.sin(r) * L * .4 + L * .34)], 13)
        o += f'<path d="{ribbon(p, np.linspace(h * .006, .6, len(p)))}"/>'
        g = np.gradient(p, axis=0)
        for i in range(3, len(p)):
            u = g[i] / np.linalg.norm(g[i])
            l = L * .22 * np.sin(np.pi * (.15 + .8 * i / len(p)))
            for s in (-1, 1):
                e = p[i] + u * l * .7 + np.array([-u[1], u[0]]) * s * l * .6 + (0, l * .5)
                o += f'<path d="{poly([p[i] - u * 2, e, p[i] + u * 3])}"/>'
    return f'<g fill="{color}">{o}</g>'


def lost_sanctuary():
    """Uncharted: one hand on the rock, a drowned temple below."""
    ink, rim = "#04120f", "#ffe392"
    img = sky([(0, "#02171a"), (.24, "#063f42"), (.5, "#0d7a6d"), (.74, "#4fb585"), (.94, "#bfd98a"), (1.12, "#f5e39a")], 32, 690)
    clouds(img, "#138a7c", 181, .10, -12, 0, 470)
    clouds(img, "#e3e59b", 186, .055, -4, 430, 660, .65, .75)
    sun(img, 1130, 420, 208, "#fff0a4", bands=.8)
    mountains(img, 101, 716, [(700, 90, 300), (950, 60, 260), (1500, 120, 300), (520, 130, 320)], "#d9e594", "#3f9a7c", "#a9cf8a", share=.12, fade=.9, rough=.8)
    haze(img, "#e6e79f", 712, 24, .6)
    sea(img, 712, "#8fcb92", "#0c5c5c", "#fff3b0", 1130, 100, 49)
    # Galleon at anchor.
    ship = ('<path d="M650,742C654,720 648,706 640,694H676V704H812L836,688L872,676L816,712C812,730 800,744 790,748C740,756 690,754 650,742Z"/><path d="M694,706V566H698V706ZM748,706V540H752V706ZM796,706V586H799V706Z"/>'
            '<path d="M670,596Q696,586 722,596Q716,616 722,634Q696,624 670,634Q676,616 670,596ZM664,642Q696,630 728,642Q722,668 728,690Q696,678 664,690Q670,668 664,642ZM722,570Q750,558 780,570Q772,592 780,612Q750,602 722,612Q730,592 722,570ZM716,620Q750,606 786,620Q778,650 786,684Q750,670 716,684Q724,650 716,620ZM780,610Q798,602 818,610Q812,626 818,642Q798,634 780,642ZM776,650Q798,640 824,650Q818,670 824,690Q798,680 776,690Z"/>')
    layer(img, ship, "#14514b", "#5aa37f", 660, 150, 171, edge=("#fff2ae", .9, 2, 1))
    # Temple: steps, colonnade, broken pediment and a colossal head.
    o = '<path d="M1010,770V742H1036V722H1062V704H1560V722H1586V742H1612V770Z"/>'
    for i, x in enumerate(range(1084, 1530, 48)):
        h = (0, 0, 0, 0, 0, 0, 40, 92, 0, 30)[i]
        o += f'<path d="M{x},704V{506 + h}H{x + 22}V704Z"/>' + (f'<path d="M{x - 6},{510}V496H{x + 28}V510Z"/>' if not h else f'<path d="M{x},{508 + h}l6,-9l8,5l8,-8v14Z"/>') + f'<path d="M{x - 5},704V694H{x + 27}V704Z"/>'
    o += '<path d="M1070,498V474H1372L1366,486L1378,498Z"/><path d="M1064,476L1222,404L1300,440L1292,452L1330,454L1378,476Z"/><path d="M1452,498V478H1500V498Z"/>'
    det = "".join(stroke([(x + k, 514), (x + k, 600), (x + k, 690)], 1.5, "#fff", 1) for x in range(1084, 1372, 48) for k in (6, 12, 18)) + '<path d="M1110,474L1222,420L1330,474H1322L1222,427L1120,474Z"/>'
    layer(img, o, "#0e4a45", "#6db184", 520, 300, 172, det, "#58a07c", ("#fff4b8", 1, -2, 1))
    q = np.random.default_rng(4)
    layer(img, vines(q, [(q.uniform(1070, 1370), 498) for _ in range(20)] + [(q.uniform(1450, 1500), 498) for _ in range(5)], 20, 130, "#000", "#000"), "#0a3a35", "#4f9a78", 540, 300, 173)
    # Cliffs with falls on the right.
    q = np.random.default_rng(10)
    xs = np.linspace(1560, 1940, 60)
    top = np.interp(xs, [1560, 1590, 1640, 1700, 1760, 1830, 1940], [770, 560, 430, 380, 330, 250, 210]) + q.normal(size=60) * 7
    layer(img, f'<path d="{poly([*zip(xs, top), (1940, 830), (1555, 830)])}"/>' + palm(1662, 420, 120, 26, q, "#000") + palm(1740, 350, 140, -20, q, "#000") + palm(1810, 280, 120, 24, q, "#000"), "#0b423e", "#5da680", 330, 520, 174, edge=("#fff2ae", 1, -2, 1))
    for x, y0, w_ in ((1682, 396, 17), (1788, 306, 25), (1872, 246, 15)):
        e = np.abs(XX - x + (noise(175, 26, 90, 3) - .5) * 20) / (w_ * (1 + (YY - y0) / 900))
        a = smooth(1, .75, e) * smooth(y0 + 6, y0 + 16, YY - (e * 9) ** 2 * .12) * smooth(826, 790, YY) * smooth(.3, .5, noise(176 + x % 7, 5, 130, 3) + .14)
        tint(img, rgb("#f3f3c4"), a * .92)
        tint(img, rgb("#e9edb8"), np.exp(-((XX - x) / 60) ** 2 - ((YY - 812) / 22) ** 2) * .8)
    hill(img, ridge(111, 900, 30, bend=lambda x: np.maximum(0, 1760 - x) * .13), 111, "#0a3532", "#3f8a6c", 150, 0, 7, 2)
    I = Ink(img, ink, rim, (.82, -.5))
    # Jungle along the bottom.
    q = np.random.default_rng(18)
    fol = "".join(palm(x, 1120, h, l, q, "#06211d", 9) for x, h, l in ((860, 170, 24), (960, 120, -20), (1180, 130, 26), (1330, 190, -30), (1460, 150, 24), (1620, 260, -40), (1760, 220, 36), (1880, 300, -30)))
    I.draw(fol)
    # The wall.
    I.rock([(-20, 330), (150, 322), (300, 330), (392, 348), (440, 392), (430, 450), (448, 520), (424, 600), (436, 690), (420, 770), (444, 850), (426, 930), (450, 1010), (440, 1100), (-20, 1100)], 181, 82, 7, 40, cell=60, stretch=2.2)
    I.rock([(-20, 560), (90, 540), (200, 600), (250, 760), (300, 900), (330, 1100), (-20, 1100)], 183, 66, 7, 40, cell=54)
    q = np.random.default_rng(22)
    I.draw(palm(120, 330, 300, 70, q, ink, 13) + palm(30, 330, 230, -20, q, ink, 11))
    I.grass(-10, 420, lambda x: 334 + max(0, x - 300) * .2, 320, 12, 60, 185, .3, .4)
    I.draw(vines(q, [(q.uniform(-10, 436), q.uniform(340, 372)) for _ in range(34)], 30, 260, ink, "#b9bd6a"))
    cast.climber(cast_at(I, 456, 904, .9))
    # Falling stones and canopy above.
    for x, y, s_, sd in ((470, 850, 13, 187), (492, 930, 9, 188), (462, 1000, 11, 189)):
        I.rock([(x - s_, y - s_ * .5), (x + s_ * .4, y - s_), (x + s_, y + s_ * .3), (x - s_ * .2, y + s_)], sd, 20, 1.5, 7, cell=9)
    I.draw(birds([(760, 260, 15), (812, 234, 12), (850, 268, 11), (1420, 250, 10), (1460, 228, 9)], "#063029"))
    return img


def into_the_blue():
    """Subnautica: a small light and a very large neighbor."""
    ink, rim, amber = "#020d18", "#9ff5da", "#ffc46b"
    n = noise(35, 240, 120, 4) - .5
    img = ramp([(0, "#c9f2cf"), (.1, "#7fdcc4"), (.3, "#2aa9ae"), (.55, "#0e6a86"), (.8, "#073f5e"), (1, "#03233d")], np.clip((YY + n * 90) / 1080, 0, 1))
    sx, sy = 1160, 210
    img[:] = mix(img, rgb("#0a5d7c"), (smooth(300, 1100, np.abs(XX - sx)) * .62)[..., None])
    # Shafts of light fan out from the surface.
    ang = np.arctan2(XX - sx, YY + 260)
    q = np.random.default_rng(6)
    k = np.linspace(-1.6, 1.6, 190)
    beam = np.interp(ang, k, nd.gaussian_filter1d(q.random(190), 1.3))
    tint(img, rgb("#c9f7d8"), smooth(.52, .7, beam + (noise(36, 60, 400, 3) - .5) * .3) * smooth(980, 60, YY) * .34)
    sun(img, sx, sy, 176, "#f6fbd6", bands=.2)
    # Ripples of the surface break the top of the disc.
    rip = noise(37, 130, 5, 4)
    tint(img, rgb("#effbe0"), smooth(.55, .62, rip) * smooth(190, 0, YY) * .8)
    tint(img, rgb("#2fa7ab"), smooth(.58, .64, noise(38, 150, 6, 4)) * smooth(250, 40, YY) * .55)
    # Leviathan passing across the light.
    b1 = [(1980, 560, 70), (1840, 470, 66), (1690, 440, 64), (1540, 470, 66), (1400, 480, 70), (1270, 420, 72), (1150, 340, 66), (1060, 310, 52)]
    body = f'<path d="{limb(b1)}"/>'
    v, det = spline(b1, 9), []
    g = np.gradient(v[:, :2], axis=0)
    for i, ((x, y, r), (a, b)) in enumerate(zip(v, g)):
        l = np.hypot(a, b)
        nx, ny = -b / l, a / l
        if i % 3 == 0 and i < len(v) - 8:
            for s, h in ((1, 34), (-1, 52)):
                body += f'<path d="{poly([(x + s * nx * r * .85 - a / l * 14, y + s * ny * r * .85 - b / l * 14), (x + s * nx * (r + h) - a / l * 44, y + s * ny * (r + h) - b / l * 44), (x + s * nx * r * .85 + a / l * 16, y + s * ny * r * .85 + b / l * 16)])}"/>'
        det.append(stroke([(x - nx * r * .7, y - ny * r * .7), (x + a / l * 12, y + b / l * 12), (x + nx * r * .7, y + ny * r * .7)], 2.4, "#fff"))
        if i % 4 == 1:
            det.append(f'<circle cx="{x + nx * r * .3:.1f}" cy="{y + ny * r * .3:.1f}" r="4.5"/>')
    body += '<path d="M1090,262C1040,244 980,250 930,280L884,300L872,318L920,320L968,330L990,342L936,346L892,366L940,380C1000,390 1060,384 1108,362Z"/>'
    body += "".join(f'<path d="{limb(p)}"/>' for p in ([(1010, 262, 13), (930, 214, 9), (850, 236, 5), (806, 290, 1)], [(1030, 376, 13), (960, 430, 9), (876, 424, 5), (826, 380, 1)], [(1060, 258, 11), (1010, 190, 7), (930, 160, 4), (870, 176, 1)], [(1080, 380, 11), (1040, 460, 7), (970, 500, 4), (906, 492, 1)]))
    layer(img, body, "#0a4862", "#1c7f95", 380, 560, 191, "".join(det), "#2b93a3", ("#d9ffe2", 1, 1, 3))
    tint(img, rgb(amber), np.clip(6.5 - np.hypot(XX - 1002, YY - 300), 0, 1))
    tint(img, rgb(amber), np.clip(4.5 - np.hypot(XX - 976, YY - 304), 0, 1))
    # Drowned ridges and vents.
    for sd, y, c, m in ((121, 800, "#0b4f69", "#0f6781"), (123, 880, "#083a55", "#0b4a65"), (125, 960, "#052a42", "#073650")):
        r = ridge(sd, y, 90, 0, 420, .62)
        tw = "".join(f'<path d="{limb([(x, 1090, w_), (x + d, y - h * .4, w_ * .7), (x + d * 1.6, y - h, w_ * .36)])}"/>' for x, h, w_, d in zip(np.random.default_rng(sd).uniform(700, 1920, 9), np.random.default_rng(sd + 1).uniform(30, 170, 9), np.random.default_rng(sd + 2).uniform(9, 26, 9), np.random.default_rng(sd + 3).normal(size=9) * 18))
        layer(img, f'<path d="M-10,1100L' + "L".join(f"{a:.0f},{b:.1f}" for a, b in zip(COLS[::8], r[::8])) + 'L1930,1100Z"/>' + tw, c, m, y, 260, sd, edge=("#6fdccb", .7, 1, 2))
    # Fish.
    fish = "".join(f'<path transform="translate({x:.0f},{y:.0f}) rotate({a:.0f}) scale({s:.2f})" d="M-9,0Q0,-5 9,0L15,-5V5L9,0Q0,5 -9,0Z"/>' for x, y, a, s in zip(q.normal(1450, 120, 60), q.normal(700, 40, 60), q.normal(4, 8, 60), q.uniform(.5, 1.3, 60)))
    layer(img, fish, "#06304a", "#06304a", 2000, 10, 195)
    # Lamp beam from the scooter.
    X, Y, K = 560, 470, .98
    lx, ly = X + 330 * K, Y + 33 * K
    t = np.degrees(np.arctan2(YY - ly, XX - lx))
    r = np.hypot(XX - lx, YY - ly)
    tint(img, rgb("#ffeab0"), smooth(13, 5, np.abs(t - 9)) * (XX > lx) * np.exp(-r / 330) * .62)
    I = Ink(img, ink, rim, (.45, -.88))
    cast.diver(cast_at(I, X, Y, K), amber)
    tint(img, rgb("#fff4cf"), np.exp(-(r / 26) ** 2) * .8)
    # Reef wall, kelp and glowing polyps.
    I.rock([(-20, 720), (90, 700), (190, 740), (300, 830), (420, 880), (560, 930), (680, 1000), (780, 1100), (-20, 1100)], 201, 34, 9, 40, cell=44, stretch=1.5)
    I.rock([(-20, 900), (140, 880), (280, 950), (380, 1040), (430, 1100), (-20, 1100)], 203, 30, 8, 36, cell=36, stretch=1.4)
    I.rock([(1240, 1100), (1330, 1040), (1480, 1010), (1640, 960), (1790, 920), (1940, 900), (1940, 1100)], 205, -18, 9, 40, cell=44, stretch=1.5)
    kel = []
    for x, y, h in ((46, 760, 720), (112, 740, 600), (176, 770, 470), (1880, 940, 860), (1812, 950, 660), (1744, 970, 420)):
        p = [(x + 24 * np.sin(i * 1.05 + x), y - h * i / 8) for i in range(9)]
        kel.append(f'<path d="{ribbon(spline(p), np.linspace(4.4, 1.2, 81))}"/>')
        v = spline(p, 6)
        for i in range(3, len(v) - 1):
            s = 1 if i % 2 else -1
            L = 50 * (1 - .5 * i / len(v)) * q.uniform(.7, 1.2)
            a, b = v[i]
            kel.append(f'<path d="M{a:.1f},{b:.1f}C{a + s * L * .4:.1f},{b - L * .5:.1f} {a + s * L * .9:.1f},{b - L * .3:.1f} {a + s * L:.1f},{b - L * .75:.1f}C{a + s * L * .8:.1f},{b - L * .05:.1f} {a + s * L * .4:.1f},{b + L * .02:.1f} {a:.1f},{b + 5:.1f}Z"/>')
    I.draw(f'<g fill="{ink}">{"".join(kel)}</g>')
    pol = []
    for x0, y0, x1, y1, m in ((20, 720, 640, 980, 46), (1330, 1040, 1920, 910, 34)):
        for _ in range(m):
            u = q.random()
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + q.uniform(-6, 40)
            h = q.uniform(12, 46)
            d = q.normal() * 8
            pol.append(f'<path d="{limb([(x, y + 14, 3.2), (x + d * .4, y - h * .5, 2.2), (x + d, y - h, 1.8)])}" fill="{ink}"/><circle cx="{x + d:.1f}" cy="{y - h:.1f}" r="{q.uniform(3, 6.5):.1f}" fill="{amber if q.random() < .5 else rim}"/>')
    lay = svg("".join(pol))
    lit = np.where((lay[..., :3].max(2) > .4), lay[..., 3], 0).astype(np.float32)
    img += rgb(amber) * (np.clip(blur(lit, 10), 0, 1) * .55)[..., None]
    over(img, lay)
    bub = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s:.1f}" fill="none" stroke="#dffbe6" stroke-width="{.8 + s * .12:.1f}" stroke-opacity=".85"/>' for x, y, s in zip(X + 150 * K + q.normal(size=34) * 26, Y - 90 - q.random(34) * 330, q.uniform(1.5, 8, 34)))
    over(img, svg(bub + dust(25, 380, "#d5fbe6", r=(.5, 2), op=(.2, .7))))
    return img


SCENES = {
    "crossing": no_way_back, "rook": the_ninth_stair, "vector": cut_the_wire, "sentinel": oath_of_winter, "static": radio_silence,
    "reeds": wind_in_the_reeds, "ridge": west_of_sundown, "eclipse": ashen_orbit, "neon": after_hours, "fjord": frostbound,
    "spire": midnight_sentinel, "cove": lost_sanctuary, "reef": into_the_blue,
}

if __name__ == "__main__":
    name, out = sys.argv[1:]
    finish(SCENES[name](), out, len(name))
