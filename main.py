#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A late-night bar inside a dark fridge: a milk carton bartender pours
itself into a glass for one tired, half-eaten chocolate-chip cookie.
Pure stdlib renderer: supersampled pixel buffer, hand-rolled PNG.
No text anywhere in the image.
"""
import math
import os
import struct
import zlib

OUT_W = 1024
OUT_H = 1024
SS = 2                      # supersampling factor
W = OUT_W * SS
H = OUT_H * SS
buf = bytearray(W * H * 3)


def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))


def _span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    base = y * W * 3
    if alpha >= 255:
        seg = bytes(col) * (x1 - x0 + 1)
        buf[base + x0 * 3: base + (x1 + 1) * 3] = seg
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        r, g, b = col
        for x in range(x0, x1 + 1):
            i = base + x * 3
            buf[i] = int(buf[i] * ia + r * a)
            buf[i + 1] = int(buf[i + 1] * ia + g * a)
            buf[i + 2] = int(buf[i + 2] * ia + b * a)


def rect(x, y, w, h, col, alpha=255):
    x, y, w, h = x * SS, y * SS, w * SS, h * SS
    for yy in range(int(y), int(y + h)):
        _span(yy, x, x + w - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, cx - dx, cx + dx, col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def polygon(pts, col, alpha=255):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    n = len(p)
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(n):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i], xs[i + 1], col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col, alpha)


def arc(cx, cy, r, a0, a1, width, col, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pt = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], width, col, alpha)
        prev = pt


def rrect(x, y, w, h, r, col, alpha=255):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, alpha)


def bite(cx, cy, r, kx, ky, kr, col):
    """Circle clipped to a disc, so a bite never paints outside the cookie."""
    cx, cy, r = cx * SS, cy * SS, r * SS
    kx, ky, kr = kx * SS, ky * SS, kr * SS
    for yy in range(int(cy - r), int(cy + r) + 1):
        t = (yy - cy) / r
        if abs(t) > 1:
            continue
        dx = r * math.sqrt(1 - t * t)
        tk = (yy - ky) / kr
        if abs(tk) > 1:
            continue
        dkx = kr * math.sqrt(1 - tk * tk)
        _span(yy, max(cx - dx, kx - dkx), min(cx + dx, kx + dkx), col)


def rot_pts(cx, cy, pts, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def gradient(y0, y1, top, bottom, x0=0, x1=OUT_W):
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0))
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        rect(x0, y, x1 - x0, 1, col)


# ---------------------------------------------------------------- scene
def draw():
    # outer darkness + fridge interior walls
    rect(0, 0, OUT_W, OUT_H, C("#060d1d"))
    gradient(36, 988, C("#1d3a63"), C("#0c1c38"), 36, 988)
    # side walls (slightly lighter, fridge cavity feel)
    polygon([(36, 36), (120, 110), (120, 920), (36, 988)], C("#27497a"))
    polygon([(988, 36), (904, 110), (904, 920), (988, 988)], C("#162e52"))
    polygon([(36, 36), (988, 36), (904, 110), (120, 110)], C("#2c5288"))
    # back wall panel lines
    for x in (300, 512, 724):
        rect(x, 110, 3, 810, C("#16305a"), 120)

    # fridge lamp + light cone + glow
    polygon([(452, 118), (572, 118), (860, 760), (170, 760)],
            C("#ffe9b0"), 34)
    polygon([(478, 118), (546, 118), (760, 760), (270, 760)],
            C("#fff3c4"), 30)
    ellipse(512, 470, 430, 360, C("#ffdf9e"), 26)
    ellipse(512, 430, 300, 260, C("#ffe9b0"), 26)
    rrect(448, 92, 128, 34, 16, C("#5b7ca8"))
    rrect(458, 98, 108, 22, 11, C("#fff6d8"))
    ellipse(512, 128, 120, 26, C("#fff6d8"), 90)

    # back shelf with dim silhouettes
    rect(120, 352, 784, 12, C("#7fa3cc"), 150)
    rect(120, 364, 784, 6, C("#0a1830"), 160)
    # dim bottles/jars left on back shelf
    for (x, w, h, col) in ((648, 48, 104, "#24456f"), (712, 40, 82, "#1d3a63")):
        rrect(x, 352 - h, w, h, 10, C(col))
        rect(x + w // 2 - 9, 352 - h - 18, 18, 20, C(col))

    # sleeping jam jar on back shelf (left), nightcap, closed eyes
    jx, jy = 196, 352
    rrect(jx - 46, jy - 108, 92, 108, 16, C("#8e2f45"))
    rrect(jx - 46, jy - 108, 92, 30, 14, C("#a83a54"))
    ellipse(jx - 20, jy - 60, 12, 30, C("#c65b74"), 160)
    polygon([(jx - 50, jy - 104), (jx + 50, jy - 104), (jx + 14, jy - 168),
             (jx - 66, jy - 150)], C("#3d5a96"))          # nightcap flop
    circle(jx - 66, jy - 148, 15, C("#f2e7c9"))           # pompom
    rrect(jx - 52, jy - 116, 104, 20, 9, C("#f2e7c9"))    # cap brim
    arc(jx - 20, jy - 52, 13, math.radians(15), math.radians(165), 5,
        C("#2a1220"))
    arc(jx + 20, jy - 52, 13, math.radians(15), math.radians(165), 5,
        C("#2a1220"))
    circle(jx, jy - 26, 6, C("#2a1220"))                  # tiny sleepy mouth

    # wall clock, hands at 3 (no numerals)
    kx, ky, kr = 812, 212, 66
    circle(kx, ky, kr + 8, C("#0a1830"), 140)
    circle(kx, ky, kr, C("#f4ecd4"))
    circle(kx, ky, kr, C("#000000"), 0)
    for i in range(12):
        a = i * math.pi / 6
        r1 = kr - 14 if i % 3 == 0 else kr - 9
        line(kx + r1 * math.cos(a), ky + r1 * math.sin(a),
             kx + (kr - 4) * math.cos(a), ky + (kr - 4) * math.sin(a),
             5 if i % 3 == 0 else 3, C("#8a7a52"))
    line(kx, ky, kx, ky - 46, 8, C("#22304a"))            # minute hand up
    line(kx, ky, kx + 36, ky, 10, C("#22304a"))           # hour hand -> 3
    circle(kx, ky, 8, C("#c0392b"))

    # ---- bar counter = fridge shelf
    rect(96, 700, 832, 26, C("#a9c6e4"))
    rect(96, 700, 832, 7, C("#e8f2fc"))
    rect(96, 726, 832, 92, C("#12294d"))
    for x in range(150, 920, 86):                          # shelf slats
        rect(x, 726, 5, 92, C("#1d3f6e"))
    rect(96, 818, 832, 10, C("#7fa3cc"), 130)
    # dim lower shelf items
    for (x, w, h, col) in ((170, 70, 96, "#16305a"), (268, 56, 76, "#1a3866"),
                           (640, 64, 88, "#16305a")):
        rrect(x, 962 - h, w, h, 10, C(col))
    rect(120, 962, 784, 10, C("#5b7ca8"), 140)

    # soft shadows on counter
    ellipse(330, 706, 150, 16, C("#060d1d"), 110)
    ellipse(575, 706, 105, 14, C("#060d1d"), 110)
    ellipse(800, 716, 120, 15, C("#060d1d"), 100)

    # ---- milk carton bartender, tilted, pouring itself
    ccx, ccy, ang = 318, 478, 30
    body = [(-108, -150), (108, -150), (108, 222), (-108, 222)]
    polygon(rot_pts(ccx, ccy, body, ang), C("#f7f3e6"))
    side = [(108, -150), (142, -118), (142, 222), (108, 222)]
    polygon(rot_pts(ccx, ccy, side, ang), C("#d9d2bd"))
    band = [(-108, 40), (108, 40), (108, 128), (-108, 128)]
    polygon(rot_pts(ccx, ccy, band, ang), C("#3e7cc4"))
    band2 = [(108, 40), (142, 40), (142, 128), (108, 128)]
    polygon(rot_pts(ccx, ccy, band2, ang), C("#2f619c"))
    # cow-spot-ish blue blobs on the band (no text, just pattern)
    for (lx, ly, r) in ((-58, 84, 24), (28, 70, 17), (66, 104, 13)):
        px, py = rot_pts(ccx, ccy, [(lx, ly)], ang)[0]
        circle(px, py, r, C("#f7f3e6"), 200)
    # gable top + open spout flap pointing at the glass
    gable = [(-108, -150), (0, -226), (108, -150)]
    polygon(rot_pts(ccx, ccy, gable, ang), C("#efe8d2"))
    gable_side = [(0, -226), (34, -194), (142, -118), (108, -150)]
    polygon(rot_pts(ccx, ccy, gable_side, ang), C("#cfc6a8"))
    flap = [(0, -226), (96, -262), (108, -150)]
    polygon(rot_pts(ccx, ccy, flap, ang), C("#fffdf2"))
    spout = rot_pts(ccx, ccy, [(96, -262)], ang)[0]

    def local(lx, ly):
        return rot_pts(ccx, ccy, [(lx, ly)], ang)[0]

    # bartender face: eyes glancing down at the glass, small smile
    for lx in (-42, 34):
        ex, ey = local(lx, -62)
        circle(ex, ey, 11, C("#22304a"))
        hx, hy = local(lx + 5, -70)
        circle(hx, hy, 4, C("#ffffff"))
    mx, my = local(-4, -18)
    arc(mx, my, 26, math.radians(25), math.radians(140), 7, C("#22304a"))
    for lx in (-74, 66):                                   # blush
        bx, by = local(lx, -26)
        ellipse(bx, by, 16, 10, C("#f2a49b"), 170)
    # red bowtie under the chin
    bx, by = local(0, 168)
    polygon(rot_pts(bx, by, [(-46, -20), (-6, 0), (-46, 20)], ang),
            C("#c0392b"))
    polygon(rot_pts(bx, by, [(46, -20), (6, 0), (46, 20)], ang),
            C("#c0392b"))
    circle(bx, by, 11, C("#96281b"))

    # ---- glass of milk on the counter, lemon slice on the rim
    gx, gtop, gbot = 578, 516, 700
    polygon([(gx - 92, gtop), (gx + 92, gtop), (gx + 66, gbot),
             (gx - 66, gbot)], C("#cfe4f5"), 120)          # glass body
    polygon([(gx - 84, gtop + 52), (gx + 84, gtop + 52), (gx + 62, gbot - 8),
             (gx - 62, gbot - 8)], C("#fffdf4"))           # milk inside
    ellipse(gx, gtop + 52, 84, 14, C("#ffffff"))           # milk surface
    for (fx, fy, fr) in ((-38, 556, 11), (2, 550, 13), (42, 557, 10)):
        circle(gx + fx, fy, fr, C("#ffffff"))              # foam
    polygon([(gx - 92, gtop), (gx - 66, gbot), (gx - 46, gbot),
             (gx - 66, gtop)], C("#ffffff"), 70)           # glass shine
    line(gx - 92, gtop, gx + 92, gtop, 7, C("#eaf5ff"), 220)
    line(gx - 92, gtop, gx - 66, gbot, 6, C("#eaf5ff"), 180)
    line(gx + 92, gtop, gx + 66, gbot, 6, C("#eaf5ff"), 180)
    # lemon slice on rim
    lx, ly = gx - 80, gtop + 4
    circle(lx, ly, 40, C("#f6c945"))
    circle(lx, ly, 32, C("#fbe38a"))
    for i in range(6):
        a = i * math.pi / 3 + 0.4
        line(lx, ly, lx + 30 * math.cos(a), ly + 30 * math.sin(a), 4,
             C("#f6c945"))
    circle(lx, ly, 6, C("#f6c945"))

    # milk stream arcing from spout into the glass
    sx, sy = spout
    ex, ey = gx - 8, gtop + 44
    cxp, cyp = (sx + ex) / 2 + 46, min(sy, ey) - 6
    for i in range(161):
        t = i / 160
        px = (1 - t) ** 2 * sx + 2 * (1 - t) * t * cxp + t ** 2 * ex
        py = (1 - t) ** 2 * sy + 2 * (1 - t) * t * cyp + t ** 2 * ey
        circle(px, py, 13 - 6 * t, C("#fffdf4"))
    for (dx, dy, r) in ((-26, 18, 7), (22, 10, 6), (4, 26, 5)):
        circle(ex + dx, ey + dy - 34, r, C("#fffdf4"))    # splash drops

    # ---- tired cookie customer on a jar-lid stool
    # stool: jar lid seat + jar body below counter line
    ellipse(800, 742, 104, 26, C("#b03a2e"))
    ellipse(800, 732, 104, 26, C("#c94f42"))
    for x in range(716, 890, 24):
        rect(x, 726, 7, 22, C("#96281b"), 160)             # lid ridges
    rrect(736, 756, 128, 120, 18, C("#6e3548"), 220)       # jam jar under seat
    rrect(736, 756, 128, 34, 16, C("#8e2f45"), 220)
    rrect(754, 774, 13, 80, 6, C("#ffffff"), 42)           # glass highlight

    kx2, ky2, kr2 = 798, 552, 152
    circle(kx2, ky2 + 8, kr2, C("#8a5a2b"))                # baked edge
    circle(kx2, ky2, kr2, C("#c98a4b"))
    circle(kx2 - 26, ky2 - 30, kr2 - 34, C("#d99e5f"), 120)
    # chocolate chips
    for (dx, dy, r) in ((-88, -70, 20), (-20, -108, 17), (52, -86, 19),
                        (-112, 8, 18), (-46, -28, 15), (84, 22, 20),
                        (-70, 78, 19), (6, 96, 17), (78, 92, 15),
                        (-128, -34, 14), (40, -140, 13)):
        ellipse(kx2 + dx, ky2 + dy, r, r * 0.82, C("#4a2a16"))
        ellipse(kx2 + dx - r * 0.3, ky2 + dy - r * 0.3, r * 0.32, r * 0.24,
                C("#7a4a26"))
    # bite taken out of the upper right: shallow scallops in wall colour,
    # crumb speckles just inside the bite boundary
    for (dx, dy, r) in ((152, -72, 38), (164, -28, 32), (124, -114, 32)):
        bite(kx2 + dx, ky2 + dy, r, kx2, ky2, kr2, C("#1d3862"))
    for (dx, dy, r) in ((116, -84, 6), (128, -52, 5), (102, -108, 5),
                        (138, -20, 4)):
        circle(kx2 + dx, ky2 + dy, r, C("#e6c188"))
    # crumbs on the counter
    for (dx, dy, r) in ((-150, 148, 9), (-118, 156, 7), (-176, 140, 6)):
        circle(kx2 + dx, ky2 + dy, r, C("#c98a4b"))
    # sleepy face: heavy half-closed lids, wavy little mouth
    for dx in (-52, 48):
        ex2, ey2 = kx2 + dx, ky2 - 6
        ellipse(ex2, ey2, 24, 17, C("#fff6e8"))
        circle(ex2, ey2 + 6, 9, C("#2a1a0c"))
        polygon([(ex2 - 26, ey2 - 20), (ex2 + 26, ey2 - 20),
                 (ex2 + 26, ey2 - 2), (ex2 - 26, ey2 - 2)], C("#c98a4b"))
        line(ex2 - 26, ey2 - 3, ex2 + 26, ey2 - 3, 7, C("#8a5a2b"))
        line(ex2 - 26, ey2 - 34, ex2 + 22, ey2 - 26, 8, C("#8a5a2b"))
    arc(kx2 - 16, ky2 + 52, 17, math.radians(200), math.radians(330), 6,
        C("#5e3a1a"))
    arc(kx2 + 16, ky2 + 52, 17, math.radians(210), math.radians(340), 6,
        C("#5e3a1a"))
    for dx in (-96, 92):
        ellipse(kx2 + dx, ky2 + 38, 20, 12, C("#e08a5a"), 150)

    # frost sparkles in the cold air
    for (x, y, s) in ((120, 170, 11), (700, 150, 10),
                      (150, 560, 9), (520, 250, 8)):
        line(x - s, y, x + s, y, 4, C("#dff0ff"), 170)
        line(x, y - s, x, y + s, 4, C("#dff0ff"), 170)

    # vignette corners
    for i in range(26):
        a = int(90 * (1 - i / 26))
        rect(0, i * 2, OUT_W, 2, C("#03060f"), a // 2)
        rect(0, OUT_H - i * 2 - 2, OUT_W, 2, C("#03060f"), a)
        rect(i * 2, 0, 2, OUT_H, C("#03060f"), a // 2)
        rect(OUT_W - i * 2 - 2, 0, 2, OUT_H, C("#03060f"), a // 2)


def downscale():
    out = bytearray(OUT_W * OUT_H * 3)
    stride = W * 3
    for y in range(OUT_H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * OUT_W * 3
        for x in range(OUT_W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                          + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                          + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = OUT_W * 3
    for y in range(OUT_H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2,
                                         0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    pixels = downscale()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, pixels)
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    w, h = struct.unpack(">II", head[16:24])
    assert (w, h) == (OUT_W, OUT_H), (w, h)
    assert size <= 1024 * 1024, size
    print("entry.png %dx%d %d bytes -> %s" % (w, h, size, path))


if __name__ == "__main__":
    main()
