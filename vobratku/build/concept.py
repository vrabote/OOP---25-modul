#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Визуальный концепт vobratku.ru — белая тема, крупная типографика.

  python3 build/concept.py

Рендерит PNG без браузера: десктопная главная, мобильная главная
и три мобильных экрана в рамках телефона.
"""

import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from brand import FONTS

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "preview"

# --- палитра: белый холст, чернила, лайм
INK = "#0B1512"
INK_SOFT = "#22302B"
BODY = "#55615B"
MUTED = "#8A948E"
HAIR = "#E4E7E1"
HAIR_SOFT = "#EFF1EC"
LIME = "#C9F24E"
LIME_DEEP = "#A8D62F"
LIME_TINT = "#F4FBE0"
WHITE = "#FFFFFF"


def f(weight, size):
    return ImageFont.truetype(str(FONTS[weight]), size)


class D:
    def __init__(self, im, scale=1):
        self.im, self.d, self.s = im, ImageDraw.Draw(im), scale
        self.W = im.width

    # ширина строки с учётом трекинга
    def w(self, txt, font, track=0):
        if not txt:
            return 0
        return self.d.textlength(txt, font=font) + track * (len(txt) - 1)

    def t(self, x, y, txt, font, fill, track=0, top=False):
        """Текст с трекингом. top=True — y это визуальный верх прописных."""
        if top:
            y -= font.getbbox("Б")[1]
        if not track:
            self.d.text((x, y), txt, font=font, fill=fill)
            return self.w(txt, font)
        cx = x
        for ch in txt:
            self.d.text((cx, y), ch, font=font, fill=fill)
            cx += self.d.textlength(ch, font=font) + track
        return cx - x - track

    def center(self, cx, y, txt, font, fill, track=0, top=False):
        self.t(cx - self.w(txt, font, track) / 2, y, txt, font, fill, track, top)

    def wrap(self, x, y, txt, font, fill, width, track=0, lh=1.55, top=False):
        lines, cur = [], ""
        for word in txt.split():
            probe = (cur + " " + word).strip()
            if self.w(probe, font, track) <= width:
                cur = probe
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        step = font.size * lh
        yy = y
        for ln in lines:
            self.t(x, yy, ln, font, fill, track, top)
            yy += step
        return yy

    def h(self, x, y, lines, font, fill, track=0, lh=1.02):
        """Крупный заголовок: строки почти вплотную."""
        yy = y
        for ln in lines:
            self.t(x, yy, ln, font, fill, track, top=True)
            yy += font.size * lh
        return yy

    def line(self, x0, y0, x1, y1, fill=HAIR, width=1):
        self.d.line([x0, y0, x1, y1], fill=fill, width=width)

    def box(self, b, radius=20, fill=WHITE, outline=HAIR, width=1):
        self.d.rounded_rectangle(b, radius=radius, fill=fill, outline=outline, width=width)

    def chip(self, x, y, txt, font, bg=WHITE, fg=INK, outline=HAIR, padx=13, pady=8, radius=999):
        h = int(font.size * 1.25) + 2 * pady
        wid = self.w(txt, font) + 2 * padx
        self.d.rounded_rectangle([x, y, x + wid, y + h], radius=radius, fill=bg, outline=outline, width=1)
        self.t(x + padx, y + (h - font.size) / 2 - 2, txt, font, fg)
        return wid, h

    def btn(self, x, y, txt, font, bg=INK, fg=WHITE, padx=28, pady=18, radius=999, w=None, outline=None):
        h = int(font.size * 1.3) + 2 * pady
        wid = w or (self.w(txt, font) + 2 * padx)
        self.d.rounded_rectangle([x, y, x + wid, y + h], radius=radius, fill=bg,
                                 outline=outline or bg, width=1)
        self.t(x + (wid - self.w(txt, font)) / 2, y + (h - font.size) / 2 - 2, txt, font, fg)
        return wid, h

    def eyebrow(self, x, y, txt, color=MUTED, dot=LIME_DEEP):
        if dot:
            self.d.rounded_rectangle([x, y + 4, x + 6, y + 10], radius=2, fill=dot)
            x += 16
        self.t(x, y, txt, f("bold", 11), color, track=2.0)

    def tick(self, cx, cy, size, color=INK, width=4):
        self.d.line([cx - size * 0.45, cy + size * 0.02,
                     cx - size * 0.1, cy + size * 0.36,
                     cx + size * 0.48, cy - size * 0.42],
                    fill=color, width=int(width), joint="curve")

    def lens(self, x, y, r, color=MUTED, width=2):
        self.d.ellipse([x, y, x + 2 * r, y + 2 * r], outline=color, width=int(width))
        self.d.line([x + 2 * r * 0.72, y + 2 * r * 0.72, x + 2 * r * 1.15, y + 2 * r * 1.15],
                    fill=color, width=int(width))

    def mark(self, x, y, size, dark=True):
        """Логотип: чёрный квадрат со стрелкой вверх-вправо."""
        self.d.rounded_rectangle([x, y, x + size, y + size], radius=size * 0.28, fill=INK)
        cx, cy, r = x + size / 2, y + size / 2, size * 0.26
        self.d.line([cx, cy + r * 0.85, cx, cy - r * 0.85], fill=LIME, width=max(2, int(size * 0.09)))
        self.d.line([cx - r * 0.75, cy - r * 0.1, cx, cy - r * 0.85], fill=LIME, width=max(2, int(size * 0.09)))
        self.d.line([cx + r * 0.75, cy - r * 0.1, cx, cy - r * 0.85], fill=LIME, width=max(2, int(size * 0.09)))

    def proto(self, x, y, w, rows, h=196, price=None, tag=None, accent=False, foot=""):
        """Карточка груза: шапка с ценой, две точки маршрута, подвал с крюком."""
        self.box([x, y, x + w, y + h], radius=18,
                 fill=WHITE, outline=LIME_DEEP if accent else HAIR, width=2 if accent else 1)
        if tag:
            self.chip(x + 20, y + 18, tag, f("semibold", 11), LIME_TINT if accent else WHITE, INK_SOFT,
                      outline="#DFEFB8" if accent else HAIR, padx=10, pady=6)
        if price:
            self.t(x + w - 20 - self.w(price, f("extrabold", 24)), y + 20, price, f("extrabold", 24), INK,
                   track=-0.5)
        yy = y + 62
        for i, (place, sub) in enumerate(rows):
            self.d.ellipse([x + 22, yy + 4, x + 32, yy + 14], outline=INK_SOFT, width=2,
                           fill=INK_SOFT if i == 0 else WHITE)
            if i == 0 and len(rows) > 1:
                self.d.line([x + 27, yy + 16, x + 27, yy + 52], fill=HAIR, width=2)
            self.t(x + 46, yy - 3, place, f("bold", 16), INK)
            self.t(x + 46, yy + 21, sub, f("regular", 13), MUTED)
            yy += 56
        if foot:
            self.line(x + 20, y + h - 46, x + w - 20, y + h - 46, HAIR_SOFT)
            self.t(x + 20, y + h - 32, foot, f("regular", 13), BODY)

    def map_graph(self, box, seed=7):
        """Абстрактная карта: сетка, дороги, лаймовый маршрут."""
        x0, y0, x1, y1 = box
        self.d.rounded_rectangle(box, radius=24, fill="#FAFBF7", outline=HAIR, width=1)
        step = 44
        for gx in range(int(x0) + step, int(x1), step):
            self.line(gx, y0 + 1, gx, y1 - 1, "#F0F2EB")
        for gy in range(int(y0) + step, int(y1), step):
            self.line(x0 + 1, gy, x1 - 1, gy, "#F0F2EB")
        # «дороги»
        roads = [
            [(x0 + 40, y1 - 70), (x0 + 170, y0 + 120), (x0 + 330, y0 + 200), (x0 + 520, y0 + 90)],
            [(x0 + 120, y1 - 40), (x0 + 300, y1 - 150), (x0 + 470, y0 + 260), (x1 - 60, y0 + 300)],
            [(x0 + 60, y0 + 240), (x0 + 220, y0 + 300), (x0 + 380, y1 - 90)],
        ]
        for pts in roads:
            self.d.line(pts, fill="#E9ECE4", width=3, joint="curve")
        # маршрут
        route = [(x0 + 70, y1 - 110), (x0 + 250, y0 + 150), (x0 + 520, y0 + 120), (x1 - 70, y0 + 70)]
        self.d.line(route, fill=LIME_DEEP, width=5, joint="curve")
        for i, (px, py) in enumerate(route):
            r = 9 if i in (0, len(route) - 1) else 6
            self.d.ellipse([px - r, py - r, px + r, py + r], fill=WHITE, outline=LIME_DEEP, width=4)
        # подписи городов — плашками, чтобы не липли к линиям
        for (lx, ly), txt, right in [((route[0][0], route[0][1]), "Казань", False),
                                     ((route[-1][0], route[-1][1]), "Нижний Новгород", True)]:
            tw = self.w(txt, f("bold", 12)) + 20
            bx = lx - tw - 12 if right else lx - 10
            by = ly - 44 if right else ly + 16
            self.d.rounded_rectangle([bx, by, bx + tw, by + 26], radius=8, fill=WHITE, outline=HAIR)
            self.t(bx + 10, by + 6, txt, f("bold", 12), INK)

    def save(self, name):
        self.im.save(OUT / name)
        print(f"✓ {name}  ({self.im.width}×{self.im.height})")


# --------------------------------------------------------------------------
# ДЕСКТОП
# --------------------------------------------------------------------------
W = 1440
PAD = 80
CW = W - 2 * PAD


def header(c, y=0, dark=False):
    c.line(0, y + 88, W, y + 88, HAIR)
    c.mark(PAD, y + 26, 36)
    c.t(PAD + 50, y + 32, "vobratku", f("extrabold", 23), INK)
    wx = PAD + 50 + c.w("vobratku", f("extrabold", 23))
    c.t(wx, y + 32, ".ru", f("extrabold", 23), MUTED)
    nav = ["Как это работает", "Тарифы", "Гарантия", "Грузовладельцам"]
    navw = sum(c.w(i, f("medium", 15)) for i in nav) + 30 * (len(nav) - 1)
    x = W - PAD - 40 - 116 - 190 - navw
    for item in nav:
        c.t(x, y + 38, item, f("medium", 15), BODY)
        x += c.w(item, f("medium", 15)) + 30
    c.t(W - PAD - 300, y + 38, "Войти", f("semibold", 15), INK)
    c.btn(W - PAD - 224, y + 24, "Разместить груз", f("bold", 14), INK, WHITE, padx=24, pady=13)


def desktop():
    H = 3400
    c = D(Image.new("RGB", (W, H), WHITE))
    header(c)

    # ---------- hero
    c.eyebrow(PAD, 176, "ПОПУТНЫЕ И ОБРАТНЫЕ ГРУЗЫ  ·  БЕСПЛАТНО НАВСЕГДА")
    # лаймовый маркер — рисуем ДО текста, чтобы он был под буквами
    und_w = c.w("не пустой.", f("extrabold", 96), -2.5)
    c.d.rounded_rectangle([PAD + 4, 196 + 96 + 82, PAD + und_w + 10, 196 + 96 + 100],
                          radius=9, fill=LIME)
    c.h(PAD, 196, ["Обратно —", "не пустой."], f("extrabold", 96), INK, track=-2.5, lh=1.0)
    c.wrap(PAD, 448, "Водитель видит грузы, которые лежат на его обратном маршруте, — с крюком "
                     "в километрах и ценой за км. Грузовладелец занимает свободное место в машине, "
                     "которая всё равно едет в его сторону.",
           f("regular", 19), BODY, 560, lh=1.6)
    c.btn(PAD, 592, "Найти попутный груз", f("bold", 17), INK, WHITE, padx=32, pady=21)
    c.btn(PAD + 300, 592, "Я грузовладелец", f("bold", 17), WHITE, INK, padx=32, pady=21, outline=INK)
    mx = PAD
    for item in ["0 ₽ на входе", "1 % только после рейса", "без лимитов"]:
        c.d.ellipse([mx, 700, mx + 5, 705], fill=LIME_DEEP)
        c.t(mx + 13, 695, item, f("medium", 13), MUTED)
        mx += c.w(item, f("medium", 13)) + 40

    # ---------- поиск + выдача (правая колонка)
    cx, cwid = 800, 560
    c.box([cx, 160, cx + cwid, 366], radius=26, fill=WHITE, outline=HAIR)
    c.t(cx + 28, 184, "ОТКУДА → КУДА", f("bold", 11), MUTED, track=2.0)
    c.t(cx + 28, 212, "Казань", f("bold", 24), INK)
    arrow_x = cx + 28 + c.w("Казань", f("bold", 24)) + 18
    c.t(arrow_x, 212, "→", f("medium", 24), MUTED)
    c.t(arrow_x + 40, 212, "Нижний Новгород", f("bold", 24), INK)
    c.line(cx + 28, 252, cx + cwid - 28, 252, HAIR_SOFT)
    chipx = cx + 28
    for chip in ["Тент 20 т", "Крюк до 30 км", "Сегодня"]:
        wid, _ = c.chip(chipx, 268, chip, f("medium", 13), WHITE, BODY, outline=HAIR, padx=12, pady=7)
        chipx += wid + 8
    c.btn(cx + 28, 312, "Найти обратки", f("bold", 14), INK, WHITE, padx=26, pady=13)
    c.t(cx + 220, 318, "47 рейсов", f("medium", 13), MUTED)

    # карточки выдачи
    c.proto(cx, 392, cwid, [("Казань", "загрузка сегодня, 18:00 · 4 паллеты"),
                            ("Нижний Новгород", "выгрузка завтра до 12:00")],
            h=196, price="38 500 ₽", tag="ПОПУТНЫЙ · 78 % СВОБОДНО", accent=True,
            foot="Крюк 14 км · тент 20 т · +6 200 ₽ к рейсу")
    c.proto(cx, 606, cwid, [("Казань", "загрузка завтра, 09:00 · 6 паллет"),
                            ("Владимир", "выгрузка завтра до 18:00")], h=196, price="21 900 ₽",
            tag="ДОГРУЗ", foot="Крюк 6 км · сборный · +3 100 ₽ к рейсу")

    # ---------- строка цифр
    y = 812
    c.line(PAD, y, W - PAD, y, HAIR)
    nums = [("35,3 %", "порожний пробег"),
            ("≈15 ₽/км", "топливо на пустом км"),
            ("5 300 ₽", "теряется за 700 км"),
            ("0 ₽", "поиск груза")]
    colw = CW / 4
    for i, (n, lbl) in enumerate(nums):
        x = PAD + i * colw
        if i:
            c.line(x - 28, y + 28, x - 28, y + 120, HAIR_SOFT)
        c.t(x, y + 36, n, f("extrabold", 36), INK, track=-1.0, top=True)
        c.t(x, y + 88, lbl, f("regular", 13), MUTED)
    c.line(PAD, y + 152, W - PAD, y + 152, HAIR)

    # ---------- как это работает
    y = 1020
    c.eyebrow(PAD, y, "КАК ЭТО РАБОТАЕТ")
    c.h(PAD, y + 30, ["Три шага — и обратка", "загружена."], f("extrabold", 52), INK, track=-1.6, lh=1.08)
    steps = [("01", "Маршрут", "Водитель вводит откуда, куда и насколько готов отклониться. "
                               "Система сразу подбирает грузы на этом плече."),
             ("02", "Крюк и деньги", "В карточке — лишние километры, цена за км и чистая "
                                     "доплата к рейсу. Без «уточняйте в личке»."),
             ("03", "Закрытие рейса", "Статусы, фото и подтверждение выгрузки в приложении. "
                                      "Дальше — 1 %, по желанию.")]
    colw = (CW - 2 * 40) / 3
    for i, (n, ttl, body) in enumerate(steps):
        x = PAD + i * (colw + 40)
        c.line(x, y + 176, x + colw - 30, y + 176, HAIR)
        c.t(x, y + 194, n, f("extrabold", 20), LIME_DEEP, track=-0.4, top=True)
        c.t(x + 46, y + 194, ttl, f("bold", 26), INK, track=-0.6, top=True)
        c.wrap(x, y + 242, body, f("regular", 15), BODY, colw - 40, lh=1.6)
    c.line(PAD, y + 396, W - PAD, y + 396, HAIR)

    # ---------- крюк / карта
    y = 1470
    c.map_graph([PAD, y, PAD + 620, y + 360])
    c.box([PAD + 24, y + 266, PAD + 340, y + 344], radius=14, fill=WHITE, outline=HAIR)
    c.t(PAD + 42, y + 280, "14 км крюка", f("bold", 13), INK)
    c.t(PAD + 42, y + 302, "≈ 210 ₽ топлива · +6 200 ₽ фрахта", f("regular", 12), MUTED)


    tx = PAD + 700
    c.eyebrow(tx, y + 8, "КРЮК, А НЕ «ПОХОЖЕЕ НАПРАВЛЕНИЕ»")
    c.h(tx, y + 38, ["Километры", "вместо слов"], f("extrabold", 46), INK, track=-1.4, lh=1.06)
    c.wrap(tx, y + 160, "На бирже груз «по пути» может означать 300 км лишнего пробега. "
                        "Мы считаем отклонение от маршрута и честно показываем, сколько "
                        "заработает водитель после топлива.", f("regular", 16), BODY, 470, lh=1.65)
    yy = y + 262
    for ttl, body in [("Крюк в километрах — до загрузки и после выгрузки",
                       "Сразу видно, окупает ли доплата лишний пробег."),
                      ("Цена за км, а не «договорная»", "Ставка в карточке — та, о которой договорились.")]:
        c.t(tx, yy, ttl, f("semibold", 15), INK)
        c.t(tx, yy + 24, body, f("regular", 13), MUTED)
        yy += 66

    # ---------- лента
    y = 1970
    c.eyebrow(PAD, y, "ЖИВАЯ ЛЕНТА ОБРАТОК")
    c.h(PAD, y + 30, ["Что видит водитель"], f("extrabold", 52), INK, track=-1.6, lh=1.05)
    c.t(W - PAD - c.w("Смотреть все →", f("semibold", 15)), y + 58, "Смотреть все →", f("semibold", 15), INK)
    cards = [("38 500 ₽", "Казань → Нижний Новгород", "сегодня 18:00 · крюк 14 км", "78 % СВОБОДНО", True),
             ("21 900 ₽", "Казань → Владимир", "завтра 09:00 · крюк 6 км", "ДОГРУЗ", False),
             ("54 000 ₽", "Москва → Казань", "сегодня 21:00 · крюк 22 км", "ФУРА ЦЕЛИКОМ", False),
             ("31 200 ₽", "Самара → Москва", "послезавтра · крюк 9 км", "СБОРНЫЙ", False)]
    cwid = (CW - 3 * 20) / 4
    for i, (pr, route, when, free, acc) in enumerate(cards):
        x = PAD + i * (cwid + 20)
        c.box([x, y + 120, x + cwid, y + 312], radius=20, fill=WHITE,
              outline=LIME_DEEP if acc else HAIR, width=2 if acc else 1)
        c.chip(x + 20, y + 142, free, f("semibold", 11), LIME_TINT if acc else WHITE, INK_SOFT,
               outline="#DFEFB8" if acc else HAIR, padx=10, pady=6)
        c.t(x + 20, y + 186, pr, f("extrabold", 30), INK, track=-0.6, top=True)
        c.wrap(x + 20, y + 228, route, f("bold", 15), INK, cwid - 40, lh=1.35)
        c.t(x + 20, y + 276, when, f("regular", 13), MUTED)
    c.t(PAD, y + 342, "Демонстрационные данные — показываем структуру карточки, не реальные заявки.",
        f("regular", 13), MUTED)

    # ---------- цена
    y = 2440
    c.line(PAD, y, W - PAD, y, HAIR)
    c.eyebrow(PAD, y + 60, "ТАРИФ")
    c.h(PAD, y + 92, ["Бесплатно.", "Дальше — 1 %", "с удачного рейса."], f("extrabold", 46), INK,
        track=-1.4, lh=1.12)
    c.wrap(PAD + 560, y + 100, "Поиск, размещение, контакты и уведомления — бесплатно и без лимитов. "
                               "Процент мы просим один раз: после подтверждённой выгрузки. "
                               "Сами не списываем.", f("regular", 16), BODY, 520, lh=1.65)
    # калькулятор
    c.box([PAD + 560, y + 210, W - PAD, y + 404], radius=22, fill=WHITE, outline=HAIR)
    c.t(PAD + 588, y + 236, "ФРАХТ ЗА РЕЙС", f("bold", 11), MUTED, track=2.0)
    c.t(PAD + 588, y + 262, "38 500 ₽", f("extrabold", 34), INK, track=-0.8, top=True)
    c.t(PAD + 588, y + 320, "Взнос 1 %", f("medium", 14), BODY)
    c.t(PAD + 588 + 94, y + 318, "385 ₽", f("extrabold", 20), LIME_DEEP, top=True)
    c.line(PAD + 588, y + 356, W - PAD - 28, y + 356, HAIR_SOFT)
    c.t(PAD + 588, y + 368, "Типичный взнос с рейса — 300–600 ₽.  Нет рейса — нет платежа.",
        f("regular", 13), MUTED)
    for i, (n, lbl) in enumerate([("0 ₽", "вход и контакты"), ("1 %", "по факту сделки"),
                                  ("0 ₽", "рейс не состоялся")]):
        xx = PAD + i * 186
        c.t(xx, y + 322, n, f("extrabold", 26), INK, track=-0.6, top=True)
        c.t(xx, y + 362, lbl, f("regular", 13), MUTED)
    c.line(PAD, y + 470, W - PAD, y + 470, HAIR)

    # ---------- CTA
    y = 2980
    c.box([PAD, y, W - PAD, y + 232], radius=32, fill=LIME, outline=LIME)
    c.h(PAD + 56, y + 54, ["Начните с одной обратки"], f("extrabold", 46), INK, track=-1.4)
    c.t(PAD + 56, y + 128, "Регистрация — две минуты, без карты и без подписки.", f("regular", 17), INK_SOFT)
    c.btn(PAD + 56, y + 168, "Найти попутный груз", f("bold", 16), INK, WHITE, padx=30, pady=15)
    c.btn(PAD + 350, y + 168, "Разместить груз", f("bold", 16), LIME, INK, padx=30, pady=15, outline=INK)

    # ---------- футер
    y = 3260
    c.line(PAD, y - 60, W - PAD, y - 60, HAIR)
    c.mark(PAD, y, 28)
    c.t(PAD + 40, y + 3, "vobratku.ru", f("bold", 15), INK)
    c.t(PAD, y + 48, "© 2026 · Попутные и обратные грузы", f("regular", 13), MUTED)
    x = 720
    for col in ["Сервис", "Перевозчикам", "Грузовладельцам", "Документы"]:
        c.t(x, y, col, f("semibold", 12), INK)
        x += 180
    c.save("k1-glavnaya.png")


# --------------------------------------------------------------------------
# МОБИЛЬНАЯ ГЛАВНАЯ
# --------------------------------------------------------------------------
MW, MPAD = 390, 20
MCW = MW - 2 * MPAD


def mobile_page():
    H = 1860
    im = Image.new("RGB", (MW * 2, H * 2), WHITE)
    c = D(im)
    S = 2
    c.s = S

    def sc(v):
        return v * S

    # заголовок
    c.mark(sc(MPAD), sc(18), sc(30))
    c.t(sc(MPAD + 40), sc(22), "vobratku", f("extrabold", 19 * S), INK)
    wx = sc(MPAD + 40) + c.w("vobratku", f("extrabold", 19 * S))
    c.t(wx, sc(22), ".ru", f("extrabold", 19 * S), MUTED)
    for i in range(2):
        c.d.rounded_rectangle([sc(MW - MPAD - 24), sc(26 + i * 8), sc(MW - MPAD), sc(28 + i * 8)],
                              radius=2, fill=INK)
    c.line(0, sc(64), im.width, sc(64), HAIR)

    y = 92
    c.eyebrow(sc(MPAD), sc(y), "БЕСПЛАТНО · 1 % ПОСЛЕ РЕЙСА", dot=LIME_DEEP)
    c.h(sc(MPAD), sc(y + 26), ["Обратно —", "не пустой."], f("extrabold", 40 * S), INK, track=-1.2, lh=1.02)
    c.wrap(sc(MPAD), sc(y + 128), "Грузы на вашем обратном маршруте: крюк в километрах, "
                                  "цена за км, без подписки.", f("regular", 15 * S), BODY, sc(MCW), lh=1.55)
    c.btn(sc(MPAD), sc(y + 206), "Найти попутный груз", f("bold", 15 * S), INK, WHITE,
          w=sc(MCW), pady=18 * S)
    c.btn(sc(MPAD), sc(y + 268), "Я грузовладелец", f("bold", 15 * S), WHITE, INK,
          w=sc(MCW), pady=18 * S, outline=HAIR)
    mx = sc(MPAD)
    for item in ["0 ₽ на входе", "без лимитов", "без подписки"]:
        c.d.ellipse([mx, sc(y + 352), mx + sc(4), sc(y + 356)], fill=LIME_DEEP)
        c.t(mx + sc(10), sc(y + 346), item, f("medium", 11 * S), MUTED)
        mx += c.w(item, f("medium", 11 * S)) + sc(20)

    # карточка поиска
    yy = 500
    c.box([sc(MPAD), sc(yy), im.width - sc(MPAD), sc(yy + 180)], radius=22 * S, fill=WHITE, outline=HAIR)
    c.t(sc(MPAD + 18), sc(yy + 18), "ОТКУДА → КУДА", f("bold", 9 * S), MUTED, track=1.6 * S)
    c.t(sc(MPAD + 18), sc(yy + 42), "Казань → Нижний Новгород", f("bold", 17 * S), INK)
    cx = sc(MPAD + 18)
    for chip in ["Тент", "Крюк 30 км"]:
        wid, _ = c.chip(cx, sc(yy + 84), chip, f("medium", 11 * S), WHITE, BODY, outline=HAIR,
                        padx=11 * S, pady=6 * S)
        cx += wid + sc(8)
    c.btn(sc(MPAD + 18), sc(yy + 128), "Показать обратки", f("bold", 13 * S), INK, WHITE,
          w=sc(MCW - 36), pady=12 * S)

    # лента
    yy = 716
    c.t(sc(MPAD), sc(yy), "ОБРАТКИ РЯДОМ", f("bold", 10 * S), MUTED, track=2.0 * S)
    c.t(im.width - sc(MPAD) - c.w("Все →", f("semibold", 12 * S)), sc(yy - 2), "Все →",
        f("semibold", 12 * S), INK)
    rows = [("38 500 ₽", "Казань → Нижний Новгород", "сегодня 18:00 · крюк 14 км", "78 % свободно", True),
            ("21 900 ₽", "Казань → Владимир", "завтра 09:00 · крюк 6 км", "догруз", False),
            ("54 000 ₽", "Москва → Казань", "сегодня 21:00 · крюк 22 км", "фура целиком", False)]
    yy += 26
    for pr, route, sub, tag, acc in rows:
        c.line(sc(MPAD), sc(yy - 14), im.width - sc(MPAD), sc(yy - 14), HAIR_SOFT)
        c.chip(sc(MPAD), sc(yy), tag.upper(), f("semibold", 9 * S), LIME_TINT if acc else WHITE, INK_SOFT,
               outline="#DFEFB8" if acc else HAIR, padx=9 * S, pady=5 * S)
        c.t(sc(MPAD), sc(yy + 34), pr, f("extrabold", 26 * S), INK, track=-0.5 * S, top=True)
        c.t(sc(MPAD), sc(yy + 74), route, f("bold", 13 * S), INK)
        c.t(sc(MPAD), sc(yy + 94), sub, f("regular", 11 * S), MUTED)
        c.t(im.width - sc(MPAD) - c.w("→", f("medium", 22 * S)), sc(yy + 40), "→", f("medium", 22 * S), MUTED)
        yy += 130
    c.line(sc(MPAD), sc(yy - 14), im.width - sc(MPAD), sc(yy - 14), HAIR)

    # 1% блок
    yy += 26
    c.box([sc(MPAD), sc(yy), im.width - sc(MPAD), sc(yy + 236)], radius=22 * S, fill=LIME_TINT,
          outline="#E2F1BE")
    c.t(sc(MPAD + 22), sc(yy + 22), "ПОСЛЕ ВЫГРУЗКИ", f("bold", 9 * S), "#6E8A22", track=1.8 * S)
    c.h(sc(MPAD + 22), sc(yy + 48), ["1 % с рейса —", "если всё прошло"], f("extrabold", 26 * S), INK,
        track=-0.8 * S, lh=1.06)
    c.wrap(sc(MPAD + 22), sc(yy + 122), "С фрахта 38 500 ₽ это 385 ₽. Перевод добровольный: "
                                        "мы ничего не удерживаем и не списываем.", f("regular", 13 * S),
           INK_SOFT, sc(MCW - 44), lh=1.5)
    c.btn(sc(MPAD + 22), sc(yy + 180), "Как это работает", f("bold", 12 * S), LIME, INK,
          padx=18 * S, pady=10 * S, outline=INK)

    # CTA + футер
    yy += 270
    c.box([sc(MPAD), sc(yy), im.width - sc(MPAD), sc(yy + 150)], radius=22 * S, fill=INK, outline=INK)
    c.h(sc(MPAD + 22), sc(yy + 24), ["Начните с одной", "обратки"], f("extrabold", 24 * S), WHITE,
        track=-0.8 * S, lh=1.08)
    c.btn(sc(MPAD + 22), sc(yy + 100), "Зарегистрироваться", f("bold", 12 * S), LIME, INK,
          padx=18 * S, pady=10 * S)
    yy += 190
    c.line(sc(MPAD), sc(yy), im.width - sc(MPAD), sc(yy), HAIR)
    c.t(sc(MPAD), sc(yy + 18), "vobratku.ru · © 2026", f("regular", 10 * S), MUTED)

    from PIL import ImageChops
    box = ImageChops.difference(c.im, Image.new("RGB", c.im.size, WHITE)).getbbox()
    c.im = c.im.crop((0, 0, c.im.width, min(c.im.height, box[3] + 40)))
    c.im.resize((MW, c.im.height // S), Image.LANCZOS).save(OUT / "k2-telefon.png")
    print(f"✓ k2-telefon.png  ({MW}×{H})")


# --------------------------------------------------------------------------
# ТРИ ЭКРАНА В ТЕЛЕФОНЕ
# --------------------------------------------------------------------------
SW, SH, S = 390, 844, 2


def frame(c, x, y, img):
    """Корпус телефона с масштабированным экраном."""
    r = 46
    c.d.rounded_rectangle([x, y, x + SW * S + 24, y + SH * S + 24], radius=r, fill="#0B1512")
    inner = img.resize((SW * S, SH * S), Image.LANCZOS)
    mask = Image.new("L", (SW * S, SH * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, SW * S, SH * S], radius=r - 12, fill=255)
    c.im.paste(inner, (int(x + 12), int(y + 12)), mask)


def screen_base(title, back=True):
    im = Image.new("RGB", (SW * S, SH * S), WHITE)
    c = D(im)
    c.line(0, 58 * S, im.width, 58 * S, HAIR)
    if back:
        c.t(20 * S, 22 * S, "←", f("medium", 18 * S), INK)
    c.t(im.width / 2 - c.w(title, f("bold", 14 * S)) / 2, 22 * S, title, f("bold", 14 * S), INK)
    return im, c


def screen_feed():
    im, c = screen_base("Обратки", back=False)
    # поисковая строка
    c.box([16 * S, 74 * S, im.width - 16 * S, 118 * S], radius=12 * S, fill=WHITE, outline=HAIR)
    c.lens(30 * S, 92 * S, 5 * S, MUTED, 1.6 * S)
    c.t(48 * S, 88 * S, "Казань → Нижний Новгород", f("regular", 12 * S), MUTED)
    cx = 16 * S
    for chip, active in [("Все", False), ("Крюк ≤ 30 км", True), ("Тент", False), ("Сегодня", False)]:
        wid, _ = c.chip(cx, 132 * S, chip, f("medium", 11 * S), INK if active else WHITE,
                        WHITE if active else BODY, outline=INK if active else HAIR,
                        padx=12 * S, pady=7 * S)
        cx += wid + 8 * S
    c.t(16 * S, 182 * S, "47 рейсов · сортировка по доплате", f("regular", 10 * S), MUTED)

    y = 208 * S
    items = [("38 500 ₽", "Казань → Нижний Новгород", "загрузка сегодня 18:00 · 4 паллеты",
              "крюк 14 км", "+6 200 ₽ к рейсу", True),
             ("21 900 ₽", "Казань → Владимир", "загрузка завтра 09:00 · догруз",
              "крюк 6 км", "+3 100 ₽ к рейсу", False),
             ("19 400 ₽", "Зеленодольск → Нижний Новгород", "сегодня 20:00 · 2 паллеты",
              "крюк 4 км", "+2 400 ₽ к рейсу", False)]
    for pr, route, sub, hook, extra, acc in items:
        c.d.rounded_rectangle([14 * S, y, im.width - 14 * S, y + 132 * S], radius=16 * S,
                              fill=WHITE, outline=LIME_DEEP if acc else HAIR, width=2 * S if acc else 1)
        c.chip(28 * S, y + 14 * S, "ПОПУТНЫЙ · 78 % СВОБОДНО" if acc else "ДОГРУЗ",
               f("semibold", 8 * S), LIME_TINT if acc else WHITE, INK_SOFT, outline="#DFEFB8" if acc else HAIR,
               padx=8 * S, pady=4 * S)
        c.t(28 * S, y + 40 * S, pr, f("extrabold", 22 * S), INK, track=-0.4 * S, top=True)
        c.t(28 * S, y + 72 * S, route, f("bold", 12 * S), INK)
        c.t(28 * S, y + 90 * S, sub, f("regular", 10 * S), MUTED)
        c.line(28 * S, y + 108 * S, im.width - 28 * S, y + 108 * S, HAIR_SOFT)
        c.t(28 * S, y + 114 * S, hook, f("medium", 10 * S), BODY)
        c.t(im.width - 28 * S - c.w(extra, f("bold", 10 * S)), y + 114 * S, extra, f("bold", 10 * S), "#4F7B12")
        y += 144 * S

    # таб-бар
    c.line(0, (SH - 72) * S, im.width, (SH - 72) * S, HAIR)
    labels = [("Лента", True), ("Рейсы", False), ("Маршрут", False), ("Профиль", False)]
    for i, (lbl, act) in enumerate(labels):
        cx = (i + 0.5) * im.width / 4
        col = INK if act else MUTED
        c.d.ellipse([cx - 8 * S, (SH - 52) * S, cx + 8 * S, (SH - 36) * S],
                    fill=LIME if act else "#E7EAE4")
        c.t(cx - c.w(lbl, f("medium", 9 * S)) / 2, (SH - 28) * S, lbl, f("medium", 9 * S), col)
    return im


def screen_card():
    im, c = screen_base("Груз")
    c.chip(16 * S, 76 * S, "ПОПУТНЫЙ · 78 % СВОБОДНО", f("semibold", 9 * S), LIME_TINT, INK_SOFT,
           outline="#DFEFB8", padx=10 * S, pady=5 * S)
    c.t(16 * S, 112 * S, "38 500 ₽", f("extrabold", 40 * S), INK, track=-1.2 * S, top=True)
    c.t(16 * S, 164 * S, "≈ 28 ₽/км · наличными или на счёт", f("regular", 11 * S), MUTED)

    # маршрут
    y = 200 * S
    c.box([16 * S, y, im.width - 16 * S, y + 192 * S], radius=16 * S, fill=WHITE, outline=HAIR)
    for i, (place, sub) in enumerate([("Казань, ул. Тихорецкая, 5", "загрузка сегодня, 18:00 · 4 паллеты"),
                                      ("Нижний Новгород, Сормовское ш., 12", "выгрузка завтра до 12:00")]):
        yy = y + 22 * S + i * 78 * S
        c.d.ellipse([30 * S, yy + 2 * S, 42 * S, yy + 14 * S], fill=INK if i == 0 else WHITE,
                    outline=INK, width=2 * S)
        if i == 0:
            c.d.line([36 * S, yy + 18 * S, 36 * S, yy + 74 * S], fill=HAIR, width=2 * S)
        c.t(56 * S, yy - 2 * S, place, f("bold", 12 * S), INK)
        c.t(56 * S, yy + 18 * S, sub, f("regular", 10 * S), MUTED)
    c.line(30 * S, y + 152 * S, im.width - 30 * S, y + 152 * S, HAIR_SOFT)
    c.t(30 * S, y + 160 * S, "Крюк 14 км · +19 мин к маршруту", f("semibold", 10 * S), "#4F7B12")

    c.box([16 * S, y + 204 * S, im.width - 16 * S, y + 246 * S], radius=12 * S, fill=LIME_TINT,
          outline="#E2F1BE")
    c.t(30 * S, y + 216 * S, "+6 200 ₽ к вашему рейсу", f("bold", 12 * S), "#4F7B12")
    c.t(im.width - 30 * S - c.w("38 500 ₽ фрахт", f("regular", 10 * S)), y + 218 * S,
        "38 500 ₽ фрахт", f("regular", 10 * S), INK_SOFT)

    # характеристики
    y = 472 * S
    specs = [("Тент", "кузов"), ("20 т", "вес"), ("82 м³", "объём"), ("2", "паллеты")]
    cwid = (im.width - 32 * S - 3 * 8 * S) / 4
    for i, (val, lbl) in enumerate(specs):
        x = 16 * S + i * (cwid + 8 * S)
        c.box([x, y, x + cwid, y + 66 * S], radius=12 * S, fill="#FAFBF7", outline=HAIR_SOFT)
        c.t(x + 10 * S, y + 12 * S, val, f("bold", 13 * S), INK)
        c.t(x + 10 * S, y + 34 * S, lbl, f("regular", 9 * S), MUTED)

    # гарантия
    y = 566 * S
    c.box([16 * S, y, im.width - 16 * S, y + 96 * S], radius=14 * S, fill=LIME_TINT, outline="#E2F1BE")
    c.t(30 * S, y + 16 * S, "Гарантия оплаты 1,5 %", f("bold", 12 * S), INK)
    c.wrap(30 * S, y + 38 * S, "Деньги резервируются до выгрузки и приходят на счёт "
                               "в течение рабочего дня.", f("regular", 10 * S), INK_SOFT,
           im.width - 60 * S, lh=1.45)

    # отклик
    c.btn(16 * S, (SH - 140) * S, "Откликнуться", f("bold", 15 * S), INK, WHITE,
          w=im.width - 32 * S, pady=17 * S)
    c.t(16 * S, (SH - 82) * S, "Бесплатно. 1 % — только после закрытого рейса.",
        f("regular", 10 * S), MUTED)
    return im


def screen_after():
    im, c = screen_base("Рейс закрыт", back=False)
    c.d.ellipse([im.width / 2 - 34 * S, 84 * S, im.width / 2 + 34 * S, 152 * S], fill=LIME)
    c.tick(im.width / 2, 118 * S, 34 * S, INK, 5 * S)

    c.center(im.width / 2, 178 * S, "Выгрузка подтверждена", f("extrabold", 21 * S), INK, track=-0.5 * S)
    c.wrap(40 * S, 214 * S, "Спасибо, что доехали. Рейс Казань → Нижний Новгород закрыт.",
           f("regular", 12 * S), MUTED, im.width - 80 * S, lh=1.5)

    c.box([16 * S, 268 * S, im.width - 16 * S, 404 * S], radius=18 * S, fill="#FAFBF7", outline=HAIR)
    c.t(34 * S, 288 * S, "ФРАХТ ЗА РЕЙС", f("bold", 9 * S), MUTED, track=1.8 * S)
    c.t(34 * S, 306 * S, "38 500 ₽", f("extrabold", 24 * S), INK, track=-0.6 * S, top=True)
    c.t(34 * S, 348 * S, "Взнос на развитие 1 %", f("medium", 11 * S), BODY)
    c.t(im.width - 34 * S - c.w("385 ₽", f("extrabold", 24 * S)), 334 * S, "385 ₽",
        f("extrabold", 24 * S), INK, top=True)
    c.line(34 * S, 380 * S, im.width - 34 * S, 380 * S, HAIR)

    c.h(16 * S, 428 * S, ["Перевести 1 %?"], f("extrabold", 26 * S), INK, track=-0.6 * S)
    c.wrap(16 * S, 470 * S, "Это не оплата доступа: поиск, контакты и рейсы остаются бесплатными. "
                            "Взнос — добровольный, мы ничего не удерживаем с расчётов.",
           f("regular", 11 * S), BODY, im.width - 32 * S, lh=1.5)

    c.btn(16 * S, 552 * S, "Перевести 385 ₽", f("bold", 15 * S), LIME, INK, w=im.width - 32 * S,
          pady=17 * S, outline=INK)
    c.btn(16 * S, 612 * S, "Позже", f("bold", 15 * S), WHITE, INK, w=im.width - 32 * S, pady=17 * S,
          outline=HAIR)
    c.t(16 * S, 668 * S, "СБП · без подписки · можно отключить напоминания", f("regular", 10 * S), MUTED)

    c.line(16 * S, (SH - 106) * S, im.width - 16 * S, (SH - 106) * S, HAIR)
    c.t(16 * S, (SH - 92) * S, "Что даёт взнос", f("bold", 11 * S), INK)
    c.wrap(16 * S, (SH - 72) * S, "Приоритет в подборе обраток и работа сервиса для тех, "
                                  "кто ездит рядом с вами.", f("regular", 10 * S), MUTED,
           im.width - 32 * S, lh=1.4)
    return im


def screens():
    gap, pad, top, cap = 64, 56, 64, 44
    total_w = 3 * (SW * S + 24) + 2 * gap + 2 * pad
    total_h = top + SH * S + 24 + cap + pad
    c = D(Image.new("RGB", (total_w, total_h), "#F6F7F3"))
    for i, (img, cap_txt) in enumerate([(screen_feed(), "Лента обраток"),
                                        (screen_card(), "Карточка груза"),
                                        (screen_after(), "После выгрузки — 1 %")]):
        x = pad + i * (SW * S + 24 + gap)
        frame(c, x, top, img)
        c.center(x + (SW * S + 24) / 2, top + SH * S + 52, cap_txt, f("semibold", 15), INK_SOFT)
        c.center(x + (SW * S + 24) / 2, top + SH * S + 76, "390 × 844 · iOS / Android", f("regular", 13), MUTED)
    c.save("k3-ekrany.png")




# --------------------------------------------------------------------------
# ТАРИФЫ — та же система на белом
# --------------------------------------------------------------------------
def pricing():
    H = 1520
    c = D(Image.new("RGB", (W, H), WHITE))
    header(c)
    c.eyebrow(PAD, 160, "ТАРИФЫ")
    c.h(PAD, 190, ["Бесплатно.", "Дальше — 1 %", "с удачного рейса."], f("extrabold", 76), INK,
        track=-2.2, lh=1.04)
    c.wrap(PAD + 760, 196, "Поиск, размещение, контакты и уведомления — бесплатно и без лимитов. "
                           "Процент просим один раз: после подтверждённой выгрузки. "
                           "Автоматически не списываем.", f("regular", 18), BODY, 500, lh=1.6)

    # калькулятор-полоса
    y = 476
    c.box([PAD, y, W - PAD, y + 116], radius=24, fill="#FAFBF7", outline=HAIR)
    cells = [("Фрахт за рейс", "38 500 ₽", True), ("Взнос 1 %", "385 ₽", True),
             ("Гарантия оплаты 1,5 %", "578 ₽", False), ("Нет рейса", "0 ₽", False)]
    cwid = CW / 4
    for i, (lbl, val, strong) in enumerate(cells):
        x = PAD + i * cwid + 30
        if i:
            c.line(PAD + i * cwid, y + 24, PAD + i * cwid, y + 92, HAIR)
        c.t(x, y + 26, lbl.upper(), f("bold", 11), MUTED, track=1.6)
        c.t(x, y + 52, val, f("extrabold", 32 if strong else 28), INK if strong else BODY,
            track=-0.8, top=True)

    # три колонки
    y = 650
    plans = [
        ("ПЕРЕВОЗЧИК", "0 ₽", "+ 1 % с рейса", "Всё для попутных загрузок — без оплаты на входе",
         ["Лента обраток по вашему маршруту", "Крюк в километрах и цена за км",
          "Контакты и отклики без лимитов", "Уведомления в Telegram", "1 % — только после выгрузки"],
         True, "Начать бесплатно"),
        ("ГАРАНТИЯ ОПЛАТЫ", "1,5 %", "от фрахта", "Деньги у сервиса до подтверждения выгрузки",
         ["Галочка в заявке", "Выплата за рабочий день", "Возврат, если рейс не состоялся",
          "Разбор спора с обеих сторон"], False, "Подробнее"),
        ("PRO · АВТОПАРКАМ", "2 490 ₽", "/ мес", "Для парка от 3 машин и работы через API",
         ["10 машин и 5 сотрудников", "Пакетный подбор обраток", "Экспорт и API",
          "Документы для бухгалтерии"], False, "Обсудить"),
    ]
    colw = (CW - 2 * 24) / 3
    for i, (tag, price, per, sub, feats, accent, cta) in enumerate(plans):
        x = PAD + i * (colw + 24)
        top = y
        box = [x, top, x + colw, top + 600]
        if accent:
            c.box(box, radius=28, fill=INK, outline=INK)
        else:
            c.box(box, radius=28, fill=WHITE, outline=HAIR)
        c.t(x + 30, top + 30, tag, f("bold", 11), LIME if accent else MUTED, track=1.6)
        c.t(x + 30, top + 58, price, f("extrabold", 46), LIME if accent else INK, track=-1.4, top=True)
        c.t(x + 36 + c.w(price, f("extrabold", 46), -1.4), top + 86, per, f("medium", 15),
            "#A9B8B1" if accent else MUTED)
        c.wrap(x + 30, top + 132, sub, f("regular", 14), "#A9B8B1" if accent else MUTED, colw - 60, lh=1.5)
        yy = top + 196
        for ft in feats:
            c.tick(x + 38, yy + 9, 16, LIME if accent else "#4F7B12", 2.6)
            c.wrap(x + 56, yy, ft, f("regular", 14), "#DDE6E1" if accent else INK_SOFT, colw - 96, lh=1.4)
            yy += 44
        c.btn(x + 30, top + 502, cta, f("bold", 15), LIME if accent else WHITE, INK,
              w=colw - 60, pady=16, outline=None if accent else INK)
    c.t(PAD, y + 660, "1 % — добровольный перевод после подтверждения выгрузки. Мы не удерживаем процент "
                      "с расчётов и не блокируем рейсы за неоплаченный взнос.", f("regular", 13), MUTED)
    c.line(PAD, y + 706, W - PAD, y + 706, HAIR)

    # FAQ кратко
    yy = y + 748
    c.eyebrow(PAD, yy, "ЧАСТЫЕ ВОПРОСЫ")
    qa = [("Обязателен ли взнос?", "Нет. Сервис бесплатный: вы можете не платить и пользоваться им."),
          ("Как вы узнаёте сумму?", "1 % считается от фрахта в закрытом рейсе, сумма показывается сразу."),
          ("Что будет с теми, кто не платит?", "Ничего. Меньше приоритета в подборе — и только.")]
    for i, (q, a) in enumerate(qa):
        x = PAD + i * (CW / 3)
        c.t(x, yy + 34, q, f("bold", 17), INK)
        c.wrap(x, yy + 64, a, f("regular", 14), BODY, CW / 3 - 40, lh=1.55)
    c.save("k4-tarify.png")




# --------------------------------------------------------------------------
# ГАРАНТИЯ
# --------------------------------------------------------------------------
def guarantee():
    H = 1300
    c = D(Image.new("RGB", (W, H), WHITE))
    header(c)
    c.eyebrow(PAD, 152, "1,5 % ОТ ФРАХТА · ВКЛЮЧАЕТСЯ ОДНОЙ ГАЛОЧКОЙ")
    c.h(PAD, 184, ["Деньги двигаются только", "после выгрузки"], f("extrabold", 72), INK,
        track=-2.2, lh=1.06)
    c.wrap(PAD, 372, "Гарантия оплаты — не страховка и не кредит. Это расчётный контур: фрахт "
                     "резервируется на счёте сервиса и разблокируется перевозчику после "
                     "подтверждения выгрузки.", f("regular", 18), BODY, 760, lh=1.6)

    y = 500
    c.line(PAD, y, W - PAD, y, HAIR)
    steps = [("1", "Резерв", "Грузовладелец включает гарантию в заявке — сумма резервируется на счёте сервиса."),
             ("2", "Рейс", "Перевозчик забирает груз. Статусы и фото фиксируются в приложении."),
             ("3", "Подтверждение", "Выгрузка подтверждена — деньги разблокируются."),
             ("4", "Выплата", "Перевозчику в течение рабочего дня. При споре — разбор с обеих сторон.")]
    colw = (CW - 3 * 18) / 4
    for i, (n, ttl, body) in enumerate(steps):
        x = PAD + i * (colw + 18)
        c.box([x, y + 40, x + colw, y + 300], radius=22, fill=WHITE, outline=HAIR)
        c.d.ellipse([x + 24, y + 64, x + 60, y + 100], fill=INK)
        c.center(x + 42, y + 72, n, f("extrabold", 15), LIME)
        c.t(x + 24, y + 118, ttl, f("bold", 19), INK)
        c.wrap(x + 24, y + 148, body, f("regular", 14), BODY, colw - 48, lh=1.55)

    # прогресс-бар
    y = 880
    c.t(PAD, y, "Фрахт 38 500 ₽", f("medium", 13), INK)
    c.t(W - PAD - c.w("Выплата перевозчику", f("medium", 13)), y, "Выплата перевозчику", f("medium", 13), INK)
    for i in range(4):
        cw = (CW - 3 * 10) / 4
        x = PAD + i * (cw + 10)
        c.d.rounded_rectangle([x, y + 30, x + cw, y + 38], radius=4,
                              fill=LIME if i < 3 else "#EFF1EC")
    c.t(PAD, y + 62, "Резерв на счёте", f("regular", 12), MUTED)
    c.t(PAD + 340, y + 62, "Рейс идёт", f("regular", 12), MUTED)
    c.t(PAD + 680, y + 62, "Выгрузка подтверждена", f("regular", 12), MUTED)
    c.t(W - PAD - c.w("Выплата за день", f("regular", 12)), y + 62, "Выплата за день", f("regular", 12), MUTED)

    # СТОИМОСТЬ
    y = 1020
    c.box([PAD, y, W - PAD, y + 200], radius=26, fill="#FAFBF7", outline=HAIR)
    c.t(PAD + 34, y + 30, "СКОЛЬКО ЭТО СТОИТ", f("bold", 11), MUTED, track=1.8)
    cells = [("38 500 ₽", "фрахт за рейс"), ("578 ₽", "1,5 % за гарантию"),
             ("+1 %", "взнос после рейса"), ("0 ₽", "если рейс не состоялся")]
    cw = (CW - 68) / 4
    for i, (n, lbl) in enumerate(cells):
        x = PAD + 34 + i * cw
        c.t(x, y + 66, n, f("extrabold", 28), INK, track=-0.8, top=True)
        c.t(x, y + 104, lbl, f("regular", 13), MUTED)
    c.t(PAD + 34, y + 156, "Гарантию платит грузовладелец — 1,5 % от фрахта. Перевозчик получает полную "
                           "сумму без вычетов.", f("regular", 13), BODY)
    c.save("k5-garantiya.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    desktop()
    pricing()
    guarantee()
    mobile_page()
    screens()
