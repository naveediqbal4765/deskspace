/**
 * DeskSpace — Shared UI & Animation Controller
 * Matches index.html animations, transitions, cart drawer, cart popup,
 * search modal, cursor follower, scroll reveals, and interactive UI helpers.
 */
(function () {
  'use strict';

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ============================================
  // THEME (LIGHT / DARK MODE)
  // ============================================
  function getPreferredTheme() {
    try {
      const saved = localStorage.getItem('deskspace_theme');
      if (saved === 'dark' || saved === 'light') return saved;
    } catch (_) {}
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      localStorage.setItem('deskspace_theme', theme);
    } catch (_) {}
  }

  applyTheme(getPreferredTheme());

  document.addEventListener('click', (e) => {
    const toggle = e.target.closest('[data-theme-toggle]');
    if (!toggle) return;
    const current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    applyTheme(current === 'dark' ? 'light' : 'dark');
  });

  // ============================================
  // SAMPLE CATALOG DATA (UI preview until BE wiring)
  // ============================================
  const SAMPLE_PRODUCTS = [
    { id: '1', slug: 'writers-desk-set', name: "The Writer's Desk Set", price: 8500, category: 'Writing Instruments', category_slug: 'writing-instruments', sku: 'DS-WRI-001', stock: 14, badge: 'New', image: '../assets/images/writers-desk-set.jpg', description: 'A balanced brass and walnut writing set engineered for daily correspondence and long-form thought.' },
    { id: '2', slug: 'brass-pen-holder', name: 'Brass Pen Holder', price: 4200, category: 'Desk Accessories', category_slug: 'desk-accessories', sku: 'DS-DSK-002', stock: 22, badge: '', image: '../assets/images/brass-pen-holder.jpg', description: 'Machined from solid unlacquered brass with a weighted base that develops a warm patina over years of use.' },
    { id: '3', slug: 'leather-desk-mat', name: 'Leather Desk Mat', price: 6800, category: 'Desk Accessories', category_slug: 'desk-accessories', sku: 'DS-DSK-003', stock: 9, badge: 'Bestseller', image: '../assets/images/leather-desk-mat.jpg', description: 'Full-grain vegetable-tanned leather desk pad with suede backing for a quiet, tactile writing surface.' },
    { id: '4', slug: 'cotton-paper-notebook', name: 'Cotton Paper Notebook', price: 1850, category: 'Paper & Notebooks', category_slug: 'paper-notebooks', sku: 'DS-PAP-004', stock: 40, badge: '', image: '../assets/images/cotton-paper-notebook.jpg', description: '192 pages of 120gsm fountain-pen-friendly cotton rag paper, Smyth-sewn to lay completely flat.' },
    { id: '5', slug: 'walnut-letter-opener', name: 'Walnut Letter Opener', price: 3500, category: 'Desk Accessories', category_slug: 'desk-accessories', sku: 'DS-DSK-005', stock: 16, badge: '', image: '../assets/images/walnut-letter-opener.jpg', description: 'Hand-shaped Pakistani walnut handle paired with a brushed brass blade for effortless opening.' },
    { id: '6', slug: 'fountain-pen-ebony', name: 'Fountain Pen — Ebony', price: 12500, category: 'Writing Instruments', category_slug: 'writing-instruments', sku: 'DS-WRI-006', stock: 7, badge: 'Limited', image: '../assets/images/hero-brass.jpg', description: 'Turned ebony barrel with a German-made fine steel nib and solid brass grip section.' },
  ];

  // ============================================
  // FORMATTERS & LOCAL CART STATE
  // ============================================
  function formatPrice(amount) {
    const num = typeof amount === 'string' ? parseFloat(amount) : amount;
    return 'Rs. ' + Math.round(num || 0).toLocaleString('en-PK');
  }

  function loadCart() {
    try {
      const raw = localStorage.getItem('deskspace_cart');
      if (raw) return JSON.parse(raw);
    } catch (_) {}
    return [];
  }

  function saveCart(items) {
    try {
      localStorage.setItem('deskspace_cart', JSON.stringify(items));
    } catch (_) {}
  }

  const cartState = {
    items: loadCart(),
  };

  function getCartTotals() {
    const count = cartState.items.reduce((sum, i) => sum + i.quantity, 0);
    const subtotal = cartState.items.reduce((sum, i) => sum + i.price * i.quantity, 0);
    return { count, subtotal };
  }

  // ============================================
  // PAGE TRANSITION
  // ============================================
  const pageTransition = document.querySelector('.page-transition');
  let pageRevealed = false;

  function revealPage() {
    if (pageRevealed) return;
    pageRevealed = true;
    if (pageTransition) pageTransition.classList.add('is-hidden');
    document.body.classList.add('is-ready');
  }

  (function schedulePageReveal() {
    const MIN_MS = 450;
    const MAX_MS = 1600;
    const waits = [];
    if (document.fonts && document.fonts.ready) waits.push(document.fonts.ready);
    Promise.race([Promise.all(waits), new Promise((r) => setTimeout(r, MAX_MS))]).then(() => {
      const wait = Math.max(0, MIN_MS - performance.now());
      setTimeout(revealPage, wait);
    });
  })();

  // ============================================
  // AUTH SESSION HELPERS (UI Routing Only)
  // ============================================
  function getAuthSession() {
    try {
      const token = localStorage.getItem('deskspace_token');
      const role = localStorage.getItem('deskspace_role') || 'customer';
      return token ? { token, role } : null;
    } catch (_) {
      return null;
    }
  }

  function setAuthSession(token, role = 'customer') {
    try {
      localStorage.setItem('deskspace_token', token);
      localStorage.setItem('deskspace_role', role);
    } catch (_) {}
  }

  function clearAuthSession() {
    try {
      localStorage.removeItem('deskspace_token');
      localStorage.removeItem('deskspace_role');
      localStorage.removeItem('deskspace_cart');
    } catch (_) {}
    cartState.items = [];
    updateCartUI();
  }

  function getAccountDestination() {
    const pagePrefix = window.location.pathname.includes('/pages/') ? '' : 'pages/';
    const session = getAuthSession();
    if (!session) return `${pagePrefix}login.html`;
    if (session.role === 'admin') return `${pagePrefix}admin.html`;
    return `${pagePrefix}account.html`;
  }

  document.addEventListener('click', (e) => {
    const accLink = e.target.closest('a[aria-label="Account"], [data-account-link]');
    if (!accLink) return;
    e.preventDefault();
    window.location.href = getAccountDestination();
  });

  // ============================================
  // NAVIGATION & MOBILE MENU & SEARCH
  // ============================================
  const nav = document.querySelector('[data-nav]');
  let navTicking = false;

  function updateNav() {
    if (!nav) return;
    nav.classList.toggle('is-scrolled', window.scrollY > 40);
    navTicking = false;
  }

  window.addEventListener('scroll', () => {
    if (!navTicking) {
      requestAnimationFrame(updateNav);
      navTicking = true;
    }
  }, { passive: true });
  updateNav();

  const menuToggle = document.querySelector('[data-menu-toggle]');
  const menuClose = document.querySelector('[data-menu-close]');
  const mobileMenu = document.querySelector('[data-mobile-menu]');

  function openMobileMenu() {
    if (mobileMenu) {
      mobileMenu.classList.add('is-open');
      document.body.style.overflow = 'hidden';
    }
  }

  function closeMobileMenu() {
    if (mobileMenu) {
      mobileMenu.classList.remove('is-open');
      document.body.style.overflow = '';
    }
  }

  if (menuToggle) menuToggle.addEventListener('click', openMobileMenu);
  if (menuClose) menuClose.addEventListener('click', closeMobileMenu);
  if (mobileMenu) {
    mobileMenu.querySelectorAll('.nav__mobile-link').forEach((l) => l.addEventListener('click', closeMobileMenu));
  }

  // Search Modal
  const searchOverlay = document.querySelector('[data-search-overlay]');
  const searchToggle = document.querySelector('[data-search-toggle]');
  const searchInput = document.querySelector('[data-search-input]');

  function openSearch() {
    if (!searchOverlay) return;
    searchOverlay.classList.add('is-open');
    document.body.style.overflow = 'hidden';
    if (searchInput) setTimeout(() => searchInput.focus(), 100);
  }

  function closeSearch() {
    if (!searchOverlay) return;
    searchOverlay.classList.remove('is-open');
    document.body.style.overflow = '';
  }

  if (searchToggle) searchToggle.addEventListener('click', openSearch);
  if (searchOverlay) {
    searchOverlay.addEventListener('click', (e) => {
      if (e.target === searchOverlay) closeSearch();
    });
  }

  // ============================================
  // CART DRAWER & POPUP
  // ============================================
  const cartDrawer = document.querySelector('[data-cart-drawer]');
  const cartOverlay = document.querySelector('[data-cart-overlay]');
  const cartToggle = document.querySelector('[data-cart-toggle]');
  const cartClose = document.querySelector('[data-cart-close]');
  const cartItemsEl = document.querySelector('[data-cart-items]');
  const cartEmptyEl = document.querySelector('[data-cart-empty]');
  const cartFooterEl = document.querySelector('[data-cart-footer]');
  const cartSubtotalEl = document.querySelector('[data-cart-subtotal]');

  const cartPopup = document.querySelector('[data-cart-popup]');
  const cartPopupClose = document.querySelector('[data-cart-popup-close]');
  const cartPopupProduct = document.querySelector('[data-cart-popup-product]');
  const cartPopupRecs = document.querySelector('[data-cart-popup-recs]');
  let popupTimer = null;

  function openCartDrawer() {
    if (cartDrawer) cartDrawer.classList.add('is-open');
    if (cartOverlay) cartOverlay.classList.add('is-open');
    document.body.style.overflow = 'hidden';
  }

  function closeCartDrawer() {
    if (cartDrawer) cartDrawer.classList.remove('is-open');
    if (cartOverlay) cartOverlay.classList.remove('is-open');
    document.body.style.overflow = '';
  }

  if (cartToggle) cartToggle.addEventListener('click', openCartDrawer);
  if (cartClose) cartClose.addEventListener('click', closeCartDrawer);
  if (cartOverlay) cartOverlay.addEventListener('click', closeCartDrawer);

  function updateCartUI() {
    const { count, subtotal } = getCartTotals();

    document.querySelectorAll('[data-cart-count]').forEach((el) => {
      el.textContent = count;
      el.classList.toggle('is-visible', count > 0);
    });
    document.querySelectorAll('[data-cart-count-mobile]').forEach((el) => {
      el.textContent = count;
    });

    if (cartItemsEl) {
      cartItemsEl.querySelectorAll('.cart-item').forEach((el) => el.remove());
      if (cartState.items.length === 0) {
        if (cartEmptyEl) cartEmptyEl.style.display = 'flex';
        if (cartFooterEl) cartFooterEl.style.display = 'none';
      } else {
        if (cartEmptyEl) cartEmptyEl.style.display = 'none';
        if (cartFooterEl) cartFooterEl.style.display = 'flex';

        cartState.items.forEach((item) => {
          const el = document.createElement('div');
          el.className = 'cart-item';
          el.innerHTML = `
            <div class="cart-item__image"><img src="${item.image}" alt="${item.name}"></div>
            <div class="cart-item__details">
              <span class="cart-item__name">${item.name}</span>
              <span class="cart-item__price">${formatPrice(item.price)}</span>
              <div class="cart-item__quantity">
                <button class="cart-item__qty-btn" data-qty-minus="${item.id}">−</button>
                <span class="cart-item__qty-value">${item.quantity}</span>
                <button class="cart-item__qty-btn" data-qty-plus="${item.id}">+</button>
                <button class="cart-item__remove" data-remove="${item.id}">Remove</button>
              </div>
            </div>
          `;
          cartItemsEl.appendChild(el);
        });
        if (cartSubtotalEl) cartSubtotalEl.textContent = formatPrice(subtotal);
      }
    }

    document.dispatchEvent(new CustomEvent('deskspace:cart-updated', { detail: { items: cartState.items, count, subtotal } }));
  }

  function addToCart(product, qty = 1) {
    const existing = cartState.items.find((i) => String(i.id) === String(product.id));
    if (existing) {
      existing.quantity += qty;
    } else {
      cartState.items.push({
        id: product.id,
        name: product.name,
        price: product.price,
        image: product.image,
        category: product.category || '',
        quantity: qty,
      });
    }
    saveCart(cartState.items);
    updateCartUI();
    showCartPopup(product);
  }

  function updateItemQty(id, delta) {
    const item = cartState.items.find((i) => String(i.id) === String(id));
    if (!item) return;
    item.quantity += delta;
    if (item.quantity <= 0) {
      cartState.items = cartState.items.filter((i) => String(i.id) !== String(id));
    }
    saveCart(cartState.items);
    updateCartUI();
  }

  function removeFromCart(id) {
    cartState.items = cartState.items.filter((i) => String(i.id) !== String(id));
    saveCart(cartState.items);
    updateCartUI();
  }

  if (cartItemsEl) {
    cartItemsEl.addEventListener('click', (e) => {
      const minus = e.target.closest('[data-qty-minus]');
      const plus = e.target.closest('[data-qty-plus]');
      const remove = e.target.closest('[data-remove]');
      if (minus) updateItemQty(minus.dataset.qtyMinus, -1);
      if (plus) updateItemQty(plus.dataset.qtyPlus, 1);
      if (remove) removeFromCart(remove.dataset.remove);
    });
  }

  function showCartPopup(product) {
    if (!cartPopup) return;
    if (popupTimer) clearTimeout(popupTimer);

    if (cartPopupProduct) {
      cartPopupProduct.innerHTML = `
        <div class="cart-popup__product-img"><img src="${product.image}" alt="${product.name}"></div>
        <div class="cart-popup__product-info">
          <span class="cart-popup__product-name">${product.name}</span>
          <span class="cart-popup__product-price">${formatPrice(product.price)}</span>
        </div>
      `;
    }

    if (cartPopupRecs) {
      const pagePrefix = window.location.pathname.includes('/pages/') ? '' : 'pages/';
      const recs = SAMPLE_PRODUCTS.filter((p) => String(p.id) !== String(product.id)).slice(0, 3);
      cartPopupRecs.innerHTML = recs.map((r) => `
        <a class="cart-popup__rec-item" href="${pagePrefix}product.html?id=${r.id}" data-rec-add="${r.id}">
          <div class="cart-popup__rec-img"><img src="${r.image}" alt="${r.name}" loading="lazy"></div>
          <span class="cart-popup__rec-name">${r.name}</span>
          <span class="cart-popup__rec-price">${formatPrice(r.price)}</span>
        </a>
      `).join('');
    }

    cartPopup.classList.add('is-visible');
    popupTimer = setTimeout(hideCartPopup, 5500);
  }

  function hideCartPopup() {
    if (cartPopup) cartPopup.classList.remove('is-visible');
    if (popupTimer) {
      clearTimeout(popupTimer);
      popupTimer = null;
    }
  }

  if (cartPopupClose) cartPopupClose.addEventListener('click', hideCartPopup);
  if (cartPopup) {
    cartPopup.addEventListener('click', (e) => {
      const rec = e.target.closest('[data-rec-add]');
      if (rec) {
        e.preventDefault();
        const prod = SAMPLE_PRODUCTS.find((p) => String(p.id) === String(rec.dataset.recAdd));
        if (prod) addToCart(prod, 1);
      }
    });
  }

  // Global quick-add delegation
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.product-card__add-btn');
    if (!btn) return;
    e.preventDefault();
    e.stopPropagation();
    const card = btn.closest('.product-card');
    const id = card?.dataset.id;
    const prod = SAMPLE_PRODUCTS.find((p) => String(p.id) === String(id)) || {
      id: id || 'custom',
      name: card?.querySelector('.product-card__name')?.textContent || 'DeskSpace Object',
      price: parseFloat((card?.querySelector('.product-card__price')?.textContent || '0').replace(/[^\d.]/g, '')) || 4500,
      image: card?.querySelector('img')?.src || '',
    };
    addToCart(prod, 1);
    const orig = btn.textContent;
    btn.textContent = 'Added ✓';
    btn.style.background = 'var(--color-olive)';
    setTimeout(() => {
      btn.textContent = orig;
      btn.style.background = '';
    }, 1400);
  });

  // ============================================
  // SCROLL REVEALS & IMAGE FADE
  // ============================================
  function initReveals() {
    const els = document.querySelectorAll('[data-reveal]');
    if (els.length) {
      const obs = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            obs.unobserve(entry.target);
          }
        });
      }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });
      els.forEach((el) => obs.observe(el));
    }
  }

  function revealGroup(selector, offsetY = 30, stepMs = 90) {
    const els = Array.from(document.querySelectorAll(selector));
    if (!els.length) return;
    els.forEach((el) => {
      el.classList.add('reveal-item');
      el.style.setProperty('--reveal-y', `${offsetY}px`);
    });
    void els[0].offsetWidth;

    const obs = new IntersectionObserver((entries) => {
      const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => els.indexOf(a.target) - els.indexOf(b.target));
      visible.forEach((entry, i) => {
        const el = entry.target;
        const delay = i * stepMs;
        el.style.setProperty('--reveal-delay', `${delay}ms`);
        el.classList.add('is-revealed');
        obs.unobserve(el);
        setTimeout(() => {
          el.classList.remove('reveal-item', 'is-revealed');
          el.style.removeProperty('--reveal-delay');
          el.style.removeProperty('--reveal-y');
        }, 1200 + delay);
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });
    els.forEach((el) => obs.observe(el));
  }

  function initImageFade() {
    document.querySelectorAll('img[loading="lazy"]').forEach((img) => {
      if (img.dataset.fade) return;
      img.dataset.fade = 'true';
      if (img.complete && img.naturalWidth > 0) return;
      img.classList.add('img-fade');
      const done = () => img.classList.add('is-loaded');
      img.addEventListener('load', done, { once: true });
      img.addEventListener('error', done, { once: true });
    });
  }

  // ============================================
  // ACCORDIONS & TABS & MODALS & TOAST
  // ============================================
  document.addEventListener('click', (e) => {
    const trigger = e.target.closest('.accordion__trigger');
    if (trigger) {
      const item = trigger.closest('.accordion__item');
      const content = item.querySelector('.accordion__content');
      const isOpen = item.classList.toggle('is-open');
      if (content) content.style.maxHeight = isOpen ? content.scrollHeight + 'px' : '0px';
    }

    const tabBtn = e.target.closest('[data-tab-target]');
    if (tabBtn) {
      const group = tabBtn.closest('[data-tab-group]') || document;
      const target = tabBtn.dataset.tabTarget;
      group.querySelectorAll('[data-tab-target]').forEach((b) => b.classList.toggle('is-active', b === tabBtn));
      group.querySelectorAll('[data-tab-panel]').forEach((p) => {
        p.style.display = p.dataset.tabPanel === target ? '' : 'none';
      });
    }

    const modalOpen = e.target.closest('[data-modal-open]');
    if (modalOpen) {
      const modal = document.querySelector(modalOpen.dataset.modalOpen);
      if (modal) {
        modal.classList.add('is-open');
        document.body.style.overflow = 'hidden';
      }
    }

    const modalClose = e.target.closest('[data-modal-close]');
    if (modalClose || e.target.classList.contains('modal-overlay')) {
      document.querySelectorAll('.modal-overlay.is-open').forEach((m) => m.classList.remove('is-open'));
      document.body.style.overflow = '';
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeCartDrawer();
      closeMobileMenu();
      closeSearch();
      document.querySelectorAll('.modal-overlay.is-open').forEach((m) => m.classList.remove('is-open'));
      document.body.style.overflow = '';
    }
  });

  function showToast(message) {
    let toast = document.querySelector('.toast');
    if (!toast) {
      toast = document.createElement('div');
      toast.className = 'toast';
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.classList.add('is-visible');
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => toast.classList.remove('is-visible'), 3000);
  }

  // ============================================
  // CURSOR FOLLOWER
  // ============================================
  function initCursorFollower() {
    if (!window.matchMedia('(pointer: fine)').matches || prefersReducedMotion) return;
    const cursor = document.createElement('div');
    cursor.className = 'custom-cursor';
    cursor.setAttribute('aria-hidden', 'true');
    document.body.appendChild(cursor);

    const interactive = 'a, button, .product-card, .collection-card, .choice-card, .pill';
    let x = 0, y = 0, cx = 0, cy = 0, rafId = 0, last = 0;

    function loop(now) {
      const dt = last ? Math.min(64, now - last) : 16.7;
      last = now;
      const k = 1 - Math.exp(-dt / 60);
      cx += (x - cx) * k;
      cy += (y - cy) * k;
      cursor.style.transform = `translate3d(${cx.toFixed(1)}px, ${cy.toFixed(1)}px, 0)`;
      if (Math.abs(x - cx) > 0.1 || Math.abs(y - cy) > 0.1) {
        rafId = requestAnimationFrame(loop);
      } else {
        rafId = 0;
        last = 0;
      }
    }

    document.addEventListener('mousemove', (e) => {
      x = e.clientX;
      y = e.clientY;
      if (!cursor.classList.contains('is-visible')) {
        cx = x; cy = y;
        cursor.classList.add('is-visible');
      }
      if (!rafId) rafId = requestAnimationFrame(loop);
    }, { passive: true });

    document.addEventListener('mouseover', (e) => {
      cursor.classList.toggle('is-active', !!(e.target.closest && e.target.closest(interactive)));
    });

    document.documentElement.addEventListener('mouseleave', () => {
      cursor.classList.remove('is-visible');
    });
  }

  // Expose shared API for page scripts
  window.DeskSpaceUI = {
    SAMPLE_PRODUCTS,
    formatPrice,
    cartState,
    getCartTotals,
    addToCart,
    updateItemQty,
    removeFromCart,
    updateCartUI,
    openCartDrawer,
    revealGroup,
    initImageFade,
    showToast,
    getAuthSession,
    setAuthSession,
    clearAuthSession,
    getAccountDestination,
  };

  // ============================================
  // CUSTOM DROPDOWNS (aligns all <select> UI/UX)
  // ============================================
  function enhanceSelect(select) {
    if (!select || select.dataset.dsEnhanced === 'true') return;
    select.dataset.dsEnhanced = 'true';

    const isField = select.classList.contains('form-select');
    const wrapper = document.createElement('div');
    wrapper.className = `ds-dropdown${isField ? ' ds-dropdown--field' : ''}`;

    select.parentNode.insertBefore(wrapper, select);
    wrapper.appendChild(select);
    select.classList.add('ds-dropdown__native');

    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'ds-dropdown__trigger';
    if (select.style.cssText) trigger.style.cssText = select.style.cssText;

    const labelSpan = document.createElement('span');
    const chevron = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    chevron.setAttribute('viewBox', '0 0 24 24');
    chevron.setAttribute('fill', 'none');
    chevron.setAttribute('stroke', 'currentColor');
    chevron.setAttribute('stroke-width', '1.8');
    chevron.classList.add('ds-dropdown__chevron');
    chevron.innerHTML = '<polyline points="6 9 12 15 18 9"/>';

    trigger.appendChild(labelSpan);
    trigger.appendChild(chevron);

    const menu = document.createElement('div');
    menu.className = 'ds-dropdown__menu';

    wrapper.appendChild(trigger);
    wrapper.appendChild(menu);

    function syncOptions() {
      const selectedOpt = select.options[select.selectedIndex];
      labelSpan.textContent = selectedOpt ? selectedOpt.textContent : 'Select...';
      menu.innerHTML = '';
      Array.from(select.options).forEach((opt) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = `ds-dropdown__option${opt.value === select.value ? ' is-selected' : ''}`;
        btn.textContent = opt.textContent;
        btn.addEventListener('click', (e) => {
          e.stopPropagation();
          select.value = opt.value;
          select.dispatchEvent(new Event('change', { bubbles: true }));
          syncOptions();
          wrapper.classList.remove('is-open');
        });
        menu.appendChild(btn);
      });
    }

    syncOptions();

    const optObserver = new MutationObserver(syncOptions);
    optObserver.observe(select, { childList: true, subtree: true, attributes: true });

    let hoverTimer = null;
    wrapper.addEventListener('mouseenter', () => {
      clearTimeout(hoverTimer);
      document.querySelectorAll('.ds-dropdown.is-open').forEach((d) => {
        if (d !== wrapper) d.classList.remove('is-open');
      });
      wrapper.classList.add('is-open');
    });
    wrapper.addEventListener('mouseleave', () => {
      hoverTimer = setTimeout(() => wrapper.classList.remove('is-open'), 150);
    });

    trigger.addEventListener('click', (e) => {
      e.stopPropagation();
      const wasOpen = wrapper.classList.contains('is-open');
      document.querySelectorAll('.ds-dropdown.is-open').forEach((d) => d.classList.remove('is-open'));
      if (!wasOpen) wrapper.classList.add('is-open');
    });
  }

  function initCustomDropdowns() {
    document.querySelectorAll('select.shop-sort, select.form-select').forEach(enhanceSelect);
    const bodyObs = new MutationObserver(() => {
      document.querySelectorAll('select.shop-sort, select.form-select').forEach(enhanceSelect);
    });
    bodyObs.observe(document.body, { childList: true, subtree: true });

    document.addEventListener('click', () => {
      document.querySelectorAll('.ds-dropdown.is-open').forEach((d) => d.classList.remove('is-open'));
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.ds-dropdown.is-open').forEach((d) => d.classList.remove('is-open'));
      }
    });
  }

  function init() {
    initReveals();
    initImageFade();
    initCursorFollower();
    initCustomDropdowns();
    revealGroup('.product-card', 30, 90);
    revealGroup('.collection-card', 40, 110);
    updateCartUI();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
