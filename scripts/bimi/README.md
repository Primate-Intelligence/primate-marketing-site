# BIMI logo

`public/bimi-logo.svg` is the BIMI mark served at
`https://primateintelligence.ai/bimi-logo.svg` and referenced by the
`default._bimi.primateintelligence.ai` TXT record.

It is generated from the canonical brand asset
`public/Darwin_v3_vinyl_transparent.png` (Darwin's head, cropped square).
It is **not** hand-edited — regenerate it instead:

```
python3 scripts/bimi/make_bimi.py          # writes /tmp/bimi/bimi-logo.svg
python3 scripts/bimi/validate_bimi.py public/bimi-logo.svg
```

Requires `potrace` (`brew install potrace`), Pillow and numpy.

## Why it is a trace and not the PNG

BIMI requires SVG Tiny Portable/Secure, which prohibits `<image>`, so the
raster PNG cannot simply be embedded. The generator maps the render onto a
fixed palette sampled from the artwork, smooths each colour plane, and traces
it to real vector paths.

## Constraints the validator enforces

- SVG Tiny PS: `version="1.2"`, `baseProfile="tiny-ps"`, `<title>` first child
- square `viewBox`, no `width`/`height`/`x`/`y` on the root
- no `<image>`, `<script>`, `<a>`, animation, CSS, external refs or `data:` URIs
- fully opaque (solid background rect, no transparency)
- under the 32 KB size limit

## Still required before Gmail will render it

A VMC or CMC certificate, published as an `a=` tag in the BIMI record.
Without it the logo will not display, no matter how valid this file is.
