#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор v2: белая тема, HTML-секции под импорт в Тильду (Zero Block).

  python3 build/gen_v2.py

На выходе:
  site/public/v2/*.html          — полноценные страницы (можно смотреть в браузере)
  tilda-import/v2/*.html         — те же секции отдельными фрагментами для импорта
  tilda-import/v2/index.html     — хаб с кнопками «скопировать фрагмент»

Требования Тильды, которые здесь соблюдены:
  • стили внутри фрагмента (<style>), без внешних CSS-файлов;
  • без JavaScript;
  • вложенность групп ≤ 3 уровней;
  • шрифт Manrope должен быть загружен в проект (Настройки сайта → Шрифты).
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site" / "public" / "v2"
TILDA = ROOT / "tilda-import" / "v2"

# ---------------------------------------------------------------- токены
BASE = """
*,*::before,*::after{box-sizing:border-box}
.vb{--ink:#0B1512;--ink2:#22302B;--body:#55615B;--muted:#8A948E;--line:#E4E7E1;
--soft:#EFF1EC;--lime:#C9F24E;--deep:#A8D62F;--tint:#F4FBE0;--white:#fff;
font-family:Manrope,'Manrope',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;
color:var(--ink);background:var(--white);-webkit-font-smoothing:antialiased;line-height:1.5}
.vb__in{max-width:1200px;margin:0 auto;padding:0 24px}
.vb h1,.vb h2,.vb h3,.vb p,.vb ul,.vb ol,.vb figure{margin:0}
.vb a{color:inherit;text-decoration:none}
.vb img{max-width:100%;display:block}
.vb__eyebrow{display:flex;align-items:center;gap:9px;font-size:12px;font-weight:800;
letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
.vb__eyebrow::before{content:"";width:6px;height:6px;border-radius:2px;background:var(--deep)}
.vb__h1{font-size:clamp(38px,6.4vw,92px);line-height:1.02;letter-spacing:-.035em;font-weight:800}
.vb__h2{font-size:clamp(28px,3.6vw,54px);line-height:1.06;letter-spacing:-.03em;font-weight:800}
.vb__h3{font-size:clamp(18px,1.5vw,26px);line-height:1.2;letter-spacing:-.02em;font-weight:700}
.vb__lead{font-size:clamp(16px,1.35vw,19px);line-height:1.6;color:var(--body)}
.vb__small{font-size:13px;color:var(--muted)}
.vb__mark{display:inline-block;background:linear-gradient(180deg,transparent 62%,var(--lime) 62%,var(--lime) 92%,transparent 92%)}
.vb__btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:56px;
padding:0 30px;border-radius:999px;font-size:16px;font-weight:800;background:var(--ink);color:#fff;
border:1.5px solid var(--ink);cursor:pointer;transition:transform .15s ease,background .15s ease}
.vb__btn:hover{transform:translateY(-1px)}
.vb__btn--ghost{background:transparent;color:var(--ink)}
.vb__btn--lime{background:var(--lime);color:var(--ink);border-color:var(--lime)}
.vb__btn--wide{width:100%}
.vb__chip{display:inline-flex;align-items:center;height:34px;padding:0 13px;border-radius:999px;
border:1px solid var(--line);font-size:13px;font-weight:600;color:var(--body);background:#fff}
.vb__chip--on{background:var(--ink);border-color:var(--ink);color:#fff}
.vb__card{background:#fff;border:1px solid var(--line);border-radius:22px}
.vb__card--accent{border:2px solid var(--deep)}
.vb__hr{height:1px;background:var(--line);border:0;margin:0}
.vb__ico{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;
border-radius:50%;background:var(--lime);flex:0 0 22px}
.vb__ico svg{width:12px;height:12px}
@media (max-width:900px){
 .vb__h1{font-size:clamp(34px,11vw,52px)}
 .vb__btn{height:54px;font-size:15px;width:100%}
 .vb__btn--auto{width:auto}
}
"""

# ---------------------------------------------------------------- хелперы
def wrap(inner, cls="", id_=""):
    attr = f' id="{id_}"' if id_ else ""
    return f'<section class="vb {cls}"{attr}><div class="vb__in">{inner}</div></section>'


def style(css):
    return f"<style>{BASE}{css}</style>"


def tick():
    return ('<span class="vb__ico"><svg viewBox="0 0 12 12" fill="none">'
            '<path d="M1.5 6.4 4.4 9.3 10.5 2.6" stroke="#0B1512" stroke-width="2.2" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg></span>')


def mark_svg(size=38):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 38 38" fill="none" aria-hidden="true">'
            '<rect width="38" height="38" rx="11" fill="#0B1512"/>'
            '<path d="M19 27.5V12.5M19 12.5l-5.5 5.5M19 12.5l5.5 5.5" stroke="#C9F24E" '
            'stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


LOGO = (f'<a class="vb-hd__logo" href="index.html">{mark_svg()}'
        '<span class="vb-hd__name">vobratku<i>.ru</i></span></a>')

# ---------------------------------------------------------------- секции
def sec_header(active=""):
    nav = [("kak-rabotaet.html", "Как это работает"), ("tarify.html", "Тарифы"),
           ("garantiya.html", "Гарантия"), ("gruzovladelcam.html", "Грузовладельцам")]
    links = ""
    for u, t in nav:
        mark = ' style="color:#0B1512"' if t == active else ""
        links += f'<a href="{u}"{mark}>{t}</a>'
    css = """
.vb-hd{border-bottom:1px solid var(--line);background:#fff;position:relative;z-index:5}
.vb-hd__in{max-width:1200px;margin:0 auto;padding:0 24px;height:88px;display:flex;align-items:center;gap:28px}
.vb-hd__logo{display:flex;align-items:center;gap:12px;flex:0 0 auto}
.vb-hd__name{font-size:22px;font-weight:800;letter-spacing:-.03em}
.vb-hd__name i{font-style:normal;color:var(--muted)}
.vb-hd__nav{display:flex;gap:26px;margin-left:auto;font-size:15px;font-weight:600;color:var(--body)}
.vb-hd__nav a:hover{color:var(--ink)}
.vb-hd__login{font-size:15px;font-weight:700;margin-left:26px}
.vb-hd__cta{height:46px;padding:0 24px;font-size:14px}
@media (max-width:1020px){.vb-hd__nav{display:none}.vb-hd__login{margin-left:auto}}
@media (max-width:560px){.vb-hd__name{font-size:19px}.vb-hd__cta{padding:0 16px;font-size:13px}}
"""
    return style(css) + f"""
<header class="vb vb-hd"><div class="vb-hd__in">{LOGO}
<nav class="vb-hd__nav">{links}</nav>
<a class="vb-hd__login" href="#">Войти</a>
<a class="vb__btn vb__btn--auto vb-hd__cta" href="#">Разместить груз</a>
</div></header>"""


def sec_hero():
    css = """
.vb-hero{padding:clamp(36px,5vw,72px) 0 clamp(32px,4vw,56px)}
.vb-hero__grid{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);gap:clamp(24px,4vw,64px);
align-items:start}
.vb-hero__h{font-size:clamp(40px,5.6vw,88px);line-height:1.02;letter-spacing:-.04em;font-weight:800;margin:22px 0 26px}
.vb-hero__lead{max-width:32em}
.vb-hero__btns{display:flex;gap:14px;margin-top:34px;flex-wrap:wrap}
.vb-hero__meta{display:flex;gap:26px;margin-top:30px;flex-wrap:wrap;font-size:14px;font-weight:600;color:var(--muted)}
.vb-hero__meta span{display:flex;align-items:center;gap:8px}
.vb-hero__meta i{width:5px;height:5px;border-radius:50%;background:var(--deep);font-style:normal}
.vb-search{padding:24px;border-radius:24px;border:1px solid var(--line);background:#fff}
.vb-search__lbl{font-size:11px;font-weight:800;letter-spacing:.18em;color:var(--muted);text-transform:uppercase}
.vb-search__row{display:flex;align-items:center;gap:12px;margin-top:12px;font-size:clamp(19px,1.9vw,26px);font-weight:800;letter-spacing:-.02em}
.vb-search__row em{font-style:normal;color:var(--muted);font-weight:500}
.vb-search__chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}
.vb-search__go{display:flex;align-items:center;gap:16px;margin-top:20px}
.vb-search__go .vb__btn{height:48px;font-size:14px;padding:0 24px}
.vb-deal{margin-top:16px;padding:20px 22px;border-radius:20px;border:1px solid var(--line);position:relative}
.vb-deal--on{border:2px solid var(--deep)}
.vb-deal__top{display:flex;justify-content:space-between;align-items:center;gap:12px}
.vb-deal__tag{font-size:10.5px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;
padding:7px 11px;border-radius:999px;background:#fff;border:1px solid var(--line);color:var(--ink2)}
.vb-deal--on .vb-deal__tag{background:var(--tint);border-color:#DFEFB8}
.vb-deal__price{font-size:clamp(22px,2.1vw,28px);font-weight:800;letter-spacing:-.03em;white-space:nowrap}
.vb-deal__route{margin-top:16px;display:grid;gap:0}
.vb-deal__pt{position:relative;padding-left:26px;padding-bottom:16px}
.vb-deal__pt:last-child{padding-bottom:0}
.vb-deal__pt::before{content:"";position:absolute;left:0;top:4px;width:11px;height:11px;border-radius:50%;
border:2px solid var(--ink2);background:var(--ink2)}
.vb-deal__pt:last-child::before{background:#fff}
.vb-deal__pt:first-child::after{content:"";position:absolute;left:4.5px;top:18px;bottom:2px;width:2px;background:var(--soft)}
.vb-deal__place{font-size:16px;font-weight:700}
.vb-deal__sub{font-size:12.5px;color:var(--muted);margin-top:2px}
.vb-deal__foot{margin-top:14px;padding-top:13px;border-top:1px solid var(--soft);font-size:12.5px;color:var(--body);
display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.vb-deal__foot b{color:var(--ink)}
@media (max-width:980px){
 .vb-hero__grid{grid-template-columns:1fr}
 .vb-hero__btns .vb__btn{width:100%}
}
"""
    deals = ""
    for on, tag, price, pts, foot in [
        (True, "Попутный · 78 % свободно", "38 500 ₽",
         [("Казань", "загрузка сегодня, 18:00 · 4 паллеты"),
          ("Нижний Новгород", "выгрузка завтра до 12:00 · 1,9 т")],
         ("Крюк 14 км · тент 20 т", "+6 200 ₽ к рейсу")),
        (False, "Догруз", "21 900 ₽",
         [("Казань", "загрузка завтра, 09:00 · 6 паллет"),
          ("Владимир", "выгрузка завтра до 18:00")],
         ("Крюк 6 км · сборный", "+3 100 ₽ к рейсу"))]:
        points = "".join(f'<div class="vb-deal__pt"><div class="vb-deal__place">{p}</div>'
                         f'<div class="vb-deal__sub">{s}</div></div>' for p, s in pts)
        deals += (f'<article class="vb-deal{" vb-deal--on" if on else ""}">'
                  f'<div class="vb-deal__top"><span class="vb-deal__tag">{tag}</span>'
                  f'<span class="vb-deal__price">{price}</span></div>'
                  f'<div class="vb-deal__route">{points}</div>'
                  f'<div class="vb-deal__foot"><span>{foot[0]}</span><b>{foot[1]}</b></div></article>')

    return style(css) + f"""
<section class="vb vb-hero"><div class="vb__in vb-hero__grid">
 <div>
  <div class="vb__eyebrow">Попутные и обратные грузы · бесплатно навсегда</div>
  <h1 class="vb-hero__h">Обратно —<br><span class="vb__mark">не пустой.</span></h1>
  <p class="vb__lead vb-hero__lead">Водитель видит грузы, которые лежат на его обратном маршруте, —
  с крюком в километрах и ценой за км. Грузовладелец занимает свободное место в машине,
  которая всё равно едет в его сторону.</p>
  <div class="vb-hero__btns">
   <a class="vb__btn" href="#">Найти попутный груз</a>
   <a class="vb__btn vb__btn--ghost" href="#">Я грузовладелец</a>
  </div>
  <div class="vb-hero__meta">
   <span><i></i>0 ₽ на входе</span><span><i></i>1 % только после рейса</span><span><i></i>без лимитов</span>
  </div>
 </div>
 <div>
  <div class="vb-search">
   <div class="vb-search__lbl">Откуда → куда</div>
   <div class="vb-search__row">Казань <em>→</em> Нижний Новгород</div>
   <div class="vb-search__chips"><span class="vb__chip vb__chip--on">Тент 20 т</span>
   <span class="vb__chip">Крюк до 30 км</span><span class="vb__chip">Сегодня</span></div>
   <div class="vb-search__go"><a class="vb__btn" href="#">Найти обратки</a>
   <span class="vb__small">47 рейсов</span></div>
  </div>
  {deals}
 </div>
</div></section>"""


def sec_metrics():
    css = """
.vb-metr{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:clamp(26px,3vw,40px) 0}
.vb-metr__grid{display:grid;grid-template-columns:repeat(4,1fr)}
.vb-metr__i{padding:0 clamp(12px,2vw,28px);border-left:1px solid var(--soft)}
.vb-metr__i:first-child{border-left:0;padding-left:0}
.vb-metr__n{font-size:clamp(24px,2.9vw,38px);font-weight:800;letter-spacing:-.035em}
.vb-metr__l{font-size:13px;color:var(--muted);margin-top:6px}
@media (max-width:820px){.vb-metr__grid{grid-template-columns:1fr 1fr;gap:22px 0}
 .vb-metr__i:nth-child(odd){border-left:0;padding-left:0}}
"""
    items = [("35,3 %", "порожний пробег грузовиков в РФ"),
             ("≈ 15 ₽/км", "топливо на пустом километре"),
             ("5 300 ₽", "теряется в обратке за 700 км"),
             ("0 ₽", "стоит поиск попутного груза")]
    body = "".join(f'<div class="vb-metr__i"><div class="vb-metr__n">{n}</div>'
                   f'<div class="vb-metr__l">{l}</div></div>' for n, l in items)
    return style(css) + f'<section class="vb vb-metr"><div class="vb__in vb-metr__grid">{body}</div></section>'


def sec_steps():
    css = """
.vb-steps{padding:clamp(48px,6vw,96px) 0}
.vb-steps__h{margin:18px 0 clamp(30px,4vw,54px);max-width:16em}
.vb-steps__grid{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(20px,3vw,44px)}
.vb-steps__i{padding-top:20px;border-top:1px solid var(--line)}
.vb-steps__top{display:flex;align-items:baseline;gap:14px}
.vb-steps__n{font-size:19px;font-weight:800;color:var(--deep)}
.vb-steps__t{font-size:clamp(19px,1.7vw,26px);font-weight:800;letter-spacing:-.02em}
.vb-steps__d{margin-top:12px;font-size:15px;line-height:1.6;color:var(--body)}
@media (max-width:820px){.vb-steps__grid{grid-template-columns:1fr;gap:28px}}
"""
    steps = [("01", "Маршрут", "Водитель вводит откуда, куда и насколько готов отклониться. "
                              "Система сразу подбирает грузы на этом плече."),
             ("02", "Крюк и деньги", "В карточке — лишние километры, цена за км и чистая доплата "
                                      "к рейсу. Без «уточняйте в личке»."),
             ("03", "Закрытие рейса", "Статусы, фото и подтверждение выгрузки. Дальше — 1 %, "
                                      "по желанию.")]
    body = "".join(f'<div class="vb-steps__i"><div class="vb-steps__top"><span class="vb-steps__n">{n}</span>'
                   f'<span class="vb-steps__t">{t}</span></div>'
                   f'<p class="vb-steps__d">{d}</p></div>' for n, t, d in steps)
    return style(css) + f"""
<section class="vb vb-steps"><div class="vb__in">
 <div class="vb__eyebrow">Как это работает</div>
 <h2 class="vb__h2 vb-steps__h">Три шага — и обратка загружена.</h2>
 <div class="vb-steps__grid">{body}</div>
</div></section>"""


def sec_hook():
    css = """
.vb-hook{padding:clamp(40px,5vw,86px) 0;border-top:1px solid var(--line)}
.vb-hook__grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.86fr);gap:clamp(28px,4vw,64px);align-items:center}
.vb-hook__map{position:relative;border:1px solid var(--line);border-radius:26px;overflow:hidden;background:#FAFBF7}
.vb-hook__map svg{display:block;width:100%;height:auto}
.vb-hook__plaque{position:absolute;left:20px;bottom:20px;background:#fff;border:1px solid var(--line);
border-radius:14px;padding:12px 16px;box-shadow:0 6px 20px rgba(11,21,18,.06)}
.vb-hook__plaque b{display:block;font-size:13.5px}
.vb-hook__plaque span{font-size:12px;color:var(--muted)}
.vb-hook__h{margin:16px 0 18px}
.vb-hook__list{display:grid;gap:20px;margin-top:28px}
.vb-hook__li{display:flex;gap:12px;align-items:flex-start}
.vb-hook__li b{display:block;font-size:15.5px}
.vb-hook__li span{font-size:13.5px;color:var(--muted)}
@media (max-width:900px){.vb-hook__grid{grid-template-columns:1fr}}
"""
    map_svg = """
<svg viewBox="0 0 620 380" role="img" aria-label="Маршрут Казань — Нижний Новгород с крюком 14 км">
 <rect width="620" height="380" fill="#FAFBF7"/>
 <g stroke="#F0F2EB" stroke-width="1">
  <path d="M44 0V380M132 0V380M220 0V380M308 0V380M396 0V380M484 0V380M572 0V380"/>
  <path d="M0 44H620M0 132H620M0 220H620M0 308H620"/>
 </g>
 <g stroke="#E9ECE4" stroke-width="3" fill="none" stroke-linecap="round">
  <path d="M40 310 L170 120 L330 200 L520 90"/>
  <path d="M120 340 L300 230 L470 260 L580 300"/>
  <path d="M60 240 L220 300 L380 290"/>
 </g>
 <path d="M70 270 L250 150 L520 120 L556 70" fill="none" stroke="#A8D62F" stroke-width="5"
       stroke-linecap="round" stroke-linejoin="round"/>
 <g fill="#fff" stroke="#A8D62F" stroke-width="4">
  <circle cx="70" cy="270" r="9"/><circle cx="250" cy="150" r="6"/>
  <circle cx="520" cy="120" r="6"/><circle cx="556" cy="70" r="9"/>
 </g>
 <g font-family="Manrope,Arial" font-size="13" font-weight="700" fill="#0B1512">
  <rect x="34" y="290" width="76" height="28" rx="9" fill="#fff" stroke="#E4E7E1"/>
  <text x="46" y="309">Казань</text>
  <rect x="416" y="26" width="140" height="28" rx="9" fill="#fff" stroke="#E4E7E1"/>
  <text x="428" y="45">Нижний Новгород</text>
 </g>
</svg>"""
    items = [("Крюк в километрах — до загрузки и после выгрузки",
              "Сразу видно, окупает ли доплата лишний пробег."),
             ("Цена за км, а не «договорная»", "Ставка в карточке — та, о которой договорились.")]
    lis = "".join(f'<div class="vb-hook__li">{tick()}<div><b>{t}</b><span>{d}</span></div></div>'
                  for t, d in items)
    return style(css) + f"""
<section class="vb vb-hook"><div class="vb__in vb-hook__grid">
 <div class="vb-hook__map">{map_svg}
  <div class="vb-hook__plaque"><b>14 км крюка</b><span>≈ 210 ₽ топлива · +6 200 ₽ фрахта</span></div>
 </div>
 <div>
  <div class="vb__eyebrow">Крюк, а не «похожее направление»</div>
  <h2 class="vb__h2 vb-hook__h">Километры<br>вместо слов</h2>
  <p class="vb__lead">На бирже груз «по пути» может означать 300 км лишнего пробега. Мы считаем
  отклонение от маршрута и честно показываем, сколько заработает водитель после топлива.</p>
  <div class="vb-hook__list">{lis}</div>
 </div>
</div></section>"""


def sec_feed():
    css = """
.vb-feed{padding:clamp(40px,5vw,86px) 0;border-top:1px solid var(--line)}
.vb-feed__top{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:28px}
.vb-feed__h{margin-top:16px}
.vb-feed__all{font-size:15px;font-weight:700;border-bottom:2px solid var(--lime);padding-bottom:2px}
.vb-feed__grid{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.vb-feed__c{padding:20px;border-radius:20px;border:1px solid var(--line);background:#fff}
.vb-feed__c--on{border:2px solid var(--deep)}
.vb-feed__tag{display:inline-block;font-size:10.5px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;
padding:6px 10px;border-radius:999px;border:1px solid var(--line);color:var(--ink2)}
.vb-feed__c--on .vb-feed__tag{background:var(--tint);border-color:#DFEFB8}
.vb-feed__p{font-size:clamp(24px,2.3vw,30px);font-weight:800;letter-spacing:-.03em;margin-top:16px}
.vb-feed__r{font-size:15px;font-weight:700;margin-top:6px;line-height:1.3}
.vb-feed__s{font-size:12.5px;color:var(--muted);margin-top:14px}
.vb-feed__note{margin-top:20px;font-size:12.5px;color:var(--muted)}
@media (max-width:1000px){.vb-feed__grid{grid-template-columns:1fr 1fr}}
@media (max-width:560px){.vb-feed__grid{grid-template-columns:1fr}}
"""
    cards = [("38 500 ₽", "Казань → Нижний Новгород", "сегодня 18:00 · крюк 14 км", "78 % свободно", True),
             ("21 900 ₽", "Казань → Владимир", "завтра 09:00 · крюк 6 км", "догруз", False),
             ("54 000 ₽", "Москва → Казань", "сегодня 21:00 · крюк 22 км", "фура целиком", False),
             ("31 200 ₽", "Самара → Москва", "послезавтра · крюк 9 км", "сборный", False)]
    body = "".join(f'<article class="vb-feed__c{" vb-feed__c--on" if on else ""}">'
                   f'<span class="vb-feed__tag">{tag}</span>'
                   f'<div class="vb-feed__p">{p}</div><div class="vb-feed__r">{r}</div>'
                   f'<div class="vb-feed__s">{s}</div></article>' for p, r, s, tag, on in cards)
    return style(css) + f"""
<section class="vb vb-feed"><div class="vb__in">
 <div class="vb-feed__top">
  <div><div class="vb__eyebrow">Живая лента обраток</div>
  <h2 class="vb__h2 vb-feed__h">Что видит водитель</h2></div>
  <a class="vb-feed__all" href="#">Смотреть все</a>
 </div>
 <div class="vb-feed__grid">{body}</div>
 <p class="vb-feed__note">Демонстрационные данные — показываем структуру карточки, не реальные заявки.</p>
</div></section>"""


def sec_price_block():
    css = """
.vb-pr{padding:clamp(44px,5vw,92px) 0;border-top:1px solid var(--line)}
.vb-pr__grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(28px,4vw,64px);align-items:start}
.vb-pr__h{margin:16px 0 26px}
.vb-pr__nums{display:flex;gap:clamp(24px,3vw,44px);flex-wrap:wrap}
.vb-pr__n{font-size:clamp(26px,2.6vw,34px);font-weight:800;letter-spacing:-.03em}
.vb-pr__l{font-size:12.5px;color:var(--muted);margin-top:4px}
.vb-calc{margin-top:26px;border:1px solid var(--line);border-radius:22px;padding:22px 24px;background:#fff}
.vb-calc__row{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;padding:12px 0;border-bottom:1px solid var(--soft)}
.vb-calc__row:last-child{border-bottom:0;padding-bottom:0}
.vb-calc__lbl{font-size:14px;color:var(--body)}
.vb-calc__val{font-size:22px;font-weight:800;letter-spacing:-.02em}
.vb-calc__val--lime{color:#4F7B12}
.vb-calc__note{font-size:12px;color:var(--muted);margin-top:14px}
@media (max-width:900px){.vb-pr__grid{grid-template-columns:1fr}}
"""
    return style(css) + f"""
<section class="vb vb-pr"><div class="vb__in vb-pr__grid">
 <div>
  <div class="vb__eyebrow">Тариф</div>
  <h2 class="vb__h2 vb-pr__h">Бесплатно. Дальше — 1 %<br>с удачного рейса.</h2>
  <div class="vb-pr__nums">
   <div><div class="vb-pr__n">0 ₽</div><div class="vb-pr__l">вход и контакты</div></div>
   <div><div class="vb-pr__n">1 %</div><div class="vb-pr__l">по факту сделки</div></div>
   <div><div class="vb-pr__n">0 ₽</div><div class="vb-pr__l">рейс не состоялся</div></div>
  </div>
 </div>
 <div>
  <p class="vb__lead">Поиск, размещение, контакты и уведомления — бесплатно и без лимитов.
  Процент мы просим один раз: после подтверждённой выгрузки. Сами не списываем.</p>
  <div class="vb-calc">
   <div class="vb-calc__row"><span class="vb-calc__lbl">Фрахт за рейс</span><span class="vb-calc__val">38 500 ₽</span></div>
   <div class="vb-calc__row"><span class="vb-calc__lbl">Взнос 1 %</span><span class="vb-calc__val vb-calc__val--lime">385 ₽</span></div>
   <div class="vb-calc__row"><span class="vb-calc__lbl">Гарантия оплаты 1,5 %</span><span class="vb-calc__val">578 ₽</span></div>
   <div class="vb-calc__row"><span class="vb-calc__lbl">Нет рейса</span><span class="vb-calc__val">0 ₽</span></div>
   <p class="vb-calc__note">Типичный взнос с рейса — 300–600 ₽. Нет рейса — нет платежа.</p>
  </div>
 </div>
</div></section>"""


def sec_cta(title="Начните с одной обратки", sub="Регистрация — две минуты, без карты и без подписки.",
            b1="Найти попутный груз", b2="Разместить груз", lime=True):
    css = """
.vb-cta{padding:clamp(30px,4vw,60px) 0}
.vb-cta__box{border-radius:32px;padding:clamp(30px,4.4vw,60px);background:var(--ink);color:#fff;
display:grid;grid-template-columns:minmax(0,1fr) auto;gap:28px;align-items:center}
.vb-cta__box--lime{background:var(--lime);color:var(--ink)}
.vb-cta__h{font-size:clamp(26px,3.4vw,46px);line-height:1.06;letter-spacing:-.03em;font-weight:800}
.vb-cta__s{margin-top:14px;font-size:16px;opacity:.75}
.vb-cta__b{display:flex;gap:12px;flex-wrap:wrap}
.vb-cta__box--lime .vb__btn{background:var(--ink);color:#fff;border-color:var(--ink)}
.vb-cta__box--lime .vb__btn--ghost{background:transparent;color:var(--ink);border-color:var(--ink)}
@media (max-width:820px){.vb-cta__box{grid-template-columns:1fr}.vb-cta__b .vb__btn{width:100%}}
"""
    ghost = ' vb__btn--ghost' if lime else ' vb__btn--ghost'
    return style(css) + f"""
<section class="vb vb-cta"><div class="vb__in">
 <div class="vb-cta__box{' vb-cta__box--lime' if lime else ''}">
  <div><div class="vb-cta__h">{title}</div><div class="vb-cta__s">{sub}</div></div>
  <div class="vb-cta__b"><a class="vb__btn" href="#">{b1}</a>
  <a class="vb__btn{ghost}" href="#">{b2}</a></div>
 </div>
</div></section>"""


def sec_footer():
    css = """
.vb-ft{border-top:1px solid var(--line);padding:34px 0 46px}
.vb-ft__grid{display:flex;justify-content:space-between;gap:28px;flex-wrap:wrap}
.vb-ft__brand{display:flex;align-items:center;gap:10px;font-size:15px;font-weight:700}
.vb-ft__cols{display:flex;gap:clamp(24px,4vw,72px);flex-wrap:wrap}
.vb-ft__col b{display:block;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin-bottom:12px}
.vb-ft__col a{display:block;font-size:14px;color:var(--body);margin-bottom:8px}
.vb-ft__col a:hover{color:var(--ink)}
.vb-ft__copy{margin-top:28px;font-size:12.5px;color:var(--muted)}
"""
    cols = [("Сервис", ["Как это работает", "Тарифы", "Гарантия"]),
            ("Перевозчикам", ["Найти обратку", "Разместить маршрут", "PRO для автопарков"]),
            ("Грузовладельцам", ["Разместить груз", "Страхование", "Документы"])]
    body = "".join(f'<div class="vb-ft__col"><b>{t}</b>'
                   + "".join(f'<a href="#">{i}</a>' for i in items) + "</div>" for t, items in cols)
    return style(css) + f"""
<footer class="vb vb-ft"><div class="vb__in">
 <div class="vb-ft__grid">
  <div><div class="vb-ft__brand">{mark_svg(30)}vobratku.ru</div>
  <div class="vb-ft__copy">Попутные и обратные грузы для тех, кто едет.</div></div>
  <div class="vb-ft__cols">{body}</div>
 </div>
 <div class="vb-ft__copy">© 2026 vobratku.ru · Демонстрационный макет</div>
</div></footer>"""




def sec_hero_simple(badge, title_html, lead, ctas, chips_=None):
    css = """
.vb-hs{padding:clamp(40px,5.4vw,80px) 0 clamp(30px,4vw,52px)}
.vb-hs__h{font-size:clamp(36px,5vw,72px);line-height:1.04;letter-spacing:-.035em;font-weight:800;margin:22px 0 24px;max-width:18em}
.vb-hs__lead{max-width:44em}
.vb-hs__b{display:flex;gap:14px;flex-wrap:wrap;margin-top:32px}
.vb-hs__chips{display:flex;gap:22px;flex-wrap:wrap;margin-top:26px;font-size:14px;font-weight:600;color:var(--muted)}
@media (max-width:820px){.vb-hs__b .vb__btn{width:100%}}
"""
    chips = ""
    if chips_:
        chips = '<div class="vb-hs__chips">' + "".join(f"<span>{c}</span>" for c in chips_) + "</div>"
    btns = "".join(f'<a class="vb__btn{(" vb__btn--ghost" if i else "")}" href="#">{t}</a>'
                   for i, t in enumerate(ctas))
    return style(css) + f"""
<section class="vb vb-hs"><div class="vb__in">
 <div class="vb__eyebrow">{badge}</div>
 <h1 class="vb-hs__h">{title_html}</h1>
 <p class="vb__lead vb-hs__lead">{lead}</p>
 <div class="vb-hs__b">{btns}</div>
 {chips}
</div></section>"""


def sec_guarantee():
    css = """
.vb-gr{padding:clamp(40px,5vw,86px) 0;border-top:1px solid var(--line)}
.vb-gr__h{margin:16px 0 20px;max-width:20em}
.vb-gr__lead{max-width:48em}
.vb-gr__grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:clamp(28px,4vw,48px)}
.vb-gr__c{border:1px solid var(--line);border-radius:20px;padding:22px}
.vb-gr__n{width:38px;height:38px;border-radius:50%;background:var(--ink);color:var(--lime);
display:flex;align-items:center;justify-content:center;font-weight:800;font-size:15px}
.vb-gr__t{font-size:18px;font-weight:800;letter-spacing:-.02em;margin-top:16px}
.vb-gr__d{font-size:14px;line-height:1.55;color:var(--body);margin-top:8px}
.vb-gr__bar{display:flex;gap:8px;margin-top:38px;flex-wrap:wrap}
.vb-gr__seg{flex:1 1 120px;height:8px;border-radius:99px;background:var(--soft)}
.vb-gr__seg--on{background:var(--lime)}
.vb-gr__labels{display:flex;justify-content:space-between;gap:12px;margin-top:12px;font-size:12.5px;color:var(--muted);flex-wrap:wrap}
@media (max-width:900px){.vb-gr__grid{grid-template-columns:1fr 1fr}}
@media (max-width:560px){.vb-gr__grid{grid-template-columns:1fr}}
"""
    steps = [("1", "Резерв", "Грузовладелец включает гарантию в заявке — сумма резервируется на счёте сервиса."),
             ("2", "Рейс", "Перевозчик забирает груз. Статусы и фото фиксируются в приложении."),
             ("3", "Подтверждение", "Выгрузка подтверждена — деньги разблокируются."),
             ("4", "Выплата", "Перевозчику в течение рабочего дня. При споре — разбор с обеих сторон.")]
    body = "".join(f'<div class="vb-gr__c"><div class="vb-gr__n">{n}</div>'
                   f'<div class="vb-gr__t">{t}</div><p class="vb-gr__d">{d}</p></div>' for n, t, d in steps)
    segs = "".join('<div class="vb-gr__seg vb-gr__seg--on"></div>' for _ in range(4))
    return style(css) + f"""
<section class="vb vb-gr"><div class="vb__in">
 <div class="vb__eyebrow">Гарантия оплаты · 1,5 % от фрахта</div>
 <h2 class="vb__h2 vb-gr__h">Деньги двигаются только после выгрузки</h2>
 <p class="vb__lead vb-gr__lead">Это не страховка и не кредит. Это расчётный контур: фрахт резервируется
 на счёте сервиса и разблокируется перевозчику после подтверждения выгрузки.</p>
 <div class="vb-gr__grid">{body}</div>
 <div class="vb-gr__bar">{segs}</div>
 <div class="vb-gr__labels"><span>Фрахт 38 500 ₽</span><span>Резерв на счёте</span>
 <span>Выгрузка подтверждена</span><span>Выплата перевозчику</span></div>
</div></section>"""


def sec_faq():
    css = """
.vb-faq{padding:clamp(40px,5vw,80px) 0;border-top:1px solid var(--line)}
.vb-faq__h{margin:16px 0 28px}
.vb-faq__grid{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(18px,3vw,40px)}
.vb-faq__q{font-size:17px;font-weight:800;letter-spacing:-.01em}
.vb-faq__a{font-size:14px;line-height:1.6;color:var(--body);margin-top:8px}
@media (max-width:820px){.vb-faq__grid{grid-template-columns:1fr}}
"""
    qa = [("Обязателен ли взнос?", "Нет. Сервис бесплатный: можно не платить и пользоваться им дальше."),
          ("Как вы узнаёте сумму?", "1 % считается от фрахта в закрытом рейсе, сумма показывается сразу."),
          ("Что будет с теми, кто не платит?", "Ничего. Меньше приоритета в подборе обраток — и только.")]
    body = "".join(f'<div><div class="vb-faq__q">{q}</div><p class="vb-faq__a">{a}</p></div>' for q, a in qa)
    return style(css) + f"""
<section class="vb vb-faq"><div class="vb__in">
 <div class="vb__eyebrow">Частые вопросы</div>
 <h2 class="vb__h2 vb-faq__h">Честно о деньгах</h2>
 <div class="vb-faq__grid">{body}</div>
</div></section>"""


def sec_plans():
    css = """
.vb-pl{padding:clamp(36px,4vw,64px) 0}
.vb-pl__grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.vb-pl__c{border:1px solid var(--line);border-radius:26px;padding:28px;display:flex;flex-direction:column}
.vb-pl__c--on{background:var(--ink);border-color:var(--ink);color:#fff}
.vb-pl__tag{font-size:11px;font-weight:800;letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
.vb-pl__c--on .vb-pl__tag{color:var(--lime)}
.vb-pl__p{font-size:clamp(34px,3.6vw,46px);font-weight:800;letter-spacing:-.035em;margin-top:12px;line-height:1}
.vb-pl__per{font-size:14px;font-weight:600;color:var(--muted);margin-left:6px}
.vb-pl__c--on .vb-pl__per{color:#A9B8B1}
.vb-pl__d{font-size:14px;line-height:1.5;color:var(--muted);margin-top:14px;min-height:3em}
.vb-pl__c--on .vb-pl__d{color:#A9B8B1}
.vb-pl__list{display:grid;gap:14px;margin:22px 0 28px;font-size:14.5px;line-height:1.45}
.vb-pl__li{display:flex;gap:11px;align-items:flex-start}
.vb-pl__c--on .vb__ico{background:var(--lime)}
.vb-pl__list .vb__ico{background:#EAF7C6}
.vb-pl__c .vb__btn{margin-top:auto}
.vb-pl__note{margin-top:22px;font-size:13px;color:var(--muted);max-width:80ch}
@media (max-width:900px){.vb-pl__grid{grid-template-columns:1fr}}
"""
    plans = [
        ("Перевозчик", "0 ₽", "+ 1 % с рейса", "Всё для попутных загрузок — без оплаты на входе",
         ["Лента обраток по вашему маршруту", "Крюк в километрах и цена за км",
          "Контакты и отклики без лимитов", "Уведомления в Telegram",
          "1 % — только после выгрузки"], True, "Начать бесплатно", "vb__btn--lime"),
        ("Гарантия оплаты", "1,5 %", "от фрахта", "Деньги у сервиса до подтверждения выгрузки",
         ["Галочка в заявке", "Выплата за рабочий день", "Возврат, если рейс не состоялся",
          "Разбор спора с обеих сторон"], False, "Подробнее", "vb__btn--ghost"),
        ("PRO · автопаркам", "2 490 ₽", "/ мес", "Для парка от 3 машин и работы через API",
         ["10 машин и 5 сотрудников", "Пакетный подбор обраток", "Экспорт и API",
          "Документы для бухгалтерии"], False, "Обсудить", "vb__btn--ghost"),
    ]
    body = ""
    for tag, price, per, d, feats, on, cta, btn in plans:
        lis = "".join(f'<div class="vb-pl__li">{tick()}<span>{f}</span></div>' for f in feats)
        body += (f'<article class="vb-pl__c{" vb-pl__c--on" if on else ""}">'
                 f'<span class="vb-pl__tag">{tag}</span>'
                 f'<div class="vb-pl__p">{price}<span class="vb-pl__per">{per}</span></div>'
                 f'<p class="vb-pl__d">{d}</p><div class="vb-pl__list">{lis}</div>'
                 f'<a class="vb__btn vb__btn--wide {btn}" href="#">{cta}</a></article>')
    return style(css) + f"""
<section class="vb vb-pl"><div class="vb__in">
 <div class="vb-pl__grid">{body}</div>
 <p class="vb-pl__note">1 % — добровольный перевод после подтверждения выгрузки. Мы не удерживаем процент
 с расчётов и не блокируем рейсы за неоплаченный взнос.</p>
</div></section>"""


# ---------------------------------------------------------------- страницы
def page(title, desc, sections, active=""):
    head = f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>html,body{{margin:0;padding:0;background:#fff}}</style>
</head><body>
"""
    return head + "".join(sections) + "\n</body></html>\n"


def build():
    SITE.mkdir(parents=True, exist_ok=True)
    TILDA.mkdir(parents=True, exist_ok=True)
    for old in TILDA.glob("*.html"):
        old.unlink()

    PAGES = {
        "index": ("vobratku.ru — попутные и обратные грузы",
                  "Бесплатный поиск попутных и обратных грузов: крюк в километрах, цена за км, "
                  "1 % только после удачного рейса.",
                  [("header", sec_header("")), ("hero", sec_hero()), ("cifry", sec_metrics()),
                   ("tri-shaga", sec_steps()), ("kryuk", sec_hook()), ("lenta", sec_feed()),
                   ("tarif", sec_price_block()), ("cta", sec_cta()), ("footer", sec_footer())]),
        "tarify": ("Тарифы — vobratku.ru",
                   "Бесплатно навсегда, 1 % с удачного рейса, гарантия оплаты 1,5 %, PRO для автопарков.",
                   [("header", sec_header("Тарифы")),
                    ("hero", sec_hero_simple("Тарифы", 'Бесплатно. Дальше — 1 %<br>'
                                             '<span class="vb__mark">с удачного рейса.</span>',
                                             "Поиск, размещение, контакты и уведомления — бесплатно и без "
                                             "лимитов. Процент просим один раз: после подтверждённой "
                                             "выгрузки. Автоматически не списываем.",
                                             ["Начать бесплатно"], ["0 ₽ на входе", "без лимитов",
                                                                    "1 % по факту сделки"])),
                    ("plany", sec_plans()), ("faq", sec_faq()), ("cta", sec_cta()), ("footer", sec_footer())]),
        "kak-rabotaet": ("Как это работает — vobratku.ru",
                         "Маршрут, крюк в километрах, закрытие рейса и взнос 1 % — четыре шага сервиса.",
                         [("header", sec_header("Как это работает")),
                          ("hero", sec_hero_simple("Как это работает",
                                                   'От маршрута до <span class="vb__mark">закрытого рейса</span>',
                                                   "Водитель не листает тысячи заявок: он один раз указывает "
                                                   "маршрут, а сервис подбирает грузы на этом плече.",
                                                   ["Найти попутный груз"], ["2 минуты", "без подписки"])),
                          ("tri-shaga", sec_steps()), ("kryuk", sec_hook()),
                          ("lenta", sec_feed()), ("cta", sec_cta()), ("footer", sec_footer())]),
        "garantiya": ("Гарантия оплаты — vobratku.ru",
                      "Фрахт резервируется до выгрузки и приходит перевозчику в течение рабочего дня. 1,5 %.",
                      [("header", sec_header("Гарантия")),
                       ("hero", sec_hero_simple("1,5 % от фрахта · включается одной галочкой",
                                                'Деньги двигаются только<br>'
                                                '<span class="vb__mark">после выгрузки</span>',
                                                "Гарантия оплаты — не страховка и не кредит. Это расчётный "
                                                "контур: фрахт резервируется на счёте сервиса и "
                                                "разблокируется перевозчику после подтверждения выгрузки.",
                                                ["Включить гарантию"], ["выплата за день",
                                                                        "возврат при отмене"])),
                       ("sxema", sec_guarantee()), ("cta", sec_cta(
                           "Считайте не «на честном слове», а по схеме",
                           "Гарантия включается одной галочкой в заявке.", "Разместить груз",
                           "Стать перевозчиком", lime=False)), ("footer", sec_footer())]),
        "gruzovladelcam": ("Грузовладельцам — vobratku.ru",
                           "Машина уже едет в вашу сторону: занимайте свободное место и платите за место, "
                           "а не за отдельную фуру.",
                           [("header", sec_header("Грузовладельцам")),
                            ("hero", sec_hero_simple("Размещение груза бесплатно",
                                                     'Машина уже едет<br>'
                                                     '<span class="vb__mark">в вашу сторону</span>',
                                                     "Паллета, поддон, полфуры или полноценный рейс — "
                                                     "отправляйте попутно. Обычно на 15–30 % дешевле "
                                                     "отдельной машины.",
                                                     ["Разместить груз", "Я перевозчик"],
                                                     ["без лимита заявок", "оплата под защитой"])),
                            ("kryuk", sec_hook()), ("lenta", sec_feed()),
                            ("cta", sec_cta("Паллета найдёт место в машине, которая уже едет",
                                            "Размещение бесплатное, оплата — только за место в рейсе.",
                                            "Разместить груз", "Как это работает")),
                            ("footer", sec_footer())]),
    }

    hub_groups = []
    for slug, (title, desc, sections) in PAGES.items():
        (SITE / f"{slug}.html").write_text(
            page(title, desc, [h for _, h in sections]), encoding="utf-8")
        frags = []
        for i, (name, html) in enumerate(sections, start=1):
            fn = f"{slug}-{i:02d}-{name}.html"
            (TILDA / fn).write_text(html, encoding="utf-8")
            frags.append((fn, name))
        hub_groups.append((slug, title, frags))

    (TILDA / "index.html").write_text(hub(hub_groups), encoding="utf-8")
    print(f"✓ страниц: {len(PAGES)} · фрагментов: {len(list(TILDA.glob('*.html'))) - 1}")


def hub(groups):
    blocks = ""
    for slug, title, frags in groups:
        cards = "".join(
            f'<div class="card"><div><span class="kicker">{fn.split("-")[1] if fn[0].isdigit() else ""}</span>'
            f'<span class="nm">{name}</span></div>'
            f'<div class="acts"><a class="btn" href="{fn}" target="_blank">Открыть</a>'
            f'<a class="btn btn-ghost" href="{fn}" download>Скачать</a></div></div>'
            for fn, name in frags)
        blocks += (f'<h2>{slug}.html</h2><p class="sub">{title}</p>'
                   f'<a class="btn btn-ghost goto" href="/v2/{slug}.html" target="_blank">'
                   f'Смотреть страницу целиком</a>{cards}')

    return f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Импорт в Тильду · v2</title><style>
body{{margin:0;background:#F6F7F3;color:#0B1512;font-family:Manrope,'Segoe UI',Arial,sans-serif}}
.wrap{{max-width:880px;margin:0 auto;padding:40px 22px 90px}}
h1{{font-size:34px;letter-spacing:-.03em;margin:0 0 10px}}
h2{{font-size:20px;margin:38px 0 4px;letter-spacing:-.02em}}
.sub{{margin:0 0 12px;font-size:14px;color:#8A948E}}
p.lead{{font-size:16px;color:#55615B;max-width:66ch;line-height:1.6}}
.card{{background:#fff;border:1px solid #E4E7E1;border-radius:14px;padding:12px 16px;margin:8px 0;
display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}}
.kicker{{font-size:11px;color:#8A948E;font-weight:800;margin-right:10px}}
.nm{{font-size:14.5px;font-weight:600}}
.acts{{display:flex;gap:8px}}
.btn{{font-size:13px;font-weight:700;border-radius:99px;padding:8px 14px;background:#0B1512;color:#fff;
text-decoration:none;white-space:nowrap}}
.btn-ghost{{background:#fff;color:#0B1512;border:1.5px solid #E4E7E1}}
.goto{{display:inline-block}}
.note{{background:#fff;border-left:4px solid #C9F24E;border-radius:12px;padding:16px 18px;font-size:14.5px;
line-height:1.6;margin:22px 0}}
</style></head><body><div class="wrap">
<h1>Секции для Тильды · v2</h1>
<p class="lead">Белая тема. Каждая секция — отдельный HTML со встроенными стилями, без JavaScript.
Импортируйте по одной секции в свой Zero Block.</p>
<div class="note"><b>Порядок:</b><br>
1. Настройки сайта → Шрифты → загрузите Manrope (400/500/600/700/800).<br>
2. Страница → Zero Block → ⋮ → «Импорт из HTML» → «Ввести HTML» → вставьте код файла.<br>
3. Включите «Уменьшить вложенность групп» → «Добавить как новую группу».<br>
4. Ссылки кнопок замените на адреса своих страниц Тильды.
</div>
{blocks}
</div></body></html>"""


if __name__ == "__main__":
    build()
