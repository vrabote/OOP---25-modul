/* ==========================================================================
   ВОбратку · vobratku.ru — скрипты (без зависимостей)
   Для Tilda: вставить в Настройки страницы → HTML-код для BODY (footer)
   Все функции «падают мягко»: отсутствующие элементы игнорируются.
   ========================================================================== */
(function () {
  'use strict';

  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var MONTHS_G = ['янв', 'фев', 'мар', 'апр', 'мая', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек'];

  /* ---------- Тост ---------- */
  var toastEl = null, toastTimer = null;
  function toast(msg) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'toast';
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    requestAnimationFrame(function () { toastEl.classList.add('show'); });
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 3200);
  }

  /* ---------- Мобильное меню ---------- */
  var burger = $('.burger'), nav = $('.main-nav');
  if (burger && nav) {
    burger.addEventListener('click', function () {
      burger.classList.toggle('open');
      nav.classList.toggle('open');
    });
    $$('a', nav).forEach(function (a) {
      a.addEventListener('click', function () {
        burger.classList.remove('open');
        nav.classList.remove('open');
      });
    });
  }

  /* ---------- FAQ (аккордеон) ---------- */
  $$('.faq-item').forEach(function (item) {
    var q = $('.faq-q', item), a = $('.faq-a', item);
    if (!q || !a) return;
    q.addEventListener('click', function () {
      var isOpen = item.classList.contains('open');
      $$('.faq-item.open').forEach(function (other) {
        other.classList.remove('open');
        var oa = $('.faq-a', other);
        if (oa) oa.style.maxHeight = null;
      });
      if (!isOpen) {
        item.classList.add('open');
        a.style.maxHeight = a.scrollHeight + 'px';
      }
    });
  });

  /* ---------- Табы в hero (главная) ---------- */
  var tabs = $$('.hero-tab');
  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      tabs.forEach(function (t) { t.classList.remove('active'); });
      tab.classList.add('active');
      var role = tab.getAttribute('data-role');
      var btn = $('#heroSubmit');
      var hint = $('#heroHint');
      if (btn) btn.textContent = role === 'driver' ? 'Указать маршрут' : 'Найти груз';
      if (hint) {
        hint.textContent = role === 'driver'
          ? 'Укажем грузы под ваш маршрут и пришлём в Telegram'
          : 'Машины по маршруту находят за минуты — размещение бесплатное';
      }
    });
  });

  /* ---------- Форма поиска в hero → биржа с параметрами ---------- */
  var heroForm = $('#heroSearch');
  if (heroForm) {
    heroForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var activeTab = $('.hero-tab.active');
      var role = activeTab ? activeTab.getAttribute('data-role') : 'shipper';
      var from = ($('#heroFrom') || {}).value || '';
      var to = ($('#heroTo') || {}).value || '';
      if (role === 'driver') {
        var params = new URLSearchParams();
        if (from) params.set('from', from);
        if (to) params.set('to', to);
        window.location.href = 'dlya-perevozchikov.html?' + params.toString() + '#route-form';
      } else {
        var q = new URLSearchParams();
        if (from) q.set('from', from);
        if (to) q.set('to', to);
        window.location.href = 'birzha.html?' + q.toString();
      }
    });
  }

  /* ---------- Счётчики ---------- */
  function animateCount(el) {
    var target = parseFloat(el.getAttribute('data-count'));
    if (isNaN(target)) return;
    var decimals = parseInt(el.getAttribute('data-decimals') || '0', 10);
    var suffix = el.getAttribute('data-suffix') || '';
    var duration = 1300, start = null;
    function frame(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / duration, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      var val = target * eased;
      el.textContent = val.toFixed(decimals).replace('.', ',') + suffix;
      if (p < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }
  var counters = $$('[data-count]');
  if (counters.length && 'IntersectionObserver' in window) {
    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { animateCount(en.target); co.unobserve(en.target); }
      });
    }, { threshold: 0.4 });
    counters.forEach(function (c) { co.observe(c); });
  } else {
    counters.forEach(animateCount);
  }

  /* ---------- Появление секций при скролле ---------- */
  var reveals = $$('.reveal');
  if (reveals.length && 'IntersectionObserver' in window) {
    var ro = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('visible'); ro.unobserve(en.target); }
      });
    }, { threshold: 0.12 });
    reveals.forEach(function (r) { ro.observe(r); });
  } else {
    reveals.forEach(function (r) { r.classList.add('visible'); });
  }

  /* ---------- Демо-отправка форм ---------- */
  function bindDemoForm(form, onSuccess) {
    if (!form) return;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var valid = true;
      $$('[required]', form).forEach(function (input) {
        input.classList.remove('input-error');
        var ok = input.type === 'checkbox' ? input.checked : String(input.value).trim().length > 0;
        if (!ok) { valid = false; input.classList.add('input-error'); }
      });
      if (!valid) { toast('Заполните обязательные поля'); return; }
      if (onSuccess) onSuccess(form);
      else {
        form.closest('.form-card') ? form.closest('.form-card').classList.add('submitted') : null;
        toast('Заявка отправлена (демо-режим)');
      }
    });
    $$('[required]', form).forEach(function (input) {
      input.addEventListener('input', function () { input.classList.remove('input-error'); });
      input.addEventListener('change', function () { input.classList.remove('input-error'); });
    });
  }

  $$('.js-demo-form').forEach(function (form) { bindDemoForm(form); });

  /* ---------- Биржа грузов ---------- */
  var LOADS = [
    { id: 1,  from: 'Москва',        to: 'Казань',           date: '2026-12-06', weight: 20,   volume: 82,   body: 'Тент',          type: 'FTL',     cargo: 'Стройматериалы',      price: 60000,  note: 'за рейс' },
    { id: 2,  from: 'Екатеринбург',  to: 'Казань',           date: '2026-12-06', weight: 8,    volume: 30,   body: 'Тент',          type: 'попутка', cargo: 'Оборудование',         price: 32000,  note: 'догрузка' },
    { id: 3,  from: 'Краснодар',     to: 'Москва',           date: '2026-12-05', weight: 10,   volume: 60,   body: 'Рефрижератор', type: 'FTL',     cargo: 'Овощи, фрукты',        price: 115000, note: 'за рейс' },
    { id: 4,  from: 'Санкт-Петербург', to: 'Нижний Новгород', date: '2026-12-07', weight: 20,   volume: 86,   body: 'Тент',          type: 'FTL',     cargo: 'Лесоматериалы',       price: 78000,  note: 'за рейс' },
    { id: 5,  from: 'Казань',        to: 'Самара',           date: '2026-12-05', weight: 3,    volume: 14,   body: 'Изотерм',       type: 'LTL',     cargo: 'Продукты питания',    price: 14000,  note: 'сборный груз' },
    { id: 6,  from: 'Москва',        to: 'Ростов-на-Дону',   date: '2026-12-08', weight: 20,   volume: 92,   body: 'Бортовой',      type: 'FTL',     cargo: 'Металлопрокат',       price: null,   note: 'по договорённости' },
    { id: 7,  from: 'Челябинск',     to: 'Уфа',              date: '2026-12-08', weight: 15,   volume: 40,   body: 'Бортовой',      type: 'попутка', cargo: 'Пиломатериалы',       price: 36000,  note: 'догрузка' },
    { id: 8,  from: 'Краснодар',     to: 'Воронеж',          date: '2026-12-05', weight: 5,    volume: 38,   body: 'Рефрижератор', type: 'LTL',     cargo: 'Замороженная продукция', price: 42000, note: 'сборный груз' },
    { id: 9,  from: 'Нижний Новгород', to: 'Рязань',         date: '2026-12-06', weight: 4,    volume: 18,   body: 'Фургон',        type: 'LTL',     cargo: 'Бытовая техника',     price: 21000,  note: 'за рейс' },
    { id: 10, from: 'Самара',        to: 'Уфа',              date: '2026-12-07', weight: 12,   volume: 55,   body: 'Тент',          type: 'попутка', cargo: 'Запчасти, шины',      price: 28000,  note: 'догрузка' },
    { id: 11, from: 'Москва',        to: 'Санкт-Петербург',  date: '2026-12-05', weight: 20,   volume: 86,   body: 'Тент',          type: 'FTL',     cargo: 'Паллетированный груз', price: 45000, note: 'за рейс' },
    { id: 12, from: 'Екатеринбург',  to: 'Новосибирск',      date: '2026-12-09', weight: 20,   volume: 90,   body: 'Тент',          type: 'FTL',     cargo: 'Негабаритный груз',   price: 95000,  note: 'за рейс' }
  ];

  var grid = $('#loadGrid');
  if (grid) {
    var state = { from: '', to: '', date: '', body: '', type: '', onlyPoputka: false, sort: 'date', shown: 6 };
    var PAGE = 6;

    // Стартовые фильтры из URL (?from=..&to=..)
    try {
      var sp = new URLSearchParams(window.location.search);
      if (sp.get('from')) { state.from = sp.get('from'); var f1 = $('#fFrom'); if (f1) f1.value = state.from; }
      if (sp.get('to')) { state.to = sp.get('to'); var f2 = $('#fTo'); if (f2) f2.value = state.to; }
    } catch (e) {}

    var MONTHS = ['янв', 'фев', 'мар', 'апр', 'мая', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек'];
    function fmtDate(iso) {
      var d = new Date(iso + 'T00:00:00');
      return d.getDate() + ' ' + MONTHS[d.getMonth()];
    }
    function fmtPrice(l) {
      if (l.price == null) return 'По договорённости';
      return l.price.toLocaleString('ru-RU') + ' ₽';
    }
    function badgeClass(t) {
      if (t === 'FTL') return 'badge-ftl';
      if (t === 'LTL') return 'badge-ltl';
      return 'badge-poputka';
    }

    function applyFilters() {
      return LOADS.filter(function (l) {
        if (state.from && l.from.toLowerCase().indexOf(state.from.toLowerCase()) === -1) return false;
        if (state.to && l.to.toLowerCase().indexOf(state.to.toLowerCase()) === -1) return false;
        if (state.date && l.date < state.date) return false;
        if (state.body && l.body !== state.body) return false;
        if (state.type && l.type !== state.type) return false;
        if (state.onlyPoputka && l.type !== 'попутка') return false;
        return true;
      }).sort(function (a, b) {
        if (state.sort === 'price') {
          var pa = a.price == null ? Infinity : a.price;
          var pb = b.price == null ? Infinity : b.price;
          return pa - pb;
        }
        return a.date < b.date ? -1 : a.date > b.date ? 1 : a.id - b.id;
      });
    }

    function render() {
      var list = applyFilters();
      var countEl = $('#loadCount');
      if (countEl) countEl.innerHTML = 'Найдено: <b>' + list.length + '</b> ' + plural(list.length, ['груз', 'груза', 'грузов']);
      var visible = list.slice(0, state.shown);
      grid.innerHTML = visible.map(function (l) {
        return '' +
          '<article class="load-card">' +
            '<div class="load-badges">' +
              '<span class="badge ' + badgeClass(l.type) + '">' + (l.type === 'попутка' ? 'попутка' : l.type) + '</span>' +
            '</div>' +
            '<div class="load-route">' + l.from + ' <span class="arrow">→</span> ' + l.to + '</div>' +
            '<div class="load-cargo">' + l.cargo + '</div>' +
            '<div class="load-meta">' +
              '<div><span class="k">Погрузка:</span> <b>' + fmtDate(l.date) + '</b></div>' +
              '<div><span class="k">Кузов:</span> <b>' + l.body + '</b></div>' +
              '<div><span class="k">Вес:</span> <b>' + l.weight + ' т</b></div>' +
              '<div><span class="k">Объём:</span> <b>' + l.volume + ' м³</b></div>' +
            '</div>' +
            '<div class="load-footer">' +
              '<div class="load-price">' + fmtPrice(l) + '<small>' + l.note + '</small></div>' +
              '<button class="btn btn-outline btn-sm js-contacts" type="button">Показать контакты</button>' +
            '</div>' +
          '</article>';
      }).join('');
      var moreBtn = $('#loadMore');
      if (moreBtn) moreBtn.style.display = list.length > state.shown ? 'inline-flex' : 'none';
      var empty = $('#loadEmpty');
      if (empty) empty.classList.toggle('show', list.length === 0);
      $$('.js-contacts', grid).forEach(function (b) {
        b.addEventListener('click', function () {
          toast('Контакты откроются после регистрации — функция скоро');
        });
      });
    }

    function plural(n, forms) {
      var n1 = n % 10, n2 = n % 100;
      if (n1 === 1 && n2 !== 11) return forms[0];
      if (n1 >= 2 && n1 <= 4 && (n2 < 12 || n2 > 14)) return forms[1];
      return forms[2];
    }

    var btnApply = $('#filtersApply');
    if (btnApply) btnApply.addEventListener('click', function () {
      state.from = ($('#fFrom') || {}).value || '';
      state.to = ($('#fTo') || {}).value || '';
      state.date = ($('#fDate') || {}).value || '';
      state.body = ($('#fBody') || {}).value || '';
      state.type = ($('#fType') || {}).value || '';
      var pop = $('#fPoputka');
      state.onlyPoputka = !!(pop && pop.checked);
      state.shown = PAGE;
      render();
      toast('Фильтры применены');
    });

    var btnReset = $('#filtersReset');
    if (btnReset) btnReset.addEventListener('click', function () {
      ['#fFrom', '#fTo', '#fDate'].forEach(function (s) { var el = $(s); if (el) el.value = ''; });
      ['#fBody', '#fType'].forEach(function (s) { var el = $(s); if (el) el.value = ''; });
      var pop = $('#fPoputka'); if (pop) pop.checked = false;
      state = { from: '', to: '', date: '', body: '', type: '', onlyPoputka: false, sort: state.sort, shown: PAGE };
      render();
    });

    var sortSel = $('#sortSelect');
    if (sortSel) sortSel.addEventListener('change', function () { state.sort = sortSel.value; state.shown = PAGE; render(); });

    var moreBtn = $('#loadMore');
    if (moreBtn) moreBtn.addEventListener('click', function () { state.shown += PAGE; render(); });

    render();
  }

  /* ---------- Живое превью карточки (страница «Разместить груз») ---------- */
  var previewRoute = $('#pvRoute');
  if (previewRoute) {
    var pv = {
      from: $('#pvFrom'), to: $('#pvTo'), date: $('#pvDate'), body: $('#pvBody'),
      weight: $('#pvWeight'), volume: $('#pvVolume'), cargo: $('#pvCargo'), price: $('#pvPrice')
    };
    function syncPreview() {
      var g = function (id) { var el = $('#' + id); return el ? el.value.trim() : ''; };
      if (pv.from) pv.from.textContent = g('acFrom') || 'Откуда';
      if (pv.to) pv.to.textContent = g('acTo') || 'Куда';
      if (pv.date) {
        var d = g('acDate');
        pv.date.textContent = d ? fmtDate(d) : 'дата погрузки';
      }
      if (pv.body) pv.body.textContent = g('acBody') || 'любой кузов';
      if (pv.weight) { var w = g('acWeight'); pv.weight.textContent = w ? w + ' т' : 'вес —'; }
      if (pv.volume) { var v = g('acVolume'); pv.volume.textContent = v ? v + ' м³' : 'объём —'; }
      if (pv.cargo) pv.cargo.textContent = g('acCargo') || 'Название груза';
      if (pv.price) {
        var mode = ($('input[name="priceMode"]:checked') || {}).value;
        var amount = g('acPrice');
        if (mode === 'negotiable' || !amount) pv.price.textContent = 'По договорённости';
        else pv.price.textContent = Number(amount).toLocaleString('ru-RU') + ' ₽' + (mode === 'perKm' ? '/км' : '');
      }
    }
    ['acFrom', 'acTo', 'acDate', 'acBody', 'acWeight', 'acVolume', 'acCargo', 'acPrice'].forEach(function (id) {
      var el = $('#' + id);
      if (el) { el.addEventListener('input', syncPreview); el.addEventListener('change', syncPreview); }
    });
    $$('input[name="priceMode"]').forEach(function (r) { r.addEventListener('change', syncPreview); });
    syncPreview();
  }

  function fmtDate(iso) {
    var d = new Date(iso + 'T00:00:00');
    if (isNaN(d)) return 'дата погрузки';
    return d.getDate() + ' ' + MONTHS_G[d.getMonth()];
  }
  /* ---------- Успешная отправка формы «указать маршрут» ---------- */
  var routeForm = $('#routeForm');
  if (routeForm) {
    bindDemoForm(routeForm, function (form) {
      form.closest('.form-card').classList.add('submitted');
      toast('Маршрут сохранён — пришлём подходящие грузы');
    });
  }

  /* ---------- Подстановка маршрута из URL на страницах ---------- */
  try {
    var params = new URLSearchParams(window.location.search);
    var pFrom = params.get('from'), pTo = params.get('to');
    ['rfFrom', 'acFromPrefill'].forEach(function () {});
    var rfFrom = $('#rfFrom'), rfTo = $('#rfTo');
    if (rfFrom && pFrom) rfFrom.value = pFrom;
    if (rfTo && pTo) rfTo.value = pTo;
  } catch (e) {}

  /* ---------- Кнопки «скоро» (вход в кабинеты) ---------- */
  $$('.js-soon').forEach(function (btn) {
    btn.addEventListener('click', function () {
      toast('Вход и регистрация откроются после запуска личного кабинета');
    });
  });

  /* ---------- Год в футере ---------- */
  $$('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });

  /* ---------- Активный пункт меню ---------- */
  var path = window.location.pathname.split('/').pop() || 'index.html';
  $$('.main-nav a').forEach(function (a) {
    var href = a.getAttribute('href') || '';
    if (href === path || (path === '' && href === 'index.html')) a.classList.add('active');
  });
})();