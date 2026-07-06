
(function () {
  'use strict';

  /* ========================================================
     TEXT REVEAL ANIMATION
     Splits text into spans for letter-by-letter reveal
  ======================================================== */
  function splitTextIntoLetters(el) {
    const text = el.textContent;
    el.innerHTML = '';
    el.setAttribute('aria-label', text);
    text.split('').forEach(function (char) {
      const span = document.createElement('span');
      span.className = 'letter';
      span.setAttribute('aria-hidden', 'true');
      span.style.display = 'inline-block';
      span.style.opacity = '0';
      span.style.transform = 'translateY(30px)';
      span.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
      span.textContent = char === ' ' ? '\u00A0' : char;
      el.appendChild(span);
    });
  }

  function revealLetters(el, delay) {
    delay = delay || 0;
    const letters = el.querySelectorAll('.letter');
    letters.forEach(function (letter, i) {
      setTimeout(function () {
        letter.style.opacity = '1';
        letter.style.transform = 'translateY(0)';
      }, delay + i * 30);
    });
  }

  /* ========================================================
     SCROLL-BASED HEADER TRANSITION
     Adds/removes 'scrolled' class on header
  ======================================================== */
  function initHeaderScroll() {
    const header = document.querySelector('header');
    if (!header) return;

    let lastY = window.scrollY;

    function onScroll() {
      const y = window.scrollY;
      if (y > 60) {
        header.setAttribute('data-state', 'scrolled');
        header.classList.add('scrolled');
      } else {
        header.removeAttribute('data-state');
        header.classList.remove('scrolled');
      }
      // Hide header on scroll down, show on scroll up
      if (y > lastY && y > 200) {
        header.style.transform = 'translateY(-100%)';
      } else {
        header.style.transform = 'translateY(0)';
      }
      lastY = y;
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* ========================================================
     INTERSECTION OBSERVER - SCROLL INTO VIEW ANIMATIONS
  ======================================================== */
  function initScrollAnimations() {
    const animateEls = document.querySelectorAll(
      '[data-animate], .animate-on-scroll, [class*="fade-in"], [class*="slide-up"]'
    );

    if (!('IntersectionObserver' in window)) {
      animateEls.forEach(function (el) { el.style.opacity = '1'; });
      return;
    }

    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            const el = entry.target;
            el.classList.add('in-view');
            el.style.opacity = '1';
            el.style.transform = 'none';
            observer.unobserve(el);
          }
        });
      },
      { threshold: 0.1, rootMargin: '0px 0px -50px 0px' }
    );

    animateEls.forEach(function (el) {
      observer.observe(el);
    });
  }

  /* ========================================================
     TEXT REVEAL ON HERO HEADINGS
  ======================================================== */
  function initTextReveal() {
    const headings = document.querySelectorAll(
      'h1[data-reveal], .hero h1, .hero h2, [data-text-reveal]'
    );

    if (!('IntersectionObserver' in window)) return;

    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            revealLetters(entry.target, 0);
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.3 }
    );

    headings.forEach(function (el) {
      splitTextIntoLetters(el);
      observer.observe(el);
    });
  }

  /* ========================================================
     MOBILE MENU TOGGLE
  ======================================================== */
  function initMobileMenu() {
    const menuBtns = document.querySelectorAll('[data-menu-toggle], [aria-controls*="menu"], [aria-controls*="nav"]');
    menuBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        const targetId = btn.getAttribute('aria-controls');
        const target = targetId ? document.getElementById(targetId) : null;
        const expanded = btn.getAttribute('aria-expanded') === 'true';
        btn.setAttribute('aria-expanded', !expanded);
        if (target) {
          target.hidden = expanded;
          target.classList.toggle('open', !expanded);
        }
      });
    });
  }

  /* ========================================================
     PARALLAX HERO IMAGE
  ======================================================== */
  function initParallax() {
    const heroImgs = document.querySelectorAll('[data-parallax], .hero img, .hero-banner img');
    if (!heroImgs.length) return;

    window.addEventListener('scroll', function () {
      const y = window.scrollY;
      heroImgs.forEach(function (img) {
        const speed = parseFloat(img.getAttribute('data-parallax-speed') || '0.3');
        img.style.transform = 'translateY(' + (y * speed) + 'px)';
      });
    }, { passive: true });
  }

  /* ========================================================
     STICKY NAV DROPDOWNS
  ======================================================== */
  function initDropdowns() {
    const navItems = document.querySelectorAll('nav [aria-haspopup="true"], nav [aria-expanded]');
    navItems.forEach(function (item) {
      let closeTimer;
      item.addEventListener('mouseenter', function () {
        clearTimeout(closeTimer);
        item.setAttribute('aria-expanded', 'true');
      });
      item.addEventListener('mouseleave', function () {
        closeTimer = setTimeout(function () {
          item.setAttribute('aria-expanded', 'false');
        }, 200);
      });
    });
  }

  /* ========================================================
     SMOOTH SCROLL FOR ANCHOR LINKS
  ======================================================== */
  function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(function (link) {
      link.addEventListener('click', function (e) {
        const id = link.getAttribute('href').slice(1);
        const target = document.getElementById(id);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  }

  /* ========================================================
     INIT ALL
  ======================================================== */
  function init() {
    initHeaderScroll();
    initScrollAnimations();
    initMobileMenu();
    initDropdowns();
    initSmoothScroll();
    // Text reveal is optional - only activate on hero sections
    // initTextReveal();
    // initParallax();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
