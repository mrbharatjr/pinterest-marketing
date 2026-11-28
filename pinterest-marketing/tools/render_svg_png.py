#!/usr/bin/env python3
"""Render the pin SVG drafts to 1000x1500 PNGs using Pillow (venv).

Reads the simple SVGs (rects, one <image>, <text>/<tspan>) produced for
the 20 pins and re-creates the same layout on a 1000x1500 canvas with
Pillow, which rasterizes TrueType text correctly.
"""
import sys, os, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_REG = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
W, H = 1000, 1500
K = W / 600.0  # scale from 600x800 design -> 1000x1500


def attr(el, name):
    m = re.search(name + r'="([^"]*)"', el)
    return m.group(1) if m else None


def render_pin(svg_path, out_path):
    text = open(svg_path).read()
    img = Image.new('RGB', (W, H), (240, 244, 240))
    draw = ImageDraw.Draw(img)

    # top bar
    bar_h = int(12 * K)
    draw.rectangle([0, 0, W, bar_h], fill=(122, 158, 126))

    # preview image
    m = re.search(r'<image href="([^"]+)" x="([^"]+)" y="([^"]+)" width="([^"]+)" height="([^"]+)"', text)
    if m:
        src = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(svg_path)), m.group(1)))
        ix, iy, iw, ih = (float(m.group(k)) for k in (2, 3, 4, 5))
        dx, dy, dw, dh = int(ix*K), int(iy*K), int(iw*K), int(ih*K)
        prev = Image.open(src).convert('RGB')
        prev = prev.resize((dw, dh), Image.LANCZOS)
        img.paste(prev, (dx, dy))

    # text elements
    for tm in re.finditer(r'<text[^>]*>(.*?)</text>', text, re.S):
        el = tm.group(0)
        x = float(attr(el, 'x') or 0)
        y = float(attr(el, 'y') or 0)
        size = float(attr(el, 'font-size') or 20)
        fill = attr(el, 'fill') or '#000000'
        weight = attr(el, 'font-weight') or ''
        col = tuple(int(fill[i:i+2], 16) for i in (1, 3, 5))
        font = ImageFont.truetype(FONT_BOLD, int(size*K)) if 'bold' in weight.lower() else ImageFont.truetype(FONT_REG, int(size*K))
        tspans = re.findall(r'<tspan x="([^"]*)" dy="([^"]*)"[^>]*>(.*?)</tspan>', tm.group(1), re.S)
        if not tspans:
            tspans = [('', '', tm.group(1).strip())]
        # compute max line width for centering
        lines = [(float(dy) if dy else 0.0, t) for (_, dy, t) in tspans]
        maxw = max(draw.textlength(t, font=font) for (_, t) in lines)
        start_x = x*K - maxw/2
        cur_x = start_x
        cur_y = y*K
        for (dy, tline) in lines:
            if dy:
                cur_y += dy*K
            # textlength vs per-glyph positioning; use textbbox for centering per line
            lw = draw.textlength(tline, font=font)
            draw.text((start_x + (maxw-lw)/2, cur_y), tline, font=font, fill=col)
            cur_x = start_x
    img.save(out_path, 'PNG')


if __name__ == '__main__':
    render_pin(sys.argv[1], sys.argv[2])
