#!/usr/bin/env python3
"""Writes the Windows .cur/.ani/.ico files from the shapes in make_cursors.py.
Usage: make_win_cursors.py DIR_WITH_MAKE_CURSORS OUTPUT_DIR"""
import os, struct, sys
sys.path.insert(0, sys.argv[1])
import cairo
import make_cursors as m

SIZES = (32, 48, 64, 96, 128)
PAD = 4                       # the 24-unit drawing sits in a 32-unit box, like normal Windows pointers
PIN = [("line", m.circle(12, 9, 4.2), 3), ("poly", [(7.6, 12), (16.4, 12), (12, 21)])]
PERSON = [("poly", m.circle(12, 6.5, 4)), ("poly", [(4.5, 21), (5.5, 14.5), (9, 12.5), (15, 12.5), (18.5, 14.5), (19.5, 21)])]
m.SHAPES["pin"] = m.still(m.corner(PIN), (4, 2.5))
m.SHAPES["person"] = m.still(m.corner(PERSON), (4, 2.5))
# registry value name -> shape
ROLES = {"Arrow": "default", "Help": "help", "AppStarting": "progress", "Wait": "wait", "Crosshair": "crosshair",
         "IBeam": "text", "NWPen": "pencil", "No": "not-allowed", "SizeNS": "ns-resize", "SizeWE": "ew-resize",
         "SizeNWSE": "nwse-resize", "SizeNESW": "nesw-resize", "SizeAll": "move", "UpArrow": "up-arrow",
         "Hand": "pointer", "Pin": "pin", "Person": "person"}

def shift(parts):
    return [(p[0], [((x+PAD)*24/32, (y+PAD)*24/32) for x, y in p[1]], *[w*24/32 for w in p[2:]]) for p in parts]

def pixels(parts, size, color):
    edge, m.EDGE = m.EDGE, m.EDGE*24/32
    im = m.draw(shift(parts), size, color); m.EDGE = edge
    return im

def dib(im):
    n = im.get_width(); px = struct.unpack(f"={n*n}I", bytes(im.get_data()))
    rows, mask = [], []
    for y in reversed(range(n)):
        out = []; bits = 0
        for x in range(n):
            v = px[y*n+x]; a = v >> 24
            if a: v = a << 24 | sum(min(255, ((v >> s & 255)*255 + a//2)//a) << s for s in (16, 8, 0))  # straight alpha
            out.append(v); bits = bits << 1 | (a == 0)
        rows.append(struct.pack(f"<{n}I", *out))
        w = (n + 31)//32*4; mask.append((bits << (w*8 - n)).to_bytes(w, "big"))
    return struct.pack("<IiiHHIIiiII", 40, n, 2*n, 1, 32, 0, 0, 0, 0, 0, 0) + b"".join(rows) + b"".join(mask)

def container(images, hot=None):       # .cur if hot is given, else .ico
    head, body, pos = struct.pack("<HHH", 0, 2 if hot else 1, len(images)), b"", 6 + 16*len(images)
    for im in images:
        n = im.get_width(); d = dib(im)
        a, b = (round((hot[0]+PAD)*n/32), round((hot[1]+PAD)*n/32)) if hot else (1, 32)
        head += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, a, b, len(d), pos); body += d; pos += len(d)
    return head + body

def chunk(tag, data): return tag + struct.pack("<I", len(data)) + data + b"\0"*(len(data) % 2)
def ani(frames):
    anih = struct.pack("<9I", 36, len(frames), len(frames), 0, 0, 0, 0, 5, 1)     # 5/60 second per frame
    body = b"ACON" + chunk(b"anih", anih) + chunk(b"LIST", b"fram" + b"".join(chunk(b"icon", f) for f in frames))
    return chunk(b"RIFF", body)

def icon(color):
    out = []
    for n in (16, 20, 24, 32, 48, 64, 128):
        im = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n); c = cairo.Context(im)
        c.translate(-.02*n, -.02*n); c.scale(n/20, n/20); c.translate(.6, -.9)
        c.set_source_surface(m.draw([m.ARROW], 24*8, color)); c.scale(1/8, 1/8)
        c.set_source_surface(m.draw([m.ARROW], 24*8, color)); c.get_source().set_filter(cairo.FILTER_BEST); c.paint()
        im.flush(); out.append(im)
    return container(out)

out = sys.argv[2]
for name, rgb in m.COLORS.items():
    os.makedirs(f"{out}/cursors/{name}", exist_ok=True)
    for role, shape in ROLES.items():
        hot, frames = m.SHAPES[shape]
        files = [container([pixels(f, s, rgb) for s in SIZES], hot) for f in frames]
        ext, data = ("ani", ani(files)) if len(files) > 1 else ("cur", files[0])
        open(f"{out}/cursors/{name}/{role}.{ext}", "wb").write(data)
    open(f"{out}/{name}.ico", "wb").write(icon(rgb))
