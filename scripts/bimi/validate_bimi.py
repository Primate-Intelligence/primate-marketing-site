#!/usr/bin/env python3
"""Validate an SVG against the BIMI SVG Tiny Portable/Secure profile."""
import re, sys, os
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
PROHIBITED = {
    "a", "animate", "animateColor", "animateMotion", "animateTransform", "audio",
    "discard", "foreignObject", "handler", "image", "listener", "prefetch",
    "script", "set", "textArea", "video", "switch", "filter", "mask",
    "clipPath", "pattern", "marker", "style", "cursor", "font", "view",
}
path = sys.argv[1]
raw = open(path, "rb").read()
text = raw.decode()
fails, warns = [], []

size = len(raw)
if size > 32 * 1024:
    fails.append(f"file is {size/1024:.1f} KB, over the 32 KB BIMI limit")

root = ET.fromstring(text)
if root.tag != f"{{{SVG}}}svg":
    fails.append(f"root element is {root.tag}, expected svg")
if root.get("version") != "1.2":
    fails.append(f'root version={root.get("version")!r}, expected "1.2"')
if root.get("baseProfile") != "tiny-ps":
    fails.append(f'root baseProfile={root.get("baseProfile")!r}, expected "tiny-ps"')
for attr in ("width", "height", "x", "y"):
    if root.get(attr) is not None:
        fails.append(f"root must not carry {attr}=")
vb = root.get("viewBox")
if not vb:
    fails.append("root is missing viewBox")
else:
    v = [float(n) for n in vb.replace(",", " ").split()]
    if len(v) != 4:
        fails.append(f"malformed viewBox {vb!r}")
    elif abs(v[2] - v[3]) > 1e-6:
        fails.append(f"viewBox must be square, got {v[2]}x{v[3]}")

kids = list(root)
if not kids:
    fails.append("svg has no children")
elif kids[0].tag != f"{{{SVG}}}title":
    fails.append(f"first child must be <title>, got <{kids[0].tag.split('}')[-1]}>")
elif not (kids[0].text or "").strip():
    fails.append("<title> is empty")

for el in root.iter():
    tag = el.tag.split("}")[-1]
    if tag in PROHIBITED:
        fails.append(f"prohibited element <{tag}>")
    for k, v in el.attrib.items():
        kk = k.split("}")[-1]
        if kk in ("href", "xlink:href"):
            fails.append(f"external reference {kk}={v!r} on <{tag}>")
        if kk == "style":
            fails.append(f"style attribute on <{tag}> (CSS not allowed)")
        if "url(" in str(v):
            fails.append(f"url() reference on <{tag}>")
        if kk in ("opacity", "fill-opacity", "stroke-opacity"):
            try:
                if float(v) < 1:
                    fails.append(f"transparency {kk}={v} on <{tag}>")
            except ValueError:
                fails.append(f"transparency {kk}={v} on <{tag}>")

if re.search(r"data:", text):
    fails.append("contains a data: URI")
if re.search(r"<!ENTITY|<!DOCTYPE", text):
    fails.append("contains DTD/entity declarations")
if re.search(r"\brgba\s*\(", text):
    fails.append("rgba() transparency")

# must paint an opaque background
bg = [e for e in kids if e.tag == f"{{{SVG}}}rect"]
if not bg:
    warns.append("no background <rect> found - confirm the canvas is opaque")

title = kids[0].text.strip() if kids and kids[0].tag == f"{{{SVG}}}title" else "-"
print(f"file   : {path}")
print(f"size   : {size} bytes ({size/1024:.1f} KB / 32 KB)")
print(f"viewBox: {vb}")
print(f"title  : {title}")
for w in warns:
    print(f"WARN   : {w}")
if fails:
    for f in fails:
        print(f"FAIL   : {f}")
    sys.exit(1)
print("RESULT : PASS - valid BIMI SVG Tiny PS")
