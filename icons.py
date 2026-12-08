"""Ícones e bandeiras SVG → CTkImage (Pillow, sem Cairo)."""
from __future__ import annotations

import os
import sys
from functools import lru_cache

from PIL import Image, ImageDraw
import customtkinter as ctk

# Lucide-style strokes (viewBox 0 0 24 24) — SVG reais em assets/icons/
SVGS = {
    "home": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M9 21v-7h6v7"/></svg>""",
    "user": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg>""",
    "heart": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-7-4.6-9.5-9A5.5 5.5 0 0 1 12 6a5.5 5.5 0 0 1 9.5 6c-2.5 4.4-9.5 9-9.5 9z"/></svg>""",
    "wallet": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/><path d="M3 7V5a2 2 0 0 1 2-2h12"/><circle cx="17" cy="13.5" r="1.2"/></svg>""",
    "backpack": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9V7a6 6 0 0 1 12 0v2"/><rect x="4" y="9" width="16" height="12" rx="2"/><path d="M9 13h6"/><path d="M10 9v0"/><path d="M14 9v0"/></svg>""",
    "sliders": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 21v-7"/><path d="M4 10V3"/><path d="M12 21v-9"/><path d="M12 8V3"/><path d="M20 21v-5"/><path d="M20 12V3"/><path d="M1 14h6"/><path d="M9 8h6"/><path d="M17 16h6"/></svg>""",
    "chart": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-6"/><path d="M22 20V8"/></svg>""",
    "history": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/><path d="M12 7v5l3 2"/></svg>""",
    "flag-br": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="16" viewBox="0 0 24 16"><rect width="24" height="16" fill="#009B3A"/><polygon points="12,2 22,8 12,14 2,8" fill="#FFDF00"/><circle cx="12" cy="8" r="3.2" fill="#002776"/></svg>""",
    "flag-en": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="16" viewBox="0 0 24 16"><rect width="24" height="16" fill="#012169"/><path d="M0 0 L24 16 M24 0 L0 16" stroke="#fff" stroke-width="2.5"/><path d="M0 0 L24 16 M24 0 L0 16" stroke="#C8102E" stroke-width="1.2"/><path d="M12 0 V16 M0 8 H24" stroke="#fff" stroke-width="4"/><path d="M12 0 V16 M0 8 H24" stroke="#C8102E" stroke-width="2"/></svg>""",
    "flag-es": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="16" viewBox="0 0 24 16"><rect width="24" height="16" fill="#AA151B"/><rect y="4" width="24" height="8" fill="#F1BF00"/></svg>""",
}

NAV_ICON = {
    "inicio": "home",
    "personagem": "user",
    "rel": "heart",
    "money": "wallet",
    "items": "backpack",
    "attr": "sliders",
    "stats": "chart",
    "backups": "history",
}

LANG_FLAG = {"pt-BR": "flag-br", "en": "flag-en", "es": "flag-es"}


def _resource_dir():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", "icons")


def ensure_svg_files():
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icons")
    os.makedirs(folder, exist_ok=True)
    for name, svg in SVGS.items():
        path = os.path.join(folder, f"{name}.svg")
        if not os.path.isfile(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write(svg)


def _hex_rgb(color: str):
    c = color.lstrip("#")
    if len(c) == 8:
        c = c[:6]
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _stroke(draw: ImageDraw.ImageDraw, pts, color, width, scale):
    if len(pts) < 2:
        return
    xy = [(x * scale, y * scale) for x, y in pts]
    draw.line(xy, fill=color, width=max(1, int(width * scale / 2)), joint="curve")


def _raster_stroke_icon(name: str, size: int, color: str) -> Image.Image:
    """Desenha ícone line-art espelhando o SVG (viewBox 24×24)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 24.0
    col = _hex_rgb(color)
    w = 2.0

    def L(*pts):
        _stroke(d, pts, col, w, s)

    def C(cx, cy, r):
        x0, y0 = (cx - r) * s, (cy - r) * s
        x1, y1 = (cx + r) * s, (cy + r) * s
        d.ellipse([x0, y0, x1, y1], outline=col, width=max(1, int(w * s / 2)))

    if name == "home":
        L((3, 10.5), (12, 3), (21, 10.5))
        L((5, 9.5), (5, 21), (19, 21), (19, 9.5))
        L((9, 21), (9, 14), (15, 14), (15, 21))
    elif name == "user":
        C(12, 8, 4)
        L((4, 21), (6, 16), (12, 14), (18, 16), (20, 21))
    elif name == "heart":
        L((12, 21), (4, 14), (3.5, 9), (7, 6), (12, 8), (17, 6), (20.5, 9), (20, 14), (12, 21))
    elif name == "wallet":
        L((3, 7), (19, 7), (21, 9), (21, 18), (19, 20), (5, 20), (3, 18), (3, 7))
        L((3, 7), (3, 5), (5, 3), (17, 3))
        C(17, 13.5, 1.2)
    elif name == "backpack":
        L((6, 9), (6, 7), (8, 3), (16, 3), (18, 7), (18, 9))
        L((4, 9), (20, 9), (20, 21), (4, 21), (4, 9))
        L((9, 13), (15, 13))
    elif name == "sliders":
        L((4, 21), (4, 14)); L((4, 10), (4, 3)); L((1, 14), (7, 14))
        L((12, 21), (12, 12)); L((12, 8), (12, 3)); L((9, 8), (15, 8))
        L((20, 21), (20, 16)); L((20, 12), (20, 3)); L((17, 16), (23, 16))
    elif name == "chart":
        L((4, 20), (4, 10)); L((10, 20), (10, 4)); L((16, 20), (16, 14)); L((22, 20), (22, 8))
    elif name == "history":
        C(12, 12, 8)
        L((3, 12), (3, 5), (8, 5))
        L((12, 7), (12, 12), (15, 14))
    else:
        C(12, 12, 6)
    return img


def _raster_flag(name: str, size: int) -> Image.Image:
    """Bandeira 3:2. Desenha com inset p/ o corner_radius do botão não cortar as faixas."""
    w, h = max(18, size), max(12, int(size * 2 / 3))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # margem interna: botões arredondados mascaram 1–2px das bordas
    pad = max(1, size // 16)
    x0, y0, x1, y1 = pad, pad, w - 1 - pad, h - 1 - pad
    if name == "flag-br":
        d.rectangle([x0, y0, x1, y1], fill=(0, 155, 58, 255))
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        d.polygon(
            [(cx, y0 + 1), (x1 - 1, cy), (cx, y1 - 1), (x0 + 1, cy)],
            fill=(255, 223, 0, 255),
        )
        r = max(2, (y1 - y0) // 5)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 39, 118, 255))
    elif name == "flag-en":
        d.rectangle([x0, y0, x1, y1], fill=(1, 33, 105, 255))
        fw, fh = x1 - x0, y1 - y0
        d.line([(x0, y0), (x1, y1)], fill=(255, 255, 255, 255), width=max(2, fh // 6))
        d.line([(x1, y0), (x0, y1)], fill=(255, 255, 255, 255), width=max(2, fh // 6))
        d.line([(x0, y0), (x1, y1)], fill=(200, 16, 46, 255), width=max(1, fh // 12))
        d.line([(x1, y0), (x0, y1)], fill=(200, 16, 46, 255), width=max(1, fh // 12))
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        d.line([(cx, y0), (cx, y1)], fill=(255, 255, 255, 255), width=max(3, fh // 4))
        d.line([(x0, cy), (x1, cy)], fill=(255, 255, 255, 255), width=max(3, fh // 4))
        d.line([(cx, y0), (cx, y1)], fill=(200, 16, 46, 255), width=max(1, fh // 7))
        d.line([(x0, cy), (x1, cy)], fill=(200, 16, 46, 255), width=max(1, fh // 7))
    elif name == "flag-es":
        # faixas 1:2:1 — bandas vermelhas um pouco mais grossas p/ não sumirem no clip
        fh = y1 - y0 + 1
        band = max(2, (fh + 2) // 4)
        d.rectangle([x0, y0, x1, y1], fill=(170, 21, 27, 255))
        d.rectangle([x0, y0 + band, x1, y1 - band], fill=(241, 191, 0, 255))
    else:
        d.rectangle([x0, y0, x1, y1], fill=(120, 120, 120, 255))
    return img


@lru_cache(maxsize=128)
def _pil(name: str, size: int, color: str) -> Image.Image:
    if name.startswith("flag-"):
        return _raster_flag(name, size)
    return _raster_stroke_icon(name, size, color)


def ctk_icon(name: str, size: int = 22, color: str = "#F5F5F7") -> ctk.CTkImage:
    pil = _pil(name, size, color)
    return ctk.CTkImage(light_image=pil, dark_image=pil, size=(pil.width, pil.height))


def nav_ctk(key: str, size: int = 22, color: str = "#B8B8C2") -> ctk.CTkImage:
    return ctk_icon(NAV_ICON.get(key, "home"), size=size, color=color)


def flag_ctk(lang: str, size: int = 22) -> ctk.CTkImage:
    return ctk_icon(LANG_FLAG.get(lang, "flag-en"), size=size)


# grava SVGs no disco ao importar (dev); no EXE vêm via --add-data
try:
    ensure_svg_files()
except Exception:
    pass
