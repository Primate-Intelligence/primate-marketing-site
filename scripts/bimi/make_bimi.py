#!/usr/bin/env python3
"""Build a BIMI-compliant SVG Tiny PS logo from the Darwin PNG.

BIMI / SVG Tiny Portable-Secure constraints handled here:
  - square viewBox, no width/height on root
  - version="1.2" baseProfile="tiny-ps"
  - <title> as first child
  - no <image>, <script>, <a>, animation, external refs  -> real vector paths only
  - solid (opaque) background, no transparency
  - target < 32KB
"""
import os, re, subprocess, sys
from PIL import Image, ImageFilter
import numpy as np

SRC = "/Users/openclaw/Projects/primate-marketing-site/public/Darwin_v3_vinyl_transparent.png"
WORK = "/tmp/bimi/work"
OUT = "/tmp/bimi/bimi-logo.svg"

CROP = (208, 170, 808, 770)      # square crop around Darwin's head
TRACE_PX = int(os.environ.get("TRACE_PX", 420))
NCOLORS = int(os.environ.get("NCOLORS", 10))
BG = (255, 255, 255)             # solid white background (BIMI forbids transparency)
ALPHAMAX = os.environ.get("ALPHAMAX", "1.3")
TURDSIZE = os.environ.get("TURDSIZE", "12")
OPTTOL = os.environ.get("OPTTOL", "1.0")
SMOOTH = int(os.environ.get("SMOOTH", 5))        # median kernel for main layers
SMOOTH_SMALL = int(os.environ.get("SMOOTH_SMALL", 3))  # gentler on nose/pupils

os.makedirs(WORK, exist_ok=True)

# 1. crop + flatten onto solid background
im = Image.open(SRC).convert("RGBA").crop(CROP)
flat = Image.new("RGB", im.size, BG)
flat.paste(im, (0, 0), im)
flat = flat.resize((TRACE_PX, TRACE_PX), Image.LANCZOS)

# 2. map to a curated palette sampled from the real artwork.
# Median-cut drops small-but-essential features (the orange nose, the pupils),
# so the palette is fixed rather than derived.
PALETTE = [
    (0xFF, 0xFF, 0xFF),  # background / lab coat / goggle highlight
    (0xE6, 0xE0, 0xDF),  # goggle + coat shading
    (0xA5, 0x9E, 0xB3),  # grey goggle frame
    (0x72, 0x8C, 0xED),  # blue highlight
    (0x51, 0x76, 0xFB),  # Darwin blue
    (0x2E, 0x56, 0xCC),  # blue shade
    (0x25, 0x37, 0x6A),  # dark navy (shirt / deep shadow)
    (0xF5, 0xE4, 0xD3),  # muzzle / ear cream
    (0xE3, 0xC9, 0xA9),  # cream shade
    (0xFA, 0xB5, 0x10),  # nose orange
    (0x1E, 0x20, 0x28),  # pupils
]
NCOLORS = len(PALETTE)
colors = PALETTE
# int32 matters: squared RGB distance overflows int16 and scrambles the mapping
pal_arr = np.array(PALETTE, dtype=np.int32)
pix = np.array(flat, dtype=np.int32)
d = ((pix[:, :, None, :] - pal_arr[None, None, :, :]) ** 2).sum(axis=3)
idx = d.argmin(axis=2)

# 3. trace each colour plane, largest area first so small details paint on top
areas = [(int((idx == i).sum()), i) for i in range(NCOLORS)]
areas.sort(reverse=True)
# features that are small but identity-critical must survive despite turdsize
SMALL_DETAIL = {9, 10}

layers = []
vb = None
for area, i in areas:
    if area == 0:
        continue
    # The background <rect> already paints this colour; tracing it again would be
    # the single largest, most complex path in the file for zero visual gain.
    if tuple(colors[i]) == BG:
        continue
    turd = "2" if i in SMALL_DETAIL else TURDSIZE
    mask = np.where(idx == i, 0, 255).astype(np.uint8)   # potrace: black = foreground
    pbm = os.path.join(WORK, f"c{i}.pbm")
    svg = os.path.join(WORK, f"c{i}.svg")
    mimg = Image.fromarray(mask)
    # The source is a soft-shaded 3D render; its colour boundaries are ragged.
    # Smoothing before tracing removes speckle, which both shrinks the file and
    # reads far better at the ~40px size BIMI actually renders at.
    k = SMOOTH_SMALL if i in SMALL_DETAIL else SMOOTH
    if k > 1:
        mimg = mimg.filter(ImageFilter.MedianFilter(size=k))
    mimg.convert("1").save(pbm)
    subprocess.run(
        ["potrace", "-b", "svg", "-a", ALPHAMAX, "-t", turd,
         "-O", OPTTOL, "-u", "10", "-o", svg, pbm],
        check=True,
    )
    raw = open(svg).read()
    if vb is None:
        m = re.search(r'viewBox="([^"]+)"', raw)
        vb = m.group(1)
    g = re.search(r"(<g transform=\"[^\"]+\")[^>]*>(.*?)</g>", raw, re.S)
    if not g:
        continue
    body = g.group(2).strip()
    if not body:
        continue
    hexc = "#%02X%02X%02X" % colors[i]
    layers.append(f'{g.group(1)} fill="{hexc}" stroke="none">{body}</g>')

# 4. assemble SVG Tiny PS
x0, y0, w, h = [float(v) for v in vb.split()]
side = max(w, h)
bg_hex = "#%02X%02X%02X" % BG
parts = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    f'<svg xmlns="http://www.w3.org/2000/svg" version="1.2" baseProfile="tiny-ps" '
    f'viewBox="0 0 {side:g} {side:g}">',
    "<title>Primate Intelligence</title>",
    f'<rect x="0" y="0" width="{side:g}" height="{side:g}" fill="{bg_hex}"/>',
]
parts += layers
parts.append("</svg>")
svg_text = "\n".join(parts)
open(OUT, "w").write(svg_text)

size = len(svg_text.encode())
print(f"colors={NCOLORS} trace={TRACE_PX} layers={len(layers)} viewBox=0 0 {side:g} {side:g}")
print(f"bytes={size} ({size/1024:.1f} KB) -> {OUT}")
if size > 32 * 1024:
    print("WARNING: over the 32KB BIMI budget", file=sys.stderr)
