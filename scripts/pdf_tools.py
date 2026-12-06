#!/usr/bin/env python3
"""Small PDF tools: extract text, render page previews, crop figures.

Requires: pip install pypdfium2 pillow

  python scripts/pdf_tools.py text  pdfs/x.pdf [--pages 1-5]          # print full text (split by page)
  python scripts/pdf_tools.py pages pdfs/x.pdf --out /tmp/x-pages     # render each page to a 100dpi PNG with a coordinate grid
  python scripts/pdf_tools.py crop  pdfs/x.pdf 3 80 120 760 520 --out papers/.../figs/fig1.webp
        # pages start at 1; coords are pixel coords on the `pages` preview images (x0 y0 x1 y1)
        # the crop is taken from a high-res render at --dpi (default 220)
"""
import argparse
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageDraw

PREVIEW_DPI = 100


def page_range(spec, n):
    if not spec:
        return list(range(n))
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        a = int(a)
        b = int(b) if b else a
        out.extend(range(a - 1, min(b, n)))
    return out


def cmd_text(a):
    pdf = pdfium.PdfDocument(a.pdf)
    for i in page_range(a.pages, len(pdf)):
        tp = pdf[i].get_textpage()
        print(f"\n===== Page {i + 1} =====\n")
        print(tp.get_text_range())


def cmd_pages(a):
    pdf = pdfium.PdfDocument(a.pdf)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for i in page_range(a.pages, len(pdf)):
        img = pdf[i].render(scale=PREVIEW_DPI / 72).to_pil().convert("RGB")
        if not a.no_grid:
            d = ImageDraw.Draw(img)
            for x in range(0, img.width, 100):
                d.line([(x, 0), (x, img.height)], fill=(255, 80, 80), width=1)
                d.text((x + 2, 2), str(x), fill=(220, 0, 0))
            for y in range(0, img.height, 100):
                d.line([(0, y), (img.width, y)], fill=(255, 80, 80), width=1)
                d.text((2, y + 2), str(y), fill=(220, 0, 0))
        p = out / f"page-{i + 1:02d}.png"
        img.save(p)
        print(p)


def cmd_crop(a):
    pdf = pdfium.PdfDocument(a.pdf)
    page = pdf[a.page - 1]
    s = a.dpi / PREVIEW_DPI
    img = page.render(scale=a.dpi / 72).to_pil().convert("RGB")
    box = tuple(int(round(v * s)) for v in (a.x0, a.y0, a.x1, a.y1))
    fig = img.crop(box)
    if fig.width > a.max_width:
        fig = fig.resize((a.max_width, round(fig.height * a.max_width / fig.width)), Image.LANCZOS)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    kw = {"quality": 88} if out.suffix.lower() in (".webp", ".jpg", ".jpeg") else {"optimize": True}
    fig.save(out, **kw)
    print(f"{out}  {fig.width}×{fig.height}  {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("text")
    t.add_argument("pdf")
    t.add_argument("--pages")
    p = sub.add_parser("pages")
    p.add_argument("pdf")
    p.add_argument("--out", required=True)
    p.add_argument("--pages")
    p.add_argument("--no-grid", action="store_true")
    c = sub.add_parser("crop")
    c.add_argument("pdf")
    c.add_argument("page", type=int)
    for k in ("x0", "y0", "x1", "y1"):
        c.add_argument(k, type=float)
    c.add_argument("--out", required=True)
    c.add_argument("--dpi", type=int, default=220)
    c.add_argument("--max-width", type=int, default=1600)
    a = ap.parse_args()
    {"text": cmd_text, "pages": cmd_pages, "crop": cmd_crop}[a.cmd](a)
