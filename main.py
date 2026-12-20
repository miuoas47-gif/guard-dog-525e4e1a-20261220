#!/usr/bin/env python3
"""World's Worst Guard Dog: a dopey dog boosts a raccoon to the cookie jar.
Pure stdlib: hand-rolled shape rasterizer + PNG encoder. Deterministic.
No text anywhere in the image.
"""
import math, os, struct, zlib

W = H = 1024
buf = bytearray(W * H * 3)

OUT = (59, 35, 20)        # warm dark outline
WALL = (255, 231, 176)
WALL2 = (255, 214, 140)
FLOOR = (196, 132, 84)
FLOOR2 = (232, 190, 150)
TEAL = (38, 139, 140)
TEAL_D = (24, 102, 108)
WOOD = (168, 102, 54)
WOOD_L = (205, 140, 82)
DOG = (240, 178, 92)
DOG_L = (255, 224, 168)
DOG_D = (196, 124, 58)
CREAM = (255, 246, 224)
PINK = (247, 120, 145)
RED = (216, 64, 64)
GRAY = (128, 138, 152)
GRAY_D = (74, 82, 98)
GRAY_L = (214, 220, 228)
COOKIE = (196, 132, 70)
CHIP = (92, 52, 28)
GLASS = (196, 232, 240)
NIGHT = (38, 52, 96)
MOON = (255, 238, 170)
WHITE = (255, 255, 255)
BLACK = (30, 24, 22)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    ext = int(math.hypot(rx, ry)) + 2
    for y in range(int(cy - ext), int(cy + ext) + 1):
        for x in range(int(cx - ext), int(cx + ext) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                px(x, y, c)


def oellipse(cx, cy, rx, ry, c, rot=0.0, ow=9):
    ellipse(cx, cy, rx + ow, ry + ow, OUT, rot)
    ellipse(cx, cy, rx, ry, c, rot)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ocircle(cx, cy, r, c, ow=8):
    circle(cx, cy, r + ow, OUT)
    circle(cx, cy, r, c)


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        base = y * W * 3
        row = bytes(c) * (min(W, x1) - max(0, x0))
        s = base + max(0, x0) * 3
        buf[s:s + len(row)] = row


def rrect(cx, cy, hw, hh, rad, c, ow=0):
    if ow:
        rrect(cx, cy, hw + ow, hh + ow, rad + ow, OUT)
    for y in range(int(cy - hh - 2), int(cy + hh + 3)):
        for x in range(int(cx - hw - 2), int(cx + hw + 3)):
            qx = max(abs(x - cx) - (hw - rad), 0)
            qy = max(abs(y - cy) - (hh - rad), 0)
            if qx * qx + qy * qy <= rad * rad:
                px(x, y, c)


def poly(pts, c, ow=0):
    if ow:
        for i in range(len(pts)):
            line(pts[i][0], pts[i][1], pts[(i + 1) % len(pts)][0],
                 pts[(i + 1) % len(pts)][1], ow * 2, OUT)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(int(nodes[i]), y, int(nodes[i + 1]) + 1, y + 1, c)


def line(x1, y1, x2, y2, w, c):
    r = w / 2.0
    ext = int(r) + 2
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy or 1
    for y in range(int(min(y1, y2) - ext), int(max(y1, y2) + ext) + 1):
        for x in range(int(min(x1, x2) - ext), int(max(x1, x2) + ext) + 1):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
            if math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)) <= r:
                px(x, y, c)


def oline(x1, y1, x2, y2, w, c):
    line(x1, y1, x2, y2, w + 16, OUT)
    line(x1, y1, x2, y2, w, c)


def path(pts, w, c):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = max(12, int(abs(a1 - a0) * 60))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def cookie(cx, cy, r):
    ocircle(cx, cy, r, COOKIE, 6)
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.05, 0.1), (-0.45, 0.4), (0.45, 0.35)):
        circle(cx + dx * r, cy + dy * r, max(4, r * 0.16), CHIP)


def heart(cx, cy, s, c=PINK):
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.55, c)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.55, c)
    poly([(cx - s * 0.95, cy), (cx + s * 0.95, cy), (cx, cy + s * 1.15)], c)


def sparkle(cx, cy, s, c=(255, 190, 60)):
    poly([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
          (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
          (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
          (cx - s * 0.28, cy - s * 0.28)], c)


def draw():
    # ---- kitchen: wall, floor tiles, night window, lamp ----
    rect(0, 0, W, 760, WALL)
    rect(0, 700, W, 760, WALL2)
    rect(0, 760, W, H, FLOOR)
    for i in range(6):
        x = i * 190 - 60
        poly([(x, 760), (x + 95, 760), (x + 150, H), (x - 20, H)],
             FLOOR2 if i % 2 else FLOOR)
    line(0, 760, W, 760, 10, OUT)
    # window with moon (the burglar came at night; the dog does not care)
    rrect(150, 165, 118, 128, 26, NIGHT, ow=10)
    line(150, 40, 150, 290, 12, OUT); line(35, 165, 265, 165, 12, OUT)
    circle(205, 105, 34, MOON); circle(190, 95, 30, NIGHT)
    for sx, sy in ((80, 80), (105, 225), (225, 225), (70, 150)):
        sparkle(sx, sy, 13, MOON)
    # hanging lamp
    line(560, 0, 560, 78, 9, OUT)
    poly([(492, 150), (628, 150), (584, 76), (536, 76)], RED, ow=7)
    circle(560, 158, 24, MOON)
    # wall clock, no numerals
    ocircle(905, 140, 62, CREAM, 9)
    line(905, 140, 905, 100, 11, OUT); line(905, 140, 938, 156, 11, OUT)
    circle(905, 140, 9, RED)

    # ---- counter with cabinets (right, clear of the boosting paw) ----
    rrect(852, 720, 176, 168, 14, TEAL, ow=9)
    for dx in (-86, 86):
        rrect(852 + dx, 720, 74, 142, 12, TEAL_D)
        rrect(852 + dx, 720, 56, 124, 10, TEAL)
        circle(852 + dx + (38 if dx < 0 else -38), 720, 11, MOON)
    rrect(838, 540, 200, 30, 14, WOOD_L, ow=9)
    line(660, 540, 1024, 540, 6, WOOD)

    # cookie jar on the counter, lid already flying off
    rrect(884, 448, 82, 66, 26, GLASS, ow=9)
    for cx, cy, r in ((845, 478, 34), (905, 486, 36), (875, 438, 32), (922, 430, 27)):
        cookie(cx, cy, r)
    line(822, 408, 822, 486, 13, WHITE)
    ellipse(884, 384, 84, 20, GLASS)
    arc(884, 384, 84, 20, 0, math.pi, 9, OUT)
    arc(884, 384, 84, 20, math.pi, 2 * math.pi, 9, OUT)
    # flying lid + motion arcs, tossed clear to the upper left
    oellipse(402, 122, 52, 20, RED, rot=-0.5, ow=7)
    circle(402, 110, 13, OUT)
    arc(402, 152, 78, 34, 0.3, 2.4, 8, GRAY_D)
    arc(402, 174, 96, 42, 0.3, 2.2, 8, GRAY_D)

    # ---- DOG: sitting proudly, boosting the thief on one paw ----
    # wagging tail + wag arcs
    path([(168, 800), (92, 760), (58, 668)], 52, OUT)
    path([(168, 800), (92, 760), (58, 668)], 36, DOG)
    arc(120, 640, 92, 70, 2.6, 4.4, 10, GRAY_D)
    arc(120, 640, 130, 102, 2.7, 4.3, 10, GRAY_D)
    # body + belly
    oellipse(318, 712, 172, 196, DOG, rot=0.08, ow=10)
    ellipse(352, 748, 104, 140, DOG_L, rot=0.08)
    # hind feet splayed
    oellipse(196, 906, 82, 40, DOG, rot=-0.25, ow=9)
    oellipse(452, 910, 86, 42, DOG, rot=0.2, ow=9)
    for fx in (160, 200, 240, 416, 458, 498):
        line(fx, 884, fx, 916, 8, OUT)
    # raised boosting arm: a proud waiter-tray paw, held high and clear
    # of the counter so the raccoon visibly stands on the dog, not the top
    oline(420, 650, 548, 514, 72, DOG)
    oellipse(574, 506, 82, 34, DOG_L, rot=-0.08, ow=9)
    for fx in (522, 556, 592, 626):
        line(fx, 484, fx, 514, 8, OUT)
    # other paw pressed to chest: "I did this. Me."
    oline(300, 660, 392, 742, 62, DOG)
    oellipse(404, 752, 48, 40, DOG_L, rot=0.5, ow=9)
    # head, tilted up toward his new best friend
    oellipse(196, 392, 62, 128, DOG_D, rot=0.42, ow=9)    # far ear
    oellipse(336, 398, 168, 156, DOG, rot=-0.06, ow=10)   # skull
    oellipse(492, 330, 56, 118, DOG_D, rot=-0.5, ow=9)    # near ear, flopped
    ellipse(336, 300, 120, 66, DOG_L)                     # forehead blaze
    # muzzle pushed right/up, huge grin, tongue lolling
    oellipse(452, 478, 104, 76, CREAM, rot=-0.15, ow=9)
    oellipse(528, 446, 42, 32, BLACK, rot=-0.2, ow=5)     # nose
    ellipse(514, 434, 13, 9, WHITE)
    arc(452, 486, 76, 52, 0.15, 2.5, 12, OUT)             # grin
    oellipse(452, 552, 34, 52, PINK, rot=0.12, ow=7)      # tongue
    line(452, 516, 452, 588, 7, (214, 84, 110))
    circle(258, 486, 30, (255, 170, 150))                 # blush
    # adoring eyes, pupils up-right at the raccoon; brows raised
    for ex, ey in ((300, 372), (408, 356)):
        oellipse(ex, ey, 34, 42, WHITE, ow=7)
        circle(ex + 13, ey - 15, 17, BLACK)
        circle(ex + 19, ey - 22, 6, WHITE)
    arc(300, 322, 42, 26, math.pi * 1.12, math.pi * 1.88, 11, OUT)
    arc(408, 306, 42, 26, math.pi * 1.12, math.pi * 1.88, 11, OUT)
    # collar + star tag (no lettering)
    arc(336, 520, 138, 92, 0.25, math.pi - 0.25, 34, RED)
    sparkle(356, 622, 30, (255, 196, 64))
    # pride sparkles + hearts
    sparkle(150, 240, 26); sparkle(560, 210, 20); sparkle(96, 470, 18)
    heart(120, 330, 26); heart(596, 128, 20)

    # ---- RACCOON: standing on the dog's paw, raiding the jar ----
    # big striped tail curling up behind, clear against the wall
    tail = [(652, 452), (566, 446), (522, 366), (552, 282), (632, 252)]
    path(tail, 78, OUT)
    for i in range(len(tail) - 1):
        for t in (0.0, 0.33, 0.66):
            x = tail[i][0] + (tail[i + 1][0] - tail[i][0]) * t
            y = tail[i][1] + (tail[i + 1][1] - tail[i][1]) * t
            seg = i * 3 + int(t * 3)
            circle(x, y, 31, GRAY if seg % 2 == 0 else GRAY_D)
    # loot sack slung on its back, overflowing with cookies
    oellipse(624, 396, 62, 74, (150, 104, 62), rot=0.3, ow=9)
    cookie(598, 330, 29); cookie(652, 320, 25)
    arc(624, 366, 42, 28, 0, math.pi, 12, OUT)
    # body leaning toward the jar, lifted clear of the counter top
    oellipse(712, 404, 84, 102, GRAY, rot=-0.28, ow=10)
    ellipse(736, 430, 50, 66, GRAY_L, rot=-0.28)
    # legs: one foot planted squarely on the dog's tray paw,
    # the other kicking out over the counter with glee
    oline(684, 478, 600, 486, 44, GRAY)
    oellipse(580, 488, 42, 22, GRAY_D, rot=-0.08, ow=7)
    oline(748, 486, 818, 528, 44, GRAY)
    oellipse(836, 536, 40, 22, GRAY_D, rot=0.35, ow=7)
    # arm deep in the jar, other arm clutching a cookie to its chest
    oline(768, 382, 850, 412, 42, GRAY)
    ocircle(860, 416, 26, GRAY_D, 7)
    oline(706, 424, 766, 456, 42, GRAY)
    cookie(786, 462, 34)
    # head with a pointed bandit mask, smug grin, one tooth
    poly([(676, 268), (650, 196), (716, 230)], GRAY, ow=7)
    poly([(776, 250), (802, 180), (728, 218)], GRAY, ow=7)
    poly([(680, 252), (668, 214), (700, 234)], PINK)
    poly([(768, 236), (782, 200), (746, 220)], PINK)
    oellipse(726, 304, 88, 76, GRAY, rot=-0.08, ow=10)
    poly([(640, 300), (726, 272), (812, 290), (796, 338),
          (726, 350), (656, 340)], GRAY_D)                # mask
    oellipse(752, 354, 52, 38, GRAY_L, rot=-0.08, ow=7)   # muzzle
    oellipse(792, 336, 18, 14, BLACK, ow=4)               # nose
    arc(752, 358, 38, 26, 0.2, 2.6, 10, OUT)              # smug grin
    poly([(740, 376), (758, 376), (749, 398)], WHITE, ow=4)  # tooth
    for ex, ey in ((692, 306), (760, 300)):
        oellipse(ex, ey, 17, 20, WHITE, ow=5)
        circle(ex + 7, ey + 3, 9, BLACK)                  # eyes on the loot
        circle(ex + 11, ey - 2, 4, WHITE)
    circle(668, 350, 17, (255, 170, 150))                 # blush

    # ---- flying / scattered snacks + crumbs + paw prints ----
    cookie(852, 262, 27); cookie(952, 300, 26)
    cookie(556, 836, 31); cookie(668, 934, 34); cookie(958, 946, 29)
    for cx, cy in ((812, 196), (920, 214), (612, 760), (780, 892), (540, 934)):
        circle(cx, cy, 7, COOKIE)
    for px_, py_ in ((120, 960), (250, 986), (700, 952)):
        ellipse(px_, py_, 20, 15, (150, 96, 58))
        for dx in (-22, 0, 22):
            circle(px_ + dx, py_ - 24, 8, (150, 96, 58))


def png_bytes():
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png_bytes())


if __name__ == "__main__":
    main()
