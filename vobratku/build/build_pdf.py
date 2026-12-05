#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор PDF-документов vobratku.ru (без внешних утилит, только reportlab).

  python3 build_pdf.py

Создаёт:
  docs/1-analiz-rynka.pdf
  docs/2-koncepciya.pdf
  docs/3-finmodel.pdf
  docs/4-sajt.pdf      (все 6 страниц сайта)
  docs/5-tilda.pdf
"""

import csv
import pathlib
import re
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus.flowables import HRFlowable

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from brand import (AMBER, BRAND, FONTS, GREEN, INK, INK_2, INK_3, LIME,
                   LIME_DARK, LINE, MUTED, PAPER, SAND, TAGLINE, WHITE)

ROOT = pathlib.Path(__file__).resolve().parent.parent  # vobratku/
OUT = ROOT / "docs"
PAGE_W, PAGE_H = A4
MARGIN = 20 * mm

# шрифты: регистрируем под удобными именами (Manrope, Manrope-Bold, ...)
_WEIGHTS = {"regular": "Manrope", "medium": "Manrope-Medium", "semibold": "Manrope-SemiBold",
            "bold": "Manrope-Bold", "extrabold": "Manrope-ExtraBold"}
for key, fname in _WEIGHTS.items():
    pdfmetrics.registerFont(TTFont(fname, str(FONTS[key])))
    pdfmetrics.registerFontFamily(fname, normal=fname, bold=fname, italic=fname, boldItalic=fname)
pdfmetrics.registerFontFamily("Manrope", normal="Manrope", bold="Manrope-Bold",
                              italic="Manrope", boldItalic="Manrope-Bold")

# ------------------------------------------------------------------ стили
BASE = dict(fontName="Manrope", textColor=colors.HexColor(INK))

S = {
    "cover_kicker": ParagraphStyle("ck", fontName="Manrope-Bold", fontSize=10, leading=13,
                                   textColor=colors.HexColor(LIME_DARK), spaceAfter=10),
    "cover_title": ParagraphStyle("ct", fontName="Manrope-ExtraBold", fontSize=28, leading=33,
                                  textColor=colors.white, spaceAfter=14),
    "cover_lead": ParagraphStyle("cl", fontName="Manrope", fontSize=12.5, leading=19,
                                 textColor=colors.HexColor("#CBDBD4")),
    "cover_meta": ParagraphStyle("cm", fontName="Manrope-Medium", fontSize=8.5, leading=13,
                                 textColor=colors.HexColor("#8FA39B")),
    "h1": ParagraphStyle("h1", fontName="Manrope-ExtraBold", fontSize=22, leading=26,
                         textColor=colors.HexColor(INK), spaceBefore=4, spaceAfter=12),
    "h2": ParagraphStyle("h2", fontName="Manrope-Bold", fontSize=15, leading=19,
                         textColor=colors.HexColor(INK), spaceBefore=16, spaceAfter=7),
    "h3": ParagraphStyle("h3", fontName="Manrope-Bold", fontSize=11.5, leading=15,
                         textColor=colors.HexColor(INK_3), spaceBefore=11, spaceAfter=4),
    "body": ParagraphStyle("body", fontSize=9.8, leading=15.2, spaceAfter=6, **BASE),
    "small": ParagraphStyle("small", fontSize=8.2, leading=12, textColor=colors.HexColor(MUTED),
                            fontName="Manrope"),
    "eyebrow": ParagraphStyle("eb", fontName="Manrope-Bold", fontSize=8, leading=11,
                              textColor=colors.HexColor(LIME_DARK), spaceAfter=5),
    "li": ParagraphStyle("li", fontSize=9.6, leading=14.6, leftIndent=11, bulletIndent=1,
                         spaceAfter=3, **BASE),
    "cell": ParagraphStyle("cell", fontSize=8.4, leading=12, fontName="Manrope",
                           textColor=colors.HexColor(INK)),
    "cell_h": ParagraphStyle("cellh", fontSize=8, leading=11, fontName="Manrope-Bold",
                             textColor=colors.HexColor(INK_3)),
    "quote": ParagraphStyle("q", fontName="Manrope-Medium", fontSize=10.5, leading=16,
                            textColor=colors.HexColor(INK_3), leftIndent=10, rightIndent=6),
}
# body должен наследовать шрифт — задаём отдельно
S["body"].fontName = "Manrope"
S["body"].textColor = colors.HexColor(INK)


def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items, style="li"):
    return [Paragraph(t, S[style], bulletText="•") for t in items]


def rule(color=LINE, width=0.7, space_before=10, space_after=10):
    return HRFlowable(width="100%", thickness=width, color=colors.HexColor(color),
                      spaceBefore=space_before, spaceAfter=space_after)


def table(rows, widths, header=True, col_align=None, zebra=True, highlight_col=None,
          font_size=8.4):
    """rows: список списков строк (первая - заголовок)."""
    st = ParagraphStyle("tc", parent=S["cell"], fontSize=font_size, leading=font_size * 1.42)
    sth = ParagraphStyle("tch", parent=S["cell_h"], fontSize=font_size - 0.4,
                         leading=font_size * 1.35)
    data = []
    for i, row in enumerate(rows):
        out = []
        for cell in row:
            txt = str(cell)
            bold = txt.startswith("**") and txt.endswith("**")
            txt = txt.strip("*")
            if i == 0 and header:
                out.append(Paragraph(txt, sth))
            elif bold:
                out.append(Paragraph(txt, ParagraphStyle("b", parent=st, fontName="Manrope-Bold")))
            else:
                out.append(Paragraph(txt, st))
        data.append(out)
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor(LINE)),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(LINE)),
    ]
    if header:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(SAND)),
                 ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor(INK_3))]
    if zebra:
        for r in range(1, len(data)):
            if r % 2 == 0:
                cmds.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#FBF8F1")))
    if highlight_col is not None:
        cmds.append(("BACKGROUND", (highlight_col, 0), (highlight_col, -1),
                     colors.HexColor("#F2FADB")))
    t.setStyle(TableStyle(cmds))
    return t


def callout(title, text, accent=LIME, bg=PAPER):
    inner = [[Paragraph(f'<b>{title}</b>', ParagraphStyle(
        "cot", fontName="Manrope-Bold", fontSize=9.4, leading=13.5,
        textColor=colors.HexColor(INK)))],
        [Paragraph(text, ParagraphStyle("cot2", fontName="Manrope", fontSize=9,
                                        leading=14, textColor=colors.HexColor(INK_3)))]]
    t = Table(inner, colWidths=[PAGE_W - 2 * MARGIN - 6])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg)),
        ("LINEBEFORE", (0, 0), (0, -1), 2.6, colors.HexColor(accent)),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def stat_row(items, width_total=None):
    """items: [(значение, подпись), ...] — плитки в один ряд."""
    width_total = width_total or (PAGE_W - 2 * MARGIN)
    w = width_total / len(items)
    cells = []
    for val, lbl in items:
        cells.append([Paragraph(val, ParagraphStyle(
            "sv", fontName="Manrope-ExtraBold", fontSize=17, leading=20,
            textColor=colors.HexColor(INK))),
            Paragraph(lbl, ParagraphStyle("sl", fontName="Manrope", fontSize=7.6,
                                          leading=10.5, textColor=colors.HexColor(MUTED)))])
    # каждая плитка — вложенная таблица, чтобы не ломать вёрстку подписями
    t = Table([[c for c in cells]], colWidths=[w] * len(items))
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(SAND)),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(LINE)),
        ("INNERGRID", (0, 0), (-1, -1), 0.7, colors.HexColor(LINE)),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    return t


# ------------------------------------------------------- шаблон документа
class Doc:
    def __init__(self, filename, title, subtitle=""):
        self.path = OUT / filename
        self.title = title
        self.subtitle = subtitle
        self.doc = BaseDocTemplate(
            str(self.path), pagesize=A4,
            leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=20 * mm,
            title=title, author=BRAND, subject=TAGLINE,
        )
        frame = Frame(MARGIN, 20 * mm, PAGE_W - 2 * MARGIN, PAGE_H - MARGIN - 20 * mm, id="main")
        self.doc.addPageTemplates([
            PageTemplate(id="cover", frames=[Frame(MARGIN, 20 * mm, PAGE_W - 2 * MARGIN,
                                                  PAGE_H - 2 * MARGIN, id="c")],
                         onPage=self._cover_bg),
            PageTemplate(id="body", frames=[frame], onPage=self._decor),
        ])
        self.story = []

    # фон обложки
    def _cover_bg(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(INK))
        canvas.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        # тонкая сетка-«дорога»
        canvas.setStrokeColor(colors.HexColor("#13362C"))
        canvas.setLineWidth(0.6)
        for i in range(1, 9):
            y = PAGE_H * i / 9
            canvas.line(0, y, PAGE_W, y)
        # лаймовый акцент справа сверху
        canvas.setFillColor(colors.HexColor(LIME))
        canvas.circle(PAGE_W - 18 * mm, PAGE_H - 20 * mm, 3.2 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor(LIME))
        canvas.rect(0, PAGE_H - 9 * mm, 46 * mm, 2.2 * mm, stroke=0, fill=1)
        canvas.restoreState()

    # колонтитулы
    def _decor(self, canvas, doc):
        canvas.saveState()
        # лайм-полоса сверху
        canvas.setFillColor(colors.HexColor(LIME))
        canvas.rect(0, PAGE_H - 5 * mm, PAGE_W, 2.4 * mm, stroke=0, fill=1)
        canvas.setFont("Manrope-Bold", 7.6)
        canvas.setFillColor(colors.HexColor(INK_3))
        canvas.drawString(MARGIN, PAGE_H - 12 * mm, BRAND.upper())
        canvas.setFont("Manrope", 7.6)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 12 * mm, self.title)
        canvas.setStrokeColor(colors.HexColor(LINE))
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN, PAGE_H - 14.5 * mm, PAGE_W - MARGIN, PAGE_H - 14.5 * mm)
        canvas.line(MARGIN, 16 * mm, PAGE_W - MARGIN, 16 * mm)
        canvas.drawString(MARGIN, 11.5 * mm, TAGLINE)
        canvas.drawRightString(PAGE_W - MARGIN, 11.5 * mm, str(doc.page))
        canvas.restoreState()

    def cover(self, kicker, title, lead, meta_lines):
        self.story.append(Spacer(1, 62 * mm))
        self.story.append(P(kicker, "cover_kicker"))
        self.story.append(P(title, "cover_title"))
        self.story.append(Spacer(1, 4 * mm))
        self.story.append(P(lead, "cover_lead"))
        self.story.append(Spacer(1, 30 * mm))
        for line in meta_lines:
            self.story.append(P(line, "cover_meta"))
        self.story.append(NextPageTemplate("body"))
        self.story.append(PageBreak())
        return self

    def body_start(self):
        """переключение на шаблон с колонтитулами"""
        return self

    def add(self, *flow):
        self.story.extend(flow)
        return self

    def h1(self, t):
        self.story.append(P(t, "h1"))
        return self

    def h2(self, t):
        self.story.append(P(t, "h2"))
        return self

    def h3(self, t):
        self.story.append(P(t, "h3"))
        return self

    def p(self, t, style="body"):
        self.story.append(P(t, style))
        return self

    def lead(self, t):
        self.story.append(Paragraph(t, ParagraphStyle(
            "ld", fontName="Manrope-Medium", fontSize=11, leading=17,
            textColor=colors.HexColor(INK_3), spaceAfter=12)))
        return self

    def ul(self, items):
        self.story.extend(bullets(items))
        self.story.append(Spacer(1, 3))
        return self

    def pagebreak(self):
        self.story.append(PageBreak())
        return self

    def save(self):
        self.doc.build(self.story)
        print("✓", self.path.relative_to(ROOT), f"({self.path.stat().st_size // 1024} КБ)")


# ---------------------------------------------------------------------------
# 01 — Анализ рынка
# ---------------------------------------------------------------------------
def doc_research():
    d = Doc("1-analiz-rynka.pdf", "Анализ рынка")
    d.cover(
        "АНАЛИЗ РЫНКА · ДЕКАБРЬ 2025",
        "Рынок попутных грузов:<br/>кто играет и где наше место",
        "Обзор 15 сервисов, пять моделей монетизации, сравнение по ключевым параметрам "
        "и обоснование выбранной модели для vobratku.ru.",
        ["vobratku.ru — сервис попутных и обратных грузов",
         "Документ 1 из 5 · подготовлен как основа продуктовых и финансовых решений"]
    )
    d.body_start()

    d.h1("1. Проблема, которую решает рынок")
    d.lead("Доля порожнего пробега грузовых автомобилей в России — около 35 %. "
           "На каждом третьем километре перевозчик теряет деньги: дизель, «Платон», "
           "амортизация и оплата водителя никуда не исчезают, просто не оплачены.")
    d.add(stat_row([("35,3 %", "порожний пробег грузовиков в РФ"),
                    ("~15 ₽/км", "только топливо на порожний километр"),
                    ("5 300 ₽", "сгорает в обратке на плече 700 км"),
                    ("0 ₽", "стоимость поиска попутного груза")]))
    d.add(Spacer(1, 5 * mm))
    d.p("Второй фактор — стоимость доступа. Профессиональные биржи рассчитаны на логиста, "
        "который весь день работает в системе, и стоят от 1 500 до 7 000 ₽ в месяц за доступ "
        "к контактам. Водитель-одиночка платить за это не готов.")
    d.p("Третий фактор — недоверие. Попутный рейс сводит незнакомых людей. Вопрос «а вдруг "
        "не заплатят» — главный барьер, из-за которого водители берут только знакомые грузы, "
        "а грузовладельцы не рассматривают попутные машины.")
    d.add(callout("Вывод для продукта",
                  "Побеждает не «самая большая база», а самый короткий путь от «машина "
                  "освободилась» до «груз на борту» при снятом риске неоплаты."))

    d.h2("2. Карта конкурентов: крупный сегмент")
    d.add(table([
        ["Сервис", "Позиционирование", "Монетизация", "Слабое место"],
        ["АТИ.SU", "Крупнейшая биржа РФ/СНГ, 150–350 тыс. грузов в день",
         "Подписка: «Перевозчик» ~3 990 ₽/30 дн., «Грузовладелец» ~6 990 ₽/30 дн.",
         "Высокий порог входа, перегруженный интерфейс"],
        ["Перевозка24", "Биржа с 2007 г. + аренда спецтехники, 1 100+ городов",
         "Заказчикам бесплатно; перевозчикам от 980 ₽/мес", "Нет ЭДО и TMS-интеграций"],
        ["Roolz", "Международная B2B, публичная + приватная биржа",
         "0 / 990 / 1 990 / 4 950 ₽/мес, Enterprise", "Лимиты контактов на бесплатном"],
        ["Monopoly.Online", "Экосистема вокруг рейса: оплата, страховка, топливо",
         "Без абонплаты; ускоренная оплата до 90 % с комиссией", "Сложная воронка, фокус на корпоративных"],
    ], widths=[26 * mm, 46 * mm, 55 * mm, 43 * mm]))

    d.add(Spacer(1, 4 * mm))
    d.h2("3. Карта конкурентов: средние и нишевые площадки")
    d.add(table([
        ["Сервис", "Модель", "Что взять себе", "Чего избегать"],
        ["Везёт Всем", "Бесплатный базовый, PRO от 490 ₽/мес, аукцион",
         "Низкий порог, акцент на обратку, уведомления", "«Экономия до 72 %» подрывает доверие"],
        ["PapaCargo", "Полностью бесплатно, чат, карта", "Простота и бесплатность", "Нет модели дохода — нет ресурса на антифрод"],
        ["Грузы 2082", "Размещение без регистрации", "Минимальный вход", "Слабая верификация заявок"],
        ["CMR24", "Бесплатное размещение, международка", "Старт с международных направлений", "Малая база внутри РФ"],
        ["Ингруз, GT-2, Автодиспетчер", "Частично бесплатный доступ", "Фильтры по кузову, уведомления", "Перегруженные интерфейсы"],
    ], widths=[32 * mm, 46 * mm, 46 * mm, 46 * mm]))

    d.add(Spacer(1, 3 * mm))
    d.add(callout("Смежная, но главная угроза — Telegram-чаты направлений",
                  "«Грузы Москва—Смоленск» и подобные сообщества — бесплатный, живой "
                  "и очень быстрый конкурент за внимание водителя. Это одновременно наш "
                  "ключевой канал привлечения и ключевой конкурент."))

    d.h2("4. Пять моделей монетизации")
    d.add(table([
        ["Модель", "Кто платит", "Плюсы", "Минусы", "Кто так делает"],
        ["Подписка за доступ", "Перевозчик", "Предсказуемая выручка", "Отталкивает мелких, уход в чаты", "АТИ, Roolz, Перевозка24"],
        ["Комиссия с рейса", "Обе стороны", "Совпадает с выгодой", "«Посредник», легко обходится", "Отдельные агрегаторы"],
        ["Freemium по частоте", "Активные перевозчики", "Бесплатный вход + понятный апгрейд", "Нужен большой трафик", "Roolz, Везёт Всем"],
        ["Сервисы вокруг рейса", "По факту сделки", "Растёт с GMV, повышает доверие", "Нужны лицензии и партнёры", "Monopoly.Online"],
        ["Реклама и продвижение", "Грузовладелец", "Просто", "Портит релевантность выдачи", "Перевозка24"],
    ], widths=[30 * mm, 24 * mm, 36 * mm, 38 * mm, 42 * mm], font_size=7.9))

    d.pagebreak()
    d.h1("5. Что выбираем и почему")
    d.p("Мы собираем два источника дохода, которые не мешают бесплатности входа:")
    d.ul(["<b>Взнос 1% с успешной сделки</b>. Вход бесплатный: поиск, размещение, контакты "
          "и уведомления без лимитов. После закрытого рейса — 1% от фрахта добровольно, "
          "без автоматического удержания.",
          "<b>Гарантия оплаты</b>, 1,5 % от фрахта. Это не только выручка, но и главный "
          "инструмент доверия, который увеличивает долю закрытых попутных рейсов — "
          "нашу ключевую метрику."])
    d.p("Дополнительно: страхование груза от 420 ₽ за рейс через партнёра-страховщика "
        "и умеренное продвижение заявок.")
    d.add(callout("Чего сознательно не делаем",
                  "Комиссию с фрахта — разрушает позиционирование «без посредников». "
                  "Платный доступ к базе — убивает бесплатный вход. Продажу контактов "
                  "поштучно — превращает сервис в лидогенератор с плохим качеством.",
                  accent=AMBER, bg="#FDF6EC"))

    d.h2("6. Где мы объективно слабее и как это закрываем")
    d.add(table([
        ["Слабость новичка", "Реальность", "Что делаем"],
        ["Нет базы заявок", "Ликвидность — главная проблема маркетплейса",
         "Стартуем на 4–6 магистральных коридорах, первые рейсы закрываем вручную"],
        ["Нет доверия бренда", "Водители осторожны с новыми сервисами",
         "Бесплатный вход, гарантия оплаты, прозрачные правила, поддержка в мессенджере"],
        ["Нет сети", "Telegram-чаты уже работают и бесплатны",
         "Не воевать с чатами: публиковать заявки со ссылкой и переводить в сервис"],
        ["Нет денег на маркетинг", "CAC в логистике высокий",
         "Рост через водительские каналы, сарафан и партнёрства с автопарками"],
    ], widths=[38 * mm, 50 * mm, 82 * mm]))

    d.h2("7. Позиционирование")
    d.add(callout("Обещание бренда",
                  "vobratku.ru — сервис попутных и обратных грузов для тех, кто едет. "
                  "Бесплатно искать и размещать, оплата под защитой, без комиссии с рейса."))
    d.add(Spacer(1, 3 * mm))
    d.p("Три обещания, которые должны читаться на первом экране:")
    d.ul(["<b>Бесплатно навсегда</b> — без триала и «14 дней».", 
          "<b>Обратка в центре</b> — маршрут машины, крюк, цена за километр.",
          "<b>Оплата под защитой</b> — 1,5 % по желанию, без подписки."])
    d.p("Отличие от АТИ: не «все грузы России», а «груз на твоё обратное плечо». "
        "Отличие от Telegram-чатов: структурированные карточки, проверка контрагента "
        "и защита оплаты.")

    d.h2("8. Риски и ответы на них")
    d.add(table([
        ["Риск", "Оценка", "Ответ"],
        ["«Холодный старт»: нет грузов, нет перевозчиков", "Высокий",
         "Фокус на узких коридорах, ручной подбор первых рейсов, партнёрства с автопарками"],
        ["Обход платформы (уход в WhatsApp)", "Высокий",
         "Ценность не в контакте, а в гарантии оплаты, истории и повторных сделках"],
        ["Мошенничество и «серые» заявки", "Средний", "Проверка ИНН, модерация, ограничение первого контакта"],
        ["Демпинг и бесплатные площадки", "Средний", "Не конкурировать ценой доступа, а сервисом и доверием"],
        ["Регуляторика по расчётам", "Средний", "Гарантия через номинальный счёт банка-партнёра, юридическая экспертиза"],
    ], widths=[52 * mm, 20 * mm, 98 * mm]))

    d.h2("9. Источники")
    d.add(P("Оценка порожнего пробега 35,3 % — данные Института логистики и управления цепями "
            "поставок, широко цитируются в отраслевых публикациях (bsens.ru, rosacademtrans.ru). "
            "Тарифы и описания АТИ.SU, Перевозка24, Roolz, Monopoly.Online, Везёт Всем, "
            "PapaCargo — публичные страницы сервисов и обзоры рынка (klerk.ru, vc.ru, dtf.ru, "
            "110km.ru, roolz.net). Данные по парку и пробегу — Росстат и ГИБДД через "
            "отраслевые обзоры. Цифры тарифов ориентировочные на декабрь 2025 и могут "
            "меняться у провайдеров; модель считает от них с запасом.", "small"))
    d.save()


# ---------------------------------------------------------------------------
# 02 — Концепция
# ---------------------------------------------------------------------------
def doc_concept():
    d = Doc("2-koncepciya.pdf", "Концепция сайта")
    d.cover("КОНЦЕПЦИЯ · ПРОДУКТ",
            "Концепция сайта:<br/>аудитория, структура, язык",
            "Задача сайта, барьеры каждой аудитории, визуальный язык и карта экранов "
            "главной страницы.",
            ["vobratku.ru — сервис попутных и обратных грузов",
             "Документ 2 из 5 · основа для вёрстки и последующей правки в Тильде"])
    d.body_start()

    d.h1("1. Задача сайта")
    d.p("Не рассказать «мы такой классный сервис», а за 40 секунд объяснить две вещи "
        "разным людям:")
    d.ul(["<b>перевозчику:</b> здесь можно загрузить обратку бесплатно, без подписки;",
          "<b>грузовладельцу:</b> здесь машина уже едет в твою сторону, дешевле отдельного рейса."])
    d.p("Сайт — лендинг-система на шесть страниц. Главная продаёт идею, внутренние страницы "
        "снимают возражения конкретной роли.")

    d.h2("2. Аудитория и барьеры")
    d.add(table([
        ["Роль", "Что хочет", "Чего боится", "Что должно быть на странице"],
        ["Водитель-одиночка / ИП", "Не ехать пустым, быстро с телефона",
         "«Опять платить за подписку», «не заплатят»", "Бесплатность, Telegram-бот, гарантия оплаты"],
        ["Автопарк / экспедитор", "Загрузить парк, отчётность", "Что сервис «игрушечный», нет API",
         "Пакетный подбор, экспорт, менеджер"],
        ["Грузовладелец (малый бизнес)", "Отправить 2–5 паллет дешевле",
         "Что груз потеряется или опоздает", "Критерии выгоды, проверка, гарантия"],
        ["Логист-скептик", "Понять, чем это лучше АТИ", "«Ещё одна биржа с пустой базой»",
         "Честное сравнение, узкий фокус, правила"],
    ], widths=[34 * mm, 38 * mm, 44 * mm, 54 * mm]))

    d.h2("3. Визуальный язык")
    d.p("Позиция — «дорога и надёжность», а не «стартап в фиолетовом градиенте». "
        "Сознательно уходим от типичного для логистики красно-синего.")
    d.ul(["<b>Палитра:</b> глубокий лесной зелёный #0A1F19 (доверие, ночь, дорога), "
          "лайм #C9F24E (движение, акцент, кнопки), песочный #F3EEE3 (дорога, тепло), "
          "бумажный #FFFDF7. Акцент занимает не более 10 % площади.",
          "<b>Типографика:</b> Manrope 700–800 в заголовках, плотный трекинг. "
          "Заголовки короткие и разговорные: «Фура едет обратно не пустой».",
          "<b>Фотография:</b> реальная дорога, кабина, склад — не стоковые рукопожатия. "
          "Обработка тёмная, тёплая, «рассвет на трассе».",
          "<b>Графика:</b> карточка рейса с пунктиром маршрута, цена за километр, бейджи. "
          "Интерфейс как доказательство продукта, а не как иллюстрация."])
    d.add(Spacer(1, 3 * mm))
    d.add(table([
        ["Цвет", "Код", "Где используется"],
        ["Лесной зелёный", "#0A1F19", "Заголовки, тёмные секции, текст"],
        ["Лайм", "#C9F24E", "Кнопки, акценты, иконки, подчёркивания"],
        ["Песочный", "#F3EEE3", "Фон чередующихся секций"],
        ["Бумажный", "#FFFDF7", "Основной фон, карточки"],
        ["Приглушённый серый", "#66756E", "Второстепенный текст"],
    ], widths=[45 * mm, 30 * mm, 95 * mm]))

    d.pagebreak()
    d.h1("4. Структура сайта")
    d.add(table([
        ["Страница", "Задача"],
        ["index.html", "Оффер → проблема → отличие → как работает → экономика → сравнение → тарифы → доверие → FAQ → CTA"],
        ["kak-rabotaet.html", "Два сценария пошагово + «один вечер одной машины»"],
        ["perevozchikam.html", "Выгоды для водителя, Telegram-бот, цены, вопросы перевозчика"],
        ["gruzovladelcam.html", "Когда попутно выгодно, сравнение стоимости, безопасность"],
        ["tarify.html", "Тарифы, что входит, почему такая модель, оплата и возвраты"],
        ["garantiya.html", "Устройство гарантии оплаты, условия, что покрывает"],
    ], widths=[42 * mm, 128 * mm]))

    d.h2("5. Главная: карта экранов")
    screens = [
        ("1. Hero", "«Фура едет обратно не пустой», два CTA (найти груз / отправить груз), "
                    "справа фото трассы и плавающая карточка рейса как доказательство продукта."),
        ("2. Проблема", "Тёмный экран с четырьмя цифрами: 35,3 % порожняка, 15 ₽/км топлива, "
                        "5 300 ₽ на обратке 700 км, 0 ₽ за поиск. Здесь формируется «зачем»."),
        ("3. Отличие", "Три карточки: обратное плечо, радиус отклонения, оплата под защитой. "
                       "Прямой ответ на возражение «чем вы лучше биржи»."),
        ("4. Как работает", "Две колонки — перевозчик (тёмная) и грузовладелец (светлая), "
                            "по три шага в каждой."),
        ("5. Лента рейсов", "Три живые карточки: крюк, цена за км, свободный объём. "
                            "Показывает продукт, а не описывает его."),
        ("6. Экономика рейса", "Таблица «порожняком против попутного груза»: −18 600 ₽ "
                              "против +13 400 ₽. Самый убедительный экран сайта."),
        ("7. Сравнение", "Честная таблица с крупными биржами: уступаем в базе, "
                         "выигрываем в цене входа и фокусе."),
        ("8. Доверие", "Проверка ИНН, проверка машины, история рейсов, разбор споров."),
        ("9. Тарифы", "Три плана, средний выделен."),
        ("10. Отзывы", "Цитаты из интервью — помечены как интервью, а не «клиенты»."),
        ("11. FAQ", "Раскрывающиеся пункты на нативном <details> — работают без JavaScript."),
        ("12. CTA", "Форма раннего доступа."),
        ("13. Футер", "Навигация, контакты, юридические ссылки, дисклеймер."),
    ]
    for name, text in screens:
        d.add(KeepTogether([P(f"<b>{name}</b>", "body"), P(text, "small")]))
        d.add(Spacer(1, 2.5 * mm))

    d.h2("6. Копирайт: принципы")
    d.ul(["Говорим языком водителя: «обратка», «порожняком», «крюк», «Платон», «паллеты». "
          "Не «логистические решения» и не «оптимизация цепочек поставок».",
          "Каждое обещание — с конкретикой. Не «выгодно», а «1 240 ₽/км». Не «безопасно», "
          "а «1,5 % от фрахта, деньги на счёте до выгрузки».",
          "Честность как приём: прямо говорим, когда попутный вариант не подходит. "
          "Это повышает доверие и снижает возвраты.",
          "Никаких «до 72 % экономии» и непроверяемых цифр в интерфейсе; числа "
          "в примерах помечены как иллюстративные."])

    d.h2("7. Как это переносится в Тильду")
    d.p("Сайт собран так, чтобы импорт был не «перерисовкой», а переносом:")
    d.ul(["CSS не зависит от JavaScript; раскрывающиеся вопросы — нативный тег details;",
          "все стили в одном файле и при сборке инлайнятся в каждый фрагмент;",
          "каждая секция страницы — самодостаточный HTML-блок с якорями;",
          "в версии для Тильды картинки встроены в base64."])
    d.add(Spacer(1, 2 * mm))
    d.p("Порядок: страница → Zero Block → меню (три точки) → «Импорт из HTML» → вставить "
        "фрагмент → «Уменьшить вложенность групп» → «Добавить как новую группу». "
        "Повторить по секциям сверху вниз.")

    d.h2("8. Что доработать руками после импорта")
    d.ul(["Подключить шрифт Manrope в настройках сайта.",
          "Загрузить изображения в файлы Тильды и подменить в блоках.",
          "Заменить форму на блок формы Тильды и подключить приём заявок.",
          "Ссылки на юридические документы — на реальные страницы.",
          "Подключить метрику и цели на кнопки.",
          "Перенести title и description в настройки страниц."])
    d.save()


# ---------------------------------------------------------------------------
# 03 — Финмодель
# ---------------------------------------------------------------------------
def read_report():
    text = (ROOT / "finmodel" / "report.md").read_text(encoding="utf-8")
    return text


def md_table_rows(lines):
    rows = []
    for ln in lines:
        if ln.strip().startswith("|") and not re.match(r"^\|[\s\-\|:]+\|$", ln.strip()):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows.append(cells)
    return rows


def doc_finmodel():
    d = Doc("3-finmodel.pdf", "Финансовая модель")
    d.cover("ФИНАНСЫ · БАЗОВЫЙ СЦЕНАРИЙ",
            "Финансовая модель:<br/>бесплатно + 1% со сделки",
            "Модель «бесплатно навсегда + взнос 1% с успешной сделки». Помесячно на 36 месяцев, "
            "три сценария, точка безубыточности и разбор чувствительности.",
            ["vobratku.ru — сервис попутных и обратных грузов",
             "Документ 3 из 5 · пересчёт: python3 finmodel/model.py"])
    d.body_start()

    rows = list(csv.DictReader(open(ROOT / "finmodel" / "model.csv", encoding="utf-8-sig")))
    be = next((i + 1 for i, r in enumerate(rows) if float(r["ebitda"]) > 0), None)
    cum, low = 0, 0
    for r in rows:
        cum += float(r["ebitda"])
        low = min(low, cum)
    peak = min(float(r["ebitda"]) for r in rows)
    total_rev = sum(float(r["revenue"]) for r in rows)
    total_gmv = sum(float(r["gmv"]) for r in rows)
    last = rows[-1]

    def rub(v):
        return f"{v:,.0f}".replace(",", " ") + " ₽"

    d.h1("1. Итоги базового сценария")
    d.add(stat_row([(f"{be}-й мес.", "выход на EBITDA > 0"),
                    (f"{abs(low) / 1e6:.1f} млн ₽", "нужно финансирование"),
                    (f"{total_rev / 1e6:.0f} млн ₽", "выручка за 36 месяцев"),
                    (f"{float(last['ebitda']) / float(last['revenue']) * 100:.0f} %",
                     "EBITDA margin 3-го года")]))
    d.add(Spacer(1, 5 * mm))
    d.p("Модель помесячная, в рублях, на 36 месяцев. Допущения вынесены в класс Config "
        "в файле model.py — любой параметр можно изменить и пересчитать одной командой. "
        "Ликвидность площадки растёт постепенно: в первый месяц через сервис закрывается "
        "лишь малая доля потенциальных рейсов, к 22-му месяцу — целевая.")
    d.add(table([
        ["Показатель", "Значение"],
        ["Выход на EBITDA > 0", f"{be}-й месяц ({rows[be - 1]['month']})"],
        ["Накопленная потребность в финансировании", rub(-low)],
        ["Пиковый месячный убыток", rub(peak)],
        ["Выручка за 36 месяцев", rub(total_rev)],
        ["GMV (объём фрахтов) за 36 месяцев", rub(total_gmv)],
        ["MAU перевозчиков на конец 3-го года", f"{int(float(last['mau'])):,}".replace(",", " ")],
        ["Подписчиков PRO (факультативно) на конец 3-го года", f"{int(float(last['paid'])):,}".replace(",", " ")],
        ["Доля добровольных взносов на 3-й год", f"{float(last['voluntary_rev']) / float(last['revenue']) * 100:.0f} %"],
        ["Отклик на взнос 1% к 3-му году", f"{last['voluntary_attach']} %"],
    ], widths=[95 * mm, 75 * mm]))

    d.h2("2. По годам")
    years = {}
    for r in rows:
        y = r["month"][:4]
        a = years.setdefault(y, dict(rev=0, cost=0, eb=0, gmv=0))
        a["rev"] += float(r["revenue"])
        a["cost"] += float(r["cost_total"])
        a["eb"] += float(r["ebitda"])
        a["gmv"] += float(r["gmv"])
        a["mau"] = r["mau"]
        a["paid"] = r["paid"]
        a["margin"] = a["eb"] / a["rev"] * 100 if a["rev"] else 0
    d.add(table([["Год", "MAU", "PRO", "GMV", "Выручка", "Расходы", "EBITDA", "Margin"]] +
                [[y, f"{int(float(a['mau'])):,}".replace(",", " "),
                  f"{int(float(a['paid'])):,}".replace(",", " "),
                  f"{a['gmv'] / 1e6:.0f} млн", f"{a['rev'] / 1e6:.0f} млн",
                  f"{a['cost'] / 1e6:.0f} млн", f"{a['eb'] / 1e6:.0f} млн",
                  f"{a['margin']:.0f} %"] for y, a in years.items()],
                widths=[14 * mm, 20 * mm, 22 * mm, 26 * mm, 26 * mm, 26 * mm, 24 * mm, 18 * mm],
                font_size=8.2))

    d.h2("3. Три сценария")
    rep = read_report()
    scen_block = rep.split("## Три сценария")[1].split("##")[0]
    srows = [["Сценарий", "Нужно финансирование, ₽", "EBITDA > 0", "Выручка 3-го года, ₽",
              "PRO, конец 3-го года", "EBITDA margin"]] + \
            md_table_rows(scen_block.strip().splitlines()[1:])
    d.add(table(srows, widths=[36 * mm, 34 * mm, 26 * mm, 32 * mm, 26 * mm, 22 * mm],
                font_size=7.8))
    d.p("Пессимистичный сценарий показывает главный риск: если конверсия в платящих "
        "остаётся низкой, а команда не оптимизируется, проект не выходит на "
        "безубыточность за три года и требует почти 80 млн ₽. Поэтому первые "
        "двенадцать месяцев команда должна уметь работать в минимальном составе.",
        "small")

    d.h1("4. Структура выручки")
    d.p("К третьему году добровольные взносы дают около 45 % выручки, гарантия оплаты и "
        "страхование — ещё около 46 %, PRO-набор для автопарков — менее 10 %. Это принципиально: "
        "модель не зависит от подписки, но и не висит на одной доброй воле — половину дохода "
        "приносят сервисы, которые покупают по факту сделки.")
    yr_rev = []
    for y, a in years.items():
        sub = sum(float(r["sub_rev"]) for r in rows if r["month"].startswith(y))
        gr = sum(float(r["guarantee_rev"]) for r in rows if r["month"].startswith(y))
        ins = sum(float(r["insurance_rev"]) for r in rows if r["month"].startswith(y))
        bo = sum(float(r["boost_rev"]) for r in rows if r["month"].startswith(y))
        tot = sub + gr + ins + bo
        vol = sum(float(r["voluntary_rev"]) for r in rows if r["month"].startswith(y))
        yr_rev.append([y, f"{vol / tot * 100:.0f} %", f"{gr / tot * 100:.0f} %",
                       f"{ins / tot * 100:.0f} %", f"{bo / tot * 100:.0f} %"])
    d.add(table([["Год", "Подписки", "Гарантия оплаты", "Страхование", "Продвижение"]] + yr_rev,
                widths=[22 * mm, 33 * mm, 40 * mm, 38 * mm, 37 * mm]))

    d.h2("5. Помесячная динамика (ключевые месяцы)")
    picks = [r for r in rows if r["month"] in (
        "2026-01", "2026-03", "2026-06", "2026-09", "2026-12",
        "2027-06", "2027-12", "2028-06", "2028-12")]
    d.add(table([["Месяц", "MAU", "PRO", "Взнос 1%", "Выручка", "Расходы", "EBITDA", "Margin"]] +
                [[r["month"], f"{int(float(r['mau'])):,}".replace(",", " "),
                  f"{int(float(r['paid'])):,}".replace(",", " "),
                  f"{float(r['voluntary_rev']) / 1e3:.0f} тыс.",
                  f"{float(r['revenue']) / 1e3:.0f} тыс.",
                  f"{float(r['cost_total']) / 1e3:.0f} тыс.",
                  f"{float(r['ebitda']) / 1e3:.0f} тыс.",
                  f"{float(r['ebitda_margin']):.0f} %"] for r in picks],
                widths=[20 * mm, 18 * mm, 16 * mm, 24 * mm, 24 * mm, 24 * mm, 22 * mm, 16 * mm],
                font_size=8.2))

    d.h2("6. Чувствительность: что реально двигает модель")
    d.add(table([
        ["Допущение", "Пессим.", "База", "Оптим.", "Комментарий"],
        ["Отклик на взнос 1%", "12 %", "32 %", "46 %",
         "Главный параметр. Ниже 12 % сервис живёт только на гарантии и страховании"],
        ["Сделок на активного перевозчика в месяц", "1,8", "3,1", "4,2",
         "Ограничено физикой: 1–2 рейса в неделю плюс попутные загрузки"],
        ["Доля сделок с гарантией оплаты", "7 %", "14 %", "22 %",
         "Растёт по мере того, как сервис становится платёжным контуром"],
        ["CAC перевозчика", "1 200 ₽", "620 ₽", "300 ₽",
         "Дешевле всего через водительские Telegram-каналы и сарафан"],
        ["Отклик на взнос 1%", "12 %", "32 %", "46 %",
         "Главный параметр: доля тех, кто реально переводит после рейса"],
    ], widths=[46 * mm, 18 * mm, 20 * mm, 20 * mm, 66 * mm], font_size=7.8))

    d.add(Spacer(1, 3 * mm))
    d.add(callout("Главный вывод",
                  "Модель «бесплатно + 1% с удачной сделки» работает, но держится на одном "
                  "числе — доле тех, кто действительно переводит. При отклике около 30 % "
                  "взносы дают почти половину выручки, остальное приносят гарантия оплаты и "
                  "страхование. Подписка осталась только как PRO для автопарков — на случай, "
                  "если отклик окажется ниже 15 %. Проверять это надо в бете на 200–300 "
                  "водителях: показывать экран взноса после выгрузки и считать долю переводов."))
    d.save()


# ---------------------------------------------------------------------------
# 04 — Сайт целиком
# ---------------------------------------------------------------------------
PAGES = [("index.html", "Главная"), ("kak-rabotaet.html", "Как это работает"),
         ("perevozchikam.html", "Перевозчикам"), ("gruzovladelcam.html", "Грузовладельцам"),
         ("tarify.html", "Тарифы"), ("garantiya.html", "Гарантия оплаты")]


def strip_tags(fragment, keep_bold=True):
    t = re.sub(r"<svg.*?</svg>", "", fragment, flags=re.S)
    t = re.sub(r"<br\s*/?>", " ", t)
    t = re.sub(r"<[^>]+>", "", t) if not keep_bold else t
    if keep_bold:
        t = re.sub(r"<(?!/?b>)[^>]+>", "", t)
        t = re.sub(r"</b>(?=[^\s<.,:;!?])", "</b> ", t)
    t = re.sub(r"[ \t\n]+", " ", t)
    return t.strip()


def section_flowables(chunk, on_heading):
    """Последовательно разбирает фрагмент и возвращает flowables в исходном порядке."""
    out = []
    pattern = re.compile(
        r"<h1[^>]*>(.*?)</h1>|<h2[^>]*>(.*?)</h2>|<h3[^>]*>(.*?)</h3>|<h4[^>]*>(.*?)</h4>"
        r"|<table.*?</table>|<ul[^>]*>.*?</ul>|<p[^>]*>(.*?)</p>", re.S)
    for m in pattern.finditer(chunk):
        g = m.groups()
        if g[0] or g[1] or g[2] or g[3]:
            lvl = next(i for i in range(4) if g[i])
            text = strip_tags(g[lvl]).strip()
            if not text:
                continue
            if lvl == 0:
                style, size, before = "h2", 15.0, 8
            elif lvl == 1:
                style, size, before = "h2", 11.2, 9
            else:
                style, size, before = "h3", 9.8, 6
            out.append(Paragraph(text, ParagraphStyle(
                f"ps{lvl}", parent=S[style], fontName="Manrope-Bold",
                fontSize=size, leading=size * 1.28,
                spaceBefore=before, spaceAfter=2.5)))
        elif m.group(0).startswith("<table"):
            rows = []
            for tr in re.findall(r"<tr.*?</tr>", m.group(0), flags=re.S):
                cells = [strip_tags(c).replace("<b>", "").replace("</b>", "").strip()
                         for c in re.findall(r"<t[hd].*?</t[hd]>", tr, flags=re.S)]
                if cells:
                    rows.append(cells)
            if len(rows) >= 2:
                ncol = max(len(r) for r in rows)
                rows = [r + [""] * (ncol - len(r)) for r in rows]
                try:
                    out.append(table(rows, widths=[(PAGE_W - 2 * MARGIN) / ncol] * ncol,
                                     font_size=7.3))
                    out.append(Spacer(1, 3 * mm))
                except Exception:
                    pass
        elif m.group(0).startswith("<ul"):
            for li in re.findall(r"<li[^>]*>(.*?)</li>", m.group(0), flags=re.S):
                txt = strip_tags(li).strip()
                if txt:
                    out.append(Paragraph(txt, ParagraphStyle(
                        "li3", parent=S["li"], fontSize=8.7, leading=13,
                        spaceAfter=2.2), bulletText="•"))
            out.append(Spacer(1, 2 * mm))
        else:
            txt = strip_tags(g[4]).strip()
            if txt:
                out.append(Paragraph(txt, ParagraphStyle(
                    "p3", parent=S["body"], fontSize=8.8, leading=13.2, spaceAfter=4.5)))
    return out


def doc_site():
    d = Doc("4-sajt.pdf", "Сайт целиком")
    d.cover("САЙТ · 6 СТРАНИЦ",
            "Сайт vobratku.ru:<br/>все страницы целиком",
            "Тексты и структура всех шести страниц в читаемом виде — для вычитки, "
            "согласования и правок. Живая версия с дизайном — в папке site/public.",
            ["vobratku.ru — сервис попутных и обратных грузов",
             "Документ 4 из 5 · текстовая версия, вёрстка в отдельных файлах"])
    d.body_start()

    for i, (fname, title) in enumerate(PAGES):
        src = (ROOT / "site" / "content" / fname).read_text(encoding="utf-8")
        d.h1(f"{i + 1}. {title}")
        sections = re.split(r"<!--@section\s+([^>]+?)-->", src)
        if sections[0].strip():
            d.add(*section_flowables(sections[0], None))
        for j in range(1, len(sections), 2):
            d.story.append(Paragraph(sections[j].strip().upper(),
                                     ParagraphStyle("secl", fontName="Manrope-Bold",
                                                    fontSize=7.2, leading=10,
                                                    textColor=colors.HexColor(LIME_DARK),
                                                    spaceBefore=9, spaceAfter=3)))
            d.add(*section_flowables(sections[j + 1], None))
        if i < len(PAGES) - 1:
            d.pagebreak()

    # страница с изображениями
    d.pagebreak()
    d.h1("Визуальные материалы")
    d.p("Изображения подготовлены для сайта. В макете они используются в первом экране "
        "и на страницах ролей; файлы лежат в site/assets/img.")
    img_row = []
    for fname, cap in (("hero-highway.jpg", "hero-highway.jpg — первый экран"),
                       ("driver-cab.jpg", "driver-cab.jpg — страница перевозчикам"),
                       ("warehouse.jpg", "warehouse.jpg — страница грузовладельцам")):
        path = ROOT / "site" / "assets" / "img" / fname
        if path.exists():
            img_row.append(Image(str(path), width=52 * mm, height=35 * mm))
    if img_row:
        t = Table([img_row], colWidths=[57 * mm] * len(img_row))
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 2),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 2)]))
        d.add(t)
        d.add(Spacer(1, 2 * mm))
        d.add(P("Слева направо: трасса на рассвете, водитель в кабине, погрузка на складе.", "small"))
    d.save()


def _docx_section_detail(self, name, chunk):
    pass


def _section(self, name, chunk):
    # заголовок секции
    if name:
        self.story.append(Paragraph(f'<font color="{LIME_DARK}">■</font> {name.upper()}',
                                    ParagraphStyle("sec", fontName="Manrope-Bold", fontSize=7.4,
                                                   leading=10, textColor=colors.HexColor(MUTED),
                                                   spaceBefore=8, spaceAfter=4)))
    # явные заголовки
    for tag, style in (("h1", "h1"), ("h2", "h2"), ("h3", "h3"), ("h4", "h3")):
        for m in re.finditer(rf"<{tag}[^>]*>(.*?)</{tag}>", chunk, flags=re.S):
            text = strip_tags(m.group(1)).strip()
            if not text:
                continue
            s = ParagraphStyle(f"{style}x", parent=S[style], fontSize=S[style].fontSize * 0.92,
                               leading=S[style].leading * 0.92, spaceBefore=6, spaceAfter=3)
            self.story.append(Paragraph(text, s))
    # таблицы
    for m in re.finditer(r"<table.*?</table>", chunk, flags=re.S):
        rows = []
        for tr in re.findall(r"<tr.*?</tr>", m.group(0), flags=re.S)[:7]:
            cells = [strip_tags(c).strip() for c in re.findall(r"<t[hd].*?</t[hd]>", tr, flags=re.S)]
            if cells:
                rows.append(cells)
        if len(rows) >= 2:
            ncol = max(len(r) for r in rows)
            rows = [r + [""] * (ncol - len(r)) for r in rows]
            try:
                self.story.append(table(rows, widths=[(PAGE_W - 2 * MARGIN) / ncol] * ncol,
                                        font_size=7.4))
                self.story.append(Spacer(1, 3 * mm))
            except Exception:
                pass
    # списки
    for m in re.finditer(r"<ul[^>]*>(.*?)</ul>", chunk, flags=re.S):
        items = [strip_tags(li).strip() for li in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), flags=re.S)]
        for it in items:
            if it:
                self.story.append(Paragraph(it, ParagraphStyle(
                    "li2", parent=S["li"], fontSize=8.8, leading=13, spaceAfter=2), bulletText="•"))
        self.story.append(Spacer(1, 2 * mm))
    # параграфы
    chunks = re.split(r"(<table.*?</table>|<ul[^>]*>.*?</ul>|<h[1-4][^>]*>.*?</h[1-4]>)", chunk, flags=re.S)
    for c in chunks:
        if not c or c.lstrip().startswith(("<table", "<ul", "<h1", "<h2", "<h3", "<h4")):
            continue
        for para in re.findall(r"<p[^>]*>(.*?)</p>", c, flags=re.S):
            txt = strip_tags(para).strip()
            if txt:
                self.story.append(Paragraph(txt, ParagraphStyle(
                    "p2", parent=S["body"], fontSize=8.8, leading=13.2, spaceAfter=4)))


Doc._section = _section


# ---------------------------------------------------------------------------
# 05 — Инструкция по Тильде
# ---------------------------------------------------------------------------
def doc_tilda():
    d = Doc("5-tilda.pdf", "Импорт в Тильду")
    d.cover("ПЕРЕНОС · ТИЛЬДА",
            "Как перенести сайт<br/>в Тильду: пошагово",
            "Что умеет импорт Zero Block, чего он не умеет, и точный порядок действий "
            "по каждой из 41 секции.",
            ["vobratku.ru — сервис попутных и обратных грузов",
             "Документ 5 из 5 · инструкция для владельца сайта"])
    d.body_start()

    d.h1("1. Коротко: что реально возможно")
    d.p("Zero Block в Тильде умеет импортировать HTML и превращать его в редактируемые "
        "элементы (текст, изображения, кнопки, группы). Это не «загрузка готового сайта», "
        "а импорт дизайна по секциям — зато после импорта всё правится мышкой.")
    d.add(table([
        ["Ограничение Тильды", "Как решено в нашем проекте"],
        ["CSS должен быть внутри HTML-файла, отдельный CSS не подключается",
         "Все стили при сборке инлайнятся в каждый фрагмент и в каждую целую страницу"],
        ["JavaScript не импортируется",
         "В проекте нет ни одной зависимости от JS: FAQ свёрнут на нативном details"],
        ["Ограничение на вложенность групп",
         "На каждом шаге включаем опцию «Уменьшить вложенность групп»"],
        ["Изображения из внешних файлов не подтягиваются",
         "В версии для Тильды картинки встроены в base64; плюс есть отдельная папка img"],
        ["Шрифт должен совпадать с проектом",
         "Manrope нужно подключить в настройках сайта до импорта"],
    ], widths=[70 * mm, 100 * mm]))

    d.h2("2. Подготовка (10 минут, один раз)")
    d.ul(["Создайте новый проект в Тильде и пустую страницу.",
          "Настройки сайта → Шрифты → подключите Manrope (начертания 400, 500, 600, 700, 800).",
          "Загрузите три изображения из папки img в файлы Тильды: hero-highway.jpg, "
          "driver-cab.jpg, warehouse.jpg.",
          "Откройте файл tilda-import/index.html в браузере — это ваш рабочий инструмент: "
          "по каждой секции есть кнопка «Скопировать HTML»."])

    d.h2("3. Импорт одной секции (повторить 41 раз)")
    steps = [
        ("Шаг 1", "На странице в Тильде нажмите «Добавить блок» → Zero Block (внизу библиотеки)."),
        ("Шаг 2", "В меню блока (три точки в правом верхнем углу) выберите «Импорт из HTML»."),
        ("Шаг 3", "Вставьте скопированный HTML в поле или загрузите файл, нажмите «Подготовить к импорту»."),
        ("Шаг 4", "В окне настроек включите «Уменьшить вложенность групп»."),
        ("Шаг 5", "Выберите «Добавить как новую группу» и нажмите «Импортировать»."),
        ("Шаг 6", "Подмените изображение, если в блоке есть фото, и проверьте текст на мобильном превью."),
    ]
    for i, (k, v) in enumerate(steps, 1):
        d.add(KeepTogether([
            Paragraph(f'<font color="{LIME_DARK}"><b>{i}.</b></font> {v}',
                      ParagraphStyle("st", parent=S["body"], fontSize=9.4, leading=14,
                                     leftIndent=8, spaceAfter=4))]))
    d.add(Spacer(1, 2 * mm))
    d.add(callout("Почему «как новую группу», а не «применить к артборду»",
                  "«Применить к артборду» затирает настройки страницы. Для набора секций "
                  "правильно добавлять каждую следующую группу на тот же артборд — так "
                  "сохраняются отступы и ваш собственный дизайн вокруг импортированных блоков."))

    d.pagebreak()
    d.h1("4. Альтернативный путь: расширение браузера")
    d.p("В папке tilda-import/pages лежат целые страницы со встроенными стилями и картинками "
        "в base64. Если у вас в профиле Тильды включена опция «Участвовать в тестировании "
        "новых функций», можно переносить страницу через официальное расширение HTML to Tilda:")
    d.ul(["Откройте страницу из папки pages в Chrome.",
          "Нажмите иконку расширения HTML to Tilda и выберите «Скопировать всю страницу» "
          "или «Выбрать элемент» для отдельной секции.",
          "Вернитесь в Zero Block и вставьте через Cmd+V / Ctrl+V.",
          "В окне импорта выберите «Добавить как новую группу»."])
    d.p("Плюс этого пути — переносятся и изображения. Минус — расширение доступно только "
        "в Chrome и требует включённой тестовой опции.", "small")

    d.h2("5. Что обязательно доработать руками")
    checks = [
        "Заменить форму в блоке «Ранний доступ» на блок формы Тильды, подключить приём заявок "
        "(почта, CRM или Telegram-бот).",
        "Прописать реальные ссылки на юридические документы в футере.",
        "Проверить контакты: e-mail и телефон поддержки в футере стоят заглушками.",
        "Подключить Яндекс.Метрику и цели на кнопки «Найти попутный груз», «Разместить груз».",
        "В настройках каждой страницы указать title и description (заготовки — в собранных HTML).",
        "Проверить SEO-адреса страниц: латиницей, без .html, например /tarify.",
        "Убрать из примеров рейсов и отзывов пометки «демо», когда появятся реальные данные.",
    ]
    for c in checks:
        d.add(Paragraph(c, ParagraphStyle("ck2", parent=S["li"], fontSize=9.2, leading=14),
                        bulletText="[ ]"))
        d.add(Spacer(1, 1.2 * mm))

    d.h2("6. Порядок секций")
    d.p("Импортировать строго сверху вниз, как на странице. Ниже — полный список.")
    src = (ROOT / "site" / "content" / "index.html").read_text(encoding="utf-8")
    order = re.findall(r"<!--@section\s+([^>]+?)-->", src)
    d.add(table([["№", "Секция главной"]] +
                [[str(i + 1), s.strip()] for i, s in enumerate(order)],
                widths=[14 * mm, 156 * mm]))
    d.p("Внутренние страницы размечены так же — их секции перечислены в файле "
        "tilda-import/index.html.", "small")

    d.add(Spacer(1, 4 * mm))
    d.add(callout("Если что-то поехало после импорта",
                  "Почти всегда причина — шрифт: он должен быть подключён в Тильде и совпадать "
                  "по названию. Вторая частая причина — отсутствие «Уменьшить вложенность "
                  "групп». Третья — импорт сразу всей страницы вместо секций: на больших "
                  "полотнах группы вкладываются глубже лимита."))
    d.save()


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    doc_research()
    doc_concept()
    doc_finmodel()
    doc_site()
    doc_tilda()
