/**
 * Customer POV: Storefront, Weekly Curated Carousel, Daily Men/Women Browsing,
 * All Sellers Directory, Policy PDF Modal, and Hold-Logo Customer Account Drawer.
 */

import {
  apiFetch,
  escHtml,
  formatINR,
  loadBootstrap,
  lockBodyScroll,
  showToast,
  state,
} from "./api.js";

export function renderProductCard(item) {
  const discountBadge = item.is_discounted
    ? `<span class="pill pill-discount">-${item.discount_pct}% OFF</span>`
    : "";
  const grailBadge = item.is_rare_grail
    ? `<span class="pill pill-grail">★ RARE GRAIL</span>`
    : "";
  const bidBadge = item.pricing_mode === "bid"
    ? `<span class="pill pill-bid">BID</span>`
    : "";

  const priceHtml = item.pricing_mode === "bid"
    ? `<span class="price-now">${formatINR(item.highest_bid || item.min_bid || item.price)}</span>
       <span style="font-size:11px; color:var(--accent); font-weight:700;">${item.bids.length} bids</span>`
    : `<span class="price-now">${formatINR(item.price)}</span>
       ${item.is_discounted ? `<span class="price-old">${formatINR(item.original_price)}</span>` : ""}`;

  return `
    <article class="mac-card product-card" data-open-item="${item.id}">
      <div class="product-img-wrap">
        <img src="${escHtml(item.cover_photo)}" alt="${escHtml(item.title)}" loading="lazy" />
        <div class="product-badges-top">
          <div>${grailBadge} ${bidBadge}</div>
          <div>${discountBadge}</div>
        </div>
      </div>
      <div class="product-body">
        <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-muted); font-weight:600;">
          <span>${escHtml(item.seller_name)}</span>
          <span>${escHtml(item.size)} · ${item.condition_rating}★</span>
        </div>
        <div class="product-title">${escHtml(item.title)}</div>
        <div class="price-row">${priceHtml}</div>
      </div>
    </article>
  `;
}

export function renderCustomerHome(root, onNavigate) {
  const { carousel, daily_browsing, policies, week_key, day_key, listings } = state.bootstrap;

  // If search/filters are active, show filtered search results
  const hasSearch = state.search.q || state.search.gender || state.search.category || state.search.size;
  if (hasSearch || state.customerView === "search") {
    renderSearchResults(root, onNavigate);
    return;
  }

  if (state.customerView === "gender") {
    renderGenderCatalog(root, onNavigate);
    return;
  }

  if (state.customerView === "sellers") {
    renderAllSellersView(root, onNavigate);
    return;
  }

  if (state.customerView === "seller-store") {
    renderSellerPublicStore(root, onNavigate);
    return;
  }

  const newDropsThumbs = carousel.new_drops_and_grails.items.slice(0, 3);
  const rareThumbs = carousel.rare_grails.items.slice(0, 3);
  const topSellers = carousel.top_sellers.sellers.slice(0, 3);
  const allCustomers = carousel.top_customers || [];
  const menCustomers = allCustomers.filter((c) => c.gender === "Men");
  const womenCustomers = allCustomers.filter((c) => c.gender === "Women");
  const adCustomers = allCustomers.slice(0, 3);
  const featuredCustomer = allCustomers.length ? allCustomers[Math.floor(Math.random() * allCustomers.length)] : null;
  const liveBids = carousel.live_bids.slice(0, 3);

  root.innerHTML = `
    <!-- Section 1: Weekly Curated Carousel (1 Large Card at a Time + Auto-Swipe) -->
    <section class="mac-panel" style="padding:18px; margin-bottom:16px;">
      <div class="section-header">
        <div>
          <h2 class="section-title">Weekly Curated Rotation</h2>
          <div class="section-sub">Auto-refreshed every week · Cycle ${escHtml(week_key)}</div>
        </div>
      </div>

      <div class="carousel-viewport" id="weeklyCarouselViewport">
        <div class="carousel-track" id="weeklyCarouselTrack">
          <!-- Card 1: New Drops & Grails -->
          <div class="mac-card highlight-card" id="cardNewDrops">
            <div>
              <span class="pill pill-bid">WEEKLY · NEW DROPS</span>
              <h3 style="margin:12px 0 8px; font-size:28px; line-height:1.1;">New Drops &amp; Grails</h3>
              <p style="margin:0 0 14px; font-size:14px; color:var(--text-secondary); line-height:1.5;">
                ${carousel.new_drops_and_grails.drops.length} active drops &amp; fresh community arrivals curated this week.
              </p>
              <span class="btn btn-accent btn-sm">Explore New Drops →</span>
            </div>
            <div class="highlight-thumb-row">
              ${newDropsThumbs.map((i) => `<img src="${escHtml(i.cover_photo)}" alt="${escHtml(i.title)}" />`).join("")}
            </div>
          </div>

          <!-- Card 2: Rare Grails -->
          <div class="mac-card highlight-card" id="cardRareGrails">
            <div>
              <span class="pill pill-grail">★ RARE GRAILS</span>
              <h3 style="margin:12px 0 8px; font-size:28px; line-height:1.1;">Rare Grails</h3>
              <p style="margin:0 0 14px; font-size:14px; color:var(--text-secondary); line-height:1.5;">
                ${carousel.rare_grails.items.length} verified archive &amp; one-of-one grail pieces.
              </p>
              <span class="btn btn-primary btn-sm">Shop Rare Grails →</span>
            </div>
            <div class="highlight-thumb-row">
              ${rareThumbs.map((i) => `<img src="${escHtml(i.cover_photo)}" alt="${escHtml(i.title)}" />`).join("")}
            </div>
          </div>

          <!-- Card 3: Top Sellers (Objective ranking -> Opens All Sellers Directory) -->
          <div class="mac-card highlight-card" id="cardTopSellers">
            <div>
              <span class="pill">OBJECTIVE RANKING</span>
              <h3 style="margin:12px 0 8px; font-size:28px; line-height:1.1;">Top Sellers</h3>
              <p style="margin:0 0 14px; font-size:14px; color:var(--text-secondary); line-height:1.5;">
                Ranked strictly by sales &amp; active listings. Tap to browse ALL community sellers.
              </p>
              <span class="btn btn-ghost btn-sm">View All Sellers →</span>
            </div>
            <div style="display:flex; flex-direction:column; gap:10px;">
              ${topSellers.map((s, idx) => `
                <div class="mac-card" style="display:flex; align-items:center; gap:10px; padding:10px 12px; font-size:13px;">
                  <strong style="color:var(--accent); font-family:var(--font-mono);">#${idx + 1}</strong>
                  <img src="${escHtml(s.pfp_url)}" alt="" style="width:32px; height:32px; border-radius:50%;" />
                  <span style="font-weight:700; flex:1;">${escHtml(s.store_name)}</span>
                  <span class="pill">${s.sales_count} sold</span>
                </div>
              `).join("")}
            </div>
          </div>

          <!-- Card 5: Live Bids -->
          <div class="mac-card highlight-card" id="cardLiveBids">
            <div>
              <span class="pill pill-bid">LIVE AUCTIONS</span>
              <h3 style="margin:12px 0 8px; font-size:28px; line-height:1.1;">Live Bids &amp; Offers</h3>
              <p style="margin:0 0 14px; font-size:14px; color:var(--text-secondary); line-height:1.5;">
                Place bids on grails — sellers approve the winning offer.
              </p>
              <span class="btn btn-primary btn-sm">Join Live Bids →</span>
            </div>
            <div class="highlight-thumb-row">
              ${liveBids.map((i) => `<img src="${escHtml(i.cover_photo)}" alt="${escHtml(i.title)}" />`).join("")}
            </div>
          </div>
        </div>
      </div>

      <div class="carousel-controls">
        <div class="carousel-dots" id="carouselDots">
          ${[0, 1, 2, 3].map((idx) => `<button class="carousel-dot ${idx === 0 ? "active" : ""}" data-slide-to="${idx}" aria-label="Slide ${idx + 1}"></button>`).join("")}
        </div>
        <div style="display:flex; gap:6px;">
          <button class="btn btn-ghost btn-sm" id="carouselPrevBtn" aria-label="Previous slide">←</button>
          <button class="btn btn-ghost btn-sm" id="carouselNextBtn" aria-label="Next slide">→</button>
        </div>
      </div>
    </section>

    <!-- Section 1B: Top Customer showcase (below the weekly rotation) -->
    <section class="mac-panel top-customer-section" style="padding:18px; margin-bottom:16px;">
      <div class="section-header">
        <div>
          <h2 class="section-title">Top Customer</h2>
          <div class="section-sub">Community models · tap to see their look</div>
        </div>
      </div>
      ${featuredCustomer ? `
      <button class="mac-card tc-feature" data-customer-id="${featuredCustomer.id}">
        <img src="${escHtml(featuredCustomer.photo_url)}" alt="${escHtml(featuredCustomer.customer_name)}" />
        <span class="tc-feature-text">
          <span class="pill pill-grail">FEATURED</span>
          <strong>${escHtml(featuredCustomer.customer_name)}</strong>
          <small>${escHtml(featuredCustomer.instagram_handle)} · tap to view</small>
        </span>
      </button>` : ""}
      <div class="tc-cats">
        <button class="btn btn-accent" data-gender="Men">Top Men →</button>
        <button class="btn btn-primary" data-gender="Women">Top Women →</button>
      </div>
      <div class="tc-strip">
        ${adCustomers.map((c) => `
          <button class="mac-card tc-ad" data-customer-id="${c.id}" aria-label="${escHtml(c.customer_name)}">
            <img src="${escHtml(c.photo_url)}" alt="${escHtml(c.customer_name)}" />
          </button>`).join("")}
      </div>
    </section>

    <!-- Section 2A: Daily Browsing — Men & Women Horizontal Blocks -->
    <section class="mac-panel" style="padding:18px; margin-bottom:16px;">
      <div class="section-header">
        <div>
          <h2 class="section-title">Daily Browsing</h2>
          <div class="section-sub">Updated daily (${escHtml(day_key)}) · Tap Men or Women to explore full categories</div>
        </div>
      </div>
      <div class="gender-blocks">
        <div class="mac-card gender-banner" id="openMenCatalog">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
              <h3 style="margin:0; font-size:20px; font-weight:800;">Men</h3>
              <span style="font-size:12px; color:var(--text-muted);">${daily_browsing.men.length} pieces · 16 categories</span>
            </div>
            <span class="btn btn-primary btn-sm">Browse Men →</span>
          </div>
          <div class="gender-preview-strip">
            ${daily_browsing.men.slice(0, 4).map((i) => `<img src="${escHtml(i.cover_photo)}" alt="${escHtml(i.title)}" onerror="this.classList.add('img-fail')" />`).join("")}
          </div>
        </div>

        <div class="mac-card gender-banner" id="openWomenCatalog">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
              <h3 style="margin:0; font-size:20px; font-weight:800;">Women</h3>
              <span style="font-size:12px; color:var(--text-muted);">${daily_browsing.women.length} pieces · 33 categories</span>
            </div>
            <span class="btn btn-accent btn-sm">Browse Women →</span>
          </div>
          <div class="gender-preview-strip">
            ${daily_browsing.women.slice(0, 4).map((i) => `<img src="${escHtml(i.cover_photo)}" alt="${escHtml(i.title)}" onerror="this.classList.add('img-fail')" />`).join("")}
          </div>
        </div>
      </div>
    </section>

    <!-- Fresh Community Picks Grid -->
    <section class="mac-panel" style="padding:18px; margin-bottom:16px;">
      <div class="section-header">
        <div>
          <h2 class="section-title">All Curated Pieces</h2>
          <div class="section-sub">${listings.length} verified thrift &amp; grail finds</div>
        </div>
      </div>
      <div class="product-grid">
        ${listings.map(renderProductCard).join("")}
      </div>
    </section>

    <!-- Section 2B: Info & Policy Horizontal Cards -->
    <section class="mac-panel" style="padding:18px;">
      <div class="section-header">
        <div>
          <h2 class="section-title">Platform Info &amp; Policies</h2>
          <div class="section-sub">View guidelines or upload official PDF documents</div>
        </div>
      </div>
      <div class="policy-grid">
        ${policies.map((p) => `
          <div class="mac-card policy-card" data-open-policy="${escHtml(p.slug)}">
            <div>
              <span class="pill">${p.pdf_url ? "📄 PDF ATTACHED" : "📝 POLICY SLOT"}</span>
              <h3 style="margin:8px 0 4px; font-size:15px;">${escHtml(p.title)}</h3>
              <p style="margin:0; font-size:12px; color:var(--text-secondary);">${escHtml(p.summary)}</p>
            </div>
            <span style="font-size:12px; font-weight:700; color:var(--accent);">Read / Attach PDF →</span>
          </div>
        `).join("")}
      </div>
    </section>
  `;

  // Wire listeners
  // 1-card-at-a-time auto-swipe hero carousel
  let activeSlide = 0;
  const totalSlides = 4;
  const track = document.getElementById("weeklyCarouselTrack");
  const viewport = document.getElementById("weeklyCarouselViewport");
  const goToSlide = (idx) => {
    activeSlide = (idx + totalSlides) % totalSlides;
    if (track) track.style.transform = `translateX(-${activeSlide * 100}%)`;
    root.querySelectorAll(".carousel-dot").forEach((d) => {
      d.classList.toggle("active", Number(d.dataset.slideTo) === activeSlide);
    });
  };
  clearInterval(window.__gcCarouselTimer);
  window.__gcCarouselTimer = setInterval(() => goToSlide(activeSlide + 1), 4500);
  viewport?.addEventListener("pointerenter", () => clearInterval(window.__gcCarouselTimer));
  viewport?.addEventListener("pointerleave", () => {
    clearInterval(window.__gcCarouselTimer);
    window.__gcCarouselTimer = setInterval(() => goToSlide(activeSlide + 1), 4500);
  });
  document.getElementById("carouselPrevBtn")?.addEventListener("click", () => goToSlide(activeSlide - 1));
  document.getElementById("carouselNextBtn")?.addEventListener("click", () => goToSlide(activeSlide + 1));
  root.querySelectorAll(".carousel-dot").forEach((d) => {
    d.addEventListener("click", () => goToSlide(Number(d.dataset.slideTo)));
  });

  root.querySelectorAll("[data-open-item]").forEach((el) => {
    el.addEventListener("click", () => onNavigate("detail", { listingId: Number(el.dataset.openItem) }));
  });
  document.getElementById("openMenCatalog")?.addEventListener("click", () => {
    state.selectedGender = "Men";
    state.selectedCategory = "";
    onNavigate("gender");
  });
  document.getElementById("openWomenCatalog")?.addEventListener("click", () => {
    state.selectedGender = "Women";
    state.selectedCategory = "";
    onNavigate("gender");
  });
  document.getElementById("cardTopSellers")?.addEventListener("click", () => onNavigate("sellers"));
  document.getElementById("cardRareGrails")?.addEventListener("click", () => {
    openFilteredModal("★ Rare Grails (Weekly Selection)", carousel.rare_grails.items, onNavigate);
  });
  document.getElementById("cardNewDrops")?.addEventListener("click", () => {
    openFilteredModal("New Drops & Grails", carousel.new_drops_and_grails.items, onNavigate);
  });
  document.getElementById("cardLiveBids")?.addEventListener("click", () => {
    openFilteredModal("Live Bids & Active Offers", carousel.live_bids, onNavigate);
  });
  root.querySelectorAll("[data-gender]").forEach((el) => {
    el.addEventListener("click", () => openCustomerListModal(el.dataset.gender));
  });
  root.querySelectorAll("[data-customer-id]").forEach((el) => {
    el.addEventListener("click", () => {
      const c = state.bootstrap.carousel.top_customers.find((x) => String(x.id) === el.dataset.customerId);
      openCustomerModal(c);
    });
  });
  root.querySelectorAll("[data-open-policy]").forEach((el) => {
    el.addEventListener("click", () => openPolicyModal(el.dataset.openPolicy));
  });
}

function renderGenderCatalog(root, onNavigate) {
  const { config, listings } = state.bootstrap;
  const gender = state.selectedGender || "Men";
  const cats = gender === "Men" ? config.mens_categories : config.womens_categories;
  const filtered = listings.filter(
    (l) => l.gender === gender && (!state.selectedCategory || l.category === state.selectedCategory)
  );

  root.innerHTML = `
    <section class="mac-panel" style="padding:18px;">
      <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom:12px;">
        <div style="display:flex; align-items:center; gap:10px;">
          <button class="btn btn-ghost btn-sm" id="backHomeBtn">← Back</button>
          <h2 class="section-title" style="margin:0;">${escHtml(gender)}'s Daily Catalog</h2>
        </div>
        <div class="segmented">
          <button class="segmented-btn ${gender === "Men" ? "active" : ""}" data-switch-gender="Men">Men</button>
          <button class="segmented-btn ${gender === "Women" ? "active" : ""}" data-switch-gender="Women">Women</button>
        </div>
      </div>

      <!-- Horizontal Category Bar filtered to active gender -->
      <div class="category-strip">
        <button class="cat-chip ${!state.selectedCategory ? "active" : ""}" data-cat="">All ${escHtml(gender)}</button>
        ${cats.map((c) => `
          <button class="cat-chip ${state.selectedCategory === c ? "active" : ""}" data-cat="${escHtml(c)}">${escHtml(c)}</button>
        `).join("")}
      </div>

      <div class="product-grid" style="margin-top:14px;">
        ${filtered.length ? filtered.map(renderProductCard).join("") : `<p style="grid-column:1/-1; color:var(--text-muted);">No items in this category yet.</p>`}
      </div>
    </section>
  `;

  document.getElementById("backHomeBtn").addEventListener("click", () => onNavigate("home"));
  root.querySelectorAll("[data-switch-gender]").forEach((b) => {
    b.addEventListener("click", () => {
      state.selectedGender = b.dataset.switchGender;
      state.selectedCategory = "";
      renderGenderCatalog(root, onNavigate);
    });
  });
  root.querySelectorAll("[data-cat]").forEach((b) => {
    b.addEventListener("click", () => {
      state.selectedCategory = b.dataset.cat;
      renderGenderCatalog(root, onNavigate);
    });
  });
  root.querySelectorAll("[data-open-item]").forEach((el) => {
    el.addEventListener("click", () => onNavigate("detail", { listingId: Number(el.dataset.openItem) }));
  });
}

function renderSearchResults(root, onNavigate) {
  const { q, gender, category, size } = state.search;
  const items = state.bootstrap.listings.filter((l) => {
    if (gender && l.gender !== gender) return false;
    if (category && l.category !== category) return false;
    if (size && l.size !== size) return false;
    if (q) {
      const ql = q.toLowerCase();
      const match =
        l.title.toLowerCase().includes(ql) ||
        l.category.toLowerCase().includes(ql) ||
        l.seller_name.toLowerCase().includes(ql) ||
        l.tags.some((t) => t.toLowerCase().includes(ql));
      if (!match) return false;
    }
    return true;
  });

  root.innerHTML = `
    <section class="mac-panel" style="padding:18px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
        <div>
          <h2 class="section-title">Search Results (${items.length})</h2>
          <div class="section-sub">Filtered across live thrift &amp; grail listings</div>
        </div>
        <button class="btn btn-ghost btn-sm" id="clearFiltersBtn">Clear Filters</button>
      </div>
      <div class="product-grid">
        ${items.length ? items.map(renderProductCard).join("") : `<p style="grid-column:1/-1; color:var(--text-muted);">No matching pieces found. Try broadening your filters.</p>`}
      </div>
    </section>
  `;

  document.getElementById("clearFiltersBtn").addEventListener("click", () => {
    state.search = { q: "", gender: "", category: "", size: "" };
    document.getElementById("globalSearchInput").value = "";
    document.getElementById("filterGender").value = "";
    document.getElementById("filterCategory").value = "";
    document.getElementById("filterSize").value = "";
    onNavigate("home");
  });
  root.querySelectorAll("[data-open-item]").forEach((el) => {
    el.addEventListener("click", () => onNavigate("detail", { listingId: Number(el.dataset.openItem) }));
  });
}

function renderAllSellersView(root, onNavigate) {
  const { sellers } = state.bootstrap;
  root.innerHTML = `
    <section class="mac-panel" style="padding:18px;">
      <div style="display:flex; align-items:center; gap:10px; margin-bottom:14px;">
        <button class="btn btn-ghost btn-sm" id="backHomeBtn">← Back</button>
        <div>
          <h2 class="section-title" style="margin:0;">All Community Sellers (${sellers.length})</h2>
          <div class="section-sub">Objectively ranked by completed sales &amp; active listings</div>
        </div>
      </div>
      <div class="form-grid two">
        ${sellers.map((s, idx) => `
          <div class="mac-card" style="padding:16px; display:flex; gap:12px; align-items:center; cursor:pointer;" data-open-seller="${s.id}">
            <img src="${escHtml(s.pfp_url)}" alt="${escHtml(s.store_name)}" style="width:58px; height:58px; border-radius:50%; object-fit:cover;" />
            <div style="flex:1;">
              <div style="display:flex; align-items:center; gap:6px;">
                <span class="pill">#${idx + 1}</span>
                <strong>${escHtml(s.store_name)}</strong>
              </div>
              <p style="margin:4px 0; font-size:12px; color:var(--text-secondary);">${escHtml(s.bio)}</p>
              <div style="font-size:11px; color:var(--text-muted); font-weight:700;">
                ${s.sales_count} sales · ${s.active_listings_count} active listings
              </div>
            </div>
          </div>
        `).join("")}
      </div>
    </section>
  `;
  document.getElementById("backHomeBtn").addEventListener("click", () => onNavigate("home"));
  root.querySelectorAll("[data-open-seller]").forEach((el) => {
    el.addEventListener("click", () => {
      state.selectedSellerId = Number(el.dataset.openSeller);
      onNavigate("seller-store");
    });
  });
}

function renderSellerPublicStore(root, onNavigate) {
  const seller = state.bootstrap.sellers.find((s) => s.id === state.selectedSellerId) || state.bootstrap.sellers[0];
  const items = state.bootstrap.listings.filter((l) => l.seller_id === seller.id);
  root.innerHTML = `
    <section class="mac-panel" style="padding:18px;">
      <button class="btn btn-ghost btn-sm" id="backSellersBtn" style="margin-bottom:12px;">← All Sellers</button>
      <div class="mac-card" style="padding:16px; display:flex; align-items:center; gap:14px; margin-bottom:16px; flex-wrap:wrap;">
        <img src="${escHtml(seller.pfp_url)}" alt="" style="width:68px; height:68px; border-radius:50%;" />
        <div style="flex:1;">
          <h2 style="margin:0; font-size:20px;">${escHtml(seller.store_name)}</h2>
          <p style="margin:4px 0; font-size:13px; color:var(--text-secondary);">${escHtml(seller.bio)}</p>
          <span class="pill">${seller.sales_count} sales · ${items.length} active items</span>
        </div>
      </div>
      <div class="product-grid">${items.map(renderProductCard).join("")}</div>
    </section>
  `;
  document.getElementById("backSellersBtn").addEventListener("click", () => onNavigate("sellers"));
  root.querySelectorAll("[data-open-item]").forEach((el) => {
    el.addEventListener("click", () => onNavigate("detail", { listingId: Number(el.dataset.openItem) }));
  });
}

function closeOverlay() {
  document.getElementById("overlayRoot").innerHTML = "";
  lockBodyScroll(false);
}

function openFilteredModal(title, items, onNavigate) {
  const overlay = document.getElementById("overlayRoot");
  lockBodyScroll(true);
  overlay.innerHTML = `
    <div class="drawer-backdrop center" id="modalBackdrop">
      <div class="modal-sheet">
        <div class="modal-sticky-header">
          <div style="display:flex; align-items:center; gap:10px;">
            <button class="btn btn-ghost btn-sm" id="backModalBtn">← Back</button>
            <h3 style="margin:0; font-size:17px;">${escHtml(title)}</h3>
          </div>
          <button class="btn btn-ghost btn-sm" id="closeModalBtn">✕</button>
        </div>
        <div class="product-grid">${items.map(renderProductCard).join("")}</div>
      </div>
    </div>
  `;
  document.getElementById("backModalBtn").addEventListener("click", closeOverlay);
  document.getElementById("closeModalBtn").addEventListener("click", closeOverlay);
  document.getElementById("modalBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "modalBackdrop") closeOverlay();
  });
  overlay.querySelectorAll("[data-open-item]").forEach((el) => {
    el.addEventListener("click", () => {
      closeOverlay();
      onNavigate("detail", { listingId: Number(el.dataset.openItem) });
    });
  });
}

function openPolicyModal(slug) {
  const doc = state.bootstrap.policies.find((p) => p.slug === slug);
  if (!doc) return;
  const overlay = document.getElementById("overlayRoot");
  lockBodyScroll(true);
  overlay.innerHTML = `
    <div class="drawer-backdrop center" id="modalBackdrop">
      <div class="modal-sheet">
        <div class="modal-sticky-header">
          <div style="display:flex; align-items:center; gap:10px;">
            <button class="btn btn-ghost btn-sm" id="backModalBtn">← Back</button>
            <h3 style="margin:0; font-size:17px;">${escHtml(doc.title)}</h3>
          </div>
          <button class="btn btn-ghost btn-sm" id="closeModalBtn">✕</button>
        </div>
        <div style="font-size:13.5px; line-height:1.6; color:var(--text-secondary);">${doc.content_html}</div>
        <hr style="border:none; border-top:1px solid var(--border-subtle); margin:16px 0;" />
        <div style="display:flex; flex-direction:column; gap:10px;">
          ${doc.pdf_url ? `
            <a class="btn btn-primary btn-sm" href="${escHtml(doc.pdf_url)}" target="_blank" rel="noopener">
              📄 Open Attached PDF (${escHtml(doc.pdf_filename || "policy.pdf")})
            </a>
          ` : `<span class="pill">No PDF uploaded yet — attach your PDF below</span>`}
          <label style="font-size:12px; font-weight:700;">Upload / Replace PDF Document:
            <input type="file" id="policyPdfInput" accept="application/pdf" style="margin-top:6px; display:block;" />
          </label>
        </div>
      </div>
    </div>
  `;
  document.getElementById("backModalBtn").addEventListener("click", closeOverlay);
  document.getElementById("closeModalBtn").addEventListener("click", closeOverlay);
  document.getElementById("modalBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "modalBackdrop") closeOverlay();
  });
  document.getElementById("policyPdfInput").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      await apiFetch(`/api/policies/${slug}/pdf`, { method: "POST", body: fd });
      await loadBootstrap();
      showToast("Policy PDF uploaded!");
      openPolicyModal(slug);
    } catch (err) {
      showToast(err.message);
    }
  });
}

export async function openCustomerAccountDrawer() {
  const overlay = document.getElementById("overlayRoot");
  lockBodyScroll(true);
  const customer = state.bootstrap.customer;

  if (!customer.is_signed_in) {
    overlay.innerHTML = `
      <div class="drawer-backdrop left" id="acctBackdrop">
        <div class="drawer-sheet">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <h3 style="margin:0;">Customer Account</h3>
            <button class="btn btn-ghost btn-sm" id="closeAcctBtn">✕</button>
          </div>
          <div class="mac-card" style="padding:22px; text-align:center; display:flex; flex-direction:column; gap:12px; align-items:center;">
            <div style="font-size:32px;">🔒</div>
            <strong style="font-size:17px;">You are Signed Out</strong>
            <p style="margin:0; font-size:13px; color:var(--text-secondary);">
              Sign in to view your orders, saved addresses, and profile preferences.
            </p>
            <button class="btn btn-accent btn-block" id="toggleSignInBtn">Sign In as @${escHtml(customer.username)}</button>
          </div>
        </div>
      </div>
    `;
    // Sign-in goes through Google (server-side). The server sends the visitor back here signed in.
    document.getElementById("toggleSignInBtn").addEventListener("click", () => {
      window.location.href = "/auth/google";
    });
    document.getElementById("closeAcctBtn").addEventListener("click", closeOverlay);
    document.getElementById("acctBackdrop").addEventListener("click", (e) => {
      if (e.target.id === "acctBackdrop") closeOverlay();
    });
    return;
  }

  const { orders } = await apiFetch(`/api/orders?customer_id=${customer.id}`);

  overlay.innerHTML = `
    <div class="drawer-backdrop left" id="acctBackdrop">
      <div class="drawer-sheet">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <h3 style="margin:0;">Customer Account</h3>
          <button class="btn btn-ghost btn-sm" id="closeAcctBtn">✕</button>
        </div>

        <div class="mac-card" style="padding:14px; display:flex; align-items:center; gap:12px;">
          <img src="${escHtml(customer.pfp_url)}" alt="" style="width:52px; height:52px; border-radius:50%;" />
          <div style="flex:1;">
            <div style="font-weight:800;">${escHtml(customer.name)}</div>
            <div style="font-size:12px; color:var(--text-muted);">@${escHtml(customer.username)} · Signed In</div>
          </div>
          <button class="btn btn-danger btn-sm" id="toggleSignInBtn">Sign Out</button>
        </div>

        <div class="segmented" style="width:100%;">
          <button class="segmented-btn active" style="flex:1;" data-acct-tab="orders">Orders (${orders.length})</button>
          <button class="segmented-btn" style="flex:1;" data-acct-tab="profile">Profile &amp; Address</button>
          <button class="segmented-btn" style="flex:1;" data-acct-tab="help">Help</button>
        </div>

        <div id="acctTabBody" style="display:flex; flex-direction:column; gap:10px;"></div>
      </div>
    </div>
  `;

  const renderTab = (tab) => {
    const body = document.getElementById("acctTabBody");
    if (tab === "orders") {
      body.innerHTML = orders.length
        ? orders.map((o) => `
          <div class="mac-card" style="padding:12px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
              <strong>${escHtml(o.order_number)}</strong>
              <span class="pill">${escHtml(o.status)}</span>
            </div>
            <div style="font-size:12px; color:var(--text-secondary);">
              ${o.items.map((i) => `${i.quantity}× ${escHtml(i.title)}`).join(", ")}
            </div>
            <div style="display:flex; justify-content:space-between; margin-top:6px; font-size:12px; font-weight:700;">
              <span>Qty: ${o.total_quantity}</span>
              <span>${formatINR(o.total_amount)}</span>
            </div>
            ${o.tracking_awb ? `<div style="margin-top:6px; font-size:11px; color:var(--accent); font-weight:700;">📦 ${escHtml(o.shipping_service)} · AWB: ${escHtml(o.tracking_awb)}</div>` : ""}
          </div>
        `).join("")
        : `<p style="color:var(--text-muted); font-size:13px;">No orders placed yet.</p>`;
    } else if (tab === "profile") {
      const cleanPhone = String(customer.phone || "").replace(/\D/g, "").slice(-10);
      body.innerHTML = `
        <form id="custProfileForm" style="display:flex; flex-direction:column; gap:10px;">
          <div class="field"><label>Full Name (max 80 chars)</label><input class="input" name="name" maxlength="80" value="${escHtml(customer.name)}" required /></div>
          <div class="field"><label>Phone Number (10 digits only)</label><input class="input" name="phone" type="tel" maxlength="10" pattern="[0-9]{10}" inputmode="numeric" value="${escHtml(cleanPhone)}" placeholder="9876543210" required /></div>
          <div class="field"><label>Email Address</label><input class="input" name="email" type="email" maxlength="100" value="${escHtml(customer.email)}" required /></div>
          <div class="field"><label>Primary Shipping Address</label><textarea class="textarea" name="shipping_address" maxlength="250" rows="2" required>${escHtml(customer.shipping_address)}</textarea></div>
          <div class="field"><label>Size Preferences (Tops / Bottoms)</label><input class="input" name="tops_pref" maxlength="40" value="${escHtml(customer.size_preferences?.tops || "L")}" placeholder="e.g. Tops: L, Bottoms: 32" /></div>
          <button class="btn btn-primary" type="submit">Save Profile &amp; Preferences</button>
        </form>
      `;
      const phoneInput = body.querySelector('input[name="phone"]');
      phoneInput.addEventListener("input", () => {
        phoneInput.value = phoneInput.value.replace(/\D/g, "").slice(0, 10);
      });
      document.getElementById("custProfileForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const name = String(fd.get("name") || "").trim();
        const phone = String(fd.get("phone") || "").replace(/\D/g, "");
        if (!name || name.length > 80) {
          showToast("Name must be 1–80 characters.");
          return;
        }
        if (phone.length !== 10) {
          showToast("Phone number must be exactly 10 digits.");
          return;
        }
        try {
          await apiFetch("/api/customer", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              name,
              phone,
              email: String(fd.get("email") || "").trim(),
              shipping_address: String(fd.get("shipping_address") || "").trim(),
              size_preferences: { ...customer.size_preferences, tops: fd.get("tops_pref") },
            }),
          });
          await loadBootstrap();
          showToast("Customer profile updated!");
        } catch (err) {
          showToast(err.message);
        }
      });
    } else {
      body.innerHTML = `
        <div class="mac-card" style="padding:14px; font-size:13px; line-height:1.5;">
          <strong>Need Help?</strong>
          <p>Reach our community support team at <a href="mailto:community@grailclub.in">community@grailclub.in</a> or DM us on Instagram.</p>
          <p style="color:var(--text-muted); font-size:12px;">Tip: Press &amp; hold the top-left GRAILCLUB logo anytime to open this Account panel.</p>
        </div>
      `;
    }
  };

  renderTab("orders");
  overlay.querySelectorAll("[data-acct-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      overlay.querySelectorAll("[data-acct-tab]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderTab(btn.dataset.acctTab);
    });
  });

  document.getElementById("toggleSignInBtn").addEventListener("click", async () => {
    await apiFetch("/api/customer", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_signed_in: false }),
    });
    await loadBootstrap();
    showToast("Signed out.");
    openCustomerAccountDrawer();
  });

  document.getElementById("closeAcctBtn").addEventListener("click", closeOverlay);
  document.getElementById("acctBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "acctBackdrop") closeOverlay();
  });
}

function tcRowHtml(c) {
  return `
    <button class="tc-row" data-customer-id="${c.id}">
      <img src="${escHtml(c.photo_url)}" alt="" />
      <span class="tc-name">${escHtml(c.customer_name)}<small>${escHtml(c.instagram_handle)}</small></span>
      <span class="tc-go">→</span>
    </button>`;
}

function openCustomerModal(c) {
  if (!c) return;
  const overlay = document.getElementById("overlayRoot");
  lockBodyScroll(true);
  overlay.innerHTML = `
    <div class="drawer-backdrop center" id="modalBackdrop">
      <div class="modal-sheet">
        <div class="modal-sticky-header">
          <div>
            <h3 style="margin:0; font-size:17px;">${escHtml(c.customer_name)}</h3>
            <div style="font-size:11px; color:var(--text-muted);">${escHtml(c.gender)} · Top Customer</div>
          </div>
          <button class="btn btn-ghost btn-sm" id="closeCustomerBtn">✕</button>
        </div>
        <img src="${escHtml(c.photo_url)}" alt="${escHtml(c.look_title)}" style="width:100%; aspect-ratio:4/5; object-fit:cover; border:3px solid var(--ink); display:block;" />
        <div style="padding:14px 0 6px; display:flex; flex-direction:column; gap:10px;">
          <div style="font-weight:800; font-size:16px;">${escHtml(c.look_title)}</div>
          <p style="margin:0; font-size:14px; color:var(--text-secondary); line-height:1.5;">${escHtml(c.bio || "")}</p>
          <p style="margin:0; font-size:13px; color:var(--text-secondary); line-height:1.5;">${escHtml(c.caption)}</p>
          <div style="font-size:12px; font-weight:700;">Wearing: ${escHtml(c.worn_item_title)}</div>
          <a class="btn btn-accent btn-block" href="${escHtml(c.instagram_url)}" target="_blank" rel="noopener">${escHtml(c.instagram_handle)} on Instagram ↗</a>
        </div>
      </div>
    </div>`;
  document.getElementById("closeCustomerBtn").addEventListener("click", closeOverlay);
  document.getElementById("modalBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "modalBackdrop") closeOverlay();
  });
}

function openCustomerListModal(gender) {
  const all = state.bootstrap.carousel.top_customers || [];
  const list = all.filter((c) => c.gender === gender);
  const overlay = document.getElementById("overlayRoot");
  lockBodyScroll(true);
  overlay.innerHTML = `
    <div class="drawer-backdrop center" id="modalBackdrop">
      <div class="modal-sheet">
        <div class="modal-sticky-header">
          <div>
            <h3 style="margin:0; font-size:17px;">Top ${escHtml(gender)}</h3>
            <div style="font-size:11px; color:var(--text-muted);">${list.length} community customers · tap a name to see their look</div>
          </div>
          <button class="btn btn-ghost btn-sm" id="closeListBtn">✕</button>
        </div>
        <div style="display:flex; flex-direction:column; gap:10px; padding:4px 0 12px;">
          ${list.map((c) => tcRowHtml(c)).join("")}
        </div>
      </div>
    </div>`;
  document.getElementById("closeListBtn").addEventListener("click", closeOverlay);
  document.getElementById("modalBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "modalBackdrop") closeOverlay();
  });
  overlay.querySelectorAll("[data-customer-id]").forEach((el) => {
    el.addEventListener("click", () => {
      const c = all.find((x) => String(x.id) === el.dataset.customerId);
      openCustomerModal(c);
    });
  });
}
