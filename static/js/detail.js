/**
 * Individual Item Detail, Media Gallery (Fullscreen + 1/N counter + Thumbnails),
 * How-to-Measure Modal, Bidding UI, and Shopping Bag / Checkout Drawer.
 */

import { openCustomerAccountDrawer } from "./customer.js";
import {
  addItemToBag,
  apiFetch,
  escHtml,
  formatINR,
  isWishlisted,
  loadBootstrap,
  lockBodyScroll,
  saveBag,
  showToast,
  state,
  toggleWishlist,
} from "./api.js";

export function renderItemDetail(root, listingId, onBack) {
  const item = state.bootstrap.listings.find((l) => l.id === listingId);
  if (!item) {
    onBack();
    return;
  }

  let activeIdx = item.primary_photo_index || 0;
  const mediaSlides = item.photos.map((url) => ({ type: "image", url }));
  if (item.video_url) {
    mediaSlides.push({ type: "video", url: item.video_url });
  }

  const wishActive = isWishlisted(item.id);
  const wordCount = (item.description || "").trim().split(/\s+/).filter(Boolean).length;

  root.innerHTML = `
    <section class="mac-panel" style="padding:18px;">
      <button class="btn btn-ghost btn-sm" id="detailBackBtn" style="margin-bottom:14px;">← Back to Browse</button>

      <div class="detail-layout">
        <!-- Left: Media Gallery -->
        <div>
          <div class="main-viewer" id="mainViewer">
            <img id="mainViewerImg" src="${escHtml(mediaSlides[activeIdx]?.url || "")}" alt="${escHtml(item.title)}" />
            <button class="viewer-expand-btn" id="expandMediaBtn" title="Fullscreen">⤢</button>
            <div class="viewer-counter" id="viewerCounter">${activeIdx + 1} / ${mediaSlides.length}</div>
          </div>

          <div class="thumb-strip" id="thumbStrip">
            ${mediaSlides.map((m, idx) => `
              <div class="thumb-item ${idx === activeIdx ? "active" : ""}" data-thumb-idx="${idx}">
                ${m.type === "video"
                  ? `<div style="width:100%;height:100%;display:grid;place-items:center;background:#18141f;color:#fff;font-size:11px;font-weight:700;">▶ VID</div>`
                  : `<img src="${escHtml(m.url)}" alt="Angle ${idx + 1}" />`}
              </div>
            `).join("")}
          </div>
        </div>

        <!-- Right: Title, Pills, Price/Bid, Fit & Editorial -->
        <div style="display:flex; flex-direction:column; gap:14px;">
          <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px;">
            <h1 style="margin:0; font-size:22px; line-height:1.25; font-weight:800;">${escHtml(item.title)}</h1>
            <div style="display:flex; gap:6px; flex-shrink:0;">
              <button class="btn btn-ghost btn-sm" id="wishlistBtn" title="Save to Wishlist">${wishActive ? "❤️" : "🤍"}</button>
              <button class="btn btn-ghost btn-sm" id="shareItemBtn" title="Share Link">🔗</button>
            </div>
          </div>

          <!-- Metadata Pills -->
          <div style="display:flex; flex-wrap:wrap; gap:6px;">
            ${item.is_rare_grail ? `<span class="pill pill-grail">★ Rare Grail</span>` : ""}
            <span class="pill">${escHtml(item.gender)}</span>
            <span class="pill">${escHtml(item.category)}</span>
            <span class="pill">Size: ${escHtml(item.size)}</span>
            <span class="pill">${item.condition_rating}★ Condition</span>
            <span class="pill">Store: ${escHtml(item.seller_name)}</span>
            ${item.tags.map((t) => `<span class="pill">#${escHtml(t)}</span>`).join("")}
          </div>

          <!-- Pricing / Discount / Bidding + Free Shipping -->
          <div class="mac-card" style="padding:14px; display:flex; flex-direction:column; gap:10px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
              ${item.pricing_mode === "bid"
                ? `<div>
                    <div style="font-size:11px; font-weight:700; color:var(--accent);">LIVE BIDDING · MIN BID ${formatINR(item.min_bid || item.price)}</div>
                    <div class="price-now" style="font-size:24px;">${formatINR(item.highest_bid || item.min_bid || item.price)}</div>
                  </div>`
                : `<div class="price-row">
                    <span class="price-now" style="font-size:24px;">${formatINR(item.price)}</span>
                    ${item.is_discounted ? `<span class="price-old" style="font-size:15px;">${formatINR(item.original_price)}</span>` : ""}
                    ${item.is_discounted ? `<span class="pill pill-discount">ON DISCOUNT · -${item.discount_pct}%</span>` : ""}
                  </div>`
              }
              <span class="pill pill-free">🚚 Free Shipping</span>
            </div>

            ${item.pricing_mode === "fixed"
              ? `<button class="btn btn-primary btn-block" id="addToBagBtn">Add to Bag · ${formatINR(item.price)}</button>`
              : `
                <form id="placeBidForm" style="display:flex; gap:8px;">
                  <input class="input" type="number" name="amount" min="${(item.highest_bid || item.min_bid || item.price) + 1}" step="50"
                         placeholder="Enter bid > ${formatINR(item.highest_bid || item.min_bid || item.price)}" required />
                  <button class="btn btn-accent" type="submit">Place Bid</button>
                </form>
                <div style="font-size:11.5px; color:var(--text-muted);">
                  Final sale is confirmed only when the seller explicitly accepts a winning bid.
                </div>
                <div style="display:flex; flex-direction:column; gap:4px; max-height:120px; overflow-y:auto;">
                  <strong style="font-size:12px;">Current Bids (${item.bids.length})</strong>
                  ${item.bids.length
                    ? item.bids.map((b) => `
                        <div style="display:flex; justify-content:space-between; font-size:12px; padding:4px 8px; background:rgba(0,0,0,0.04); border-radius:8px;">
                          <span>${escHtml(b.customer_name)}</span>
                          <strong>${formatINR(b.amount)}</strong>
                        </div>
                      `).join("")
                    : `<span style="font-size:12px; color:var(--text-muted);">No bids placed yet. Be the first!</span>`}
                </div>
              `
            }
          </div>

          <!-- Fit Notes & How to Measure -->
          <div class="mac-card" style="padding:14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <div style="font-size:12px; font-weight:700; color:var(--text-muted);">FIT &amp; MEASUREMENTS</div>
              <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:4px;">
                <span class="pill">Fit: ${escHtml(item.fit_notes)}</span>
                ${item.length_cm ? `<span class="pill">Length: ${item.length_cm} cm</span>` : ""}
                ${item.chest_cm ? `<span class="pill">Chest: ${item.chest_cm} cm</span>` : ""}
                ${item.waist_cm ? `<span class="pill">Waist: ${item.waist_cm} cm</span>` : ""}
                ${item.inseam_cm ? `<span class="pill">Inseam: ${item.inseam_cm} cm</span>` : ""}
              </div>
            </div>
            <button class="btn btn-ghost btn-sm" id="howToMeasureBtn">📏 How to Measure</button>
          </div>

          <!-- Scrollable Editorial Description -->
          <div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
              <strong style="font-size:13px;">Editorial Description &amp; Provenance</strong>
              <span style="font-size:11px; color:var(--text-muted);">${wordCount} words</span>
            </div>
            <div class="editorial-box">${escHtml(item.description)}</div>
          </div>
        </div>
      </div>
    </section>
  `;

  const setSlide = (idx) => {
    activeIdx = idx;
    const slide = mediaSlides[idx];
    const viewer = document.getElementById("mainViewer");
    const counter = document.getElementById("viewerCounter");
    const existingMedia = viewer.querySelector("img, video");
    if (slide.type === "video") {
      const vid = document.createElement("video");
      vid.src = slide.url;
      vid.controls = true;
      vid.autoplay = true;
      existingMedia.replaceWith(vid);
    } else {
      const img = document.createElement("img");
      img.id = "mainViewerImg";
      img.src = slide.url;
      img.alt = item.title;
      existingMedia.replaceWith(img);
    }
    counter.textContent = `${idx + 1} / ${mediaSlides.length}`;
    root.querySelectorAll(".thumb-item").forEach((el) => {
      el.classList.toggle("active", Number(el.dataset.thumbIdx) === idx);
    });
  };

  root.querySelectorAll(".thumb-item").forEach((el) => {
    el.addEventListener("click", () => setSlide(Number(el.dataset.thumbIdx)));
  });

  document.getElementById("detailBackBtn").addEventListener("click", onBack);

  document.getElementById("expandMediaBtn").addEventListener("click", () => {
    const slide = mediaSlides[activeIdx];
    const overlay = document.getElementById("overlayRoot");
    overlay.innerHTML = `
      <div class="drawer-backdrop center" id="fsBackdrop" style="background:rgba(10,8,14,0.88);">
        <div style="position:relative; max-width:92vw; max-height:92vh;">
          <button class="btn btn-ghost btn-sm" id="closeFsBtn" style="position:absolute; top:10px; right:10px; z-index:2;">✕ Close</button>
          ${slide.type === "video"
            ? `<video src="${escHtml(slide.url)}" controls autoplay style="max-width:90vw; max-height:88vh; border-radius:16px;"></video>`
            : `<img src="${escHtml(slide.url)}" alt="" style="max-width:90vw; max-height:88vh; border-radius:16px; object-fit:contain;" />`}
        </div>
      </div>
    `;
    document.getElementById("closeFsBtn").addEventListener("click", () => (overlay.innerHTML = ""));
    document.getElementById("fsBackdrop").addEventListener("click", (e) => {
      if (e.target.id === "fsBackdrop") overlay.innerHTML = "";
    });
  });

  document.getElementById("wishlistBtn").addEventListener("click", (e) => {
    const nowLiked = toggleWishlist(item.id);
    e.currentTarget.textContent = nowLiked ? "❤️" : "🤍";
    if (nowLiked && item.pricing_mode === "fixed") {
      addItemToBag(item);
      showToast("Liked & added to Bag!");
    } else {
      if (!nowLiked) {
        const bagIdx = state.bag.findIndex((b) => b.listing_id === item.id);
        if (bagIdx >= 0) {
          state.bag.splice(bagIdx, 1);
          saveBag();
        }
      }
      showToast(nowLiked ? "Saved to Wishlist" : "Removed from Wishlist");
    }
  });

  document.getElementById("shareItemBtn").addEventListener("click", async () => {
    const url = `${window.location.origin}/?item=${item.id}`;
    await navigator.clipboard?.writeText(url).catch(() => {});
    showToast("Item link copied to clipboard!");
  });

  document.getElementById("howToMeasureBtn").addEventListener("click", () => {
    const overlay = document.getElementById("overlayRoot");
    overlay.innerHTML = `
      <div class="drawer-backdrop center" id="measureBackdrop">
        <div class="modal-sheet" style="max-width:480px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <h3 style="margin:0;">📏 How to Measure</h3>
            <button class="btn btn-ghost btn-sm" id="closeMeasureBtn">✕</button>
          </div>
          <p style="font-size:13px; color:var(--text-secondary);">All garments are measured flat-lay on a table:</p>
          <ul style="font-size:13px; line-height:1.6; padding-left:18px;">
            <li><strong>Chest (Pit-to-Pit):</strong> Measure straight across 2 cm below the armhole seams.</li>
            <li><strong>Length:</strong> Measure from the highest point of the shoulder/collar seam straight down to the hem.</li>
            <li><strong>Waist (Bottoms):</strong> Measure straight across the top waistband edge laid flat.</li>
            <li><strong>Inseam (Bottoms):</strong> Measure from the crotch seam along the inner leg to the cuff.</li>
          </ul>
          <div class="mac-card" style="padding:10px; font-size:12px;">
            <strong>This piece (${escHtml(item.size)}):</strong>
            Length ${item.length_cm || "—"} cm · Chest ${item.chest_cm || "—"} cm · Fit: ${escHtml(item.fit_notes)}
          </div>
        </div>
      </div>
    `;
    document.getElementById("closeMeasureBtn").addEventListener("click", () => (overlay.innerHTML = ""));
    document.getElementById("measureBackdrop").addEventListener("click", (e) => {
      if (e.target.id === "measureBackdrop") overlay.innerHTML = "";
    });
  });

  document.getElementById("addToBagBtn")?.addEventListener("click", () => {
    const existing = state.bag.find((b) => b.listing_id === item.id);
    if (existing) existing.quantity += 1;
    else {
      state.bag.push({
        listing_id: item.id,
        title: item.title,
        price: item.price,
        photo: item.cover_photo,
        size: item.size,
        quantity: 1,
      });
    }
    saveBag();
    showToast("Added to Shopping Bag!");
  });

  document.getElementById("placeBidForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const amount = Number(new FormData(e.target).get("amount"));
    try {
      await apiFetch(`/api/listings/${item.id}/bids`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ amount, customer_name: state.bootstrap.customer?.name }),
      });
      await loadBootstrap();
      showToast(`Bid of ${formatINR(amount)} placed!`);
      renderItemDetail(root, item.id, onBack);
    } catch (err) {
      showToast(err.message);
    }
  });
}

export function openBagDrawer(onCheckoutSuccess) {
  const overlay = document.getElementById("overlayRoot");
  const customer = state.bootstrap.customer;
  // Refresh prices from the live catalogue so the total matches what the server will charge
  const liveById = new Map(state.bootstrap.listings.map((l) => [l.id, l]));
  state.bag.forEach((b) => {
    const live = liveById.get(b.listing_id);
    if (live) {
      b.price = live.price;
      b.photo = live.cover_photo || b.photo;
    }
  });
  saveBag();
  const unavailableCount = state.bag.filter((b) => !liveById.has(b.listing_id)).length;
  const total = state.bag.reduce((sum, i) => sum + i.price * i.quantity, 0);

  overlay.innerHTML = `
    <div class="drawer-backdrop" id="bagBackdrop">
      <div class="drawer-sheet">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <h3 style="margin:0;">🛍️ Shopping Bag (${state.bag.reduce((s, i) => s + i.quantity, 0)})</h3>
          <button class="btn btn-ghost btn-sm" id="closeBagBtn">✕</button>
        </div>

        <div style="display:flex; flex-direction:column; gap:10px; flex:1;">
          ${state.bag.length
            ? state.bag.map((b, idx) => `
              <div class="mac-card" style="padding:10px; display:flex; gap:10px; align-items:center;">
                <img src="${escHtml(b.photo)}" alt="" style="width:54px; height:64px; object-fit:cover; border-radius:8px;" />
                <div style="flex:1;">
                  <div style="font-size:13px; font-weight:700;">${escHtml(b.title)}</div>
                  <div style="font-size:11px; color:var(--text-muted);">Size ${escHtml(b.size)} · ${formatINR(b.price)}</div>
                  ${liveById.has(b.listing_id) ? "" : `<div style="font-size:11px; font-weight:800; color:var(--ink); background:var(--pink); display:inline-block; padding:2px 6px; margin-top:4px;">No longer available: remove to check out</div>`}
                  <div style="display:flex; align-items:center; gap:6px; margin-top:6px;">
                    <button class="tiny-btn" data-bag-dec="${idx}">-</button>
                    <span style="font-size:12px; font-weight:700;">${b.quantity}</span>
                    <button class="tiny-btn" data-bag-inc="${idx}">+</button>
                    <button class="tiny-btn" data-bag-rm="${idx}" style="margin-left:auto; background:var(--pink); color:var(--ink);">Remove</button>
                  </div>
                </div>
              </div>
            `).join("")
            : `<p style="color:var(--text-muted); font-size:13px;">Your bag is empty. Add curated pieces to checkout.</p>`}
        </div>

        ${state.bag.length && unavailableCount > 0 ? `
          <div class="mac-card" style="padding:12px; font-size:13px; font-weight:700;">Remove the unavailable piece${unavailableCount > 1 ? "s" : ""} above to check out.</div>
        ` : ""}
        ${state.bag.length && !customer.is_signed_in && unavailableCount === 0 ? `
          <div class="mac-card" style="padding:14px; display:flex; flex-direction:column; gap:10px; text-align:center;">
            <strong>Sign in to check out</strong>
            <span style="font-size:12px; color:var(--text-secondary);">Your bag is saved. Sign in to place your order.</span>
            <button class="btn btn-accent btn-block" type="button" id="bagSignInBtn">Sign In to Check Out</button>
          </div>
        ` : ""}
        ${state.bag.length && customer.is_signed_in && unavailableCount === 0 ? `
          <form id="checkoutForm" class="mac-card" style="padding:14px; display:flex; flex-direction:column; gap:8px;">
            <div style="display:flex; justify-content:space-between; font-weight:800; font-size:15px;">
              <span>Total (Free Shipping)</span>
              <span>${formatINR(total)}</span>
            </div>
            <input class="input" name="customer_name" value="${escHtml(customer.name)}" placeholder="Full Name" required />
            <input class="input" name="customer_phone" value="${escHtml(customer.phone)}" placeholder="Phone" required />
            <input class="input" name="customer_email" value="${escHtml(customer.email)}" placeholder="Email" required />
            <textarea class="textarea" name="shipping_address" rows="2" placeholder="Shipping Address" required>${escHtml(customer.shipping_address)}</textarea>
            <button class="btn btn-accent btn-block" type="submit">Place Order · ${formatINR(total)}</button>
          </form>
        ` : ""}
      </div>
    </div>
  `;

  overlay.querySelectorAll("[data-bag-inc]").forEach((btn) => {
    btn.addEventListener("click", () => {
      showToast("Each piece is one-of-one, so the quantity stays at 1.");
    });
  });
  overlay.querySelectorAll("[data-bag-dec]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.bagDec);
      if (state.bag[idx].quantity > 1) state.bag[idx].quantity -= 1;
      else state.bag.splice(idx, 1);
      saveBag();
      openBagDrawer(onCheckoutSuccess);
    });
  });
  overlay.querySelectorAll("[data-bag-rm]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.bag.splice(Number(btn.dataset.bagRm), 1);
      saveBag();
      openBagDrawer(onCheckoutSuccess);
    });
  });

  document.getElementById("checkoutForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch("/api/orders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          items: state.bag.map((b) => ({ listing_id: b.listing_id, quantity: b.quantity })),
          customer_name: fd.get("customer_name"),
          customer_phone: fd.get("customer_phone"),
          customer_email: fd.get("customer_email"),
          shipping_address: fd.get("shipping_address"),
        }),
      });
      state.bag = [];
      saveBag();
      overlay.innerHTML = "";
      await loadBootstrap();
      showToast("Order placed! Sent to seller's Pending queue.");
      if (onCheckoutSuccess) onCheckoutSuccess();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("bagSignInBtn")?.addEventListener("click", () => {
    overlay.innerHTML = "";
    openCustomerAccountDrawer();
  });
  document.getElementById("closeBagBtn").addEventListener("click", () => (overlay.innerHTML = ""));
  document.getElementById("bagBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "bagBackdrop") overlay.innerHTML = "";
  });
}
