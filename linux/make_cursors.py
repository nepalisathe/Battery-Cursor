#!/usr/bin/env python3
"""Draws the Battery Cursor shapes and writes three Xcursor themes.
Usage: make_cursors.py OUTPUT_DIR   (needs python3-cairo, only on the building PC)"""
import math, os, struct, sys
import cairo

COLORS = {"White": (1, 1, 1), "Yellow": (1, .80, 0), "Red": (.95, .10, .13)}
SIZES = (24, 32, 48, 64, 96)
DARK = (.09, .09, .11)
EDGE = 1.15          # outline thickness, in 24-unit space

# A shape is a list of parts: ("poly", points) filled, ("line", points, width) stroked.
# Every part is first drawn dark and a little bigger, then in color, so parts join cleanly.
# ("ink", points, width) is a thin dark detail on top.
ARROW = ("poly", [(4, 2.5), (4, 18.3), (7.9, 14.8), (10.5, 20.6), (13.3, 19.4), (10.7, 13.7), (15.8, 13.3)])

def circle(x, y, r, a0=0, a1=360, n=40):
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def rot(parts, deg, cx=12, cy=12):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    f = lambda p: (cx + (p[0]-cx)*c - (p[1]-cy)*s, cy + (p[0]-cx)*s + (p[1]-cy)*c)
    return [(p[0], [f(q) for q in p[1]], *p[2:]) for p in parts]

def both(deg=0):      # double arrow, left-right before turning
    return rot([("line", [(6, 12), (18, 12)], 2),
                ("poly", [(2, 12), (7, 7.5), (7, 16.5)]), ("poly", [(22, 12), (17, 7.5), (17, 16.5)])], deg)
def edge(deg=0):      # arrow pushing against a bar, to the right before turning
    return rot([("line", [(4, 12), (13, 12)], 2), ("poly", [(18, 12), (12, 7.5), (12, 16.5)]),
                ("line", [(20.5, 6.5), (20.5, 17.5)], 2)], deg)
def split(deg=0):
    return rot([("line", [(12, 4), (12, 20)], 2), ("line", [(4, 12), (20, 12)], 1.6),
                ("poly", [(1.8, 12), (6.3, 8), (6.3, 16)]), ("poly", [(22.2, 12), (17.7, 8), (17.7, 16)])], deg)
def small(parts, x, y, k):
    return [(p[0], [(x + a*k, y + b*k) for a, b in p[1]], *[w*k for w in p[2:]]) for p in parts]

PLUS = [("line", [(12, 5), (12, 19)], 3), ("line", [(5, 12), (19, 12)], 3)]
BAN = [("line", circle(12, 12, 7.5), 2.6), ("line", [(6.9, 6.9), (17.1, 17.1)], 2.6)]
MOVE = both() + both(90)
QUESTION = [("line", circle(12, 8, 4.2, 180, 405) + [(12, 13), (12, 14.8)], 2.6), ("line", [(12, 19.5), (12, 19.6)], 3)]
LINK = [("line", [(6, 18), (7, 12), (15, 9)], 3), ("poly", [(20, 8), (13, 3.5), (15, 14)])]
MENU = [("poly", [(5, 4), (19, 4), (19, 20), (5, 20)]), ("ink", [(8, 9), (16, 9)], 1.8), ("ink", [(8, 14), (16, 14)], 1.8)]
def corner(p, k=.5):  # arrow with a small sign beside it
    return [ARROW] + small(p, 12, 11.5, k)
def hand(tips):       # fingers end at the given heights; low tips make a closed hand
    xs = (9, 12.1, 15.1, 18)
    parts = [("line", [(x, t), (x, 16)], 2.7) for x, t in zip(xs, tips)]
    parts += [("line", [(5.2, 12.8), (9, 17.2)], 2.7),
              ("poly", [(7.7, 13), (19.3, 13), (19.3, 17), (17.6, 21.4), (10.4, 21.4), (7.7, 17.5)])]
    parts += [("ink", [((a+b)/2, max(s, t)+.6), ((a+b)/2, 14)], .8)
              for a, b, s, t in zip(xs, xs[1:], tips, tips[1:])]
    return parts
def spinner(i, n):
    return [("line", circle(12, 12, 7.5), 3.6), ("ink", circle(12, 12, 7.5, i*360/n, i*360/n + 100, 14), 2.6)]
def lens(sign):
    return [("line", [(15, 15), (20.5, 20.5)], 3), ("poly", circle(10, 10, 6.8)), ("ink", [(6.8, 10), (13.2, 10)], 1.7)] + \
           ([("ink", [(10, 6.8), (10, 13.2)], 1.7)] if sign else [])
IBEAM = [("line", [(12, 4), (12, 20)], 2.4), ("line", [(9, 3.5), (12, 4.3), (15, 3.5)], 2), ("line", [(9, 20.5), (12, 19.7), (15, 20.5)], 2)]
CROSS = [("line", [(12, 3), (12, 21)], 2), ("line", [(3, 12), (21, 12)], 2)]
N = 12
C = (12, 12)
def still(parts, hot=C): return hot, [parts]
SHAPES = {
    "default": still([ARROW], (4, 2.5)),
    "right_ptr": still([("poly", [(24-x, y) for x, y in ARROW[1]])], (20, 2.5)),
    "pointer": still(hand((3.5, 9.3, 9.8, 10.8)), (9, 2.5)),
    "grab": still(hand((5, 3.6, 4.4, 6.6))),
    "grabbing": still(hand((10, 9.4, 9.8, 10.8))),
    "text": still(IBEAM), "vertical-text": still(rot(IBEAM, 90)),
    "crosshair": still(CROSS),
    "cell": still([("line", [(12, 5), (12, 19)], 4), ("line", [(5, 12), (19, 12)], 4)]),
    "wait": (C, [spinner(i, N) for i in range(N)]),
    "progress": ((4, 2.5), [corner(spinner(i, N), .52) for i in range(N)]),
    "help": still(corner(QUESTION), (4, 2.5)), "copy": still(corner(PLUS), (4, 2.5)),
    "alias": still(corner(LINK), (4, 2.5)), "context-menu": still(corner(MENU), (4, 2.5)),
    "no-drop": still(corner(BAN), (4, 2.5)), "not-allowed": still(BAN),
    "move": still(MOVE),
    "ew-resize": still(both()), "ns-resize": still(both(90)),
    "nwse-resize": still(both(45)), "nesw-resize": still(both(-45)),
    "col-resize": still(split()), "row-resize": still(split(90)),
    "e-resize": still(edge(), (20.5, 12)), "s-resize": still(edge(90), (12, 20.5)),
    "w-resize": still(edge(180), (3.5, 12)), "n-resize": still(edge(-90), (12, 3.5)),
    "se-resize": still(edge(45), (18, 18)), "sw-resize": still(edge(135), (6, 18)),
    "nw-resize": still(edge(225), (6, 6)), "ne-resize": still(edge(-45), (18, 6)),
    "zoom-in": still(lens(True), (10, 10)), "zoom-out": still(lens(False), (10, 10)),
    "up-arrow": still([("line", [(12, 9), (12, 21)], 2.4), ("poly", [(12, 2.5), (6.8, 9.5), (17.2, 9.5)])], (12, 2.5)),
    "pencil": still([("poly", [(3.5, 20.5), (5, 15.5), (16.5, 4), (20, 7.5), (8.5, 19)])], (3.5, 20.5)),
    "X_cursor": still(rot(PLUS, 45)),
}
ALIASES = """
default: left_ptr arrow top_left_arrow
right_ptr: draft_large draft_small
pointer: hand hand2 pointing_hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106
grab: openhand hand1 5aca4d189052212118709018842178c0
grabbing: closedhand dnd-none dnd-move 208530c400c041818281048008011002 fcf21c00b30f7e3f83fe0dfd12e71cff
text: xterm ibeam
vertical-text: 048008013003cff3c00c801001200000
crosshair: cross cross_reverse diamond_cross tcross
cell: plus
wait: watch
progress: left_ptr_watch half-busy 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599 00000000000000020006000e7e9ffc3f
help: question_arrow whats_this left_ptr_help dnd-ask d9ce0ab605698f320427677b458ad60b 5c6cd98b3f3ebcb1f9c7f1c204630408
copy: dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8
alias: link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8
no-drop: dnd-no-drop 03b6e0fcb3499374a867d041f52298f0
not-allowed: crossed_circle forbidden circle 03b6e0fcb3499374a867c041f52298f0
move: fleur all-scroll size_all 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f
ew-resize: sb_h_double_arrow h_double_arrow size_hor 028006030e0e7ebffc7f7070c0600140
ns-resize: sb_v_double_arrow v_double_arrow double_arrow size_ver 00008160000006810000408080010102
nwse-resize: bd_double_arrow size_fdiag size-fdiag c7088f0f3e6c8088236ef8e1e3e70000
nesw-resize: fd_double_arrow size_bdiag size-bdiag fcf1c3c7cd4491d801f1e1c78f100000
col-resize: split_h 14fef782d02440884392942c11205230
row-resize: split_v 2870a09082c103050810ffdffffe0204
e-resize: right_side right_tee sb_right_arrow
w-resize: left_side left_tee sb_left_arrow
n-resize: top_side top_tee
s-resize: bottom_side bottom_tee sb_down_arrow
ne-resize: top_right_corner ur_angle
nw-resize: top_left_corner ul_angle
se-resize: bottom_right_corner lr_angle
sw-resize: bottom_left_corner ll_angle
up-arrow: up_arrow sb_up_arrow center_ptr
pencil: draft
X_cursor: pirate x-cursor
"""

def draw(parts, size, color):
    im = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(im); c.scale(size/24, size/24)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    def trace(p):
        c.new_path()
        for q in p[1]: c.line_to(*q)
        if p[0] == "poly": c.close_path()
    for big, rgb in ((2*EDGE, DARK), (0, color)):
        c.set_source_rgb(*rgb)
        for p in parts:
            if p[0] == "ink": continue
            trace(p)
            if p[0] == "poly":
                c.fill_preserve()
            c.set_line_width((p[2] if p[0] == "line" else .5) + big); c.stroke()
    c.set_source_rgb(*DARK)
    for p in parts:
        if p[0] == "ink": trace(p); c.set_line_width(p[2]); c.stroke()
    im.flush(); return im

def xcursor(shape, color):
    (hx, hy), frames = shape
    chunks = []
    for s in SIZES:
        for f in frames:
            im = draw(f, s, color)
            px = struct.unpack(f"={s*s}I", bytes(im.get_data()))
            chunks.append((s, struct.pack("<9I", 36, 0xfffd0002, s, 1, s, s, round(hx*s/24), round(hy*s/24),
                          80 if len(frames) > 1 else 0) + struct.pack(f"<{s*s}I", *px)))
    pos = 16 + 12*len(chunks); toc = b""
    for s, d in chunks:
        toc += struct.pack("<3I", 0xfffd0002, s, pos); pos += len(d)
    return b"Xcur" + struct.pack("<3I", 16, 0x10000, len(chunks)) + toc + b"".join(d for _, d in chunks)

def main(out):
    for name, rgb in COLORS.items():
        d = f"{out}/BatteryCursor-{name}"; os.makedirs(d + "/cursors", exist_ok=True)
        with open(d + "/index.theme", "w") as f:
            f.write(f"[Icon Theme]\nName=Battery Cursor {name}\nComment=Used by Battery Cursor\nInherits=Adwaita\n")
        for s, shape in SHAPES.items():
            with open(f"{d}/cursors/{s}", "wb") as f: f.write(xcursor(shape, rgb))
    with open(f"{out}/aliases.txt", "w") as f:
        for line in ALIASES.strip().splitlines():
            target, links = line.split(":"); assert target in SHAPES
            for l in links.split(): assert l not in SHAPES; f.write(f"{l} {target}\n")

def preview(path):
    k = 64; cols = 10; names = list(SHAPES); rows = math.ceil(len(names)/cols)
    im = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols*(k+16), rows*(k+16)*3); c = cairo.Context(im)
    for j, (n, rgb) in enumerate(COLORS.items()):
        g = (.93, .45, .15)[j]; c.set_source_rgb(g, g, g); c.rectangle(0, j*rows*(k+16), 9999, rows*(k+16)); c.fill()
        for i, s in enumerate(names):
            c.set_source_surface(draw(SHAPES[s][1][0], k, rgb), (i % cols)*(k+16)+8, (i//cols+j*rows)*(k+16)+8); c.paint()
    im.write_to_png(path)

if __name__ == "__main__":
    main(sys.argv[1])
    if len(sys.argv) > 2: preview(sys.argv[2])
