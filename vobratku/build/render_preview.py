#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Рендер превью страниц vobratku.ru в PNG (без браузера — PIL).

  python3 build/render_preview.py

Собирает композицию страницы по секциям из дизайн-системы: сетка, шрифты Manrope,
палитра. Это не скриншот браузера, а аккуратная реконструкция макета —
нужна для быстрого просмотра «как выглядит» без запуска сайта.
"""

import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from brand import AMBER, FONTS, GREEN, INK, INK_2, INK_3, LIME, LIME_DARK, LINE, MUTED, PAPER, SAND

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "preview"
IMG = ROOT / "site" / "assets" / "img"

W = 1280
PAD = 64


def f(weight, size):
    return ImageFont.truetype(str(FONTS[weight]), size)


class Canvas:
    def __init__(self, height, bg=PAPER):
        self.im = Image.new("RGB", (W, height), bg)
        self.d = ImageDraw.Draw(self.im)
        self.y = 0

    def fill(self, y0, y1, color):
        self.d.rectangle([0, y0, W, y1], fill=color)

    def text(self, xy, txt, font, color, spacing=1.35, width=None, anchor="la"):
        x, y = xy
        width = width or (W - 2 * PAD - x)
        lines, cur = [], ""
        for word in txt.split():
            probe = (cur + " " + word).strip()
            if self.d.textlength(probe, font=font) <= width:
                cur = probe
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        lh = int(font.size * spacing)
        for ln in lines:
            self.d.text((x, y), ln, font=font, fill=color, anchor=anchor)
            y += lh
        return y

    def measure(self, txt, font, width, spacing=1.35):
        lines, cur = 0, ""
        for word in txt.split():
            probe = (cur + " " + word).strip()
            if self.d.textlength(probe, font=font) <= width:
                cur = probe
            else:
                lines += 1
                cur = word
        return (lines + (1 if cur else 0)) * int(font.size * spacing)

    def pill(self, x, y, txt, font, bg, fg, padx=16, pady=9, border=None):
        tw = self.d.textlength(txt, font=font)
        h = font.size + 2 * pady
        self.d.rounded_rectangle([x, y, x + tw + 2 * padx, y + h], radius=h // 2,
                                 fill=bg, outline=border, width=2 if border else 0)
        self.d.text((x + padx, y + pady - 2), txt, font=font, fill=fg)
        return h

    def button(self, x, y, txt, font, bg, fg, padx=34, pady=20, radius=99, w=None):
        tw = self.d.textlength(txt, font=font)
        width = w or (tw + 2 * padx)
        h = font.size + 2 * pady
        self.d.rounded_rectangle([x, y, x + width, y + h], radius=radius, fill=bg)
        self.d.text((x + (width - tw) / 2, y + pady - 2), txt, font=font, fill=fg)
        return h, width

    def card(self, box, fill=PAPER, border=LINE, radius=20):
        self.d.rounded_rectangle(box, radius=radius, fill=fill, outline=border, width=1)

    def photo(self, box, fname, radius=26):
        im = Image.open(IMG / fname).convert("RGB")
        tw, th = box[2] - box[0], box[3] - box[1]
        scale = max(tw / im.width, th / im.height)
        im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1), Image.LANCZOS)
        left = (im.width - tw) // 2
        top = (im.height - th) // 2
        crop = im.crop((left, top, left + tw, top + th))
        mask = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw, th], radius=radius, fill=255)
        self.im.paste(crop, (box[0], box[1]), mask)


def header(c, active=""):
    c.fill(0, 96, PAPER)
    c.d.line([0, 96, W, 96], fill=LINE, width=1)
    # логотип
    c.d.rounded_rectangle([PAD, 30, PAD + 36, 66], radius=11, fill=INK)
    c.d.text((PAD + 10, 40), "⌂", font=f("bold", 20), fill=LIME)
    c.d.text((PAD + 50, 38), "vobratku", font=f("extrabold", 22), fill=INK)
    c.d.text((PAD + 50 + c.d.textlength("vobratku", font=f("extrabold", 22)), 38), ".",
             font=f("extrabold", 22), fill=LIME_DARK)
    c.d.text((PAD + 50 + c.d.textlength("vobratku.", font=f("extrabold", 22)), 38), "ru",
             font=f("extrabold", 22), fill=INK)
    # навигация
    nav = ["Как работает", "Перевозчикам", "Грузовладельцам", "Тарифы", "Гарантия"]
    x = 420
    fnt = f("semibold", 15)
    for item in nav:
        col = INK if item == active else (90, 105, 98)
        c.d.text((x, 40), item, font=fnt, fill=col)
        x += c.d.textlength(item, font=fnt) + 26
    # кнопки
    h, w1 = c.button(W - PAD - 300, 30, "Я перевозчик", f("bold", 14), PAPER, INK,
                     padx=18, pady=11, radius=99)
    c.d.rounded_rectangle([W - PAD - 300, 30, W - PAD - 300 + w1, 30 + h], radius=99,
                          outline=INK_3, width=2)
    c.button(W - PAD - 168, 30, "Разместить груз", f("bold", 14), LIME, INK,
             padx=20, pady=11, radius=99)


def hero(c, photo, badge, h1_lines, lead, meta, card=None):
    y = 150
    c.pill(PAD, y, badge, f("bold", 13), (240, 250, 214), INK_2, border=(176, 208, 90))
    y += 62
    for line in h1_lines:
        c.d.text((PAD, y), line, font=f("extrabold", 60), fill=INK)
        if line.endswith("|"):
            txt = line.rstrip("|")
            tw = c.d.textlength(txt, font=f("extrabold", 60))
            c.d.rectangle([PAD, y + 68, PAD + tw, y + 80], fill=LIME)
        y += 68
    y += 18
    y = c.text((PAD, y), lead, f("regular", 19), (58, 82, 74), spacing=1.5, width=560)
    y += 26
    h, w1 = c.button(PAD, y, "Найти попутный груз", f("bold", 17), LIME, INK, pady=21)
    c.d.rounded_rectangle([PAD, y, PAD + w1, y + h], radius=99, fill=LIME)
    c.d.text((PAD + 34, y + 18), "Найти попутный груз", font=f("bold", 17), fill=INK)
    x2 = PAD + w1 + 14
    c.d.rounded_rectangle([x2, y, x2 + 320, y + h], radius=99, outline=INK_3, width=2)
    c.d.text((x2 + 26, y + 18), "Отправить груз попутно", font=f("bold", 17), fill=INK)
    y += h + 34
    x = PAD
    for m in meta:
        c.d.text((x, y), m, font=f("medium", 14), fill=MUTED)
        x += c.d.textlength(m, font=f("medium", 14)) + 34

    # фото справа
    c.photo((660, 140, W - PAD, 700), photo)
    if card:
        return y + 90
    return y + 60


def route_card(c, x, y, title, price, rows, foot_left, foot_right, w=420):
    h = 250
    c.d.rounded_rectangle([x, y, x + w, y + h], radius=18, fill=PAPER, outline=LINE, width=1)
    c.d.text((x + 22, y + 22), title, font=f("bold", 15), fill=MUTED)
    c.d.text((x + w - 22 - c.d.textlength(price, font=f("extrabold", 24)), y + 14),
             price, font=f("extrabold", 24), fill=INK)
    yy = y + 62
    for i, (place, sub) in enumerate(rows):
        c.d.ellipse([x + 24, yy + 4, x + 34, yy + 14], outline=INK_3, width=2,
                    fill=INK_3 if i else PAPER)
        c.d.text((x + 48, yy - 2), place, font=f("bold", 16), fill=INK)
        c.d.text((x + 48, yy + 20), sub, font=f("regular", 13), fill=MUTED)
        if i == 0:
            for k in range(6):
                c.d.line([x + 29, yy + 20 + k * 9, x + 29, yy + 25 + k * 9], fill=LINE, width=2)
        yy += 60
    c.d.line([x + 22, y + h - 56, x + w - 22, y + h - 56], fill=LINE, width=1)
    c.d.text((x + 22, y + h - 44), foot_left, font=f("regular", 13), fill=MUTED)
    c.d.text((x + w - 22 - c.d.textlength(foot_right, font=f("bold", 14)), y + h - 45),
             foot_right, font=f("bold", 14), fill=GREEN)


def stats(c, y, items, dark=True):
    bg = INK if dark else SAND
    fg = WHITE if dark else INK
    sub = (155, 184, 174) if dark else MUTED
    c.fill(y, y + 150, bg)
    w = (W - 2 * PAD) // len(items)
    for i, (num, lbl) in enumerate(items):
        x = PAD + i * w
        c.d.text((x + 26, y + 34), num, font=f("extrabold", 34), fill=LIME if dark else INK)
        c.text((x + 26, y + 84), lbl, f("regular", 13), sub, width=w - 50, spacing=1.4)
        if i:
            c.d.line([x, y + 24, x, y + 126], fill=(30, 66, 55) if dark else LINE, width=1)


WHITE = "#FFFFFF"


def make_main():
    h = 1900
    c = Canvas(h)
    header(c)
    y = hero(c, "hero-highway.jpg",
             "● Попутные грузы · запуск весной 2026",
             ["Фура едет", "обратно не пустой|"],
             "vobratku.ru сводит водителя, у машины которого освободилось место после "
             "выгрузки, с грузом, который ждёт на его обратном маршруте. Поиск и размещение — "
             "бесплатно навсегда.",
             ["✓ Без комиссии с рейса", "✓ Без подписки"])
    route_card(c, 720, 560, "ПОПУТНЫЙ · 78% СВОБОДНО", "38 500 ₽",
               [("Казань", "загрузка сегодня, 18:00 · 4 паллеты"),
                ("Нижний Новгород", "выгрузка завтра до 12:00 · 1,9 т")],
               "Отклонение от маршрута: 14 км", "+6 200 ₽ к рейсу")

    # ---- проблема (тёмная)
    y0 = 860
    c.fill(y0, y0 + 520, INK)
    c.d.text((PAD, y0 + 54), "ПОЧЕМУ ЭТО ВАЖНО", font=f("bold", 13), fill=LIME)
    c.d.text((PAD, y0 + 82), "Каждый третий километр фура едет без груза",
             font=f("extrabold", 40), fill=WHITE)
    c.text((PAD, y0 + 146), "Такова доля порожнего пробега грузовых автомобилей в России по "
                            "оценкам отраслевых институтов. Дизель, «Платон», зарплата водителя "
                            "и амортизация в этих километрах не исчезают — они просто не оплачены.",
           f("regular", 18), (203, 219, 212), width=1000, spacing=1.5)
    stats(c, y0 + 250, [("35,3 %", "порожний пробег грузовиков в РФ (оценка ИЛУЦП)"),
                        ("≈15 ₽/км", "только топливо на порожний километр"),
                        ("5 300 ₽", "сгорает в обратке на рейсе 700 км"),
                        ("0 ₽", "стоимость поиска попутного груза")])

    # ---- отличие
    y0 = 1420
    c.d.text((PAD, y0 + 40), "ЧТО МЫ ДЕЛАЕМ ИНАЧЕ", font=f("bold", 13), fill=LIME_DARK)
    c.d.text((PAD, y0 + 68), "Не биржа грузов. Поиск по вашему маршруту",
             font=f("extrabold", 36), fill=INK)
    c.text((PAD, y0 + 126), "На обычной бирже вы ищете груз в списке из тысяч заявок и сами "
                            "прикидываете, по пути ли он. Мы начинаем с маршрута машины.",
           f("regular", 17), (74, 96, 88), width=900, spacing=1.5)
    cards = [("Обратное плечо", "Грузы именно на вашем обратном отрезке, а не «похожие направления»."),
             ("Радиус отклонения", "Крюк в километрах и честная пометка, если он съедает заработок."),
             ("Оплата под защитой", "Гарантия 1,5% от фрахта — деньги у сервиса до выгрузки.")]
    x = PAD
    cw = (W - 2 * PAD - 2 * 20) // 3
    for i, (t, d) in enumerate(cards):
        c.card([x, y0 + 240, x + cw, y0 + 470])
        c.d.rounded_rectangle([x + 24, y0 + 264, x + 70, y0 + 310], radius=12, fill=(232, 248, 186))
        c.d.text((x + 38, y0 + 274), str(i + 1), font=f("extrabold", 20), fill=INK)
        c.d.text((x + 24, y0 + 330), t, font=f("bold", 20), fill=INK)
        c.text((x + 24, y0 + 364), d, f("regular", 15), MUTED, width=cw - 48, spacing=1.5)
        x += cw + 20
    im = c.im.crop((0, 0, W, 1900))
    im.save(OUT / "01-glavnaya.png")
    print("✓ 01-glavnaya.png")


def make_driver():
    c = Canvas(1180)
    header(c, "Перевозчикам")
    y = hero(c, "driver-cab.jpg",
             "● Бесплатно · 1% только после удачного рейса",
             ["Обратка, которая", "платит за себя|"],
             "Вы не ищете «какой-нибудь груз». Вы загружаете плечо, на котором едете домой. "
             "Фильтры по крюку, кузову и цене за километр — сразу, без подписки и лимитов.",
             ["✓ Регистрация 2 минуты", "✓ Без подписки"])
    y0 = int(y) + 70
    c.fill(y0, y0 + 420, SAND)
    c.d.text((PAD, y0 + 46), "СДЕЛАНО ДЛЯ ТЕЛЕФОНА НА СТОЯНКЕ", font=f("bold", 13), fill=LIME_DARK)
    c.d.text((PAD, y0 + 74), "Что важно в дороге", font=f("extrabold", 38), fill=INK)
    items = [("Крюк в километрах", "Сколько лишних км до загрузки и от выгрузки."),
             ("Догруз и сборные", "Свободный объём — часть груза по пути лучше нуля."),
             ("Документы до звонка", "ТТН, доверенность, фото груза в карточке."),
             ("Оплата не «через месяц»", "Деньги на счёте сервиса до подтверждения выгрузки."),
             ("Никаких «договорных»", "Цена в карточке — та, о которой договорились."),
             ("Репутация работает", "Закрытые рейсы поднимают в подборе обраток.")]
    cw = (W - 2 * PAD - 2 * 20) // 3
    for i, (t, d) in enumerate(items):
        x = PAD + (i % 3) * (cw + 20)
        yy = y0 + 160 + (i // 3) * 130
        c.card([x, yy, x + cw, yy + 108])
        c.d.rounded_rectangle([x + 20, yy + 20, x + 58, yy + 58], radius=10, fill=(232, 248, 186))
        c.d.text((x + 84, yy + 22), t, font=f("bold", 16), fill=INK)
        c.text((x + 20, yy + 66), d, f("regular", 14), MUTED, width=cw - 40, spacing=1.4)

    # тарифы-кратко
    y0 += 440
    c.fill(y0, y0 + 260, INK)
    c.d.text((PAD, y0 + 40), "СКОЛЬКО СТОИТ", font=f("bold", 13), fill=LIME)
    c.d.text((PAD, y0 + 66), "Сначала бесплатно. Платите, когда поедете часто",
             font=f("extrabold", 28), fill=WHITE)
    stats(c, y0 + 110, [("0 ₽", "старт: 5 контактов в сутки"), ("590 ₽/мес", "безлимит для водителя"),
                        ("0 %", "комиссия с рейса"), ("1,5 %", "гарантия, по желанию")])
    c.im.crop((0, 0, W, 1180)).save(OUT / "02-perevozchikam.png")
    print("✓ 02-perevozchikam.png")


def make_cargo():
    c = Canvas(1150)
    header(c, "Грузовладельцам")
    y = hero(c, "warehouse.jpg",
             "● Размещение груза бесплатно",
             ["Машина уже едет", "в вашу сторону"],
             "Паллета, поддон, полфуры или полноценный рейс — отправляйте попутно и платите "
             "за место, а не за отдельную машину. Обычно на 15–30% дешевле.",
             ["✓ Без лимита заявок", "✓ Оплата под защитой"])
    y0 = int(y) + 60
    c.fill(y0, y0 + 400, SAND)
    c.d.text((PAD, y0 + 44), "КОГДА ЭТО ВЫГОДНО", font=f("bold", 13), fill=LIME_DARK)
    c.d.text((PAD, y0 + 72), "Попутно — не значит «наугад»", font=f("extrabold", 38), fill=INK)
    # две карточки
    half = (W - 2 * PAD - 22) // 2
    for i, (tag, ttl, body, bullets, accent) in enumerate([
        ("ПОДХОДИТ", "Регулярные небольшие отправки",
         "2–5 паллет в соседнюю область каждую неделю. Отдельная машина — переплата, сборный "
         "груз с перегрузкой — лишние риски.",
         ["срок «в течение 1–2 дней» устраивает", "без особого температурного режима",
          "готова самовыгрузка"], LIME_DARK),
        ("ЛУЧШЕ ОТДЕЛЬНЫМ РЕЙСОМ", "Жёсткие сроки и спецрежим",
         "Если нужна доставка «к 9:00» или строгий температурный коридор, попутный рейс может "
         "не подойти: машина подстраивается под чужой маршрут.",
         ["окно доставки меньше 4 часов", "нужна погрузка силами перевозчика",
          "требуется сопровождение"], AMBER)]):
        x = PAD + i * (half + 22)
        c.card([x, y0 + 150, x + half, y0 + 370])
        c.pill(x + 22, y0 + 172, tag, f("bold", 12), (240, 250, 214) if i == 0 else (253, 246, 236),
               INK_2 if i == 0 else "#8A5A16", border=accent)
        c.d.text((x + 22, y0 + 214), ttl, font=f("bold", 19), fill=INK)
        c.text((x + 22, y0 + 246), body, f("regular", 14), MUTED, width=half - 44, spacing=1.45)
        yy = y0 + 300
        for b in bullets:
            c.d.text((x + 22, yy), "•", font=f("bold", 14), fill=accent)
            c.d.text((x + 38, yy), b, font=f("regular", 13), fill=(70, 92, 84))
            yy += 22
    c.im.crop((0, 0, W, 1150)).save(OUT / "03-gruzovladelcam.png")
    print("✓ 03-gruzovladelcam.png")


def make_pricing():
    c = Canvas(1090)
    header(c, "Тарифы")
    c.d.text((W // 2, 142), "ТАРИФЫ", font=f("bold", 13), fill=LIME_DARK, anchor="ma")
    c.d.text((W // 2, 168), "Бесплатно. Дальше — 1% с удачного рейса",
             font=f("extrabold", 40), fill=INK, anchor="ma")
    c.text((PAD + 110, 236), "Поиск, размещение, контакты и уведомления — бесплатно и без лимитов. "
                             "Когда сделка состоялась и рейс закрыт, просим перевести 1% на развитие.",
           f("regular", 17), (74, 96, 88), width=780, spacing=1.5)

    # плитки «главное»
    y = 320
    tiles = [("0 ₽", "вход, поиск и уведомления"), ("1 %", "с фрахта, только по сделке"),
             ("300–600 ₽", "типичный взнос с рейса"), ("0 ₽", "если рейс не состоялся")]
    tw = (W - 2 * PAD) // 4
    c.d.rounded_rectangle([PAD, y, W - PAD, y + 118], radius=18, fill=SAND, outline=LINE)
    for i, (num, lbl) in enumerate(tiles):
        x = PAD + i * tw + 26
        c.d.text((x, y + 24), num, font=f("extrabold", 30), fill=INK)
        c.text((x, y + 68), lbl, f("regular", 13), MUTED, width=tw - 40, spacing=1.4)
        if i:
            c.d.line([PAD + i * tw, y + 18, PAD + i * tw, y + 100], fill=LINE, width=1)

    plans = [("ОСНОВНОЙ", "0 ₽", " + 1% с рейса", "Всё для попутных загрузок, без оплаты на входе",
              ["Размещение без лимита", "Контакты и отклики без лимита",
               "Уведомления в Telegram", "Фильтры: крюк и цена за км",
               "Проверка контрагента", "1% после удачной сделки"], True, "Начать бесплатно"),
             ("ГАРАНТИЯ ОПЛАТЫ", "1,5%", " от фрахта", "Деньги у сервиса до подтверждения выгрузки",
              ["Галочка в заявке", "Выплата за рабочий день",
               "Возврат, если рейс не был", "Разбор спора"], False, "Подробнее"),
             ("PRO · АВТОПАРКАМ", "2 490 ₽", " / мес", "Для парка от 3 машин и работы через API",
              ["10 машин и 5 сотрудников", "Пакетный подбор обраток",
               "Экспорт и API", "Документы для бухгалтерии"], False, "Обсудить")]

    cw = (W - 2 * PAD - 2 * 22) // 3
    for i, (tag, price, per, sub, feats, feat, cta) in enumerate(plans):
        x = PAD + i * (cw + 22)
        top = 470 - (16 if feat else 0)
        box = [x, top, x + cw, top + 520]
        if feat:
            c.d.rounded_rectangle(box, radius=28, fill=INK)
        else:
            c.card(box, radius=28)
        c.d.text((x + 30, top + 30), tag, font=f("bold", 12), fill=LIME if feat else MUTED)
        c.d.text((x + 30, top + 58), price, font=f("extrabold", 40), fill=LIME if feat else INK)
        pw = c.d.textlength(price, font=f("extrabold", 40))
        c.d.text((x + 34 + pw, top + 76), per, font=f("medium", 14),
                 fill=(170, 190, 182) if feat else MUTED)
        c.text((x + 30, top + 118), sub, f("regular", 14),
               (170, 190, 182) if feat else MUTED, width=cw - 60, spacing=1.45)
        yy = top + 182
        for ft in feats:
            c.d.ellipse([x + 30, yy + 3, x + 46, yy + 19], fill=LIME)
            c.d.text((x + 34, yy + 4), "✓", font=f("bold", 11), fill=INK)
            c.text((x + 56, yy), ft, f("regular", 14),
                   (195, 211, 204) if feat else (60, 84, 76), width=cw - 90, spacing=1.4)
            yy += 40
        bh, bw = c.button(x + 30, top + 442, cta, f("bold", 15),
                          LIME if feat else PAPER, INK, w=cw - 60, pady=17)
        if not feat:
            c.d.rounded_rectangle([x + 30, top + 442, x + 30 + bw, top + 442 + bh], radius=99,
                                  outline=INK_3, width=2)
    c.d.text((W // 2, 1026), "Взнос 1% не удерживается автоматически: это добровольный перевод "
                             "после подтверждения выгрузки.",
             font=f("regular", 14), fill=MUTED, anchor="ma")
    c.im.crop((0, 0, W, 1090)).save(OUT / "04-tarify.png")
    print("✓ 04-tarify.png")


def make_garantiya():
    c = Canvas(1000)
    header(c, "Гарантия")
    c.pill(PAD, 150, "● 1,5% от фрахта · включается одной галочкой", f("bold", 13),
           (240, 250, 214), INK_2, border=(176, 208, 90))
    c.d.text((PAD, 218), "Деньги двигаются только", font=f("extrabold", 52), fill=INK)
    c.d.text((PAD, 282), "после выгрузки", font=f("extrabold", 52), fill=INK)
    c.text((PAD, 372), "Гарантия оплаты — это не страховка и не кредит. Это расчётный контур: "
                       "фрахт резервируется на счёте сервиса и разблокируется перевозчику "
                       "после подтверждения выгрузки.",
           f("regular", 19), (58, 82, 74), width=760, spacing=1.5)
    # 4 шага
    y0 = 540
    c.fill(y0, y0 + 400, SAND)
    c.d.text((PAD, y0 + 40), "СХЕМА", font=f("bold", 13), fill=LIME_DARK)
    c.d.text((PAD, y0 + 66), "Четыре шага без «на честном слове»", font=f("extrabold", 34), fill=INK)
    steps = [("1", "Резерв", "Грузовладелец включает гарантию в заявке — сумма резервируется."),
             ("2", "Рейс", "Перевозчик забирает груз. Статусы и фото фиксируются."),
             ("3", "Подтверждение", "Выгрузка подтверждена — деньги разблокируются."),
             ("4", "Выплата", "Перевозчику в течение рабочего дня. При споре — разбор.")]
    cw = (W - 2 * PAD - 3 * 16) // 4
    for i, (n, t, d) in enumerate(steps):
        x = PAD + i * (cw + 16)
        c.card([x, y0 + 140, x + cw, y0 + 360])
        c.d.ellipse([x + 22, y0 + 162, x + 62, y0 + 202], fill=INK)
        c.d.text((x + 38, y0 + 172), n, font=f("extrabold", 16), fill=LIME)
        c.d.text((x + 22, y0 + 220), t, font=f("bold", 18), fill=INK)
        c.text((x + 22, y0 + 252), d, f("regular", 14), MUTED, width=cw - 44, spacing=1.45)
    c.im.crop((0, 0, W, 1000)).save(OUT / "05-garantiya.png")
    print("✓ 05-garantiya.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    make_main()
    make_driver()
    make_cargo()
    make_pricing()
    make_garantiya()
