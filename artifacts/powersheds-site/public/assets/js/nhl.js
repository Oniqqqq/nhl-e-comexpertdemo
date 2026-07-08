/* Интерактив и анимации прототипа ГК «НХЛ»
   (шапка, мегаменю, hero-слайдер, закрашивание текста по скроллу,
   бегущие строки, табы товаров, карусели, блок поддержки) */
(function () {
  'use strict';

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var EASE = 'cubic-bezier(0.22, 1, 0.36, 1)';

  /* ========================================================
     ШАПКА: sticky-состояние + скрытие при скролле вниз
  ======================================================== */
  function initHeader() {
    var wrap = $('[data-nhl-header]');
    if (!wrap) return;
    var lastY = window.scrollY;
    function onScroll() {
      var y = window.scrollY;
      wrap.setAttribute('data-state', y > 60 ? 'scrolled' : 'not-scrolled');
      if (y > lastY + 4 && y > 250 && !wrap.hasAttribute('data-menu-open')) {
        wrap.setAttribute('data-visibility', 'hidden');
      } else if (y < lastY - 4 || y <= 250) {
        wrap.setAttribute('data-visibility', 'show');
      }
      lastY = y;
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* ========================================================
     МЕГАМЕНЮ ШАПКИ
  ======================================================== */
  function initNav() {
    var header = $('[data-nhl-header]');
    var triggers = $$('[data-nhl-nav]');
    var panels = $$('[data-nhl-menu]');
    if (!triggers.length || !panels.length) return;
    var closeTimer = null;

    function panelFor(key) {
      return panels.filter(function (p) { return p.getAttribute('data-nhl-menu') === key; })[0];
    }
    function closeAll() {
      triggers.forEach(function (b) {
        b.setAttribute('data-state', 'closed');
        b.setAttribute('aria-expanded', 'false');
      });
      panels.forEach(function (p) { p.classList.add('hidden'); });
      if (header) header.removeAttribute('data-menu-open');
    }
    function open(key) {
      clearTimeout(closeTimer);
      triggers.forEach(function (b) {
        var on = b.getAttribute('data-nhl-nav') === key;
        b.setAttribute('data-state', on ? 'open' : 'closed');
        b.setAttribute('aria-expanded', on ? 'true' : 'false');
      });
      panels.forEach(function (p) {
        p.classList.toggle('hidden', p.getAttribute('data-nhl-menu') !== key);
      });
      if (header) header.setAttribute('data-menu-open', '');
    }
    function scheduleClose() {
      clearTimeout(closeTimer);
      closeTimer = setTimeout(closeAll, 180);
    }

    triggers.forEach(function (btn) {
      var key = btn.getAttribute('data-nhl-nav');
      btn.addEventListener('mouseenter', function () { open(key); });
      btn.addEventListener('click', function () {
        if (btn.getAttribute('data-state') === 'open') closeAll(); else open(key);
      });
      btn.addEventListener('mouseleave', scheduleClose);
    });
    panels.forEach(function (p) {
      p.addEventListener('mouseenter', function () { clearTimeout(closeTimer); });
      p.addEventListener('mouseleave', scheduleClose);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeAll();
    });

    /* Мобильное меню: собираем панель из тех же данных */
    var burger = $('button[aria-controls="radix-:r2:"]');
    if (burger) {
      var mob = document.createElement('div');
      mob.className = 'nhl-mobile-menu hidden theme-dark bg-background text-foreground';
      var inner = '';
      triggers.forEach(function (btn) {
        var key = btn.getAttribute('data-nhl-nav');
        var panel = panelFor(key);
        if (!panel) return;
        inner += '<div class="nhl-mob-group"><div class="nhl-mob-label font-headings text-xs uppercase">'
          + btn.textContent + '</div>';
        $$('a', panel).forEach(function (a) {
          var title = a.querySelector('.text-sm');
          inner += '<a class="nhl-mob-link" href="' + a.getAttribute('href') + '">'
            + (title ? title.textContent : a.textContent) + '</a>';
        });
        inner += '</div>';
      });
      inner += '<div class="nhl-mob-group"><a class="nhl-mob-link" href="https://gk-nhl.ru/contacts/maps/">Контакты</a>'
        + '<a class="nhl-mob-link" href="tel:+78312883884">+7 831 2-883-884</a></div>';
      mob.innerHTML = inner;
      var headerEl = $('[data-nhl-header]');
      if (headerEl) headerEl.appendChild(mob);
      burger.addEventListener('click', function () {
        var opened = !mob.classList.contains('hidden');
        mob.classList.toggle('hidden', opened);
        burger.setAttribute('aria-expanded', String(!opened));
      });
    }
  }

  /* ========================================================
     ПОСЛОВНОЕ ПОЯВЛЕНИЕ (data-nhl-words)
  ======================================================== */
  function buildWords(el) {
    if (el.getAttribute('data-nhl-built')) return;
    var text = el.textContent.replace(/\s+/g, ' ').trim();
    el.setAttribute('data-nhl-built', '1');
    var sr = '<span class="sr-only">' + text + '</span>';
    var words = text.split(' ').map(function (w) {
      return '<span><span class="-mb-2 inline-block overflow-hidden"><span class="nhl-word -mt-2 mb-2 inline-block" style="opacity:0;transform:translateY(110%)">' + w + '</span></span></span>';
    }).join(' ');
    el.innerHTML = sr + '<div aria-hidden="true">' + words + '</div>';
  }
  function revealWords(el, delay) {
    $$('.nhl-word', el).forEach(function (w, i) {
      w.style.transition = 'opacity .7s ' + EASE + ' ' + (delay + i * 70) + 'ms, transform .7s ' + EASE + ' ' + (delay + i * 70) + 'ms';
      w.style.opacity = '1';
      w.style.transform = 'translateY(0)';
    });
  }
  function resetWords(el) {
    $$('.nhl-word', el).forEach(function (w) {
      w.style.transition = 'none';
      w.style.opacity = '0';
      w.style.transform = 'translateY(110%)';
    });
  }

  /* ========================================================
     HERO-СЛАЙДЕР с кнопками-иконками департаментов
  ======================================================== */
  function initHero() {
    var heroNav = $('[data-nhl-hero-nav]');
    if (!heroNav) return;
    var emblaRoot = $('.embla.relative.theme-dark');
    var container = emblaRoot && $('.embla__container', emblaRoot);
    if (!container) return;
    var slides = Array.prototype.slice.call(container.children);
    var btns = $$('[data-nhl-slide-to]', heroNav);
    var idx = -1;
    var timer = null;
    var INTERVAL = 7000;

    $$('[data-nhl-words]', container).forEach(buildWords);

    function activate(slide) {
      var tag = $('[data-nhl-tagline]', slide);
      var cta = $('[data-nhl-cta]', slide);
      var words = $('[data-nhl-words]', slide);
      if (tag) {
        tag.style.transition = 'opacity .6s ' + EASE + ' .1s, transform .6s ' + EASE + ' .1s';
        tag.style.opacity = '1';
        tag.style.transform = 'translateY(0)';
      }
      if (words) revealWords(words, 250);
      if (cta) {
        cta.style.transition = 'opacity .6s ' + EASE + ' .55s, transform .6s ' + EASE + ' .55s';
        cta.style.opacity = '1';
        cta.style.transform = 'translateY(0)';
      }
      var rot = $('[data-nhl-rotator]', slide);
      if (rot) {
        rot.style.transition = 'opacity .6s ' + EASE + ' .5s, transform .6s ' + EASE + ' .5s';
        rot.style.opacity = '1';
        rot.style.transform = 'translateY(0)';
      }
      $$('[data-nhl-words]', slide).forEach(function (w) { revealWords(w, 250); });
    }
    function deactivate(slide) {
      var tag = $('[data-nhl-tagline]', slide);
      var cta = $('[data-nhl-cta]', slide);
      if (tag) { tag.style.transition = 'none'; tag.style.opacity = '0'; tag.style.transform = 'translateY(-20px)'; }
      if (cta) { cta.style.transition = 'none'; cta.style.opacity = '0'; cta.style.transform = 'translateY(40px)'; }
      $$('[data-nhl-words]', slide).forEach(resetWords);
      var rot = $('[data-nhl-rotator]', slide);
      if (rot) { rot.style.transition = 'none'; rot.style.opacity = '0'; rot.style.transform = 'translateY(0.75em)'; }
    }

    function goTo(n, manual) {
      if (n === idx) return;
      var prev = idx;
      idx = (n + slides.length) % slides.length;
      var w = emblaRoot.clientWidth;
      container.style.transition = prev < 0 || REDUCED ? 'none' : 'transform .8s ' + EASE;
      container.style.transform = 'translate3d(' + (-idx * w) + 'px, 0, 0)';
      btns.forEach(function (b, i) {
        b.classList.toggle('bg-primary', i === idx);
        b.classList.toggle('text-primary-foreground', i === idx);
      });
      slides.forEach(function (s, i) { if (i !== idx) deactivate(s); });
      if (REDUCED) {
        $$('[data-nhl-tagline],[data-nhl-cta],[data-nhl-rotator]', slides[idx]).forEach(function (el) {
          el.style.transition = 'none'; el.style.opacity = '1'; el.style.transform = 'none';
        });
        $$('.nhl-word', slides[idx]).forEach(function (word) {
          word.style.transition = 'none'; word.style.opacity = '1'; word.style.transform = 'none';
        });
      } else {
        setTimeout(function () { activate(slides[idx]); }, prev < 0 ? 100 : 350);
      }
      if (manual) restartTimer();
    }
    function restartTimer() {
      clearInterval(timer);
      if (REDUCED) return;
      timer = setInterval(function () {
        if (document.hidden) return;
        goTo(idx + 1);
      }, INTERVAL);
    }

    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        goTo(parseInt(b.getAttribute('data-nhl-slide-to'), 10), true);
      });
    });
    window.addEventListener('resize', function () {
      container.style.transition = 'none';
      container.style.transform = 'translate3d(' + (-idx * emblaRoot.clientWidth) + 'px, 0, 0)';
    });

    goTo(0);
    restartTimer();

    /* ротатор слов на брендовом слайде */
    var rotator = $('[data-nhl-rotator]');
    if (rotator && !REDUCED) {
      var wordEls = $$('div > div', rotator);
      if (wordEls.length > 1) {
        var wi = 0;
        setInterval(function () {
          if (document.hidden) return;
          wordEls[wi].style.transition = 'opacity .4s ease';
          wordEls[wi].style.opacity = '0';
          wi = (wi + 1) % wordEls.length;
          wordEls[wi].style.transition = 'opacity .4s ease .15s';
          wordEls[wi].style.opacity = '1';
        }, 2200);
      }
    }
  }

  /* ========================================================
     ЗАКРАШИВАНИЕ ТЕКСТА ПО СКРОЛЛУ (data-nhl-fill)
  ======================================================== */
  function initFill() {
    var els = $$('[data-nhl-fill]');
    if (!els.length) return;
    els.forEach(function (el) {
      var text = el.textContent.replace(/\s+/g, ' ').trim();
      var sr = '<span class="sr-only">' + text + '</span>';
      var words = text.split(' ').map(function (w) {
        var letters = w.split('').map(function (ch) {
          return '<span class="relative"><span class="absolute opacity-20">' + ch + '</span>'
            + '<span class="nhl-letter transition-opacity" style="opacity:0">' + ch + '</span></span>';
        }).join('');
        return '<span class="inline-block">' + letters + '</span>';
      }).join(' ');
      el.innerHTML = sr + '<span aria-hidden="true">' + words + '</span>';
    });

    if (REDUCED) {
      els.forEach(function (el) {
        $$('.nhl-letter', el).forEach(function (l) { l.style.opacity = '1'; });
      });
      return;
    }

    var items = els.map(function (el) {
      return { el: el, letters: $$('.nhl-letter', el), shown: -1 };
    });
    var ticking = false;
    function update() {
      ticking = false;
      var vh = window.innerHeight;
      items.forEach(function (it) {
        var r = it.el.getBoundingClientRect();
        if (r.bottom < -100 || r.top > vh + 100) return;
        var progress = (vh * 0.85 - r.top) / (r.height + vh * 0.45);
        progress = Math.max(0, Math.min(1, progress));
        var n = Math.round(progress * it.letters.length);
        if (n === it.shown) return;
        for (var i = 0; i < it.letters.length; i++) {
          it.letters[i].style.opacity = i < n ? '1' : '0';
        }
        it.shown = n;
      });
    }
    function onScroll() {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    update();
  }

  /* ========================================================
     УТП-КАРТОЧКИ: появление при скролле
  ======================================================== */
  function initTiles() {
    var tiles = $$('.group\\/tiles > span');
    if (!tiles.length) return;
    if (REDUCED || !('IntersectionObserver' in window)) {
      tiles.forEach(function (t) { t.style.opacity = '1'; t.style.transform = 'none'; });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var t = e.target;
        var i = tiles.indexOf(t);
        setTimeout(function () {
          t.style.opacity = '1';
          t.style.transform = 'none';
        }, (i % 4) * 120);
        io.unobserve(t);
      });
    }, { threshold: 0.2 });
    tiles.forEach(function (t) { io.observe(t); });
  }

  /* ========================================================
     БЕГУЩАЯ СТРОКА (тёмная, data-nhl-marquee)
  ======================================================== */
  function initMarquee() {
    var mq = $('[data-nhl-marquee]');
    if (!mq || REDUCED) return;
    var x = 0;
    var period = 0;
    function measure() { period = mq.scrollWidth / 2; }
    measure();
    window.addEventListener('resize', measure);
    var last = performance.now();
    function tick(now) {
      var dt = Math.min(now - last, 100);
      last = now;
      if (!document.hidden && period > 0) {
        x -= dt * 0.05; /* ~50 px/с */
        if (-x >= period) x += period;
        mq.style.transform = 'translate3d(' + x + 'px, 0, 0)';
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  /* ========================================================
     ТАБЫ ТОВАРОВ (data-nhl-tabs)
  ======================================================== */
  function initProductTabs() {
    var root = $('[data-nhl-tabs]');
    if (!root) return;
    var tabs = $$('[data-nhl-tab]', root);
    var panels = $$('[data-nhl-panel]', root);
    var indicator = $('[data-nhl-tab-indicator]', root);

    function place(btn) {
      if (!indicator) return;
      indicator.style.left = btn.offsetLeft + 'px';
      indicator.style.width = btn.offsetWidth + 'px';
    }
    function select(key) {
      tabs.forEach(function (t) {
        var on = t.getAttribute('data-nhl-tab') === key;
        t.setAttribute('data-state', on ? 'active' : 'inactive');
        t.setAttribute('aria-selected', String(on));
        if (on) place(t);
      });
      panels.forEach(function (p) {
        var on = p.getAttribute('data-nhl-panel') === key;
        p.setAttribute('data-state', on ? 'active' : 'inactive');
        if (on) p.removeAttribute('hidden'); else p.setAttribute('hidden', '');
        if (on) {
          var carousel = $('[data-nhl-carousel]', p);
          if (carousel && carousel._nhlRefresh) carousel._nhlRefresh();
        }
      });
    }
    tabs.forEach(function (t) {
      t.addEventListener('click', function () { select(t.getAttribute('data-nhl-tab')); });
    });
    var first = tabs[0];
    if (first) place(first);
    window.addEventListener('resize', function () {
      var active = tabs.filter(function (t) { return t.getAttribute('data-state') === 'active'; })[0];
      if (active) place(active);
    });
  }

  /* ========================================================
     КАРУСЕЛИ (страничная прокрутка: стрелки + точки)
  ======================================================== */
  function initCarousel(embla) {
    var viewport = $('.embla__viewport', embla);
    var container = viewport && $('.embla__container', viewport);
    if (!container) return;
    if (container.hasAttribute('data-nhl-marquee')) return;
    var prev = $('.embla__prev', embla);
    var next = $('.embla__next', embla);
    var dotsWrap = $('.embla__dots', embla);
    if (!prev && !next) return;

    var page = 0;
    var pages = 1;
    var progress = null;

    function measure() {
      var vw = viewport.clientWidth;
      var total = container.scrollWidth;
      pages = Math.max(1, Math.ceil((total - 4) / vw));
      if (page > pages - 1) page = pages - 1;
      if (dotsWrap) {
        var html = '';
        for (var i = 0; i < pages; i++) {
          html += '<button class="embla__dot group/dots w-full py-4" type="button" data-dot="' + i + '">'
            + '<span class="block bg-gray-300 group-hover/dots:bg-gray-500 h-0.5 w-full"></span></button>';
        }
        html += '<span class="absolute top-1/2 block bg-primary text-foreground transition-all h-0.5" '
          + 'style="width:' + (100 / pages) + '%; transform: translate(' + (page * 100) + '%, -50%);" data-dot-progress></span>';
        dotsWrap.innerHTML = html;
        progress = $('[data-dot-progress]', dotsWrap);
        $$('[data-dot]', dotsWrap).forEach(function (d) {
          d.addEventListener('click', function () {
            goTo(parseInt(d.getAttribute('data-dot'), 10));
          });
        });
      }
      apply(false);
    }
    function apply(animate) {
      var vw = viewport.clientWidth;
      var maxX = container.scrollWidth - vw;
      var x = Math.min(page * vw, maxX);
      container.style.transition = animate && !REDUCED ? 'transform .6s ' + EASE : 'none';
      container.style.transform = 'translate3d(' + (-x) + 'px, 0, 0)';
      if (prev) prev.disabled = page <= 0;
      if (next) next.disabled = page >= pages - 1;
      if (progress) {
        progress.style.width = (100 / pages) + '%';
        progress.style.transform = 'translate(' + (page * 100) + '%, -50%)';
      }
    }
    function goTo(p) {
      page = Math.max(0, Math.min(pages - 1, p));
      apply(true);
    }
    if (prev) prev.addEventListener('click', function () { goTo(page - 1); });
    if (next) next.addEventListener('click', function () { goTo(page + 1); });
    window.addEventListener('resize', measure);
    embla._nhlRefresh = measure;
    if ($('[data-nhl-carousel]', embla) === null && embla.hasAttribute && embla.hasAttribute('data-nhl-carousel')) {
      embla._nhlRefresh = measure;
    }
    measure();
  }

  function initCarousels() {
    $$('.embla').forEach(function (embla) {
      if (embla.closest('[data-nhl-header]')) return; /* промо-бар */
      if ($('[data-nhl-hero-nav]') && embla === $('.embla.relative.theme-dark')) return; /* hero */
      if ($('[data-nhl-marquee]', embla)) return; /* бегущая строка */
      initCarousel(embla);
    });
    /* карусели внутри панелей табов */
    $$('[data-nhl-carousel]').forEach(function (c) {
      if (!c._nhlRefresh) initCarousel(c);
    });
  }

  /* ========================================================
     БЛОК «БОЛЬШЕ, ЧЕМ ПОСТАВКА» — табы с таймером
  ======================================================== */
  function initSupport() {
    var root = $('[data-nhl-support]');
    if (!root) return;
    var btns = $$('[data-nhl-support-tab]', root);
    var bars = $$('[data-nhl-support-bar]', root);
    var progs = $$('[data-nhl-support-progress]', root);
    var texts = $$('[data-nhl-support-text]', root);
    var mobs = $$('[data-nhl-support-mob]', root);
    var imgs = $$('[data-nhl-support-img]', root);
    var idx = 0;
    var DURATION = 6000;
    var start = performance.now();
    var inView = true;
    var raf = null;

    function select(n) {
      idx = n % btns.length;
      start = performance.now();
      btns.forEach(function (b, i) {
        var on = i === idx;
        b.setAttribute('data-status', on ? 'active' : 'inactive');
        b.classList.toggle('opacity-100', on);
        b.classList.toggle('opacity-20', !on);
      });
      bars.forEach(function (b, i) {
        b.classList.toggle('opacity-100', i === idx);
        b.classList.toggle('opacity-0', i !== idx);
      });
      progs.forEach(function (p, i) { p.style.width = i === idx ? '0%' : '0%'; });
      texts.forEach(function (t, i) {
        var on = i === idx;
        t.style.opacity = on ? '1' : '0';
        t.style.visibility = on ? 'visible' : 'hidden';
      });
      mobs.forEach(function (m2, i) { m2.style.opacity = i === idx ? '1' : '0.3'; });
      imgs.forEach(function (im, i) {
        im.style.opacity = i === idx ? '1' : '0';
        im.style.zIndex = i === idx ? '1' : '0';
      });
    }
    function loop(now) {
      raf = requestAnimationFrame(loop);
      if (REDUCED || !inView || document.hidden) { start = now - (start ? now - start : 0); return; }
      var t = (now - start) / DURATION;
      if (t >= 1) {
        select(idx + 1);
        return;
      }
      if (progs[idx]) progs[idx].style.width = (t * 100) + '%';
    }
    btns.forEach(function (b, i) {
      b.addEventListener('click', function () { select(i); });
    });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          inView = e.isIntersecting;
          if (inView) start = performance.now();
        });
      }, { threshold: 0.2 }).observe(root);
    }
    select(0);
    if (!REDUCED) raf = requestAnimationFrame(loop);
  }

  /* ========================================================
     ФОРМА ПОДПИСКИ (заглушка прототипа)
  ======================================================== */
  function initForm() {
    var form = $('[data-nhl-form]');
    if (!form) return;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var btn = $('button[type="submit"]', form);
      var input = $('input[type="email"]', form);
      if (input && !input.value) { input.focus(); return; }
      if (btn) btn.textContent = 'Спасибо!';
      if (input) input.value = '';
    });
  }

  /* ========================================================
     ПЛАВНЫЙ СКРОЛЛ ПО ЯКОРЯМ
  ======================================================== */
  function initSmoothScroll() {
    $$('a[href^="#"]').forEach(function (link) {
      link.addEventListener('click', function (e) {
        var id = link.getAttribute('href').slice(1);
        var target = id && document.getElementById(id);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'start' });
        }
      });
    });
  }

  /* ========================================================
     ФУТЕР: SVG-маска с вырезанными скруглёнными уголками
  ======================================================== */
  function initFooterNotch() {
    var el = $('[data-nhl-footer]');
    if (!el) return;
    function apply() {
      var w = el.offsetWidth;
      var h = el.offsetHeight;
      if (!w || !h) return;
      var cs = getComputedStyle(el);
      var r = parseFloat(cs.getPropertyValue('--notch')) || 22;
      /* Вогнутые ("вырезанные") уголки: в каждом углу треугольник center→start→(дуга)→end
         вычитается (evenodd) из прямоугольника; дуга центрирована в самой угловой точке,
         поэтому контур "проваливается" внутрь формы — эффект как у Supaste. */
      function corner(cx, cy, sx, sy, ex, ey) {
        return 'M ' + cx + ' ' + cy + ' L ' + sx + ' ' + sy
          + ' A ' + r + ' ' + r + ' 0 0 1 ' + ex + ' ' + ey + ' Z';
      }
      var d = corner(0, 0, r, 0, 0, r)
        + ' ' + corner(w, 0, w, r, w - r, 0)
        + ' ' + corner(w, h, w - r, h, w, h - r)
        + ' ' + corner(0, h, 0, h - r, r, h);
      var full = 'M 0 0 H ' + w + ' V ' + h + ' H 0 Z';
      var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + w + '" height="' + h + '">'
        + '<path fill="#fff" fill-rule="evenodd" d="' + full + ' ' + d + '"/></svg>';
      var url = 'url("data:image/svg+xml,' + encodeURIComponent(svg) + '")';
      el.style.setProperty('--nhl-notch-mask', url);
    }
    apply();
    window.addEventListener('resize', apply);
    if ('ResizeObserver' in window) {
      new ResizeObserver(apply).observe(el);
    }
  }

  function init() {
    initHeader();
    initNav();
    initHero();
    initFill();
    initTiles();
    initMarquee();
    initProductTabs();
    initCarousels();
    initSupport();
    initForm();
    initSmoothScroll();
    initFooterNotch();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
