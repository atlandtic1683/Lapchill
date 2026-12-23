(function () {
  "use strict";

  const THEME_STORAGE_KEY = "lapchill-theme";

  const GALLERY_ITEMS = [
    {
      slug: "01-cutting-beams",
      step: "01",
      shortLabel: "Cutting Beams",
      title: "Cut the wood into the 4 support beams",
      caption: "Cutting the recycled table legs to size.",
      alt: "Cutting recycled wooden table legs into four support beams"
    },
    {
      slug: "02-frame-layout",
      step: "02",
      shortLabel: "Frame Layout",
      title: "Laying out the frame",
      caption: "The layout of the wooden frame.",
      alt: "Dry-fit layout of the rectangular wooden cooling stand frame"
    },
    {
      slug: "03-corner-assembly",
      step: "03",
      shortLabel: "Corner Assembly",
      title: "Assembly of the frame",
      caption: "L-brackets and screws were used to hold the frame together.",
      alt: "L-brackets and wood screws fastening the frame corners"
    },
    {
      slug: "04-air-separation-plate",
      step: "04",
      shortLabel: "Air Separation",
      title: "Screw on plates for mounting and air separation",
      caption: "Installing a recycled floorboard piece to separate intake and exhaust air.",
      alt: "Recycled floorboard plate mounted to separate cool intake air from hot exhaust"
    },
    {
      slug: "05-fan-mounting",
      step: "05",
      shortLabel: "Fan Mounting",
      title: "Mounting the fans on the plate",
      caption: "Fan alignment (air is pushing up).",
      alt: "Dual 80mm fans mounted on the plate oriented to push cool air upward"
    },
    {
      slug: "06-laptop-fit-hero",
      step: "06",
      shortLabel: "Finished Rig",
      title: "Putting the laptop on the stand",
      caption: "The laptop fit. This is the testing apparatus.",
      alt: "ASUS ROG Zephyrus G14 seated on the cooling stand testing apparatus"
    },
    {
      slug: "07-final-dimensions",
      step: "07",
      shortLabel: "Final Dimensions",
      title: "Final measured dimensions",
      caption: "Final measured dimensions of the finished frame (31.5 × 27.5 × 9 cm).",
      alt: "Final measured external dimensions of the completed wooden frame"
    }
  ];

  const HERO_THUMB_TO_GALLERY = [5, 0, 1, 2];

  const DEFAULT_METRICS = {
    summary: {
      control: {
        label: "Control (Flat Table)",
        trials: 2,
        cpu_w: 16.23,
        cpu_c: 92.0,
        gpu_w: 72.86,
        gpu_c: 86.58,
        total_w: 89.09,
        db: 52.45,
        fps: 64.0
      },
      stand: {
        label: "Stand (Passive)",
        trials: 3,
        cpu_w: 11.67,
        cpu_c: 78.46,
        gpu_w: 83.14,
        gpu_c: 85.14,
        total_w: 94.81,
        db: 50.6,
        fps: 65.3
      },
      fan: {
        label: "Fan (Active 2\u00d780mm)",
        trials: 3,
        cpu_w: 11.47,
        cpu_c: 75.93,
        gpu_w: 83.29,
        gpu_c: 82.97,
        total_w: 94.76,
        db: 48.9,
        fps: 66.0
      }
    },
    deltas_vs_control: {
      stand: {
        cpu_w: -4.56,
        cpu_c: -13.54,
        gpu_w: 10.28,
        gpu_c: -1.44,
        total_w: 5.72,
        db: -1.85,
        fps: 1.3
      },
      fan: {
        cpu_w: -4.76,
        cpu_c: -16.07,
        gpu_w: 10.43,
        gpu_c: -3.61,
        total_w: 5.67,
        db: -3.55,
        fps: 2.0
      }
    }
  };

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatSigned(num, decimals, unit) {
    const sign = num > 0 ? "+" : "";
    return sign + num.toFixed(decimals) + " " + unit;
  }

  function formatFixed(num, decimals, unit) {
    return num.toFixed(decimals) + " " + unit;
  }

  /* -------------------------------------------------------------------------
   * 1. Theme System (System / Light / Dark synced with OS + localStorage)
   * ------------------------------------------------------------------------- */
  function initTheme() {
    const root = document.documentElement;
    const buttons = Array.from(document.querySelectorAll("[data-theme-btn]"));
    const media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

    function getSavedPref() {
      try {
        const val = window.localStorage.getItem(THEME_STORAGE_KEY);
        if (val === "system" || val === "light" || val === "dark") {
          return val;
        }
      } catch (e) {}
      return "system";
    }

    function applyTheme(pref, persist) {
      const osDark = Boolean(media && media.matches);
      const resolved = pref === "system" ? (osDark ? "dark" : "light") : pref;
      root.setAttribute("data-theme", resolved);
      root.setAttribute("data-theme-pref", pref);

      buttons.forEach(function (btn) {
        const isCurrent = btn.getAttribute("data-theme-btn") === pref;
        btn.setAttribute("aria-pressed", isCurrent ? "true" : "false");
      });

      if (persist) {
        try {
          window.localStorage.setItem(THEME_STORAGE_KEY, pref);
        } catch (e) {}
      }

      window.dispatchEvent(new CustomEvent("lapchill:themechange", { detail: { theme: resolved, pref: pref } }));
    }

    const initialPref = getSavedPref();
    applyTheme(initialPref, false);

    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const nextPref = btn.getAttribute("data-theme-btn") || "system";
        applyTheme(nextPref, true);
      });
    });

    if (media) {
      const onSystemChange = function () {
        if (root.getAttribute("data-theme-pref") === "system") {
          applyTheme("system", false);
        }
      };
      if (typeof media.addEventListener === "function") {
        media.addEventListener("change", onSystemChange);
      } else if (typeof media.addListener === "function") {
        media.addListener(onSystemChange);
      }
    }
  }

  /* -------------------------------------------------------------------------
   * 2. Responsive Mobile Navigation Drawer
   * ------------------------------------------------------------------------- */
  function initMobileNav() {
    const toggle = document.getElementById("nav-toggle");
    const drawer = document.getElementById("mobile-drawer");
    if (!toggle || !drawer) return;

    function setOpen(open) {
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Close navigation menu" : "Open navigation menu");
      drawer.hidden = !open;
    }

    toggle.addEventListener("click", function () {
      const currentlyOpen = toggle.getAttribute("aria-expanded") === "true";
      setOpen(!currentlyOpen);
    });

    drawer.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        setOpen(false);
      });
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
        setOpen(false);
        toggle.focus();
      }
    });

    window.addEventListener("resize", function () {
      if (window.innerWidth > 768 && !drawer.hidden) {
        setOpen(false);
      }
    });
  }

  /* -------------------------------------------------------------------------
   * 3. Hero Gallery 4-Thumbnail Switcher
   * ------------------------------------------------------------------------- */
  function initHeroGallery() {
    const thumbs = Array.from(document.querySelectorAll("[data-hero-thumb]"));
    const mainSource = document.getElementById("hero-main-source");
    const mainImg = document.getElementById("hero-main-img");
    const mainStep = document.getElementById("hero-main-step");
    const mainCaption = document.getElementById("hero-main-caption");
    const trigger = document.getElementById("hero-preview-trigger");
    if (!thumbs.length || !mainSource || !mainImg || !trigger) return;

    thumbs.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const thumbIdx = Number(btn.getAttribute("data-hero-thumb"));
        const galleryIdx = HERO_THUMB_TO_GALLERY[thumbIdx];
        const item = GALLERY_ITEMS[galleryIdx];
        if (!item) return;

        mainSource.setAttribute("srcset", "./assets/img/" + item.slug + ".webp");
        mainImg.setAttribute("src", "./assets/img/" + item.slug + ".jpg");
        mainImg.setAttribute("alt", item.alt);

        if (mainStep) {
          mainStep.textContent = "FIG " + item.step;
        }
        if (mainCaption) {
          mainCaption.textContent = item.shortLabel + ": " + item.caption;
        }
        trigger.setAttribute("data-lightbox-index", String(galleryIdx));
        trigger.setAttribute("aria-label", "Open full-resolution photo: " + item.title);

        thumbs.forEach(function (t) {
          const active = t === btn;
          t.classList.toggle("is-active", active);
          t.setAttribute("aria-pressed", active ? "true" : "false");
        });
      });
    });
  }

  /* -------------------------------------------------------------------------
   * 4. Full-Resolution Photo Lightbox Modal
   * ------------------------------------------------------------------------- */
  function initLightbox() {
    const modal = document.getElementById("lightbox");
    const sourceEl = document.getElementById("lightbox-source");
    const imgEl = document.getElementById("lightbox-img");
    const titleEl = document.getElementById("lightbox-title");
    const counterEl = document.getElementById("lightbox-counter");
    const captionEl = document.getElementById("lightbox-caption");
    const closeBtn = document.getElementById("lightbox-close");
    const prevBtn = document.getElementById("lightbox-prev");
    const nextBtn = document.getElementById("lightbox-next");
    if (!modal || !sourceEl || !imgEl || !closeBtn || !prevBtn || !nextBtn) return;

    let currentIndex = 0;
    let lastFocused = null;

    function renderSlide(index) {
      const total = GALLERY_ITEMS.length;
      currentIndex = ((index % total) + total) % total;
      const item = GALLERY_ITEMS[currentIndex];
      sourceEl.setAttribute("srcset", "./assets/img/" + item.slug + ".webp");
      imgEl.setAttribute("src", "./assets/img/" + item.slug + ".jpg");
      imgEl.setAttribute("alt", item.alt);
      if (titleEl) titleEl.textContent = item.title;
      if (counterEl) counterEl.textContent = item.step + " / 0" + total;
      if (captionEl) captionEl.textContent = item.caption;
    }

    function openLightbox(index, opener) {
      lastFocused = opener || document.activeElement;
      renderSlide(index);
      modal.hidden = false;
      document.body.style.overflow = "hidden";
      closeBtn.focus();
    }

    function closeLightbox() {
      if (modal.hidden) return;
      modal.hidden = true;
      document.body.style.overflow = "";
      if (lastFocused && typeof lastFocused.focus === "function") {
        lastFocused.focus();
      }
    }

    document.addEventListener("click", function (event) {
      const trigger = event.target.closest("[data-lightbox-index]");
      if (trigger) {
        const idx = Number(trigger.getAttribute("data-lightbox-index"));
        if (!Number.isNaN(idx)) {
          openLightbox(idx, trigger);
        }
        return;
      }
      if (event.target.closest("[data-lightbox-close]")) {
        closeLightbox();
      }
    });

    closeBtn.addEventListener("click", closeLightbox);
    prevBtn.addEventListener("click", function () {
      renderSlide(currentIndex - 1);
    });
    nextBtn.addEventListener("click", function () {
      renderSlide(currentIndex + 1);
    });

    document.addEventListener("keydown", function (event) {
      if (modal.hidden) return;
      if (event.key === "Escape") {
        event.preventDefault();
        closeLightbox();
      } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        renderSlide(currentIndex - 1);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        renderSlide(currentIndex + 1);
      }
    });
  }

  /* -------------------------------------------------------------------------
   * 5. Interactive Comparison Bar Charts (All 3 Configs + Delta vs. Control)
   * ------------------------------------------------------------------------- */
  function createComparisonController() {
    const container = document.getElementById("comparison-charts-body");
    const modeTabs = Array.from(document.querySelectorAll("[data-chart-mode]"));
    const filterBtns = Array.from(document.querySelectorAll("[data-metric-filter]"));
    const controlLegend = document.querySelector("[data-legend-control]");

    let metricsData = DEFAULT_METRICS;
    let currentMode = "all";
    let currentFilter = "all";

    function renderAllConfigs(summary, deltas) {
      const cards = [];

      if (currentFilter === "all" || currentFilter === "temps") {
        cards.push(
          buildAbsoluteCard({
            title: "Temperatures (Load Steady-State)",
            pill: "-16.07 °C CPU · -3.61 °C GPU",
            spanFull: currentFilter === "temps",
            metrics: [
              {
                name: "CPU Temperature",
                scaleNote: "0–100 °C · Lower is better",
                max: 100,
                unit: "°C",
                decimals: 2,
                rows: [
                  { key: "control", label: "Control (Flat Table)", val: summary.control.cpu_c },
                  { key: "stand", label: "Stand (Passive)", val: summary.stand.cpu_c, delta: deltas.stand.cpu_c },
                  { key: "fan", label: "Fan (Active 2\u00d780mm)", val: summary.fan.cpu_c, delta: deltas.fan.cpu_c }
                ]
              },
              {
                name: "GPU Temperature",
                scaleNote: "0–100 °C · Lower is better",
                max: 100,
                unit: "°C",
                decimals: 2,
                rows: [
                  { key: "control", label: "Control (Flat Table)", val: summary.control.gpu_c },
                  { key: "stand", label: "Stand (Passive)", val: summary.stand.gpu_c, delta: deltas.stand.gpu_c },
                  { key: "fan", label: "Fan (Active 2\u00d780mm)", val: summary.fan.gpu_c, delta: deltas.fan.gpu_c }
                ]
              }
            ]
          })
        );
      }

      if (currentFilter === "all" || currentFilter === "power") {
        cards.push(
          buildAbsoluteCard({
            title: "Power Delivery (Sustained)",
            pill: "+10.43 W GPU · +5.67 W Pkg",
            spanFull: currentFilter === "power",
            metrics: [
              {
                name: "GPU Power",
                scaleNote: "0–90 W · Higher is better",
                max: 90,
                unit: "W",
                decimals: 2,
                rows: [
                  { key: "control", label: "Control (Flat Table)", val: summary.control.gpu_w },
                  { key: "stand", label: "Stand (Passive)", val: summary.stand.gpu_w, delta: deltas.stand.gpu_w },
                  { key: "fan", label: "Fan (Active 2\u00d780mm)", val: summary.fan.gpu_w, delta: deltas.fan.gpu_w }
                ]
              },
              {
                name: "CPU Power",
                scaleNote: "0–25 W · Dynamic Boost reallocation",
                max: 25,
                unit: "W",
                decimals: 2,
                neutralDelta: true,
                rows: [
                  { key: "control", label: "Control (Flat Table)", val: summary.control.cpu_w },
                  { key: "stand", label: "Stand (Passive)", val: summary.stand.cpu_w, delta: deltas.stand.cpu_w },
                  { key: "fan", label: "Fan (Active 2\u00d780mm)", val: summary.fan.cpu_w, delta: deltas.fan.cpu_w }
                ]
              },
              {
                name: "Combined Package Power",
                scaleNote: "0–110 W · Higher is better",
                max: 110,
                unit: "W",
                decimals: 2,
                rows: [
                  { key: "control", label: "Control (Flat Table)", val: summary.control.total_w },
                  { key: "stand", label: "Stand (Passive)", val: summary.stand.total_w, delta: deltas.stand.total_w },
                  { key: "fan", label: "Fan (Active 2\u00d780mm)", val: summary.fan.total_w, delta: deltas.fan.total_w }
                ]
              }
            ]
          })
        );
      }

      if (currentFilter === "all" || currentFilter === "acoustics") {
        cards.push(
          buildAbsoluteCard({
            title: "Acoustics & Frame Rate",
            pill: "-3.55 dB · +2.0 FPS",
            spanFull: currentFilter === "all" || currentFilter === "acoustics",
            metrics: [
              {
                name: "Load Noise",
                scaleNote: "0–60 dB · Lower is better",
                max: 60,
                unit: "dB",
                decimals: 2,
                rows: [
                  { key: "control", label: "Control (Flat Table)", val: summary.control.db },
                  { key: "stand", label: "Stand (Passive)", val: summary.stand.db, delta: deltas.stand.db },
                  { key: "fan", label: "Fan (Active 2\u00d780mm)", val: summary.fan.db, delta: deltas.fan.db }
                ]
              },
              {
                name: "Average FPS (Black Myth: Wukong)",
                scaleNote: "0–75 FPS · Higher is better",
                max: 75,
                unit: "FPS",
                decimals: 1,
                rows: [
                  { key: "control", label: "Control (Flat Table)", val: summary.control.fps },
                  { key: "stand", label: "Stand (Passive)", val: summary.stand.fps, delta: deltas.stand.fps },
                  { key: "fan", label: "Fan (Active 2\u00d780mm)", val: summary.fan.fps, delta: deltas.fan.fps }
                ]
              }
            ]
          })
        );
      }

      return cards.join("");
    }

    function buildAbsoluteCard(spec) {
      const spanClass = spec.spanFull ? " span-full" : "";
      const blocksHtml = spec.metrics
        .map(function (metric) {
          const rowsHtml = metric.rows
            .map(function (row) {
              const pct = Math.max(2, Math.min(100, (row.val / metric.max) * 100));
              const deltaHtml =
                typeof row.delta === "number"
                  ? '<span class="bar-delta-tag mono' +
                    (metric.neutralDelta ? " is-neutral" : "") +
                    '">(' +
                    escapeHtml(formatSigned(row.delta, metric.decimals, metric.unit)) +
                    ")</span>"
                  : "";
              return (
                '<div class="bar-row">' +
                '  <div class="bar-row-head">' +
                '    <span class="bar-label"><span class="swatch swatch-' +
                row.key +
                '" aria-hidden="true"></span>' +
                escapeHtml(row.label) +
                "</span>" +
                '    <span class="bar-val-wrap"><span class="bar-val mono">' +
                escapeHtml(formatFixed(row.val, metric.decimals, metric.unit)) +
                "</span>" +
                deltaHtml +
                "</span>" +
                "  </div>" +
                '  <div class="bar-track">' +
                '    <div class="bar-fill bar-fill-' +
                row.key +
                '" style="width:' +
                pct.toFixed(1) +
                '%"></div>' +
                "  </div>" +
                "</div>"
              );
            })
            .join("");

          return (
            '<div class="metric-block">' +
            '  <div class="metric-block-head">' +
            '    <span class="metric-block-name">' +
            escapeHtml(metric.name) +
            "</span>" +
            '    <span class="metric-block-scale mono">' +
            escapeHtml(metric.scaleNote) +
            "</span>" +
            "  </div>" +
            rowsHtml +
            "</div>"
          );
        })
        .join("");

      return (
        '<article class="bar-group-card' +
        spanClass +
        '">' +
        '  <div class="bar-group-header">' +
        '    <h4 class="bar-group-title">' +
        escapeHtml(spec.title) +
        "</h4>" +
        '    <span class="highlight-pill">' +
        escapeHtml(spec.pill) +
        "</span>" +
        "  </div>" +
        blocksHtml +
        "</article>"
      );
    }

    function renderDeltaMode(deltas) {
      const cards = [];

      if (currentFilter === "all" || currentFilter === "temps") {
        cards.push(
          buildDeltaCard({
            title: "Temperature Reductions vs. Control",
            pill: "Negative = Cooler",
            spanFull: currentFilter === "temps",
            metrics: [
              {
                name: "CPU Temperature Delta",
                scaleNote: "Axis: \u00b120 °C · Lower is better",
                maxAbs: 20,
                unit: "°C",
                decimals: 2,
                stand: deltas.stand.cpu_c,
                fan: deltas.fan.cpu_c
              },
              {
                name: "GPU Temperature Delta",
                scaleNote: "Axis: \u00b15 °C · Lower is better",
                maxAbs: 5,
                unit: "°C",
                decimals: 2,
                stand: deltas.stand.gpu_c,
                fan: deltas.fan.gpu_c
              }
            ]
          })
        );
      }

      if (currentFilter === "all" || currentFilter === "power") {
        cards.push(
          buildDeltaCard({
            title: "Power Budget Shifts vs. Control",
            pill: "Positive = More Sustained Power",
            spanFull: currentFilter === "power",
            metrics: [
              {
                name: "GPU Power Delta",
                scaleNote: "Axis: \u00b112 W · Higher is better",
                maxAbs: 12,
                unit: "W",
                decimals: 2,
                stand: deltas.stand.gpu_w,
                fan: deltas.fan.gpu_w
              },
              {
                name: "Combined Package Power Delta",
                scaleNote: "Axis: \u00b112 W · Higher is better",
                maxAbs: 12,
                unit: "W",
                decimals: 2,
                stand: deltas.stand.total_w,
                fan: deltas.fan.total_w
              },
              {
                name: "CPU Power Delta (Dynamic Boost Shift)",
                scaleNote: "Axis: \u00b112 W · Reallocated to GPU",
                maxAbs: 12,
                unit: "W",
                decimals: 2,
                stand: deltas.stand.cpu_w,
                fan: deltas.fan.cpu_w,
                note: "Dynamic Boost shifted ~4.6–4.8 W from CPU toward the GPU as cooling removed the ~87 °C GPU ceiling, yielding a net +5.67 W to +5.72 W total package gain."
              }
            ]
          })
        );
      }

      if (currentFilter === "all" || currentFilter === "acoustics") {
        cards.push(
          buildDeltaCard({
            title: "Acoustics & Frame Rate Deltas vs. Control",
            pill: "Quieter + Higher FPS",
            spanFull: currentFilter === "all" || currentFilter === "acoustics",
            metrics: [
              {
                name: "Load Noise Delta",
                scaleNote: "Axis: \u00b15 dB · Negative is quieter",
                maxAbs: 5,
                unit: "dB",
                decimals: 2,
                stand: deltas.stand.db,
                fan: deltas.fan.db
              },
              {
                name: "Average FPS Delta",
                scaleNote: "Axis: \u00b13 FPS · Positive is faster",
                maxAbs: 3,
                unit: "FPS",
                decimals: 2,
                stand: deltas.stand.fps,
                fan: deltas.fan.fps
              }
            ]
          })
        );
      }

      return cards.join("");
    }

    function buildDeltaCard(spec) {
      const spanClass = spec.spanFull ? " span-full" : "";
      const blocksHtml = spec.metrics
        .map(function (metric) {
          const rows = [
            { key: "stand", label: "Stand (Passive)", val: metric.stand },
            { key: "fan", label: "Fan (Active 2\u00d780mm)", val: metric.fan }
          ];
          const rowsHtml = rows
            .map(function (row) {
              const halfPct = Math.max(2, Math.min(50, (Math.abs(row.val) / metric.maxAbs) * 50));
              const dirClass = row.val < 0 ? "is-neg" : "is-pos";
              return (
                '<div class="bar-row">' +
                '  <div class="bar-row-head">' +
                '    <span class="bar-label"><span class="swatch swatch-' +
                row.key +
                '" aria-hidden="true"></span>' +
                escapeHtml(row.label) +
                "</span>" +
                '    <span class="bar-val mono">' +
                escapeHtml(formatSigned(row.val, metric.decimals, metric.unit)) +
                "</span>" +
                "  </div>" +
                '  <div class="delta-track">' +
                '    <span class="delta-zero-line" aria-hidden="true"></span>' +
                '    <div class="delta-fill bar-fill-' +
                row.key +
                " " +
                dirClass +
                '" style="width:' +
                halfPct.toFixed(1) +
                '%"></div>' +
                "  </div>" +
                "</div>"
              );
            })
            .join("");

          const noteHtml = metric.note
            ? '<p class="delta-note">' + escapeHtml(metric.note) + "</p>"
            : "";

          return (
            '<div class="metric-block">' +
            '  <div class="metric-block-head">' +
            '    <span class="metric-block-name">' +
            escapeHtml(metric.name) +
            "</span>" +
            '    <span class="metric-block-scale mono">' +
            escapeHtml(metric.scaleNote) +
            "</span>" +
            "  </div>" +
            rowsHtml +
            noteHtml +
            "</div>"
          );
        })
        .join("");

      return (
        '<article class="bar-group-card' +
        spanClass +
        '">' +
        '  <div class="bar-group-header">' +
        '    <h4 class="bar-group-title">' +
        escapeHtml(spec.title) +
        "</h4>" +
        '    <span class="highlight-pill">' +
        escapeHtml(spec.pill) +
        "</span>" +
        "  </div>" +
        blocksHtml +
        "</article>"
      );
    }

    function render() {
      if (!container) return;
      const summary = metricsData.summary || DEFAULT_METRICS.summary;
      const deltas = metricsData.deltas_vs_control || DEFAULT_METRICS.deltas_vs_control;

      container.classList.toggle("is-single-col", currentFilter !== "all");
      container.setAttribute("aria-labelledby", currentMode === "all" ? "tab-mode-all" : "tab-mode-delta");
      if (controlLegend) {
        controlLegend.classList.toggle("is-hidden", currentMode === "delta");
      }

      container.innerHTML =
        currentMode === "all" ? renderAllConfigs(summary, deltas) : renderDeltaMode(deltas);
    }

    modeTabs.forEach(function (tab, idx) {
      tab.addEventListener("click", function () {
        const nextMode = tab.getAttribute("data-chart-mode") || "all";
        currentMode = nextMode;
        modeTabs.forEach(function (t) {
          const active = t === tab;
          t.classList.toggle("is-active", active);
          t.setAttribute("aria-selected", active ? "true" : "false");
        });
        render();
      });

      tab.addEventListener("keydown", function (event) {
        if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
          event.preventDefault();
          const nextIdx = (idx + 1) % modeTabs.length;
          modeTabs[nextIdx].focus();
          modeTabs[nextIdx].click();
        }
      });
    });

    filterBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentFilter = btn.getAttribute("data-metric-filter") || "all";
        filterBtns.forEach(function (b) {
          const active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", active ? "true" : "false");
        });
        render();
      });
    });

    render();

    return {
      updateMetrics: function (newMetrics) {
        if (newMetrics && newMetrics.summary && newMetrics.deltas_vs_control) {
          metricsData = newMetrics;
          render();
        }
      }
    };
  }

  /* -------------------------------------------------------------------------
   * 6. Interactive Scatter Plot with 70-90 W / 80-90 C Zoomed Inset
   * ------------------------------------------------------------------------- */
  function classifyScatterPoint(pt) {
    if (!pt || typeof pt.gw !== "number" || typeof pt.gc !== "number") {
      return null;
    }
    const trial = String(pt.t || "").toLowerCase();
    if (trial.includes("test")) return null;
    if (trial.includes("fan")) return "fan";
    if (trial.includes("control")) return "control";
    if (trial.includes("stand")) return "stand";
    if (pt.g === "control" || pt.g === "stand" || pt.g === "fan") {
      return pt.g;
    }
    return null;
  }

  function createScatterPlotController() {
    const wrap = document.getElementById("scatter-canvas-wrap");
    const canvas = document.getElementById("scatter-canvas");
    const tooltip = document.getElementById("scatter-tooltip");
    const errorEl = document.getElementById("scatter-error");
    const countEl = document.getElementById("scatter-count");
    const toggleBtns = Array.from(document.querySelectorAll("[data-series-toggle]"));

    if (!wrap || !canvas) {
      return { setPoints: function () {}, showError: function () {} };
    }

    const ctx = canvas.getContext("2d");
    let points = [];
    const visible = { control: true, stand: true, fan: true };
    let hoveredPoint = null;
    let layout = null;

    const SERIES_META = {
      control: { label: "Control (Flat Table)", cssVar: "--c-control" },
      stand: { label: "Stand (Passive)", cssVar: "--c-stand" },
      fan: { label: "Fan (Active 2\u00d780mm)", cssVar: "--c-fan" }
    };

    function getThemeColors() {
      const styles = window.getComputedStyle(document.documentElement);
      return {
        bg: styles.getPropertyValue("--bg").trim() || "#f6f5f2",
        surface: styles.getPropertyValue("--surface").trim() || "#ffffff",
        surfaceAlt: styles.getPropertyValue("--surface-alt").trim() || "#efede8",
        border: styles.getPropertyValue("--border").trim() || "#dcd9d0",
        text: styles.getPropertyValue("--text").trim() || "#1a1d21",
        muted: styles.getPropertyValue("--muted").trim() || "#5b626e",
        accent: styles.getPropertyValue("--accent").trim() || "#0f766e",
        grid: styles.getPropertyValue("--grid-line").trim() || "rgba(26, 29, 33, 0.08)",
        control: styles.getPropertyValue("--c-control").trim() || "#c24136",
        stand: styles.getPropertyValue("--c-stand").trim() || "#9a5800",
        fan: styles.getPropertyValue("--c-fan").trim() || "#0369a1"
      };
    }

    function computeLayout(cssW) {
      const isCompact = cssW < 660;
      if (!isCompact) {
        const cssH = Math.round(Math.min(580, Math.max(460, cssW * 0.62)));
        const mainPlot = {
          x: 68,
          y: 22,
          w: cssW - 92,
          h: cssH - 76,
          xMin: 10,
          xMax: 90,
          yMin: 60,
          yMax: 90
        };
        const mapMainX = function (v) {
          return mainPlot.x + ((v - mainPlot.xMin) / (mainPlot.xMax - mainPlot.xMin)) * mainPlot.w;
        };
        const mapMainY = function (v) {
          return mainPlot.y + ((mainPlot.yMax - v) / (mainPlot.yMax - mainPlot.yMin)) * mainPlot.h;
        };

        const insetCard = {
          x: mapMainX(62.2),
          y: mapMainY(73.1),
          w: mapMainX(89.1) - mapMainX(62.2),
          h: mapMainY(60.6) - mapMainY(73.1)
        };
        const insetPlot = {
          x: insetCard.x + 28,
          y: insetCard.y + 10,
          w: insetCard.w - 38,
          h: insetCard.h - 32,
          xMin: 70,
          xMax: 90,
          yMin: 80,
          yMax: 90
        };

        return {
          isCompact: false,
          cssW: cssW,
          cssH: cssH,
          mainPlot: mainPlot,
          insetCard: insetCard,
          insetPlot: insetPlot
        };
      }

      const mainH = 265;
      const gapH = 54;
      const insetH = 225;
      const topPad = 18;
      const bottomPad = 46;
      const cssH = topPad + mainH + gapH + insetH + bottomPad;

      const mainPlot = {
        x: 54,
        y: topPad,
        w: cssW - 70,
        h: mainH,
        xMin: 10,
        xMax: 90,
        yMin: 60,
        yMax: 90
      };
      const insetPlot = {
        x: 54,
        y: topPad + mainH + gapH,
        w: cssW - 70,
        h: insetH,
        xMin: 70,
        xMax: 90,
        yMin: 80,
        yMax: 90
      };
      const insetCard = {
        x: insetPlot.x - 36,
        y: insetPlot.y - 10,
        w: insetPlot.w + 46,
        h: insetPlot.h + 40
      };

      return {
        isCompact: true,
        cssW: cssW,
        cssH: cssH,
        mainPlot: mainPlot,
        insetCard: insetCard,
        insetPlot: insetPlot
      };
    }

    function mapX(plot, val) {
      return plot.x + ((val - plot.xMin) / (plot.xMax - plot.xMin)) * plot.w;
    }

    function mapY(plot, val) {
      return plot.y + ((plot.yMax - val) / (plot.yMax - plot.yMin)) * plot.h;
    }

    function drawMarker(group, x, y, r, colors, isHighlight) {
      if (group === "control") {
        const s = r * 1.85;
        ctx.strokeStyle = colors.control;
        ctx.lineWidth = isHighlight ? 2.2 : 1.35;
        ctx.strokeRect(x - s / 2, y - s / 2, s, s);
      } else if (group === "stand") {
        ctx.fillStyle = colors.stand;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      } else if (group === "fan") {
        ctx.fillStyle = colors.fan;
        ctx.beginPath();
        ctx.moveTo(x, y - r * 1.2);
        ctx.lineTo(x + r * 1.08, y + r * 0.88);
        ctx.lineTo(x - r * 1.08, y + r * 0.88);
        ctx.closePath();
        ctx.fill();
      }
    }

    function drawPlotPoints(plot, markerRadius, colors, filterToBounds) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(plot.x, plot.y, plot.w, plot.h);
      ctx.clip();

      const drawOrder = ["control", "stand", "fan"];
      for (let gIdx = 0; gIdx < drawOrder.length; gIdx += 1) {
        const grp = drawOrder[gIdx];
        if (!visible[grp]) continue;
        ctx.globalAlpha = grp === "control" ? 0.85 : 0.86;
        for (let i = 0; i < points.length; i += 1) {
          const pt = points[i];
          if (pt.group !== grp) continue;
          if (
            filterToBounds &&
            (pt.gw < plot.xMin || pt.gw > plot.xMax || pt.gc < plot.yMin || pt.gc > plot.yMax)
          ) {
            continue;
          }
          const px = mapX(plot, pt.gw);
          const py = mapY(plot, pt.gc);
          drawMarker(grp, px, py, markerRadius, colors, false);
        }
      }

      if (hoveredPoint && visible[hoveredPoint.group]) {
        const inBounds =
          hoveredPoint.gw >= plot.xMin &&
          hoveredPoint.gw <= plot.xMax &&
          hoveredPoint.gc >= plot.yMin &&
          hoveredPoint.gc <= plot.yMax;
        if (inBounds) {
          const hx = mapX(plot, hoveredPoint.gw);
          const hy = mapY(plot, hoveredPoint.gc);

          ctx.globalAlpha = 0.35;
          ctx.strokeStyle = colors.text;
          ctx.lineWidth = 1;
          ctx.setLineDash([3, 3]);
          ctx.beginPath();
          ctx.moveTo(hx, plot.y);
          ctx.lineTo(hx, plot.y + plot.h);
          ctx.moveTo(plot.x, hy);
          ctx.lineTo(plot.x + plot.w, hy);
          ctx.stroke();
          ctx.setLineDash([]);

          ctx.globalAlpha = 1;
          ctx.fillStyle = colors.surface;
          ctx.beginPath();
          ctx.arc(hx, hy, markerRadius + 4.5, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = colors.text;
          ctx.lineWidth = 1.8;
          ctx.stroke();

          drawMarker(hoveredPoint.group, hx, hy, markerRadius + 1.2, colors, true);
        }
      }

      ctx.restore();
    }

    function updateCountBadge() {
      if (!countEl) return;
      let shown = 0;
      for (let i = 0; i < points.length; i += 1) {
        if (visible[points[i].group]) shown += 1;
      }
      countEl.textContent = shown + " / " + points.length + " samples";
    }

    function draw() {
      if (!points.length || !ctx) return;
      const cssW = Math.max(280, Math.floor(wrap.clientWidth));
      layout = computeLayout(cssW);
      const dpr = Math.min(window.devicePixelRatio || 1, 3);

      canvas.width = Math.round(layout.cssW * dpr);
      canvas.height = Math.round(layout.cssH * dpr);
      canvas.style.width = layout.cssW + "px";
      canvas.style.height = layout.cssH + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const colors = getThemeColors();
      const monoFont = 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace';
      const sansFont = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';

      ctx.clearRect(0, 0, layout.cssW, layout.cssH);
      ctx.fillStyle = colors.bg;
      ctx.fillRect(0, 0, layout.cssW, layout.cssH);

      const main = layout.mainPlot;

      /* Main plot surface */
      ctx.fillStyle = colors.surface;
      ctx.fillRect(main.x, main.y, main.w, main.h);

      /* Main gridlines */
      const mainXTicks = [10, 30, 50, 70, 90];
      const mainXMinor = [20, 40, 60, 80];
      const mainYTicks = [60, 70, 80, 90];
      const mainYMinor = [65, 75, 85];

      ctx.strokeStyle = colors.grid;
      ctx.lineWidth = 1;
      mainXTicks.forEach(function (tick) {
        const x = Math.round(mapX(main, tick)) + 0.5;
        ctx.beginPath();
        ctx.moveTo(x, main.y);
        ctx.lineTo(x, main.y + main.h);
        ctx.stroke();
      });
      mainYTicks.forEach(function (tick) {
        const y = Math.round(mapY(main, tick)) + 0.5;
        ctx.beginPath();
        ctx.moveTo(main.x, y);
        ctx.lineTo(main.x + main.w, y);
        ctx.stroke();
      });

      /* Main points */
      drawPlotPoints(main, layout.isCompact ? 2.8 : 3.2, colors, true);

      /* Main border & ticks */
      ctx.strokeStyle = colors.text;
      ctx.lineWidth = 1.4;
      ctx.strokeRect(main.x, main.y, main.w, main.h);

      ctx.fillStyle = colors.muted;
      ctx.font = "11px " + monoFont;
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      mainXTicks.forEach(function (tick) {
        const x = mapX(main, tick);
        ctx.beginPath();
        ctx.moveTo(x, main.y + main.h);
        ctx.lineTo(x, main.y + main.h - 6);
        ctx.stroke();
        ctx.fillText(String(tick), x, main.y + main.h + 7);
      });
      mainXMinor.forEach(function (tick) {
        const x = mapX(main, tick);
        ctx.beginPath();
        ctx.moveTo(x, main.y + main.h);
        ctx.lineTo(x, main.y + main.h - 3.5);
        ctx.stroke();
      });

      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      mainYTicks.forEach(function (tick) {
        const y = mapY(main, tick);
        ctx.beginPath();
        ctx.moveTo(main.x, y);
        ctx.lineTo(main.x + 6, y);
        ctx.stroke();
        ctx.fillText(String(tick), main.x - 8, y);
      });
      mainYMinor.forEach(function (tick) {
        const y = mapY(main, tick);
        ctx.beginPath();
        ctx.moveTo(main.x, y);
        ctx.lineTo(main.x + 3.5, y);
        ctx.stroke();
      });

      /* Axis labels on main plot */
      ctx.fillStyle = colors.text;
      ctx.font = "600 12px " + sansFont;
      if (!layout.isCompact) {
        ctx.textAlign = "center";
        ctx.textBaseline = "bottom";
        ctx.fillText("GPU Power (W)", main.x + main.w / 2, layout.cssH - 10);
      }

      ctx.save();
      ctx.translate(18, main.y + main.h / 2);
      ctx.rotate(-Math.PI / 2);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("GPU Temperature (°C)", 0, 0);
      ctx.restore();

      /* Zoom box on main plot (70-90 W x 80-90 C) */
      const zLeft = mapX(main, 70);
      const zRight = mapX(main, 90);
      const zTop = mapY(main, 90);
      const zBottom = mapY(main, 80);

      ctx.save();
      ctx.strokeStyle = colors.muted;
      ctx.lineWidth = 1.25;
      ctx.setLineDash([5, 4]);
      ctx.strokeRect(zLeft, zTop, zRight - zLeft, zBottom - zTop);
      ctx.restore();

      /* Inset area */
      const inset = layout.insetPlot;
      const card = layout.insetCard;

      if (!layout.isCompact) {
        ctx.save();
        ctx.fillStyle = colors.bg;
        ctx.strokeStyle = colors.border;
        ctx.lineWidth = 1;
        ctx.fillRect(card.x, card.y, card.w, card.h);
        ctx.strokeRect(card.x, card.y, card.w, card.h);
        ctx.restore();
      } else {
        ctx.fillStyle = colors.muted;
        ctx.font = "700 10.5px " + monoFont;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText("ZOOMED INSET · 70–90 W × 80–90 °C", inset.x, inset.y - 16);
      }

      /* Dashed guide connectors from zoom box to inset plot */
      ctx.save();
      ctx.strokeStyle = colors.muted;
      ctx.lineWidth = 1.15;
      ctx.setLineDash([5, 4]);
      ctx.beginPath();
      ctx.moveTo(zLeft, zBottom);
      ctx.lineTo(inset.x, inset.y);
      ctx.moveTo(zRight, zBottom);
      ctx.lineTo(inset.x + inset.w, inset.y);
      ctx.stroke();
      ctx.restore();

      /* Inset background & grid */
      ctx.fillStyle = colors.surface;
      ctx.fillRect(inset.x, inset.y, inset.w, inset.h);

      const insetXTicks = layout.isCompact ? [70, 75, 80, 85, 90] : [70, 80, 90];
      const insetYTicks = [80, 85, 90];

      ctx.strokeStyle = colors.grid;
      ctx.lineWidth = 1;
      insetXTicks.forEach(function (tick) {
        const x = Math.round(mapX(inset, tick)) + 0.5;
        ctx.beginPath();
        ctx.moveTo(x, inset.y);
        ctx.lineTo(x, inset.y + inset.h);
        ctx.stroke();
      });
      insetYTicks.forEach(function (tick) {
        const y = Math.round(mapY(inset, tick)) + 0.5;
        ctx.beginPath();
        ctx.moveTo(inset.x, y);
        ctx.lineTo(inset.x + inset.w, y);
        ctx.stroke();
      });

      /* Inset data points */
      drawPlotPoints(inset, layout.isCompact ? 3.5 : 3.4, colors, true);

      /* Inset border & labels */
      ctx.strokeStyle = colors.text;
      ctx.lineWidth = 1.35;
      ctx.strokeRect(inset.x, inset.y, inset.w, inset.h);

      ctx.fillStyle = colors.muted;
      ctx.font = "10.5px " + monoFont;
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      insetXTicks.forEach(function (tick) {
        const x = mapX(inset, tick);
        ctx.beginPath();
        ctx.moveTo(x, inset.y + inset.h);
        ctx.lineTo(x, inset.y + inset.h + 4);
        ctx.stroke();
        ctx.fillText(String(tick), x, inset.y + inset.h + 6);
      });

      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      insetYTicks.forEach(function (tick) {
        const y = mapY(inset, tick);
        ctx.beginPath();
        ctx.moveTo(inset.x, y);
        ctx.lineTo(inset.x - 4, y);
        ctx.stroke();
        ctx.fillText(String(tick), inset.x - 6, y);
      });

      if (layout.isCompact) {
        ctx.fillStyle = colors.text;
        ctx.font = "600 12px " + sansFont;
        ctx.textAlign = "center";
        ctx.textBaseline = "bottom";
        ctx.fillText("GPU Power (W)", inset.x + inset.w / 2, layout.cssH - 10);

        ctx.save();
        ctx.translate(18, inset.y + inset.h / 2);
        ctx.rotate(-Math.PI / 2);
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("GPU Temp (°C)", 0, 0);
        ctx.restore();
      }
    }

    function isInsideRect(x, y, rect, pad) {
      const p = pad || 0;
      return (
        x >= rect.x - p &&
        x <= rect.x + rect.w + p &&
        y >= rect.y - p &&
        y <= rect.y + rect.h + p
      );
    }

    function findNearestPoint(cssX, cssY, maxDist) {
      if (!layout || !points.length) return null;

      let activePlot = null;
      if (isInsideRect(cssX, cssY, layout.insetPlot, 6)) {
        activePlot = layout.insetPlot;
      } else if (
        isInsideRect(cssX, cssY, layout.mainPlot, 6) &&
        (layout.isCompact || !isInsideRect(cssX, cssY, layout.insetCard, 0))
      ) {
        activePlot = layout.mainPlot;
      }

      if (!activePlot) return null;

      const maxDistSq = maxDist * maxDist;
      let best = null;
      let bestDistSq = maxDistSq;
      let bestPx = 0;
      let bestPy = 0;

      for (let i = 0; i < points.length; i += 1) {
        const pt = points[i];
        if (!visible[pt.group]) continue;
        if (
          pt.gw < activePlot.xMin ||
          pt.gw > activePlot.xMax ||
          pt.gc < activePlot.yMin ||
          pt.gc > activePlot.yMax
        ) {
          continue;
        }
        const px = mapX(activePlot, pt.gw);
        const py = mapY(activePlot, pt.gc);
        const dx = cssX - px;
        const dy = cssY - py;
        const dSq = dx * dx + dy * dy;
        if (dSq <= bestDistSq) {
          bestDistSq = dSq;
          best = pt;
          bestPx = px;
          bestPy = py;
        }
      }

      if (!best) return null;
      return { point: best, x: bestPx, y: bestPy };
    }

    function showTooltip(pt, anchorX, anchorY) {
      if (!tooltip) return;
      const meta = SERIES_META[pt.group] || { label: pt.group };
      const cpuWText = typeof pt.cw === "number" ? pt.cw.toFixed(2) + " W" : "N/A";
      const cpuCText = typeof pt.cc === "number" ? pt.cc.toFixed(1) + " °C" : "N/A";

      tooltip.innerHTML =
        '<div class="tooltip-title">' +
        '  <span class="swatch swatch-' +
        escapeHtml(pt.group) +
        '" aria-hidden="true"></span>' +
        "  <span>" +
        escapeHtml(meta.label) +
        "</span>" +
        "</div>" +
        '<div class="tooltip-trial mono">' +
        escapeHtml(pt.t) +
        "</div>" +
        '<div class="tooltip-grid">' +
        "  <span>GPU Power</span><span>" +
        escapeHtml(pt.gw.toFixed(2) + " W") +
        "</span>" +
        "  <span>GPU Temp</span><span>" +
        escapeHtml(pt.gc.toFixed(1) + " °C") +
        "</span>" +
        "  <span>CPU Power</span><span>" +
        escapeHtml(cpuWText) +
        "</span>" +
        "  <span>CPU Temp</span><span>" +
        escapeHtml(cpuCText) +
        "</span>" +
        "</div>";

      tooltip.hidden = false;

      const wrapW = wrap.clientWidth;
      const wrapH = wrap.clientHeight;
      const tipW = tooltip.offsetWidth;
      const tipH = tooltip.offsetHeight;
      const margin = 10;

      let left = anchorX + 14;
      if (left + tipW + margin > wrapW) {
        left = anchorX - tipW - 14;
      }
      left = Math.max(margin, Math.min(left, wrapW - tipW - margin));

      let top = anchorY - tipH - 12;
      if (top < margin) {
        top = anchorY + 14;
      }
      top = Math.max(margin, Math.min(top, wrapH - tipH - margin));

      tooltip.style.transform = "translate(" + Math.round(left) + "px, " + Math.round(top) + "px)";
    }

    function hideTooltip() {
      const hadHover = hoveredPoint !== null;
      hoveredPoint = null;
      if (tooltip) {
        tooltip.hidden = true;
      }
      if (hadHover) {
        draw();
      }
    }

    function handlePointer(event, radius) {
      if (!points.length || !layout) return;
      const rect = canvas.getBoundingClientRect();
      const cssX = event.clientX - rect.left;
      const cssY = event.clientY - rect.top;
      const hit = findNearestPoint(cssX, cssY, radius);

      if (hit) {
        const changed = hoveredPoint !== hit.point;
        hoveredPoint = hit.point;
        if (changed) {
          draw();
        }
        showTooltip(hit.point, hit.x, hit.y);
      } else {
        hideTooltip();
      }
    }

    canvas.addEventListener("pointermove", function (event) {
      if (event.pointerType === "mouse") {
        handlePointer(event, 14);
      }
    });

    canvas.addEventListener("pointerdown", function (event) {
      const radius = event.pointerType === "touch" ? 24 : 14;
      handlePointer(event, radius);
    });

    canvas.addEventListener("pointerleave", function (event) {
      if (event.pointerType === "mouse") {
        hideTooltip();
      }
    });

    toggleBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const series = btn.getAttribute("data-series-toggle");
        if (!series || !(series in visible)) return;
        visible[series] = !visible[series];
        btn.classList.toggle("is-active", visible[series]);
        btn.setAttribute("aria-pressed", visible[series] ? "true" : "false");
        if (hoveredPoint && !visible[hoveredPoint.group]) {
          hoveredPoint = null;
          if (tooltip) tooltip.hidden = true;
        }
        updateCountBadge();
        draw();
      });
    });

    let resizeFrame = 0;
    function scheduleDraw() {
      if (resizeFrame) {
        window.cancelAnimationFrame(resizeFrame);
      }
      resizeFrame = window.requestAnimationFrame(function () {
        resizeFrame = 0;
        draw();
      });
    }

    window.addEventListener("lapchill:themechange", scheduleDraw);

    if (typeof window.ResizeObserver === "function") {
      const ro = new window.ResizeObserver(scheduleDraw);
      ro.observe(wrap);
    } else {
      window.addEventListener("resize", scheduleDraw);
    }

    function setPoints(rawList) {
      const parsed = [];
      for (let i = 0; i < rawList.length; i += 1) {
        const raw = rawList[i];
        const group = classifyScatterPoint(raw);
        if (!group) continue;
        const gw = Number(raw.gw);
        const gc = Number(raw.gc);
        if (Number.isNaN(gw) || Number.isNaN(gc)) continue;
        if (gw < 10 || gw > 90 || gc < 60 || gc > 90) continue;
        parsed.push({
          group: group,
          t: String(raw.t || group),
          gw: gw,
          gc: gc,
          cw: typeof raw.cw === "number" ? raw.cw : null,
          cc: typeof raw.cc === "number" ? raw.cc : null
        });
      }

      points = parsed;
      if (errorEl) errorEl.hidden = true;
      canvas.hidden = false;
      updateCountBadge();
      draw();
    }

    function showError(message) {
      points = [];
      hoveredPoint = null;
      canvas.hidden = true;
      if (tooltip) tooltip.hidden = true;
      if (countEl) countEl.textContent = "Data unavailable";
      if (errorEl) {
        errorEl.textContent = message;
        errorEl.hidden = false;
      }
    }

    return {
      setPoints: setPoints,
      showError: showError
    };
  }

  /* -------------------------------------------------------------------------
   * 7. Sync Summary Table from metrics.json (Preserves Static SSR Fallback)
   * ------------------------------------------------------------------------- */
  function updateSummaryTable(data) {
    const tbody = document.getElementById("summary-table-body");
    if (!tbody || !data || !data.summary || !data.deltas_vs_control) return;

    const s = data.summary;
    const d = data.deltas_vs_control;
    if (!s.control || !s.stand || !s.fan || !d.stand || !d.fan) return;

    function buildDeltaSub(val, decimals, unit, good) {
      const cls = good ? "delta-sub delta-good" : "delta-sub";
      return '<span class="' + cls + '">' + escapeHtml(formatSigned(val, decimals, unit)) + "</span>";
    }

    const rows = [
      {
        key: "control",
        row: s.control,
        delta: null
      },
      {
        key: "stand",
        row: s.stand,
        delta: d.stand
      },
      {
        key: "fan",
        row: s.fan,
        delta: d.fan
      }
    ];

    tbody.innerHTML = rows
      .map(function (item) {
        const r = item.row;
        const dl = item.delta;
        return (
          "<tr>" +
          '  <td class="cell-strong">' +
          '    <span class="config-cell"><span class="swatch swatch-' +
          item.key +
          '" aria-hidden="true"></span>' +
          escapeHtml(r.label) +
          "</span>" +
          "  </td>" +
          '  <td class="mono">n = ' +
          escapeHtml(String(r.trials)) +
          "</td>" +
          '  <td class="mono">' +
          escapeHtml(formatFixed(r.cpu_w, 2, "W")) +
          (dl ? buildDeltaSub(dl.cpu_w, 2, "W", false) : "") +
          "</td>" +
          '  <td class="mono">' +
          escapeHtml(formatFixed(r.cpu_c, 2, "°C")) +
          (dl ? buildDeltaSub(dl.cpu_c, 2, "°C", dl.cpu_c < 0) : "") +
          "</td>" +
          '  <td class="mono">' +
          escapeHtml(formatFixed(r.gpu_w, 2, "W")) +
          (dl ? buildDeltaSub(dl.gpu_w, 2, "W", dl.gpu_w > 0) : "") +
          "</td>" +
          '  <td class="mono">' +
          escapeHtml(formatFixed(r.gpu_c, 2, "°C")) +
          (dl ? buildDeltaSub(dl.gpu_c, 2, "°C", dl.gpu_c < 0) : "") +
          "</td>" +
          '  <td class="mono">' +
          escapeHtml(formatFixed(r.total_w, 2, "W")) +
          (dl ? buildDeltaSub(dl.total_w, 2, "W", dl.total_w > 0) : "") +
          "</td>" +
          '  <td class="mono">' +
          escapeHtml(formatFixed(r.db, 2, "dB")) +
          (dl ? buildDeltaSub(dl.db, 2, "dB", dl.db < 0) : "") +
          "</td>" +
          '  <td class="mono">' +
          escapeHtml(formatFixed(r.fps, 1, "FPS")) +
          (dl ? buildDeltaSub(dl.fps, 1, "FPS", dl.fps > 0) : "") +
          "</td>" +
          "</tr>"
        );
      })
      .join("");
  }

  /* -------------------------------------------------------------------------
   * 8. Safe Entrance Reveals (Never Hides Content on No-JS or Anchor Jumps)
   * ------------------------------------------------------------------------- */
  function initReveal() {
    const prefersReduced =
      window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced || typeof window.IntersectionObserver !== "function") {
      return;
    }

    const targets = Array.from(document.querySelectorAll(".reveal"));
    if (!targets.length) return;

    function revealAll() {
      targets.forEach(function (el) {
        el.classList.remove("is-hidden-reveal");
      });
    }

    const foldY = window.innerHeight * 0.96;
    const pending = [];

    targets.forEach(function (el) {
      const rect = el.getBoundingClientRect();
      if (rect.top > foldY) {
        el.classList.add("is-hidden-reveal");
        pending.push(el);
      }
    });

    if (!pending.length) return;

    const observer = new window.IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.remove("is-hidden-reveal");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.04, rootMargin: "0px 0px -16px 0px" }
    );

    pending.forEach(function (el) {
      observer.observe(el);
    });

    window.addEventListener("hashchange", function () {
      revealAll();
      observer.disconnect();
    });

    document.addEventListener("click", function (event) {
      const anchor = event.target.closest('a[href^="#"]');
      if (anchor) {
        revealAll();
        observer.disconnect();
      }
    });
  }

  /* -------------------------------------------------------------------------
   * 9. Application Bootstrap & Telemetry Loader
   * ------------------------------------------------------------------------- */
  function init() {
    initTheme();
    initMobileNav();
    initHeroGallery();
    initLightbox();
    initReveal();

    const comparisonCtrl = createComparisonController();
    const scatterCtrl = createScatterPlotController();

    fetch("./data/metrics.json")
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.json();
      })
      .then(function (data) {
        comparisonCtrl.updateMetrics(data);
        updateSummaryTable(data);
        if (Array.isArray(data.scatter) && data.scatter.length) {
          scatterCtrl.setPoints(data.scatter);
        } else {
          scatterCtrl.showError("No scatter telemetry points found in ./data/metrics.json.");
        }
      })
      .catch(function () {
        scatterCtrl.showError(
          "Unable to load ./data/metrics.json. If viewing locally via file://, serve this directory over HTTP (for example: python3 -m http.server) to render the interactive scatter plot."
        );
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
