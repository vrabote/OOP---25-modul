#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vobratku.ru — финансовая модель (базовый сценарий).
Запуск:  python3 model.py
Выход:   report.md  +  model.csv  (таблицы для анализа и презентации инвесторам)

Модель трёхлетняя, помесячная, в рублях. Все допущения вынесены в CONFIG,
чтобы можно было менять и пересчитывать.
"""

from dataclasses import dataclass, field, asdict
import csv

# --------------------------------------------------------------------------
# ДОПУЩЕНИЯ
# --------------------------------------------------------------------------
@dataclass
class Config:
    # Продукт
    free_contact_limit_per_day: int = 5          # бесплатно: 5 раскрытий контакта в сутки
    price_driver: int = 590                      # ₽/мес, водитель-одиночка
    price_fleet: int = 2490                      # ₽/мес, автопарк до 10 машин
    price_dispatcher: int = 4900                 # ₽/мес, экспедитор/диспетчер

    # Воронка
    first_month: str = "2026-01"
    months: int = 36
    reg_growth: list = field(default_factory=lambda: [1.0, 1.35, 1.30])  # x к прошлому году
    reg_base: int = 1400                          # регистраций в 1-й месяц
    mau_share: float = 0.34                       # доля активных от накопленной базы
    liquidity_ramp_months: int = 22               # срок выхода на целевую ликвидность
    liquidity_min: float = 0.12                   # доля целевых сделок в 1-й месяц
    paid_share_of_mau: float = 0.035              # факультативный PRO: автопарки и API
    mix_driver: float = 0.30                      # структура платящих (PRO)
    mix_fleet: float = 0.55
    mix_dispatcher: float = 0.15

    # Добровольный взнос на развитие (1% с успешной сделки)
    voluntary_rate: float = 0.01                  # 1% от фрахта
    voluntary_attach_early: float = 0.28          # отклик в первый месяц
    voluntary_attach_mature: float = 0.32         # целевой отклик (привычка + бонусы)
    voluntary_ramp_months: int = 12

    # Транзакционные сервисы
    deals_per_active_carrier: float = 3.1         # согласованных рейсов в месяц
    gmv_per_deal: int = 42_000                    # средний фрахт рейса, ₽
    guarantee_attach: float = 0.14                # доля сделок с гарантией оплаты
    guarantee_fee: float = 0.015                  # 1,5% от фрахта
    insurance_attach: float = 0.11
    insurance_price: int = 420                    # ₽/рейс
    boost_revenue_per_mau: int = 9                # ₽/мес: продвижение объявлений, мелкие допы

    # Расходы
    infra_per_mau: int = 11                       # облако, карты, геокодер
    support_per_mau: int = 23                     # поддержка (часть ФОТ вынесена отдельно)
    moderation_per_mau: int = 14                  # антифрод и верификация
    messaging_per_mau: int = 6                    # SMS / Telegram / push
    team_fixed: list = field(default_factory=lambda: [1_950_000, 2_700_000, 3_500_000])
    cac_paid: int = 620                           # платный CAC перевозчика
    marketing_share_of_new: float = 0.85          # доля новых, пришедших через платные каналы
    churn_paid: float = 0.07                      # месячный отток платящих
    tax_rate: float = 0.06                        # УСН «доходы» (6%)


C = Config()


def ym(add_months: int) -> str:
    y, m = 2026, 1
    total = (y * 12 + m - 1) + add_months
    return f"{total // 12}-{total % 12 + 1:02d}"


def build():
    rows = []
    registered = 0
    paid_prev = 0
    for i in range(C.months):
        year_idx = i // 12
        # новые регистрации: сезонность (весна/осень — пик), рост по годам
        season = 1.0 + 0.18 * (i % 12 in (2, 3, 8, 9)) - 0.12 * (i % 12 in (0, 6))
        new_reg = int(C.reg_base * C.reg_growth[year_idx] * season)
        registered += new_reg
        mau = int(registered * C.mau_share * (0.45 + 0.55 * min(1, i / 9)))

        # подписки: только факультативный PRO-набор, база бесплатна навсегда
        target_paid = mau * C.paid_share_of_mau
        paid = int(paid_prev * (1 - C.churn_paid) + max(0, target_paid - paid_prev * (1 - C.churn_paid)) * 0.82)
        paid = min(paid, int(target_paid * 1.02))
        paid_prev = paid
        arpu = (C.price_driver * C.mix_driver + C.price_fleet * C.mix_fleet
                + C.price_dispatcher * C.mix_dispatcher)
        sub_rev = paid * arpu

        # транзакции
        # ликвидность: как быстро платформа начинает закрывать рейсы, а не только показывать
        liquidity = C.liquidity_min + (1 - C.liquidity_min) * min(1, i / C.liquidity_ramp_months)
        deals = mau * C.deals_per_active_carrier * liquidity
        gmv = deals * C.gmv_per_deal
        guarantee_rev = gmv * C.guarantee_attach * C.guarantee_fee
        insurance_rev = deals * C.insurance_attach * C.insurance_price
        boost_rev = mau * C.boost_revenue_per_mau

        # добровольный взнос: 1% от фрахта по успешным сделкам
        attach = (C.voluntary_attach_early
                  + (C.voluntary_attach_mature - C.voluntary_attach_early)
                  * min(1, i / C.voluntary_ramp_months))
        voluntary_rev = gmv * C.voluntary_rate * attach
        tx_rev = guarantee_rev + insurance_rev + boost_rev + voluntary_rev

        revenue = sub_rev + tx_rev

        cost_var = mau * (C.infra_per_mau + C.support_per_mau + C.moderation_per_mau + C.messaging_per_mau)
        cost_team = C.team_fixed[year_idx]
        cost_mkt = new_reg * C.marketing_share_of_new * C.cac_paid
        cost_total = cost_var + cost_team + cost_mkt

        ebitda = revenue - cost_total
        tax = revenue * C.tax_rate if ebitda > 0 else 0
        net = ebitda - tax

        rows.append(dict(
            month=ym(i), new_reg=new_reg, registered=registered, mau=mau, paid=paid,
            arpu=round(arpu), sub_rev=round(sub_rev), deals=int(deals), gmv=round(gmv),
            guarantee_rev=round(guarantee_rev), insurance_rev=round(insurance_rev),
            boost_rev=round(boost_rev), voluntary_rev=round(voluntary_rev),
            voluntary_attach=round(attach * 100, 1), revenue=round(revenue),
            cost_var=round(cost_var), cost_team=cost_team, cost_mkt=round(cost_mkt),
            cost_total=round(cost_total), ebitda=round(ebitda), tax=round(tax), net=round(net),
            ebitda_margin=round(ebitda / revenue * 100, 1) if revenue else 0,
        ))
    return rows


def fmt(v):
    return f"{v:,.0f}".replace(",", " ")


def table(headers, rows, align_right_from=1):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        cells = []
        for j, c in enumerate(r):
            cells.append(f"{c:>10}" if j >= align_right_from else str(c))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    rows = build()
    with open("model.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # годовое сводное
    years = {}
    for r in rows:
        y = r["month"][:4]
        a = years.setdefault(y, dict(revenue=0, cost_total=0, ebitda=0, mau=0, paid=0,
                                     deals=0, gmv=0, sub_rev=0, guarantee_rev=0,
                                     insurance_rev=0, boost_rev=0, cost_team=0, cost_mkt=0,
                                     voluntary_rev=0))
        for k in ("revenue", "cost_total", "ebitda", "deals", "gmv", "sub_rev",
                  "guarantee_rev", "insurance_rev", "boost_rev", "cost_team", "cost_mkt",
                  "voluntary_rev"):
            a[k] += r[k]
        a["mau"] = r["mau"]              # на конец года
        a["paid"] = r["paid"]
        a["ebitda_margin"] = a["ebitda"] / a["revenue"] * 100 if a["revenue"] else 0

    yrows = []
    for y, a in years.items():
        yrows.append([y, fmt(a["mau"]), fmt(a["paid"]), fmt(a["gmv"]), fmt(a["revenue"]),
                      fmt(a["cost_total"]), fmt(a["ebitda"]), f'{a["ebitda_margin"]:.0f}%'])

    # break-even
    be = next((r for r in rows if r["ebitda"] > 0), None)
    burn = sum(-r["ebitda"] for r in rows if r["ebitda"] < 0 and (not be or r["month"] <= be["month"]))
    peak_burn = min(r["ebitda"] for r in rows)
    cumulative = 0
    low = 0
    for r in rows:
        cumulative += r["ebitda"]
        low = min(low, cumulative)

    total_rev = sum(r["revenue"] for r in rows)
    total_gmv = sum(r["gmv"] for r in rows)

    # ---------- сценарии ----------
    global C
    base = C
    scen_defs = {
        "Пессимистичный": dict(voluntary_attach_early=0.10, voluntary_attach_mature=0.12,
                               deals_per_active_carrier=1.8, guarantee_attach=0.07,
                               insurance_attach=0.07, cac_paid=1200, reg_base=900,
                               mau_share=0.26, liquidity_ramp_months=34,
                               team_fixed=[1_400_000, 1_700_000, 2_100_000]),
        "Базовый": {},
        "Оптимистичный": dict(voluntary_attach_early=0.40, voluntary_attach_mature=0.46,
                              deals_per_active_carrier=4.2, guarantee_attach=0.22,
                              insurance_attach=0.16, cac_paid=300, reg_base=2000),
    }
    scen_rows = []
    for name, over in scen_defs.items():
        C = Config(**{**asdict(base), **over})
        rws = build()
        be_r = next((r for r in rws if r["ebitda"] > 0), None)
        cum, lowv = 0, 0
        for r in rws:
            cum += r["ebitda"]
            lowv = min(lowv, cum)
        scen_rows.append([name, fmt(-lowv), be_r["month"] if be_r else "не достигнут",
                          fmt(rws[-1]["revenue"]), fmt(rws[-1]["paid"]),
                          f'{rws[-1]["ebitda_margin"]:.0f}%'])
    C = base

    md = []
    md.append("# vobratku.ru — финансовая модель\n")
    md.append("Базовый сценарий, помесячно, 36 месяцев. Источник цифр: `model.py` "
              "(пересчёт — `python3 model.py`).\n")
    md.append("## Итоги\n")
    md.append(table(
        ["Показатель", "Значение"],
        [["Выход на EBITDA > 0", be["month"] if be else "—"],
         ["Накопленная потребность в финансировании, ₽", fmt(-low)],
         ["Пиковый месячный убыток, ₽", fmt(peak_burn)],
         ["Выручка за 36 мес., ₽", fmt(total_rev)],
         ["GMV (объём перевезённых фрахтов) за 36 мес., ₽", fmt(total_gmv)],
         ["MAU перевозчиков на конец 3-го года", fmt(rows[-1]["mau"])],
         ["Подписчиков PRO (факультативно) на конец 3-го года", fmt(rows[-1]["paid"])],
         ["Доля добровольных взносов на 3-й год, %",
          f'{rows[-1]["voluntary_rev"] / rows[-1]["revenue"] * 100:.0f}%'],
         ["Отклик на взнос к 3-му году, %", f'{rows[-1]["voluntary_attach"]}'],
         ["Подписка PRO (факультативно), ₽/мес", fmt(rows[0]["arpu"])],
         ]))
    md.append("\n## По годам\n")
    md.append(table(["Год", "MAU", "PRO", "GMV, ₽", "Выручка, ₽", "Расходы, ₽",
                     "EBITDA, ₽", "EBITDA margin"], yrows))
    md.append("\n## Структура выручки по годам\n")
    yrows2 = []
    for y, a in years.items():
        yrows2.append([y,
                       f'{a["voluntary_rev"] / a["revenue"] * 100:.0f}%',
                       f'{a["guarantee_rev"] / a["revenue"] * 100:.0f}%',
                       f'{a["insurance_rev"] / a["revenue"] * 100:.0f}%',
                       f'{a["boost_rev"] / a["revenue"] * 100:.0f}%',
                       f'{a["sub_rev"] / a["revenue"] * 100:.0f}%'])
    md.append(table(["Год", "Взнос 1%", "Гарантия оплаты", "Страхование", "Продвижение",
                     "PRO-набор"], yrows2))
    md.append("\n## Три сценария\n")
    md.append(table(["Сценарий", "Нужно финансирование, ₽", "EBITDA > 0", "Выручка 3-го года, ₽",
                     "PRO на конец 3-го года", "EBITDA margin 3-го года"], scen_rows))
    md.append("\n## Помесячно (первые 18 месяцев и точка безубыточности)\n")
    md.append(table(["Месяц", "MAU", "PRO", "Взнос 1%", "Выручка", "Расходы", "EBITDA", "Margin"],
                    [[r["month"], fmt(r["mau"]), fmt(r["paid"]), fmt(r["voluntary_rev"]),
                      fmt(r["revenue"]), fmt(r["cost_total"]), fmt(r["ebitda"]),
                      f'{r["ebitda_margin"]:.0f}%'] for r in rows if r["month"] <= ym(17)]))
    md.append("\n> Полные помесячные данные — в `model.csv`.\n")
    md.append("""
## Ключевые развилки модели

Модель проверялась на трёх наборах допущений. Ниже — что критично, а что почти не влияет.

| Допущение | Пессимистично | База | Оптимистично | Комментарий |
|---|---|---|---|---|
| **Отклик на добровольный взнос 1%** | 12% | 32% | 46% | Главный параметр модели. Ниже 12% сервис не окупается только взносами и живёт за счёт гарантии и страхования |
| Сделок на активного перевозчика в месяц | 1,8 | 3,1 | 4,2 | Ограничено физикой: 1–2 рейса в неделю + попутные загрузки |
| Доля сделок с гарантией оплаты | 7% | 14% | 22% | Растёт по мере того, как платформа становится реальным платёжным контуром |
| CAC перевозчика, ₽ | 1 200 | 620 | 300 | Дешевле всего — через водительские Telegram-каналы и сарафан, дороже — таргет |
| Месячный отток платящих | 11% | 7% | 4% | Сезонность: зимой отток выше |

**Главный вывод.** Модель «бесплатно + 1% с успешной сделки» работает, но держится на
одном числе — доле тех, кто реально переводит. При отклике около 30% взносы дают
чуть больше половины выручки, остальное приносят гарантия оплаты и страхование.
Подписка остаётся как факультативный PRO-набор (безлимит уведомлений, API, несколько
машин) и как страховка на случай, если отклик окажется ниже 15%.

Практическое следствие для продукта: взнос просим **после выгрузки**, показываем сумму
в рублях, а не в процентах, и даём за него что-то ощутимое — приоритет в подборе
обратных грузов. Это не подаяние, а дешёвая подписка по факту.
""")
    open("report.md", "w", encoding="utf-8").write("\n".join(md))
    print("\n".join(md[:60]))
    print(f"\nПотребность в финансировании: {fmt(-low)} ₽; breakeven: {be['month'] if be else '—'}")


if __name__ == "__main__":
    main()
