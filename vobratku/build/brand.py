# -*- coding: utf-8 -*-
"""Бренд-палитра и константы для PDF/DOCX."""
import pathlib

INK = "#0A1F19"
INK_2 = "#123127"
INK_3 = "#1D4739"
LIME = "#C9F24E"
LIME_DARK = "#8DB32B"
SAND = "#F3EEE3"
PAPER = "#FFFDF7"
LINE = "#DCD4C4"
MUTED = "#66756E"
MUTED_LIGHT = "#A9B8B1"
GREEN = "#23703C"
AMBER = "#A9531B"
WHITE = "#FFFFFF"

FONT_DIR = pathlib.Path(__file__).resolve().parent.parent / "fonts"
FONTS = {
    "regular": FONT_DIR / "Manrope-Regular.ttf",
    "medium": FONT_DIR / "Manrope-Medium.ttf",
    "semibold": FONT_DIR / "Manrope-SemiBold.ttf",
    "bold": FONT_DIR / "Manrope-Bold.ttf",
    "extrabold": FONT_DIR / "Manrope-ExtraBold.ttf",
}

BRAND = "vobratku.ru"
TAGLINE = "Попутные и обратные грузы для тех, кто едет"
