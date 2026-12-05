#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка сайта vobratku.ru из фрагментов.

  python3 build.py

Что делает:
 1. public/        — обычный сайт (CSS отдельным файлом, картинки по путям) для превью и хостинга.
 2. tilda-import/  — те же страницы, но CSS встроен в <style>, картинки в base64,
                     без внешних файлов и без JS → такой HTML можно вставить в
                     Zero Block → «Импорт из HTML» и он разберётся на элементы.
 3. tilda-import/index.html — страница-шпаргалка: кнопка «скопировать HTML» для каждой секции.
"""

import base64
import html
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).parent
SITE = ROOT / "site"
DIST = SITE / "public"
TILDA = ROOT / "tilda-import"

PAGES = [
    ("index", "Главная", ""),
    ("kak-rabotaet", "Как это работает", "Как это работает"),
    ("perevozchikam", "Перевозчикам", "Перевозчикам"),
    ("gruzovladelcam", "Грузовладельцам", "Грузовладельцам"),
    ("tarify", "Тарифы", "Тарифы"),
    ("garantiya", "Гарантия оплаты", "Гарантия оплаты"),
]

NAV = [("kak-rabotaet", "Как работает"), ("perevozchikam", "Перевозчикам"),
       ("gruzovladelcam", "Грузовладельцам"), ("tarify", "Тарифы"), ("garantiya", "Гарантия")]

LOGO = """<a class="vb-logo" href="index.html" aria-label="vobratku.ru — на главную">
<svg class="vb-logo-mark" viewBox="0 0 40 40" fill="none" aria-hidden="true"><rect width="40" height="40" rx="11" fill="#0A1F19"/><path d="M11 26.5V20l9-9 9 9v6.5" stroke="#C9F24E" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M16.5 26.5v-6h7v6" stroke="#C9F24E" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><circle cx="30" cy="11" r="3.2" fill="#C9F24E"/></svg>
<span>vobratku<span class="vb-logo-dot">.</span>ru</span></a>"""


def header(active=""):
    parts = []
    for slug, title in NAV:
        style = ' style="opacity:1;color:#0A1F19"' if slug == active else ""
        parts.append(f'<a href="{slug}.html"{style}>{html.escape(title)}</a>')
    links = "".join(parts)
    return f"""<header class="vb-header">
  <div class="vb-wrap vb-header-in">
    {LOGO}
    <nav class="vb-nav">{links}</nav>
    <div class="vb-header-cta">
      <a class="vb-btn vb-btn--ghost vb-btn--sm" href="perevozchikam.html">Я перевозчик</a>
      <a class="vb-btn vb-btn--primary vb-btn--sm" href="#start">Разместить груз</a>
    </div>
  </div>
</header>"""


FOOTER = """<footer class="vb-footer">
  <div class="vb-wrap">
    <div class="vb-footer-grid">
      <div>
        <a class="vb-logo" href="index.html" style="color:#fff">
          <svg class="vb-logo-mark" viewBox="0 0 40 40" fill="none" aria-hidden="true"><rect width="40" height="40" rx="11" fill="#C9F24E"/><path d="M11 26.5V20l9-9 9 9v6.5" stroke="#0A1F19" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M16.5 26.5v-6h7v6" stroke="#0A1F19" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><circle cx="30" cy="11" r="3.2" fill="#0A1F19"/></svg>
          <span>vobratku<span class="vb-logo-dot">.</span>ru</span>
        </a>
        <p style="margin-top:18px;max-width:32ch;font-size:14.5px;color:#8FA39B">
          Попутные и обратные грузы для тех, кто едет. Без комиссии за договор.
        </p>
        <p style="font-size:14px;color:#8FA39B">
          <a href="mailto:hello@vobratku.ru">hello@vobratku.ru</a><br>
          Поддержка: 8 800 000-00-00, ежедневно 7:00–22:00 МСК
        </p>
      </div>
      <div>
        <h4>Сервис</h4>
        <ul>
          <li><a href="kak-rabotaet.html">Как это работает</a></li>
          <li><a href="tarify.html">Тарифы</a></li>
          <li><a href="garantiya.html">Гарантия оплаты</a></li>
          <li><a href="index.html#faq">Вопросы и ответы</a></li>
        </ul>
      </div>
      <div>
        <h4>Пользователям</h4>
        <ul>
          <li><a href="perevozchikam.html">Перевозчикам</a></li>
          <li><a href="gruzovladelcam.html">Грузовладельцам</a></li>
          <li><a href="perevozchikam.html#telegram">Telegram-бот с грузами</a></li>
          <li><a href="index.html#start">Оставить заявку</a></li>
        </ul>
      </div>
      <div>
        <h4>Документы</h4>
        <ul>
          <li><a href="#">Пользовательское соглашение</a></li>
          <li><a href="#">Политика конфиденциальности</a></li>
          <li><a href="#">Правила размещения грузов</a></li>
          <li><a href="#">Обработка персональных данных</a></li>
        </ul>
      </div>
    </div>
    <div class="vb-footer-bot">
      <span>© 2026 vobratku.ru · Сервис поиска попутных грузов</span>
      <span>Демонстрационный макет. Данные в примерах рейсов — иллюстративные.</span>
    </div>
  </div>
</footer>"""


def page_shell(slug, title, body, css_href="assets/css/vb.css", inline=False):
    active = slug
    head_css = ""
    if inline:
        css = (SITE / "assets/css/vb.css").read_text(encoding="utf-8")
        head_css = f"<style>\n{css}\n</style>"
    else:
        head_css = f'<link rel="stylesheet" href="{css_href}">'
    doc = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="vobratku.ru — сервис попутных и обратных грузов для грузоперевозчиков. Размещение и поиск бесплатны, оплата под защитой сервиса, без комиссии за договор.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
{head_css}
</head>
<body class="vb">
{header(active)}
{body}
{FOOTER}
</body>
</html>
"""
    return doc


IMG_RE = re.compile(r'assets/img/([\w\-.]+)')


def inline_images_and_css(doc):
    """CSS -> <style>, картинки -> data URI. Нужно для импорта в Tilda."""
    css = (SITE / "assets/css/vb.css").read_text(encoding="utf-8")
    doc = re.sub(r'<link rel="stylesheet" href="assets/css/vb.css">', "<style>\n" + css + "\n</style>", doc)

    def repl(m):
        p = SITE / "assets/img" / m.group(1)
        if not p.exists():
            return m.group(0)
        b64 = base64.b64encode(p.read_bytes()).decode()
        return f"data:image/jpeg;base64,{b64}"
    doc = IMG_RE.sub(repl, doc)
    return doc


def split_sections(body):
    """Режем страницу по маркерам <!--@section Имя--> для раздельного импорта."""
    parts = re.split(r"<!--@section\s+([^>]+?)-->", body)
    out = []
    if parts[0].strip():
        out.append(("Верх", parts[0]))
    for i in range(1, len(parts), 2):
        out.append((parts[i].strip(), parts[i + 1]))
    return out


def main():
    for d in (DIST, TILDA / "pages"):
        d.mkdir(parents=True, exist_ok=True)

    # 1. обычный сайт
    for slug, title, _ in PAGES:
        body = (SITE / "content" / f"{slug}.html").read_text(encoding="utf-8")
        (DIST / f"{slug}.html").write_text(page_shell(slug, title + " · vobratku.ru", body),
                                            encoding="utf-8")

    # картинки и CSS общие для всех страниц
    for sub in ("css", "img"):
        (DIST / "assets" / sub).mkdir(parents=True, exist_ok=True)
        for f in (SITE / "assets" / sub).iterdir():
            if f.is_file():
                shutil.copy(f, DIST / "assets" / sub / f.name)

    # 2. версии для Тильды
    for slug, title, _ in PAGES:
        body = (SITE / "content" / f"{slug}.html").read_text(encoding="utf-8")
        full = page_shell(slug, title, body, inline=True)
        (TILDA / "pages" / f"{slug}.html").write_text(inline_images_and_css(full), encoding="utf-8")

    # 3. шпаргалка для импорта в Тильду
    rows = []
    for slug, title, _ in PAGES:
        src = (SITE / "content" / f"{slug}.html").read_text(encoding="utf-8")
        for name, chunk in split_sections(src):
            if not chunk.strip():
                continue
            rows.append((slug, title, name, chunk.strip()))

    nav = "".join(
        f'<a href="#s-{i}" class="chip">{html.escape(t)} · {html.escape(n)}</a>'
        for i, (_, t, n, _) in enumerate(rows))
    cards = []
    for i, (slug, title, name, chunk) in enumerate(rows):
        cards.append(f"""
<section class="card" id="s-{i}">
  <div class="card-head">
    <div>
      <div class="kicker">{html.escape(title)}</div>
      <h3>{html.escape(name)}</h3>
    </div>
    <div class="card-actions">
      <button class="btn" data-copy="frag-{i}">Скопировать HTML</button>
      <a class="btn btn-ghost" href="pages/{slug}.html" target="_blank">Вся страница</a>
    </div>
  </div>
  <details>
    <summary>Показать код ({len(chunk) // 1024} КБ)</summary>
    <textarea id="frag-{i}" spellcheck="false">{chunk.replace("</textarea>", "&lt;/textarea&gt;")}</textarea>
  </details>
</section>""")

    helper = f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Импорт в Тильду · vobratku.ru</title>
<style>
:root{{--ink:#0A1F19;--lime:#C9F24E;--sand:#F3EEE3;--line:#DCD4C4;--muted:#66756E}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:'Manrope',-apple-system,'Segoe UI',Roboto,Arial,sans-serif;background:var(--sand);color:var(--ink);line-height:1.55}}
a{{color:inherit}}
.wrap{{max-width:980px;margin:0 auto;padding:36px 22px 80px}}
h1{{font-size:clamp(26px,4vw,40px);letter-spacing:-.03em;line-height:1.1;margin:0 0 14px}}
h2{{font-size:22px;margin:38px 0 12px}}
h3{{font-size:18px;margin:0}}
p,li{{font-size:15.5px}}
.lead{{font-size:17.5px;color:#2A463C;max-width:70ch}}
ol{{padding-left:20px}} ol li{{margin-bottom:10px}}
.note{{background:#fff;border:1px solid var(--line);border-left:4px solid var(--lime);border-radius:10px;padding:16px 18px;font-size:15px;margin:20px 0}}
.note b{{display:block;margin-bottom:4px}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 8px}}
.chip{{font-size:13px;text-decoration:none;padding:7px 12px;border-radius:99px;background:#fff;border:1px solid var(--line)}}
.chip:hover{{border-color:var(--ink)}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:12px 0}}
.card-head{{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;align-items:center}}
.kicker{{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);font-weight:700}}
.card-actions{{display:flex;gap:8px;flex-wrap:wrap}}
.btn{{font:inherit;font-size:14px;font-weight:700;border:0;border-radius:99px;padding:10px 18px;background:var(--ink);color:#fff;cursor:pointer;text-decoration:none}}
.btn:hover{{opacity:.88}}
.btn-ghost{{background:transparent;color:var(--ink);border:1.5px solid var(--line)}}
.btn.done{{background:#23703C}}
details{{margin-top:12px}}
summary{{cursor:pointer;font-size:14px;color:var(--muted)}}
textarea{{width:100%;height:180px;margin-top:10px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;line-height:1.45;border:1px solid var(--line);border-radius:8px;padding:10px;background:#FBF9F4;color:#33453E;resize:vertical}}
.imgrow{{display:flex;gap:14px;flex-wrap:wrap;margin-top:12px}}
.imgrow figure{{margin:0;width:200px}}
.imgrow img{{width:100%;border-radius:8px;border:1px solid var(--line);display:block}}
.imgrow figcaption{{font-size:12.5px;color:var(--muted);margin-top:6px;word-break:break-all}}
</style></head>
<body><div class="wrap">
<h1>Перенос vobratku.ru в Тильду</h1>
<p class="lead">Каждая секция страницы — самодостаточный HTML-фрагмент со встроенными стилями и без JavaScript.
Его можно вставить в Zero Block → «Импорт из HTML» и получить редактируемые элементы.</p>

<div class="note"><b>Порядок работы</b>
1. В Тильде создайте страницу и добавьте Zero Block.<br>
2. В меню блока (три точки) → «Импорт из HTML» → «Ввести HTML» → вставьте фрагмент ниже.<br>
3. В окне импорта включите «Уменьшить вложенность групп» и выберите «Добавить как новую группу».<br>
4. Повторите для каждой секции сверху вниз. Картинки загрузите в Тильду и подмените в блоках.
</div>

<h2>Что важно знать заранее</h2>
<ul>
  <li><b>Шрифт.</b> В Тильде подключите Manrope (Настройки сайта → Шрифты), иначе браузер подставит системный — размеры могут «поехать».</li>
  <li><b>Изображения.</b> В фрагментах пути относительные (<code>assets/img/…</code>). После импорта загрузите три JPG в Тильду и подмените картинки в блоках.</li>
  <li><b>JavaScript не импортируется.</b> Раскрывающиеся вопросы работают на нативном <code>&lt;details&gt;</code> — JS не нужен, они продолжат работать.</li>
  <li><b>Формы.</b> Форма в блоке «Ранний доступ» — обычная разметка. В Тильде замените её на блок формы (BF/ME) и подключите приём заявок.</li>
  <li><b>Адаптив.</b> В CSS три точки перелома (1080 / 900 / 620 px). При импорте возьмите брейкпоинты со страницы или оставьте стандартные Тильды.</li>
</ul>

<h2>Изображения</h2>
<div class="imgrow">
  <figure><img src="../site/assets/img/hero-highway.jpg" alt=""><figcaption>assets/img/hero-highway.jpg</figcaption></figure>
  <figure><img src="../site/assets/img/driver-cab.jpg" alt=""><figcaption>assets/img/driver-cab.jpg</figcaption></figure>
  <figure><img src="../site/assets/img/warehouse.jpg" alt=""><figcaption>assets/img/warehouse.jpg</figcaption></figure>
</div>

<h2>Секции</h2>
<div class="chips">{nav}</div>
{"".join(cards)}

<h2>Альтернатива: импорт через расширение браузера</h2>
<p>Папка <code>pages/</code> содержит целые страницы со встроенными стилями и картинками в base64.
Откройте такую страницу в Chrome, нажмите расширение «HTML to Tilda», выберите всю страницу или секцию и вставьте в Zero Block (⌘V / Ctrl+V).
Этот путь переносит и изображения, но требует включённой опции тестирования новых функций в профиле Тильды.</p>

<script>
document.addEventListener('click', function (e) {{
  var b = e.target.closest('[data-copy]');
  if (!b) return;
  var ta = document.getElementById(b.getAttribute('data-copy'));
  if (!ta) return;
  ta.select();
  navigator.clipboard.writeText(ta.value).then(function () {{
    var old = b.textContent;
    b.textContent = 'Скопировано ✓';
    b.classList.add('done');
    setTimeout(function () {{ b.textContent = old; b.classList.remove('done'); }}, 1600);
  }});
}});
</script>
</div></body></html>
"""
    (TILDA / "index.html").write_text(helper, encoding="utf-8")
    shutil.copytree(SITE / "assets/img", TILDA / "img", dirs_exist_ok=True)
    print(f"Готово: {len(PAGES)} страниц, {len(rows)} секций для импорта в Tilda.")


if __name__ == "__main__":
    main()
