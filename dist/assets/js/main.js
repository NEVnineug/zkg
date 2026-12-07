/* ZKG — interactions. No dependencies. */
(() => {
  'use strict';
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const root = document.documentElement;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ROOT = root.dataset.root || './';
  const EXPLICIT = root.dataset.explicit === 'true';

  /* ---------- Sticky header state ---------- */
  const header = $('[data-header]');
  const mbar = $('[data-mbar]');
  let lastY = 0;
  const onScroll = () => {
    const y = window.scrollY;
    header && header.classList.toggle('is-stuck', y > 8);
    if (mbar) mbar.classList.toggle('is-visible', y > 480 && !(y > lastY + 4 && y > document.body.scrollHeight - window.innerHeight * 1.6));
    lastY = y;
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- Mega menu ---------- */
  const megaItems = $$('[data-mega]');
  const closeMega = (except) => megaItems.forEach((li) => {
    if (li === except) return;
    li.classList.remove('is-open');
    const b = $('button', li); b && b.setAttribute('aria-expanded', 'false');
  });
  const openMega = (li) => {
    closeMega(li);
    li.classList.add('is-open');
    $('button', li).setAttribute('aria-expanded', 'true');
  };
  const canHover = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  megaItems.forEach((li) => {
    const btn = $('button', li);
    let t;
    btn.addEventListener('click', () => {
      li.classList.contains('is-open') ? closeMega() : openMega(li);
    });
    if (canHover) {
      li.addEventListener('mouseenter', () => { clearTimeout(t); t = setTimeout(() => openMega(li), 90); });
      li.addEventListener('mouseleave', () => { clearTimeout(t); t = setTimeout(() => { li.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false'); }, 160); });
    }
    li.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { closeMega(); btn.focus(); }
    });
    li.addEventListener('focusout', (e) => {
      if (!li.contains(e.relatedTarget)) { li.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false'); }
    });
  });
  document.addEventListener('click', (e) => { if (!e.target.closest('[data-mega]')) closeMega(); });

  /* ---------- Drawer (mobile nav) ---------- */
  const drawer = $('[data-drawer]');
  const drawerOpenBtn = $('[data-drawer-open]');
  let lastFocus = null;
  const setDrawer = (open) => {
    if (!drawer) return;
    drawer.classList.toggle('is-open', open);
    drawer.setAttribute('aria-hidden', String(!open));
    drawerOpenBtn && drawerOpenBtn.setAttribute('aria-expanded', String(open));
    document.body.style.overflow = open ? 'hidden' : '';
    if (open) { lastFocus = document.activeElement; setTimeout(() => $('[data-drawer-close]', drawer).focus(), 50); }
    else if (lastFocus) lastFocus.focus();
  };
  drawerOpenBtn && drawerOpenBtn.addEventListener('click', () => setDrawer(true));
  drawer && drawer.addEventListener('click', (e) => {
    if (e.target === drawer || e.target.closest('[data-drawer-close]')) setDrawer(false);
    if (e.target.closest('a')) setDrawer(false);
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && drawer && drawer.classList.contains('is-open')) setDrawer(false);
    if (e.key === 'Tab' && drawer && drawer.classList.contains('is-open')) {
      const f = $$('a, button, summary, [tabindex]:not([tabindex="-1"])', $('.drawer__panel', drawer)).filter((el) => el.offsetParent !== null);
      if (!f.length) return;
      if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
    }
  });
  window.addEventListener('resize', () => { if (window.innerWidth > 1180 && drawer && drawer.classList.contains('is-open')) setDrawer(false); });

  /* ---------- Dialogs ---------- */
  const openDialog = (dlg) => {
    if (!dlg) return;
    if (drawer && drawer.classList.contains('is-open')) setDrawer(false);
    if (typeof dlg.showModal === 'function') dlg.showModal(); else dlg.setAttribute('open', '');
  };
  $$('dialog').forEach((dlg) => {
    dlg.addEventListener('click', (e) => {
      if (e.target === dlg || e.target.closest('[data-close]')) dlg.close();
    });
  });
  const callback = $('#callback');
  $$('[data-callback]').forEach((b) => b.addEventListener('click', () => {
    openDialog(callback);
    setTimeout(() => { const i = $('input', callback); i && i.focus(); }, 60);
  }));

  /* ---------- Lead forms ---------- */
  const phoneOk = (v) => v.replace(/\D/g, '').length >= 10;
  const emailOk = (v) => !v || /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);
  $$('[data-lead-form]').forEach((form) => {
    const fields = {
      name: form.elements.name, phone: form.elements.phone, email: form.elements.email,
    };
    const consent = form.elements.consent;
    const mark = (input, bad) => {
      if (!input) return;
      const wrap = input.closest('.field');
      wrap && wrap.classList.toggle('is-invalid', bad);
      input.setAttribute('aria-invalid', String(bad));
      const err = wrap && $('.field__error', wrap);
      if (err) { err.id = err.id || input.id + '-err'; input.setAttribute('aria-describedby', err.id); }
    };
    const validate = () => {
      const bad = {
        name: !fields.name.value.trim(),
        phone: !phoneOk(fields.phone.value),
        email: !emailOk(fields.email.value.trim()),
      };
      Object.keys(bad).forEach((k) => mark(fields[k], bad[k]));
      const c = consent.closest('.consent');
      c.classList.toggle('is-invalid', !consent.checked);
      const firstBad = Object.keys(bad).find((k) => bad[k]);
      if (firstBad) { fields[firstBad].focus(); return false; }
      if (!consent.checked) { consent.focus(); return false; }
      return true;
    };
    Object.values(fields).forEach((inp) => inp && inp.addEventListener('input', () => {
      if (inp.closest('.field').classList.contains('is-invalid')) {
        const ok = inp === fields.name ? !!inp.value.trim() : inp === fields.phone ? phoneOk(inp.value) : emailOk(inp.value.trim());
        mark(inp, !ok);
      }
    }));
    fields.phone.addEventListener('focus', () => { if (!fields.phone.value) fields.phone.value = '+380'; });
    fields.phone.addEventListener('blur', () => { if (fields.phone.value === '+380') fields.phone.value = ''; });
    consent.addEventListener('change', () => consent.closest('.consent').classList.toggle('is-invalid', !consent.checked));

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!validate()) return;
      const data = {
        name: fields.name.value.trim(), phone: fields.phone.value.trim(), email: fields.email.value.trim(),
        message: form.elements.message ? form.elements.message.value.trim() : '', page: document.title, url: location.href,
      };
      const btn = $('button[type="submit"]', form);
      const endpoint = form.dataset.endpoint;
      const success = $('[data-success-text]', form);
      btn.disabled = true;
      try {
        if (endpoint) {
          const r = await fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
          if (!r.ok) throw new Error('send failed');
          success.textContent = "Ми отримали вашу заявку і зв'яжемося з вами найближчим часом у робочий час.";
        } else {
          // No server endpoint configured: hand the request to the visitor's e-mail client.
          const body = `Ім'я: ${data.name}\nТелефон: ${data.phone}\nE-mail: ${data.email || '—'}\n\n${data.message || ''}\n\nСторінка: ${data.page}\n${data.url}`;
          window.location.href = `mailto:${form.dataset.mail}?subject=${encodeURIComponent(form.dataset.subject || 'Заявка з сайту')}&body=${encodeURIComponent(body)}`;
          success.innerHTML = `Ми відкрили ваш поштовий застосунок із готовим листом на <a href="mailto:${form.dataset.mail}">${form.dataset.mail}</a> — залишилось натиснути «Надіслати». Якщо лист не відкрився, зателефонуйте: <a href="tel:+380322444004">+38 (032) 244-40-04</a>.`;
        }
        form.classList.add('is-sent');
        $('.form__success', form).focus();
      } catch (err) {
        btn.disabled = false;
        alert('Не вдалося надіслати заявку. Будь ласка, зателефонуйте нам: +38 (032) 244-40-04');
      }
    });
  });

  /* ---------- Search palette ---------- */
  const search = $('#search');
  const sInput = search && $('[data-search-input]', search);
  const sList = search && $('[data-search-results]', search);
  let data = null; let active = 0; let results = [];
  const norm = (s) => s.toLowerCase().replace(/[’'`ʼ«»"“”]/g, '').replace(/ё/g, 'е');
  const hrefFor = (item) => {
    if (item.p === null || item.p === undefined) return item.u;
    if (item.p === '') return ROOT + (EXPLICIT ? 'index.html' : '');
    return ROOT + item.p + (EXPLICIT ? 'index.html' : '');
  };
  const hl = (text, q) => {
    if (!q) return text;
    const i = norm(text).indexOf(norm(q));
    if (i < 0) return text;
    return text.slice(0, i) + '<mark>' + text.slice(i, i + q.length) + '</mark>' + text.slice(i + q.length);
  };
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const renderResults = () => {
    const q = sInput.value.trim();
    const nq = norm(q);
    const words = nq.split(/\s+/).filter(Boolean);
    results = !data ? [] : (words.length
      ? data.filter((d) => { const h = norm(d.t + ' ' + d.s); return words.every((w) => h.includes(w)); })
      : data.filter((d) => d.s === 'Розділ сайту'));
    results = results.slice(0, 40);
    active = 0;
    sList.innerHTML = results.length
      ? results.map((r, i) => `<li><a href="${esc(hrefFor(r))}" role="option" ${i === 0 ? 'class="is-active" aria-selected="true"' : ''}><strong>${hl(esc(r.t), esc(q))}</strong><span>${esc(r.s)}</span></a></li>`).join('')
      : `<li class="search__empty">Нічого не знайдено за запитом «${esc(q)}». Спробуйте інше слово або <a href="${ROOT}kontakty/${EXPLICIT ? 'index.html' : ''}">зв'яжіться з нами</a>.</li>`;
  };
  const loadData = () => new Promise((res) => {
    if (window.ZKG_SEARCH) return res(window.ZKG_SEARCH);
    const s = document.createElement('script');
    s.src = ROOT + 'assets/js/search-data.js';
    s.onload = () => res(window.ZKG_SEARCH || []);
    s.onerror = () => res([]);
    document.head.appendChild(s);
  });
  const openSearch = async () => {
    openDialog(search);
    sInput.value = '';
    data = await loadData();
    renderResults();
    sInput.focus();
  };
  $$('[data-search-open]').forEach((b) => b.addEventListener('click', openSearch));
  if (sInput) {
    sInput.addEventListener('input', renderResults);
    sInput.addEventListener('keydown', (e) => {
      const links = $$('a[role="option"]', sList);
      if (!links.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        links[active].classList.remove('is-active'); links[active].removeAttribute('aria-selected');
        active = (active + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
        links[active].classList.add('is-active'); links[active].setAttribute('aria-selected', 'true');
        links[active].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter') {
        e.preventDefault(); links[active].click();
      }
    });
  }
  document.addEventListener('keydown', (e) => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) || document.activeElement.isContentEditable;
    if (!typing && (e.key === '/' || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k')) && search && !search.open) {
      e.preventDefault(); openSearch();
    }
  });

  /* ---------- Reveal on scroll ---------- */
  const revealEls = $$('.reveal, .reveal-stagger');
  if ('IntersectionObserver' in window && !reduceMotion) {
    const io = new IntersectionObserver((entries) => entries.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
    }), { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    revealEls.forEach((el) => io.observe(el));
  } else revealEls.forEach((el) => el.classList.add('is-in'));

  /* ---------- Timeline progress ---------- */
  $$('.timeline').forEach((tl) => {
    const items = $$(':scope > li', tl);
    const update = () => {
      const r = tl.getBoundingClientRect();
      const vh = window.innerHeight * 0.6;
      const p = Math.max(0, Math.min(1, (vh - r.top) / r.height));
      tl.style.setProperty('--progress', (p * 100).toFixed(1) + '%');
      items.forEach((li) => li.classList.toggle('is-in', li.getBoundingClientRect().top < vh));
    };
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    update();
  });

  /* ---------- TOC scrollspy ---------- */
  $$('[data-toc]').forEach((toc) => {
    const links = $$('a[href^="#"]', toc);
    const targets = links.map((a) => document.getElementById(decodeURIComponent(a.hash.slice(1)))).filter(Boolean);
    if (!('IntersectionObserver' in window) || !targets.length) return;
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) {
          links.forEach((a) => a.classList.toggle('is-active', a.hash === '#' + en.target.id));
        }
      });
    }, { rootMargin: '-20% 0px -70% 0px' });
    targets.forEach((t) => io.observe(t));
  });

  /* ---------- Collapsible long-reads ---------- */
  $$('[data-collapse]').forEach((box) => {
    const btn = $('.collapse__toggle', box);
    if (!btn) return;
    box.classList.add('is-collapsed');
    btn.hidden = false;
    btn.addEventListener('click', () => {
      const collapsed = box.classList.toggle('is-collapsed');
      btn.setAttribute('aria-expanded', String(!collapsed));
      $('span', btn).textContent = collapsed ? btn.dataset.more : btn.dataset.less;
      if (collapsed) box.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
    });
  });

  // TOC links inside a collapsed long-read expand it first
  $$('[data-toc] a[href^="#"]').forEach((a) => a.addEventListener('click', () => {
    const box = $('[data-collapse].is-collapsed');
    if (box && box.contains(document.getElementById(a.hash.slice(1)))) {
      box.classList.remove('is-collapsed');
      const b = $('.collapse__toggle', box); if (b) { b.setAttribute('aria-expanded', 'true'); $('span', b).textContent = b.dataset.less; }
    }
  }));

  /* ---------- FAQ: one open at a time inside [data-accordion-single] ---------- */
  $$('[data-accordion-single]').forEach((acc) => {
    const ds = $$('details', acc);
    ds.forEach((d) => d.addEventListener('toggle', () => { if (d.open) ds.forEach((o) => { if (o !== d) o.open = false; }); }));
  });

  /* ---------- Cookie notice ---------- */
  const cookie = $('[data-cookie]');
  try {
    if (cookie && !localStorage.getItem('zkg-cookie-ok')) {
      setTimeout(() => cookie.classList.add('is-visible'), 1200);
      $('[data-cookie-accept]', cookie).addEventListener('click', () => {
        localStorage.setItem('zkg-cookie-ok', '1');
        cookie.classList.remove('is-visible');
      });
    }
  } catch (e) { /* storage unavailable */ }

  /* ---------- Copy-to-clipboard for requisites ---------- */
  $$('[data-copy]').forEach((b) => b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(b.dataset.copy); const o = b.innerHTML; b.textContent = 'Скопійовано'; setTimeout(() => { b.innerHTML = o; }, 1400); } catch (e) { /* ignore */ }
  }));

  /* ---------- Office hours status (Europe/Kyiv, Mon–Fri 8:30–18:30) ---------- */
  $$('[data-hours]').forEach((el) => {
    try {
      const parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Kyiv', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date());
      const get = (t) => (parts.find((p) => p.type === t) || {}).value;
      const day = get('weekday'); const mins = (+get('hour') % 24) * 60 + (+get('minute'));
      const open = !['Sat', 'Sun'].includes(day) && mins >= 510 && mins < 1110;
      el.textContent = open ? 'Зараз відкрито — до 18:30 (за київським часом)' : 'Зараз зачинено — залиште заявку, ми зв\'яжемося в робочий час';
      el.classList.add(open ? 'is-open' : 'is-closed');
    } catch (e) { el.hidden = true; }
  });
})();
