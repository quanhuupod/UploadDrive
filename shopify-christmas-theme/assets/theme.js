/* Jolly POD theme — vanilla JS, no dependencies */
(function () {
  'use strict';

  var theme = window.theme || {};
  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------------- Money ---------------- */
  function formatMoney(cents, format) {
    format = format || theme.moneyFormat || '${{amount}}';
    cents = Number(cents) || 0;
    var re = /\{\{\s*(\w+)\s*\}\}/;
    function fmt(n, decimals, thousands, decimal) {
      thousands = thousands || ','; decimal = decimal || '.';
      var parts = (n / 100).toFixed(decimals).split('.');
      return parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, thousands) + (parts[1] ? decimal + parts[1] : '');
    }
    var match = format.match(re);
    var value;
    switch (match ? match[1] : 'amount') {
      case 'amount_no_decimals': value = fmt(cents, 0); break;
      case 'amount_with_comma_separator': value = fmt(cents, 2, '.', ','); break;
      case 'amount_no_decimals_with_comma_separator': value = fmt(cents, 0, '.', ','); break;
      case 'amount_with_apostrophe_separator': value = fmt(cents, 2, "'", '.'); break;
      default: value = fmt(cents, 2);
    }
    return format.replace(re, value);
  }

  /* ---------------- Toast ---------------- */
  var toastEl, toastTimer;
  function toast(msg) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'toast';
      toastEl.setAttribute('role', 'status');
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    toastEl.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('is-visible'); }, 3200);
  }

  /* ---------------- Drawers ---------------- */
  var lastFocus = null;
  function openDrawer(drawer) {
    if (!drawer) return;
    lastFocus = document.activeElement;
    drawer.classList.add('is-open');
    drawer.setAttribute('aria-hidden', 'false');
    document.body.classList.add('is-locked');
    var panel = $('.drawer__panel', drawer);
    setTimeout(function () { panel && panel.focus(); }, 50);
    $$('[aria-controls="' + drawer.id + '"]').forEach(function (b) { b.setAttribute('aria-expanded', 'true'); });
  }
  function closeDrawer(drawer) {
    if (!drawer) return;
    drawer.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    if (!$('.drawer.is-open')) document.body.classList.remove('is-locked');
    $$('[aria-controls="' + drawer.id + '"]').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  document.addEventListener('click', function (e) {
    var opener = e.target.closest('[data-drawer-open]');
    if (opener) { e.preventDefault(); openDrawer(document.getElementById(opener.getAttribute('data-drawer-open'))); return; }

    var closer = e.target.closest('[data-drawer-close]');
    if (closer) { e.preventDefault(); closeDrawer(closer.closest('[data-drawer]')); return; }

    var cartOpen = e.target.closest('[data-cart-open]');
    if (cartOpen && theme.cartType === 'drawer' && $('#CartDrawer') && !document.body.classList.contains('template-cart')) {
      e.preventDefault(); openDrawer($('#CartDrawer')); return;
    }

    var searchToggle = e.target.closest('[data-search-toggle]');
    if (searchToggle) {
      var bar = $('[data-search-bar]');
      if (bar) {
        bar.hidden = !bar.hidden;
        if (!bar.hidden) { var input = $('input[type="search"]', bar); input && input.focus(); }
      }
      return;
    }

    var dlgOpen = e.target.closest('[data-dialog-open]');
    if (dlgOpen) {
      var dlg = document.getElementById(dlgOpen.getAttribute('data-dialog-open'));
      if (dlg && dlg.showModal) dlg.showModal();
      return;
    }
    var dlgClose = e.target.closest('[data-dialog-close]');
    if (dlgClose) { var d = dlgClose.closest('dialog'); d && d.close(); return; }
    if (e.target.tagName === 'DIALOG') { e.target.close(); return; }

    var lineBtn = e.target.closest('[data-line-change]');
    if (lineBtn) {
      e.preventDefault();
      changeLine(Number(lineBtn.getAttribute('data-line-change')), Math.max(0, Number(lineBtn.getAttribute('data-qty'))));
      return;
    }

    var stepBtn = e.target.closest('[data-qty-input] [data-step]');
    if (stepBtn) {
      var wrap = stepBtn.closest('[data-qty-input]');
      var qtyInput = $('input', wrap);
      var min = Number(qtyInput.min || 0);
      var next = Math.max(min, (Number(qtyInput.value) || 0) + Number(stepBtn.getAttribute('data-step')));
      qtyInput.value = next;
      qtyInput.dispatchEvent(new Event('change', { bubbles: true }));
      return;
    }

    var recoverToggle = e.target.closest('[data-toggle-recover]');
    if (recoverToggle) { e.preventDefault(); var r = $('#recover'); r && r.classList.toggle('is-open'); }
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      $$('.drawer.is-open').forEach(closeDrawer);
      var bar = $('[data-search-bar]');
      if (bar && !bar.hidden) bar.hidden = true;
      $$('details.facet[open]').forEach(function (d) { d.open = false; });
    }
  });

  /* ---------------- Cart (AJAX + Section Rendering API) ---------------- */
  var cartDrawer = $('#CartDrawer');

  function renderCartDrawer(sections) {
    if (!sections || !sections['cart-drawer']) return;
    var doc = new DOMParser().parseFromString(sections['cart-drawer'], 'text/html');
    var fresh = $('[data-cart-drawer-content]', doc);
    var current = $('[data-cart-drawer-content]');
    if (fresh && current) {
      current.replaceWith(fresh);
      updateCount(Number(fresh.getAttribute('data-count')));
    }
  }

  function updateCount(count) {
    $$('[data-cart-count]').forEach(function (el) {
      el.textContent = count;
      el.classList.toggle('is-empty', !count);
      el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump');
    });
  }

  function setLoading(state) {
    var c = $('[data-cart-drawer-content]');
    if (c) c.classList.toggle('is-loading', state);
  }

  function addToCart(form, button) {
    var formData = new FormData(form);
    if (!formData.get('id')) return;
    formData.append('sections', 'cart-drawer');
    formData.append('sections_url', window.location.pathname);

    var label = button && (button.querySelector('[data-atc-text]') || button.querySelector('span'));
    var original = label ? label.textContent : '';
    if (button) { button.classList.add('is-loading'); if (label) label.textContent = theme.strings.adding || 'Adding…'; }
    var errorEl = form.id ? document.querySelector('[data-form-error]') : null;
    if (errorEl) errorEl.hidden = true;

    fetch(theme.routes.cartAdd, { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest', Accept: 'application/json' }, body: formData })
      .then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
      .then(function (r) {
        if (!r.ok || r.data.status) {
          var msg = r.data.description || r.data.message || 'Sorry, something went wrong.';
          if (errorEl) { errorEl.textContent = msg; errorEl.hidden = false; } else { toast(msg); }
          return;
        }
        if (theme.cartType === 'drawer' && cartDrawer) {
          renderCartDrawer(r.data.sections);
          openDrawer(cartDrawer);
        } else {
          window.location.href = theme.routes.cart;
        }
      })
      .catch(function () { toast('Network error — please try again.'); })
      .finally(function () {
        if (button) { button.classList.remove('is-loading'); if (label) label.textContent = original; }
      });
  }

  function changeLine(line, quantity) {
    setLoading(true);
    fetch(theme.routes.cartChange, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ line: line, quantity: quantity, sections: 'cart-drawer', sections_url: window.location.pathname })
    })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        if (data.status) { toast(data.description || data.message); }
        renderCartDrawer(data.sections);
      })
      .catch(function () { toast('Network error — please try again.'); })
      .finally(function () { setLoading(false); });
  }

  document.addEventListener('submit', function (e) {
    var form = e.target.closest('form[data-ajax-cart]');
    if (!form || !theme.routes || !theme.routes.cartAdd) return;
    e.preventDefault();
    var btn = e.submitter || form.querySelector('[type="submit"]') || (form.id && document.querySelector('[type="submit"][form="' + form.id + '"]'));
    addToCart(form, btn);
  });

  // Cart page: auto-submit when quantity changes
  $$('[data-cart-update]').forEach(function (input) {
    var t;
    input.addEventListener('change', function () {
      clearTimeout(t);
      t = setTimeout(function () { input.form && input.form.submit(); }, 500);
    });
  });

  // Address forms: preselect the saved country
  $$('select[data-default]').forEach(function (sel) { if (sel.getAttribute('data-default')) sel.value = sel.getAttribute('data-default'); });

  /* ---------------- Announcement rotator ---------------- */
  $$('[data-announce]').forEach(function (bar) {
    var msgs = $$('.announce__msg', bar);
    if (msgs.length < 2) return;
    var i = 0, timer;
    function tick() { msgs[i].classList.remove('is-active'); i = (i + 1) % msgs.length; msgs[i].classList.add('is-active'); }
    function start() { timer = setInterval(tick, 4500); }
    bar.addEventListener('mouseenter', function () { clearInterval(timer); });
    bar.addEventListener('mouseleave', start);
    start();
  });

  /* ---------------- Sticky header shadow ---------------- */
  var header = $('[data-header]');
  if (header) {
    var onScroll = function () { header.classList.toggle('is-scrolled', window.scrollY > 10); };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* ---------------- Countdown ---------------- */
  function nextChristmas() {
    var now = new Date();
    var y = now.getFullYear();
    var d = new Date(y, 11, 25, 0, 0, 0);
    if (now > d) d = new Date(y + 1, 11, 25, 0, 0, 0);
    return d;
  }
  function parseDate(str) {
    if (!str) return null;
    var d = new Date(str);
    return isNaN(d.getTime()) ? null : d;
  }
  function christmasDate() {
    var d = parseDate(theme.christmasDate);
    if (!d || d < new Date()) d = nextChristmas();
    return d;
  }
  var pad = function (n) { return (n < 10 ? '0' : '') + n; };

  $$('[data-countdown]').forEach(function (el) {
    var attr = el.getAttribute('data-countdown');
    var target = parseDate(attr) || nextChristmas();
    var isChristmas = !attr || attr === theme.christmasDate;
    if (isChristmas && target < new Date()) target = nextChristmas();
    var parts = { d: $('[data-days]', el), h: $('[data-hours]', el), m: $('[data-minutes]', el), s: $('[data-seconds]', el) };
    function update() {
      var diff = target - new Date();
      if (diff <= 0) {
        clearInterval(timer);
        el.classList.add('is-expired');
        var txt = el.getAttribute('data-expired-text');
        if (txt) {
          var p = document.createElement('p');
          p.className = 'cutoff__expired';
          p.textContent = txt;
          el.parentNode.insertBefore(p, el.nextSibling);
        }
        return;
      }
      var s = Math.floor(diff / 1000);
      if (parts.d) parts.d.textContent = pad(Math.floor(s / 86400));
      if (parts.h) parts.h.textContent = pad(Math.floor((s % 86400) / 3600));
      if (parts.m) parts.m.textContent = pad(Math.floor((s % 3600) / 60));
      if (parts.s) parts.s.textContent = pad(s % 60);
    }
    var timer = setInterval(update, 1000);
    update();
  });

  /* ---------------- Snow ---------------- */
  var snow = $('.snow');
  if (snow && !reduceMotion) {
    var amount = { light: 28, medium: 50, heavy: 85 }[snow.getAttribute('data-snow')] || 28;
    if (window.innerWidth < 750) amount = Math.round(amount * 0.55);
    var frag = document.createDocumentFragment();
    for (var i = 0; i < amount; i++) {
      var f = document.createElement('i');
      var size = (Math.random() * 4 + 2).toFixed(1);
      f.style.left = (Math.random() * 100).toFixed(2) + 'vw';
      f.style.width = f.style.height = size + 'px';
      f.style.opacity = (Math.random() * 0.5 + 0.4).toFixed(2);
      f.style.animationDuration = (Math.random() * 10 + 9).toFixed(1) + 's';
      f.style.animationDelay = (-Math.random() * 18).toFixed(1) + 's';
      f.style.setProperty('--sway', (Math.random() * 80 - 40).toFixed(0) + 'px');
      frag.appendChild(f);
    }
    snow.appendChild(frag);
  }

  /* ---------------- Product page ---------------- */
  $$('[data-product]').forEach(function (section) {
    var variantsEl = $('[data-variants]', section);
    var variants = [];
    try { variants = variantsEl ? JSON.parse(variantsEl.textContent) : []; } catch (err) { variants = []; }
    var idInputs = $$('[data-variant-id]', section);
    var atc = $('[data-atc]', section);
    var atcText = $('[data-atc-text]', section);
    var stickyBtn = $('[data-sticky-atc-btn]', section);
    var stock = $('[data-stock]', section);
    var track = $('[data-gallery-track]', section);
    var thumbs = $$('[data-thumb]', section);
    var dots = $$('.gallery__dot', section);
    var url = section.getAttribute('data-url');

    function selectedOptions() {
      return $$('.opt', section).map(function (fs) {
        var checked = $('input:checked', fs);
        return checked ? checked.value : null;
      });
    }

    function goToSlide(index) {
      if (!track) return;
      var slide = track.children[index];
      if (slide) track.scrollTo({ left: slide.offsetLeft, behavior: reduceMotion ? 'auto' : 'smooth' });
    }

    function setActiveThumb(index) {
      thumbs.forEach(function (t, i) { t.classList.toggle('is-active', i === index); });
      dots.forEach(function (d, i) { d.classList.toggle('is-active', i === index); });
    }

    function updateAvailability(opts) {
      // Mark option values that cannot form an available variant with the other current selections
      $$('.opt', section).forEach(function (fs, optIndex) {
        $$('input', fs).forEach(function (input) {
          var test = opts.slice(); test[optIndex] = input.value;
          var ok = variants.some(function (v) {
            return v.available && v.options.every(function (o, i) { return test[i] == null || o === test[i]; });
          });
          var label = input.nextElementSibling;
          if (label) label.classList.toggle('is-unavailable', !ok);
        });
      });
    }

    function onVariantChange() {
      var opts = selectedOptions();
      $$('[data-option-label]', section).forEach(function (el) {
        var i = Number(el.getAttribute('data-option-label'));
        if (opts[i] != null) el.textContent = opts[i];
      });
      var variant = variants.filter(function (v) {
        return v.options.every(function (o, i) { return o === opts[i]; });
      })[0];
      updateAvailability(opts);
      $$('.opt', section).forEach(function (fs, i) {
        if (opts[i] == null) return;
        fs.classList.remove('is-missing');
        var e = $('[data-opt-error]', fs); if (e) e.hidden = true;
      });
      if (opts.some(function (o) { return o == null; })) return; // still choosing

      if (!variant) {
        if (atc) atc.disabled = true;
        if (atcText) atcText.textContent = theme.strings.unavailable;
        if (stickyBtn) stickyBtn.textContent = theme.strings.unavailable;
        return;
      }
      idInputs.forEach(function (input) {
        if (String(input.value) === String(variant.id)) return;
        input.value = variant.id;
        input.dispatchEvent(new Event('change', { bubbles: true }));
      });
      $$('[data-price]', section).forEach(function (el) {
        el.textContent = formatMoney(variant.price);
        el.classList.toggle('is-sale', variant.compare > variant.price);
      });
      var compare = $('[data-compare]', section);
      var save = $('[data-save]', section);
      if (compare) { compare.hidden = !(variant.compare > variant.price); compare.textContent = formatMoney(variant.compare); }
      if (save) { save.hidden = !(variant.compare > variant.price); save.textContent = 'Save ' + formatMoney(variant.compare - variant.price); }

      if (atc) atc.disabled = !variant.available;
      var label = variant.available ? theme.strings.addToCart : theme.strings.soldOut;
      if (atcText) atcText.textContent = label;
      if (stickyBtn) stickyBtn.textContent = label;

      if (stock) {
        if (variant.available && variant.inv !== null && variant.inv > 0 && variant.inv <= 5) {
          stock.textContent = 'Only ' + variant.inv + ' left — order soon!';
          stock.hidden = false;
        } else { stock.hidden = true; }
      }

      if (variant.media && track) {
        var slides = Array.prototype.slice.call(track.children);
        var idx = slides.findIndex(function (s) { return String(s.getAttribute('data-media-id')) === String(variant.media); });
        if (idx > -1) { goToSlide(idx); setActiveThumb(idx); }
      }

      if (url && window.history.replaceState) {
        window.history.replaceState({}, '', url + '?variant=' + variant.id);
      }
    }

    $$('.opt input', section).forEach(function (input) { input.addEventListener('change', onVariantChange); });

    // No option is pre-selected: stop Add to Cart (theme or Teeinblue) until every option is picked
    function missingOptions() {
      var missing = $$('.opt', section).filter(function (fs) { return !fs.hidden && $('input[type="radio"]', fs) && !$('input:checked', fs); });
      missing.forEach(function (fs) {
        fs.classList.remove('is-missing'); void fs.offsetWidth; fs.classList.add('is-missing');
        var e = $('[data-opt-error]', fs); if (e) e.hidden = false;
      });
      if (missing.length) {
        // land just below whatever is fixed at the top (header, or the pinned mobile preview)
        var cover = function () {
          var c = 0;
          ['.section-header', '.tib-pinbar.is-on', '.cl-slot.cl-pinned'].forEach(function (sel) {
            var el = document.querySelector(sel);
            if (el) c = Math.max(c, el.getBoundingClientRect().bottom);
          });
          return c;
        };
        var target = missing[0];
        window.scrollTo({ top: target.getBoundingClientRect().top + window.pageYOffset - cover() - 16, behavior: reduceMotion ? 'auto' : 'smooth' });
        // a pinned preview may appear or go away during the scroll: settle once it has stopped
        setTimeout(function () {
          var gap = target.getBoundingClientRect().top - cover() - 16;
          if (Math.abs(gap) > 4) window.scrollBy({ top: gap, behavior: 'auto' });
        }, 700);
      }
      return missing.length > 0;
    }
    if ($$('.opt', section).length) {
      document.addEventListener('submit', function (e) {
        var form = e.target;
        if (!form.matches || !form.matches('form[data-product-form]') || !section.contains(form)) return;
        if (missingOptions()) { e.preventDefault(); e.stopImmediatePropagation(); }
      }, true);
      document.addEventListener('click', function (e) {
        // Teeinblue and Customily add to cart with their own buttons: check the size first, before
        // the app checks (and scrolls to) its own fields, so the shopper goes top-down
        if (!e.target.closest || !e.target.closest('#teeinblue-form .tee-btn--atc, #customily-cart-btn, .customily-product-form [name="add"]')) return;
        if (missingOptions()) { e.preventDefault(); e.stopImmediatePropagation(); }
      }, true);
    }
    if (variants.length > 1) updateAvailability(selectedOptions());

    thumbs.forEach(function (t) {
      t.addEventListener('click', function () {
        var i = Number(t.getAttribute('data-thumb'));
        goToSlide(i); setActiveThumb(i);
      });
    });
    if (track) {
      var st;
      track.addEventListener('scroll', function () {
        clearTimeout(st);
        st = setTimeout(function () {
          var i = Math.round(track.scrollLeft / track.clientWidth);
          setActiveThumb(i);
        }, 80);
      }, { passive: true });
    }

    // Character counter for personalization fields
    $$('[data-char-count]', section).forEach(function (field) {
      var out = field.parentNode.querySelector('[data-char-output]');
      var max = field.getAttribute('maxlength');
      var update = function () { if (out) out.textContent = field.value.length + '/' + max; };
      field.addEventListener('input', update);
      update();
    });

    // Sticky add to cart
    var sticky = $('[data-sticky-atc]', section);
    if (sticky && atc && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        var visible = !entries[0].isIntersecting && entries[0].boundingClientRect.top < 0;
        sticky.classList.toggle('is-visible', visible);
        sticky.setAttribute('aria-hidden', visible ? 'false' : 'true');
        if (stickyBtn) stickyBtn.tabIndex = visible ? 0 : -1;
      }).observe(atc);
      if (stickyBtn) stickyBtn.addEventListener('click', function () {
        var form = document.getElementById(atc.getAttribute('form'));
        if (form && !form.checkValidity()) {
          atc.scrollIntoView({ behavior: 'smooth', block: 'center' });
          setTimeout(function () { form.reportValidity(); }, 400);
          return;
        }
        atc.click();
      });
    }
  });

  /* ---------------- Delivery estimate ---------------- */
  function addBusinessDays(date, days) {
    var d = new Date(date.getTime());
    var added = 0;
    while (added < days) {
      d.setDate(d.getDate() + 1);
      var day = d.getDay();
      if (day !== 0 && day !== 6) added++;
    }
    return d;
  }
  $$('[data-delivery]').forEach(function (el) {
    var n = function (k) { return Number(el.getAttribute('data-' + k)) || 0; };
    var now = new Date();
    var from = addBusinessDays(now, n('pmin') + n('smin'));
    var to = addBusinessDays(now, Math.max(n('pmax') + n('smax'), n('pmin') + n('smin')));
    var opt = { month: 'short', day: 'numeric' };
    var md = function (d) { return d.toLocaleDateString('en-US', opt); };
    var span = function (a, b) {
      if (a.toDateString() === b.toDateString()) return md(a);
      return md(a) + '-' + (a.getMonth() === b.getMonth() ? String(b.getDate()) : md(b));
    };
    var range = $('[data-delivery-range]', el);
    if (range) range.textContent = span(from, to);

    /* Timeline popup: order placed today → ships after processing → delivered */
    var shipFrom = addBusinessDays(now, n('pmin'));
    var shipTo = addBusinessDays(now, Math.max(n('pmax'), n('pmin')));
    var setTxt = function (sel, txt) { var t = $(sel, el); if (t) t.textContent = txt; };
    setTxt('[data-eta-placed]', md(now));
    setTxt('[data-eta-ships]', span(shipFrom, shipTo));
    setTxt('[data-eta-delivered]', span(from, to));
    var eta = $('[data-eta]', el);
    var toggle = $('[data-eta-toggle]', el);
    if (eta && toggle) {
      var setOpen = function (open) { eta.classList.toggle('is-open', open); toggle.setAttribute('aria-expanded', open ? 'true' : 'false'); };
      toggle.addEventListener('click', function (e) { e.preventDefault(); setOpen(!eta.classList.contains('is-open')); });
      document.addEventListener('click', function (e) { if (!eta.contains(e.target)) setOpen(false); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
      window.addEventListener('scroll', function () { if (eta.classList.contains('is-open')) setOpen(false); }, { passive: true });
    }

    var xmas = christmasDate();
    var daysToXmas = (xmas - now) / 86400000;
    var note = $('[data-delivery-xmas]', el);
    /* Only warn: never promise Christmas delivery. Shown once the latest estimate falls on/after Christmas Day. */
    if (note && daysToXmas > 0 && daysToXmas < 60 && to >= xmas) {
      note.textContent = from >= xmas
        ? '⚠️ Orders placed now will arrive after Christmas (estimated ' + span(from, to) + ').'
        : '⚠️ May arrive after Christmas: orders placed now are estimated to arrive ' + span(from, to) + '.';
      note.classList.add('is-warn');
      note.hidden = false;
    }
  });

  /* ---------------- Judge.me: open "Store reviews" when the product has none ---------------- */
  (function () {
    if (!document.querySelector('#judgeme_product_reviews')) return;
    var tries = 0;
    var timer = setInterval(function () {
      tries++;
      var tabs = $$('#judgeme_product_reviews button.jdgm-tab');
      if (tabs.length || tries > 40) clearInterval(timer);
      if (!tabs.length) return;
      var zero = /\(\s*0\s*\)/;
      var active = tabs.filter(function (t) { return t.classList.contains('jdgm-tab--active'); })[0];
      var other = tabs.filter(function (t) { return t !== active && !zero.test(t.textContent); })[0];
      if (active && zero.test(active.textContent) && other) other.click();
    }, 400);
  })();


  /* ---------------- Add to cart in progress (Teeinblue / Customily need a few seconds) ---------------- */
  (function () {
    var BUSY = /(^|\s)(tee-processing|running)(\s|$)/;
    var SEL = '.tee-btn--atc, #customily-cart-btn';
    function note(btn, on) {
      var n = btn.nextElementSibling && btn.nextElementSibling.classList.contains('sj-adding') ? btn.nextElementSibling : null;
      if (on && !n) {
        n = document.createElement('p');
        n.className = 'sj-adding'; n.setAttribute('role', 'status');
        n.textContent = 'Saving your design and adding it to your cart…';
        btn.insertAdjacentElement('afterend', n);
      } else if (!on && n) n.remove();
    }
    function check(btn) { note(btn, BUSY.test(btn.className)); }
    new MutationObserver(function (list) {
      list.forEach(function (m) { if (m.target.matches && m.target.matches(SEL)) check(m.target); });
    }).observe(document.body, { subtree: true, attributes: true, attributeFilter: ['class'] });
    // no second add while the first one is still being processed
    document.addEventListener('click', function (e) {
      var btn = e.target.closest && e.target.closest(SEL);
      if (btn && BUSY.test(btn.className)) { e.preventDefault(); e.stopImmediatePropagation(); }
    }, true);
  })();

  /* ---------------- Product photo zoom ---------------- */
  (function () {
    var main = document.querySelector('[data-gallery-track]');
    if (!main) return;
    function open(src, alt) {
      var box = document.createElement('div');
      box.className = 'sj-zoom'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Zoomed product photo');
      box.innerHTML = '<button type="button" class="sj-zoom__close" aria-label="Close">×</button>';
      var img = new Image(); img.src = src; img.alt = alt || '';
      box.appendChild(img);
      document.body.appendChild(box);
      requestAnimationFrame(function () { box.classList.add('is-on'); });
      var close = function () { box.classList.remove('is-on'); setTimeout(function () { box.remove(); }, 200); document.removeEventListener('keydown', onKey); };
      var onKey = function (ev) { if (ev.key === 'Escape') close(); };
      box.addEventListener('click', close);
      document.addEventListener('keydown', onKey);
    }
    main.addEventListener('click', function (e) {
      var img = e.target.closest && e.target.closest('.gallery__slide img');
      if (!img) return;
      // a personalized live preview (Customily) sits over the photo: zoom that instead when possible
      var gal = main.closest('[data-gallery]');
      var cv = gal && gal.querySelector('.cl-slot canvas');
      if (cv && cv.offsetWidth) { try { open(cv.toDataURL('image/png'), img.alt); return; } catch (err) {} }
      var src = img.currentSrc || img.src;
      open(src.replace(/([?&])width=\d+/, '$1width=1600'), img.alt);
    });
  })();

  /* ---------------- Product recommendations ---------------- */
  $$('[data-recommendations]').forEach(function (el) {
    if (el.children.length) return;
    var src = el.getAttribute('data-url');
    if (!src) return;
    var load = function () {
      fetch(src).then(function (r) { return r.text(); }).then(function (html) {
        var doc = new DOMParser().parseFromString(html, 'text/html');
        var fresh = doc.querySelector('[data-recommendations]');
        if (fresh && fresh.innerHTML.trim()) el.innerHTML = fresh.innerHTML;
        else el.remove();
      }).catch(function () {});
    };
    // The section is empty (0px tall) until filled, which an IntersectionObserver may never
    // report as visible, so watch its wrapper and fall back to loading after the page settles.
    var started = false;
    var go = function () { if (!started) { started = true; load(); } };
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        if (entries.some(function (e) { return e.isIntersecting; })) { io.disconnect(); go(); }
      }, { rootMargin: '600px' });
      io.observe(el.parentElement || el);
    }
    setTimeout(go, 2500);
  });

  /* ---------------- Collection filters ---------------- */
  $$('[data-facets-form]').forEach(function (form) {
    $$('[data-auto-submit]', form).forEach(function (input) {
      input.addEventListener('change', function () { submitFacets(form); });
    });
    form.addEventListener('submit', function (e) { e.preventDefault(); submitFacets(form); });
  });
  function submitFacets(form) {
    var params = new URLSearchParams();
    new FormData(form).forEach(function (value, key) { if (value !== '') params.append(key, value); });
    window.location.search = params.toString();
  }
  document.addEventListener('click', function (e) {
    $$('details.facet[open]').forEach(function (d) { if (!d.contains(e.target)) d.open = false; });
  });
})();
