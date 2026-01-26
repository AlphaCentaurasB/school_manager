/* home.js — Landing page interactions
   - Mobile nav toggle (burger)
   - Hero slider: autoplay, prev/next, dots, swipe, pause-on-hover
   - Global background slider: autoplay + pause on tab hidden
*/

(() => {
  "use strict";

  // ---------- Helpers ----------
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // ---------- Mobile nav (burger) ----------
  const burger = $("#burger");
  const navlinks = $("#navlinks");

  if (burger && navlinks) {
    const closeMenu = () => navlinks.classList.remove("open");
    const toggleMenu = () => navlinks.classList.toggle("open");

    burger.addEventListener("click", toggleMenu);

    // Close menu when clicking a link (nice UX on mobile)
    navlinks.addEventListener("click", (e) => {
      const a = e.target.closest("a");
      if (a) closeMenu();
    });

    // Close menu if user clicks outside
    document.addEventListener("click", (e) => {
      const clickedInsideNav = navlinks.contains(e.target);
      const clickedBurger = burger.contains(e.target);
      if (!clickedInsideNav && !clickedBurger) closeMenu();
    });

    // Close menu on ESC
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeMenu();
    });
  }

  // ======================================================
  // Init sliders AFTER DOM is ready (fixes bg-slider issue)
  // ======================================================
  document.addEventListener("DOMContentLoaded", () => {
    // ---------- Hero Slider ----------
    const slider = $("#slider");
    if (slider) {
      const slides = $$(".slide", slider);
      const prevBtn = $("#prev");
      const nextBtn = $("#next");
      const dotsWrap = $("#dots");

      if (slides.length) {
        let index = 0;
        let timer = null;

        // Config (safe defaults)
        const AUTOPLAY_MS = 4500;
        const PAUSE_ON_HOVER = true;

        const setActive = (i) => {
          // normalize index
          index = (i + slides.length) % slides.length;

          slides.forEach((s, k) => s.classList.toggle("active", k === index));

          // sync dots
          if (dotsWrap) {
            const dots = $$(".dot", dotsWrap);
            dots.forEach((d, k) => d.classList.toggle("active", k === index));
          }
        };

        const buildDots = () => {
          if (!dotsWrap) return;
          dotsWrap.innerHTML = "";

          slides.forEach((_, i) => {
            const b = document.createElement("button");
            b.type = "button";
            b.className = "dot" + (i === index ? " active" : "");
            b.setAttribute("aria-label", `Slide ${i + 1}`);
            b.addEventListener("click", () => {
              stopAutoplay();
              setActive(i);
              startAutoplay();
            });
            dotsWrap.appendChild(b);
          });
        };

        const next = () => setActive(index + 1);
        const prev = () => setActive(index - 1);

        const startAutoplay = () => {
          stopAutoplay();
          timer = window.setInterval(() => next(), AUTOPLAY_MS);
        };

        const stopAutoplay = () => {
          if (timer) window.clearInterval(timer);
          timer = null;
        };

        // Buttons
        if (nextBtn) {
          nextBtn.addEventListener("click", () => {
            stopAutoplay();
            next();
            startAutoplay();
          });
        }
        if (prevBtn) {
          prevBtn.addEventListener("click", () => {
            stopAutoplay();
            prev();
            startAutoplay();
          });
        }

        // Keyboard support
        slider.addEventListener("keydown", (e) => {
          if (e.key === "ArrowRight") {
            stopAutoplay();
            next();
            startAutoplay();
          } else if (e.key === "ArrowLeft") {
            stopAutoplay();
            prev();
            startAutoplay();
          }
        });

        // Make slider focusable for keyboard arrows
        slider.setAttribute("tabindex", "0");

        // Pause on hover (desktop)
        if (PAUSE_ON_HOVER) {
          slider.addEventListener("mouseenter", () => stopAutoplay());
          slider.addEventListener("mouseleave", () => startAutoplay());
        }

        // Swipe (mobile)
        let startX = 0;
        let startY = 0;
        let tracking = false;

        const onTouchStart = (e) => {
          if (!e.touches || e.touches.length !== 1) return;
          tracking = true;
          startX = e.touches[0].clientX;
          startY = e.touches[0].clientY;
          stopAutoplay();
        };

        const onTouchMove = (e) => {
          if (!tracking || !e.touches || e.touches.length !== 1) return;
        };

        const onTouchEnd = (e) => {
          if (!tracking) return;
          tracking = false;

          const t = (e.changedTouches && e.changedTouches[0]) ? e.changedTouches[0] : null;
          if (!t) {
            startAutoplay();
            return;
          }

          const dx = t.clientX - startX;
          const dy = t.clientY - startY;

          // Ignore mostly-vertical swipes (user is scrolling)
          if (Math.abs(dy) > Math.abs(dx)) {
            startAutoplay();
            return;
          }

          // Threshold
          const THRESH = 40;
          if (dx <= -THRESH) next();
          else if (dx >= THRESH) prev();

          startAutoplay();
        };

        slider.addEventListener("touchstart", onTouchStart, { passive: true });
        slider.addEventListener("touchmove", onTouchMove, { passive: true });
        slider.addEventListener("touchend", onTouchEnd, { passive: true });

        // If user switches tab, pause autoplay (prevents wasted CPU)
        document.addEventListener("visibilitychange", () => {
          if (document.hidden) stopAutoplay();
          else startAutoplay();
        });

        // Init
        buildDots();
        setActive(0);
        startAutoplay();
      }
    }

    // ======================================================
    // GLOBAL BACKGROUND SLIDER (FIXED)
    // ======================================================
    const bgSlides = $$(".bg-slide");
    if (bgSlides.length >= 2) {
      // Ensure exactly one active slide at start
      let bgIndex = bgSlides.findIndex((s) => s.classList.contains("active"));
      if (bgIndex === -1) bgIndex = 0;

      bgSlides.forEach((s, i) => s.classList.toggle("active", i === bgIndex));

      const BG_AUTOPLAY_MS = 7000;
      let bgTimer = null;

      const bgSetActive = (i) => {
        bgIndex = (i + bgSlides.length) % bgSlides.length;
        bgSlides.forEach((s, k) => s.classList.toggle("active", k === bgIndex));
      };

      const bgStart = () => {
        bgStop();
        bgTimer = window.setInterval(() => bgSetActive(bgIndex + 1), BG_AUTOPLAY_MS);
      };

      const bgStop = () => {
        if (bgTimer) window.clearInterval(bgTimer);
        bgTimer = null;
      };

      // Pause when tab hidden (same as hero)
      document.addEventListener("visibilitychange", () => {
        if (document.hidden) bgStop();
        else bgStart();
      });

      bgStart();
    }
  });
})();
