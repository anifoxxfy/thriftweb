/**
 * Seller POV: Dashboard, Listing Builder/Editor (10+ photos, 3-5MB video,
 * gender-dependent categories, 1-5★ condition, adaptive sizing, 500-800w editor,
 * Fixed/Discount/Bid + seller approval), 5-stage Orders, Payouts, Drops, Bank Profile.
 */

import {
  apiFetch,
  escHtml,
  formatINR,
  loadBootstrap,
  showToast,
  state,
} from "./api.js";

const BOTTOM_CATS = new Set([
  "Jeans", "Shorts", "Trousers", "Short", "Boxer", "Skirt", "Skorts",
  "Culottes", "Leggings", "Pajama", "Cargo", "Pant", "Track Pant", "Jogger",
]);
const SHOE_CATS = new Set(["Shoes", "Sandals & Slippers"]);
const ACC_CATS = new Set(["Bags", "Jewellery", "Belts", "Belt", "Caps", "Hat"]);

export async function renderSellerWorkspace(root, onPreviewStorefront) {
  const seller = state.bootstrap.active_seller;
  const { orders } = await apiFetch(`/api/orders?seller_id=${seller.id}`);
  const { listings } = await apiFetch(`/api/listings?seller_id=${seller.id}&status=all`);
  const payoutsData = await apiFetch(`/api/sellers/${seller.id}/payouts`);
  const drops = state.bootstrap.drops.filter((d) => d.seller_id === seller.id);

  const pendingOrders = orders.filter((o) => o.status === "Pending");
  const activeListings = listings.filter((l) => l.status === "active");
  const liveBidsCount = activeListings.filter((l) => l.pricing_mode === "bid").length;
  const igUrl = `${window.location.origin}/@${seller.slug}`;

  root.innerHTML = `
    <section class="mac-panel" style="padding:18px; margin-bottom:16px;">
      <!-- Store Identity Header -->
      <div style="display:flex; justify-content:space-between; align-items:center; gap:14px; flex-wrap:wrap; margin-bottom:14px;">
        <div style="display:flex; align-items:center; gap:12px;">
          <img src="${escHtml(seller.pfp_url)}" alt="${escHtml(seller.store_name)}" style="width:58px; height:58px; border-radius:50%; object-fit:cover;" />
          <div>
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
              <h2 style="margin:0; font-size:20px;">${escHtml(seller.store_name)}</h2>
              <select id="switchSellerSelect" class="filter-select" title="Switch Seller Account">
                ${state.bootstrap.sellers.map((s) => `<option value="${s.id}" ${s.id === seller.id ? "selected" : ""}>${escHtml(s.store_name)}</option>`).join("")}
              </select>
            </div>
            <div style="font-size:12px; color:var(--text-secondary); margin-top:2px;">${escHtml(seller.bio)}</div>
          </div>
        </div>

        <!-- Shareable Store Link -->
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
          <code style="font-size:11px; padding:6px 10px; border-radius:999px; background:rgba(0,0,0,0.06);">${escHtml(igUrl)}</code>
          <button class="btn btn-ghost btn-sm" id="copyStoreLinkBtn">📋 Copy Link</button>
          <button class="btn btn-primary btn-sm" id="previewStoreBtn">👁️ Preview Storefront</button>
        </div>
      </div>

      <!-- Seller Navigation Tabs -->
      <div class="category-strip">
        ${[
          ["dashboard", "Dashboard"],
          ["listings", `Listings (${listings.length})`],
          ["orders", `Orders (${orders.length})`],
          ["payouts", "Payouts"],
          ["drops", `Drops (${drops.length})`],
          ["profile", "Profile & Bank"],
        ].map(([id, label]) => `
          <button class="cat-chip ${state.sellerTab === id ? "active" : ""}" data-seller-tab="${id}">${label}</button>
        `).join("")}
      </div>
    </section>

    <div id="sellerTabContent"></div>
  `;

  document.getElementById("switchSellerSelect").addEventListener("change", async (e) => {
    state.selectedSellerId = Number(e.target.value);
    state.editingListingId = null;
    await loadBootstrap();
    renderSellerWorkspace(root, onPreviewStorefront);
  });

  document.getElementById("copyStoreLinkBtn").addEventListener("click", async () => {
    await navigator.clipboard?.writeText(igUrl).catch(() => {});
    showToast("Instagram bio store link copied!");
  });

  document.getElementById("previewStoreBtn").addEventListener("click", () => {
    onPreviewStorefront(seller.id);
  });

  root.querySelectorAll("[data-seller-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.sellerTab = btn.dataset.sellerTab;
      state.editingListingId = null;
      renderSellerWorkspace(root, onPreviewStorefront);
    });
  });

  const content = document.getElementById("sellerTabContent");
  if (state.sellerTab === "dashboard") {
    content.innerHTML = `
      <div class="stats-grid" style="margin-bottom:16px;">
        <div class="mac-card stat-card"><span class="stat-label">Active Listings</span><span class="stat-value">${activeListings.length}</span></div>
        <div class="mac-card stat-card"><span class="stat-label">Pending Orders</span><span class="stat-value" style="color:var(--accent);">${pendingOrders.length}</span></div>
        <div class="mac-card stat-card"><span class="stat-label">Live Drops / Bids</span><span class="stat-value">${drops.length} / ${liveBidsCount}</span></div>
        <div class="mac-card stat-card"><span class="stat-label">Pending Payout</span><span class="stat-value" style="color:var(--success);">${formatINR(payoutsData.pending_payout)}</span></div>
      </div>

      <div class="mac-panel" style="padding:18px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
          <h3 style="margin:0;">Quick Actions</h3>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button class="btn btn-accent btn-sm" id="qaNewListing">+ New Listing</button>
            <button class="btn btn-primary btn-sm" id="qaNewDrop">+ Create Drop</button>
            <button class="btn btn-ghost btn-sm" id="qaPendingOrders">Review Pending Orders (${pendingOrders.length})</button>
          </div>
        </div>
        <p style="margin:0; font-size:13px; color:var(--text-secondary);">
          Use the tabs above to manage 10+ photo listings, approve winning bids, fulfill orders across all 5 stages, schedule drops, and configure bank payouts.
        </p>
      </div>
    `;
    document.getElementById("qaNewListing").addEventListener("click", () => {
      state.sellerTab = "listings";
      state.editingListingId = "new";
      renderSellerWorkspace(root, onPreviewStorefront);
    });
    document.getElementById("qaNewDrop").addEventListener("click", () => {
      state.sellerTab = "drops";
      renderSellerWorkspace(root, onPreviewStorefront);
    });
    document.getElementById("qaPendingOrders").addEventListener("click", () => {
      state.sellerTab = "orders";
      state.sellerOrderTab = "Pending";
      renderSellerWorkspace(root, onPreviewStorefront);
    });
  } else if (state.sellerTab === "listings") {
    renderSellerListings(content, listings, seller, () => renderSellerWorkspace(root, onPreviewStorefront));
  } else if (state.sellerTab === "orders") {
    renderSellerOrders(content, orders, () => renderSellerWorkspace(root, onPreviewStorefront));
  } else if (state.sellerTab === "payouts") {
    renderSellerPayouts(content, payoutsData);
  } else if (state.sellerTab === "drops") {
    renderSellerDrops(content, drops, listings, seller, () => renderSellerWorkspace(root, onPreviewStorefront));
  } else if (state.sellerTab === "profile") {
    renderSellerProfile(content, seller, () => renderSellerWorkspace(root, onPreviewStorefront));
  }
}

function renderSellerListings(container, listings, seller, refresh) {
  if (state.editingListingId) {
    const existing = state.editingListingId === "new"
      ? null
      : listings.find((l) => l.id === state.editingListingId);
    renderListingEditor(container, existing, seller, () => {
      state.editingListingId = null;
      refresh();
    });
    return;
  }

  container.innerHTML = `
    <div class="mac-panel" style="padding:18px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; flex-wrap:wrap; gap:8px;">
        <h3 style="margin:0;">Manage Listings (${listings.length})</h3>
        <button class="btn btn-accent btn-sm" id="createListingBtn">+ Create New Listing</button>
      </div>

      <div style="display:flex; flex-direction:column; gap:10px;">
        ${listings.map((item) => `
          <div class="mac-card" style="padding:12px; display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
            <img src="${escHtml(item.cover_photo)}" alt="" style="width:60px; height:74px; border-radius:10px; object-fit:cover;" />
            <div style="flex:1; min-width:180px;">
              <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
                <strong>${escHtml(item.title)}</strong>
                ${item.is_rare_grail ? `<span class="pill pill-grail">★ Grail</span>` : ""}
                <span class="pill">${escHtml(item.status.toUpperCase())}</span>
                ${item.is_discounted ? `<span class="pill pill-discount">ON DISCOUNT</span>` : ""}
              </div>
              <div style="font-size:12px; color:var(--text-muted); margin-top:2px;">
                ${escHtml(item.gender)} · ${escHtml(item.category)} · Size ${escHtml(item.size)} · ${item.photos.length} photos · ${item.pricing_mode === "bid" ? `Bid (${item.bids.length})` : formatINR(item.price)}
              </div>
              ${item.pricing_mode === "bid" && item.bids.length && item.status === "active" ? `
                <div style="margin-top:6px; display:flex; gap:6px; flex-wrap:wrap;">
                  ${item.bids.slice(0, 3).map((b) => `
                    <button class="btn btn-success btn-sm" data-accept-bid="${b.id}" data-bid-listing="${item.id}">
                      Accept ${escHtml(b.customer_name)}: ${formatINR(b.amount)}
                    </button>
                  `).join("")}
                </div>
              ` : ""}
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn btn-ghost btn-sm" data-edit-listing="${item.id}">✏️ Edit</button>
              <button class="btn btn-ghost btn-sm" data-toggle-status="${item.id}" data-next-status="${item.status === "active" ? "draft" : "active"}">
                ${item.status === "active" ? "Set Draft" : "Activate"}
              </button>
              <button class="btn btn-danger btn-sm" data-del-listing="${item.id}">Delete</button>
            </div>
          </div>
        `).join("")}
      </div>
    </div>
  `;

  document.getElementById("createListingBtn").addEventListener("click", () => {
    state.editingListingId = "new";
    renderSellerListings(container, listings, seller, refresh);
  });
  container.querySelectorAll("[data-edit-listing]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.editingListingId = Number(btn.dataset.editListing);
      renderSellerListings(container, listings, seller, refresh);
    });
  });
  container.querySelectorAll("[data-toggle-status]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/listings/${btn.dataset.toggleStatus}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: btn.dataset.nextStatus }),
        });
        await loadBootstrap();
        showToast("Listing status updated!");
        refresh();
      } catch (err) {
        showToast(err.message);
      }
    });
  });
  container.querySelectorAll("[data-del-listing]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiFetch(`/api/listings/${btn.dataset.delListing}`, { method: "DELETE" });
      await loadBootstrap();
      showToast("Listing deleted.");
      refresh();
    });
  });
  container.querySelectorAll("[data-accept-bid]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiFetch(`/api/listings/${btn.dataset.bidListing}/bids/${btn.dataset.acceptBid}/accept`, {
        method: "POST",
      });
      await loadBootstrap();
      showToast("Winning bid accepted! Order moved to Pending.");
      refresh();
    });
  });
}

function renderListingEditor(container, existing, seller, onDone) {
  const { config } = state.bootstrap;
  const photos = existing ? [...existing.photos] : [];
  let primaryIndex = existing ? existing.primary_photo_index : 0;
  let videoUrl = existing ? existing.video_url : null;
  let conditionRating = existing ? existing.condition_rating : 4;
  let selectedTags = existing ? [...existing.tags] : ["vintage"];
  let dragIdx = null;

  const initGender = existing ? existing.gender : "Men";
  const initCat = existing ? existing.category : config.mens_categories[0];

  container.innerHTML = `
    <div class="mac-panel" style="padding:18px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
        <h3 style="margin:0;">${existing ? "Edit Listing" : "Create New Listing"}</h3>
        <button class="btn btn-ghost btn-sm" id="cancelEditBtn">← Back to Listings</button>
      </div>

      <form id="listingForm" style="display:flex; flex-direction:column; gap:14px;">
        <!-- Media Uploader (Min 10 photos + 1 short video 3-5MB) -->
        <div class="mac-card" style="padding:14px;">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
            <div>
              <strong>Photos (<span id="photoCountNum">${photos.length}</span> / min 10 required)</strong>
              <div style="font-size:11px; color:var(--text-muted);">Drag to reorder · Click ★ to set Primary Cover</div>
            </div>
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <label class="btn btn-primary btn-sm" style="cursor:pointer;">
                + Upload Photos
                <input type="file" id="photoUploadInput" accept="image/*" multiple hidden />
              </label>
              <button type="button" class="btn btn-ghost btn-sm" id="addSamplePhotosBtn">+ Fill 10 Sample Photos (Test)</button>
            </div>
          </div>
          <div class="photo-manager-grid" id="photoManagerGrid"></div>
        </div>

        <!-- Core Fields -->
        <div class="form-grid two">
          <div class="field">
            <label>Title</label>
            <input class="input" name="title" maxlength="100" value="${escHtml(existing?.title || "")}" placeholder="e.g. 90s Carhartt Detroit Jacket" required />
          </div>
          <div class="field" style="display:flex; align-items:center; gap:8px; padding-top:20px;">
            <input type="checkbox" id="rareGrailCheck" name="is_rare_grail" ${existing?.is_rare_grail ? "checked" : ""} />
            <label for="rareGrailCheck" style="margin:0; cursor:pointer;">★ Mark as Rare Grail</label>
          </div>

          <div class="field">
            <label>Gender</label>
            <select class="select" name="gender" id="editorGenderSelect">
              <option value="Men" ${initGender === "Men" ? "selected" : ""}>Men</option>
              <option value="Women" ${initGender === "Women" ? "selected" : ""}>Women</option>
            </select>
          </div>
          <div class="field">
            <label>Category (Gender-Dependent)</label>
            <select class="select" name="category" id="editorCategorySelect"></select>
          </div>
        </div>

        <!-- 1-5 Star Condition Rating -->
        <div class="field">
          <label>Condition Rating: <span id="condLabel">${escHtml(config.condition_labels[conditionRating])}</span></label>
          <div id="starSelector" style="display:flex; gap:4px;">
            ${[1, 2, 3, 4, 5].map((n) => `
              <button type="button" class="star-btn ${n <= conditionRating ? "filled" : ""}" data-star="${n}">★</button>
            `).join("")}
          </div>
        </div>

        <!-- Adaptive Sizing & Measurements -->
        <div class="form-grid two">
          <div class="field">
            <label>Size (Adapts to Top / Bottom / Shoe)</label>
            <select class="select" name="size" id="editorSizeSelect"></select>
          </div>
          <div class="field">
            <label>Fit Notes</label>
            <select class="select" name="fit_notes">
              ${config.fit_presets.map((f) => `<option value="${escHtml(f)}" ${existing?.fit_notes === f ? "selected" : ""}>${escHtml(f)}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>Length (cm)</label><input class="input" type="number" step="0.5" name="length_cm" value="${existing?.length_cm ?? ""}" /></div>
          <div class="field"><label>Chest (cm)</label><input class="input" type="number" step="0.5" name="chest_cm" value="${existing?.chest_cm ?? ""}" /></div>
          <div class="field"><label>Waist (cm · optional for bottoms)</label><input class="input" type="number" step="0.5" name="waist_cm" value="${existing?.waist_cm ?? ""}" /></div>
          <div class="field"><label>Inseam (cm · optional for bottoms)</label><input class="input" type="number" step="0.5" name="inseam_cm" value="${existing?.inseam_cm ?? ""}" /></div>
        </div>

        <!-- Pricing Mode: Fixed Price vs Bid -->
        <div class="mac-card" style="padding:14px;">
          <div class="form-grid two">
            <div class="field">
              <label>Pricing Mode</label>
              <select class="select" name="pricing_mode" id="pricingModeSelect">
                <option value="fixed" ${existing?.pricing_mode !== "bid" ? "selected" : ""}>Fixed Price (Lowering price auto-marks On Discount)</option>
                <option value="bid" ${existing?.pricing_mode === "bid" ? "selected" : ""}>Bid Mode (Minimum Bid + Seller Approval)</option>
              </select>
            </div>
            <div class="field" id="fixedPriceField">
              <label>Selling Price (₹)</label>
              <input class="input" type="number" name="price" value="${existing?.price ?? 2500}" />
            </div>
            <div class="field hidden" id="minBidField">
              <label>Minimum Bid (₹)</label>
              <input class="input" type="number" name="min_bid" value="${existing?.min_bid ?? existing?.price ?? 2500}" />
            </div>
          </div>
        </div>

        <!-- Tags -->
        <div class="field">
          <label>Tags (Click presets or add custom)</label>
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px;" id="tagPresetsWrap">
            ${config.tag_presets.map((t) => `
              <button type="button" class="cat-chip ${selectedTags.includes(t) ? "active" : ""}" data-tag-preset="${escHtml(t)}">#${escHtml(t)}</button>
            `).join("")}
          </div>
          <div style="display:flex; gap:8px;">
            <input class="input" id="customTagInput" placeholder="Add custom tag..." />
            <button type="button" class="btn btn-ghost btn-sm" id="addCustomTagBtn">Add</button>
          </div>
        </div>

        <!-- Editorial Description (500-800 words) -->
        <div class="field">
          <label>Editorial Description (500–800 words recommended) · <span id="descWordCount">0</span> words</label>
          <textarea class="textarea" name="description" maxlength="300" id="descTextarea" rows="7" placeholder="Share provenance, fabric/stitching details, flaws, and styling notes...">${escHtml(existing?.description || "")}</textarea>
        </div>

        <div style="display:flex; gap:10px; flex-wrap:wrap;">
          <button class="btn btn-primary" type="submit" data-submit-status="active">Publish Active Listing</button>
          <button class="btn btn-ghost" type="submit" data-submit-status="draft">Save as Draft</button>
        </div>
      </form>
    </div>
  `;

  let submitStatus = existing?.status || "active";
  container.querySelectorAll("[data-submit-status]").forEach((b) => {
    b.addEventListener("click", () => (submitStatus = b.dataset.submitStatus));
  });

  const renderPhotos = () => {
    document.getElementById("photoCountNum").textContent = String(photos.length);
    const grid = document.getElementById("photoManagerGrid");
    grid.innerHTML = photos.map((url, idx) => `
      <div class="photo-tile ${idx === primaryIndex ? "primary" : ""}" draggable="true" data-p-idx="${idx}">
        <img src="${escHtml(url)}" alt="" />
        <div class="photo-tile-actions">
          <button type="button" class="tiny-btn" data-set-cover="${idx}">${idx === primaryIndex ? "★ Cover" : "☆"}</button>
          <button type="button" class="tiny-btn" data-rm-photo="${idx}">✕</button>
        </div>
      </div>
    `).join("");

    grid.querySelectorAll(".photo-tile").forEach((tile) => {
      tile.addEventListener("dragstart", () => (dragIdx = Number(tile.dataset.pIdx)));
      tile.addEventListener("dragover", (e) => e.preventDefault());
      tile.addEventListener("drop", () => {
        const dropIdx = Number(tile.dataset.pIdx);
        if (dragIdx === null || dragIdx === dropIdx) return;
        const [moved] = photos.splice(dragIdx, 1);
        photos.splice(dropIdx, 0, moved);
        primaryIndex = 0;
        renderPhotos();
      });
    });
    grid.querySelectorAll("[data-set-cover]").forEach((b) => {
      b.addEventListener("click", () => {
        primaryIndex = Number(b.dataset.setCover);
        renderPhotos();
      });
    });
    grid.querySelectorAll("[data-rm-photo]").forEach((b) => {
      b.addEventListener("click", () => {
        photos.splice(Number(b.dataset.rmPhoto), 1);
        if (primaryIndex >= photos.length) primaryIndex = 0;
        renderPhotos();
      });
    });
  };
  renderPhotos();

  const updateCategoriesAndSizes = (gender, currentCat) => {
    const cats = gender === "Men" ? config.mens_categories : config.womens_categories;
    const catSel = document.getElementById("editorCategorySelect");
    catSel.innerHTML = cats.map((c) => `<option value="${escHtml(c)}" ${c === currentCat ? "selected" : ""}>${escHtml(c)}</option>`).join("");
    const activeCat = catSel.value;
    let sizePool = config.sizes.top;
    if (BOTTOM_CATS.has(activeCat)) sizePool = config.sizes.bottom;
    else if (SHOE_CATS.has(activeCat)) sizePool = config.sizes.shoe;
    else if (ACC_CATS.has(activeCat)) sizePool = config.sizes.accessory;
    const sizeSel = document.getElementById("editorSizeSelect");
    sizeSel.innerHTML = sizePool.map((s) => `<option value="${escHtml(s)}" ${existing?.size === s ? "selected" : ""}>${escHtml(s)}</option>`).join("");
  };
  updateCategoriesAndSizes(initGender, initCat);

  document.getElementById("editorGenderSelect").addEventListener("change", (e) => {
    updateCategoriesAndSizes(e.target.value, "");
  });
  document.getElementById("editorCategorySelect").addEventListener("change", (e) => {
    updateCategoriesAndSizes(document.getElementById("editorGenderSelect").value, e.target.value);
  });

  const syncPricingFields = () => {
    const mode = document.getElementById("pricingModeSelect").value;
    document.getElementById("fixedPriceField").classList.toggle("hidden", mode === "bid");
    document.getElementById("minBidField").classList.toggle("hidden", mode !== "bid");
  };
  syncPricingFields();
  document.getElementById("pricingModeSelect").addEventListener("change", syncPricingFields);

  container.querySelectorAll("[data-star]").forEach((btn) => {
    btn.addEventListener("click", () => {
      conditionRating = Number(btn.dataset.star);
      document.getElementById("condLabel").textContent = config.condition_labels[conditionRating];
      container.querySelectorAll("[data-star]").forEach((b) => {
        b.classList.toggle("filled", Number(b.dataset.star) <= conditionRating);
      });
    });
  });

  container.querySelectorAll("[data-tag-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const t = btn.dataset.tagPreset;
      if (selectedTags.includes(t)) selectedTags = selectedTags.filter((x) => x !== t);
      else selectedTags.push(t);
      btn.classList.toggle("active");
    });
  });

  document.getElementById("addCustomTagBtn").addEventListener("click", () => {
    const inp = document.getElementById("customTagInput");
    const val = inp.value.trim().toLowerCase();
    if (val && !selectedTags.includes(val)) {
      selectedTags.push(val);
      showToast(`Added tag #${val}`);
    }
    inp.value = "";
  });

  const descEl = document.getElementById("descTextarea");
  const updateWords = () => {
    const wc = descEl.value.trim().split(/\s+/).filter(Boolean).length;
    document.getElementById("descWordCount").textContent = String(wc);
  };
  updateWords();
  descEl.addEventListener("input", updateWords);

  document.getElementById("photoUploadInput").addEventListener("change", async (e) => {
    for (const file of e.target.files) {
      const fd = new FormData();
      fd.append("kind", "image");
      fd.append("file", file);
      const res = await apiFetch("/api/upload/media", { method: "POST", body: fd });
      photos.push(res.url);
    }
    renderPhotos();
  });

  document.getElementById("addSamplePhotosBtn").addEventListener("click", () => {
    const sample = state.bootstrap.listings[0]?.photos || [];
    while (photos.length < 10 && sample.length) {
      photos.push(sample[photos.length % sample.length]);
    }
    renderPhotos();
    showToast("Sample photos added to reach 10!");
  });

  document.getElementById("cancelEditBtn").addEventListener("click", onDone);

  document.getElementById("listingForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      seller_id: seller.id,
      title: fd.get("title"),
      is_rare_grail: Boolean(fd.get("is_rare_grail")),
      gender: fd.get("gender"),
      category: fd.get("category"),
      condition_rating: conditionRating,
      size: fd.get("size"),
      fit_notes: fd.get("fit_notes"),
      length_cm: fd.get("length_cm") || null,
      chest_cm: fd.get("chest_cm") || null,
      waist_cm: fd.get("waist_cm") || null,
      inseam_cm: fd.get("inseam_cm") || null,
      pricing_mode: fd.get("pricing_mode"),
      price: Number(fd.get("price") || fd.get("min_bid") || 0),
      min_bid: fd.get("min_bid") ? Number(fd.get("min_bid")) : null,
      tags: selectedTags,
      photos,
      primary_photo_index: primaryIndex,
      video_url: videoUrl,
      description: fd.get("description"),
      status: submitStatus,
    };
    try {
      if (existing) {
        await apiFetch(`/api/listings/${existing.id}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        showToast("Listing updated!");
      } else {
        await apiFetch("/api/listings", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        showToast("Listing created!");
      }
      await loadBootstrap();
      onDone();
    } catch (err) {
      showToast(err.message);
    }
  });
}

function renderSellerOrders(container, orders, refresh) {
  const stages = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"];
  const couriers = state.bootstrap.config.couriers;
  const filtered = orders.filter((o) => o.status === state.sellerOrderTab);

  container.innerHTML = `
    <div class="mac-panel" style="padding:18px;">
      <h3 style="margin:0 0 12px;">Orders Workflow</h3>
      <div class="category-strip">
        ${stages.map((st) => {
          const cnt = orders.filter((o) => o.status === st).length;
          return `<button class="cat-chip ${state.sellerOrderTab === st ? "active" : ""}" data-order-stage="${st}">${st} (${cnt})</button>`;
        }).join("")}
      </div>

      <div style="display:flex; flex-direction:column; gap:12px; margin-top:14px;">
        ${filtered.length ? filtered.map((o) => `
          <div class="mac-card" style="padding:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
              <div>
                <strong>${escHtml(o.order_number)}</strong>
                ${o.total_quantity > 1 ? `<span class="pill pill-grail">MULTI-ITEM (${o.total_quantity} items)</span>` : `<span class="pill">Qty: ${o.total_quantity}</span>`}
              </div>
              <strong style="font-size:16px;">${formatINR(o.total_amount)}</strong>
            </div>

            <div style="font-size:12.5px; color:var(--text-secondary); margin-bottom:8px;">
              <div><strong>Items:</strong> ${o.items.map((i) => `${i.quantity}× ${escHtml(i.title)} (${escHtml(i.size)})`).join(" · ")}</div>
              <div><strong>Customer:</strong> ${escHtml(o.customer_name)} · ${escHtml(o.customer_phone)} · ${escHtml(o.customer_email)}</div>
              <div><strong>Address:</strong> ${escHtml(o.shipping_address)}</div>
              ${o.tracking_awb ? `<div><strong>Tracking:</strong> ${escHtml(o.shipping_service)} — AWB ${escHtml(o.tracking_awb)}</div>` : ""}
            </div>

            ${o.status === "Pending" ? `
              <div style="display:flex; gap:8px;">
                <button class="btn btn-success btn-sm" data-order-act="accept" data-oid="${o.id}">✓ Accept Order</button>
                <button class="btn btn-danger btn-sm" data-order-act="refuse" data-oid="${o.id}">✕ Refuse / Cancel</button>
              </div>
            ` : ""}

            ${o.status === "Processing" ? `
              <form class="ship-form" data-ship-oid="${o.id}" style="display:flex; gap:8px; flex-wrap:wrap;">
                <select class="filter-select" name="shipping_service" required>
                  <option value="">Select Courier...</option>
                  ${couriers.map((c) => `<option value="${escHtml(c)}">${escHtml(c)}</option>`).join("")}
                </select>
                <input class="input" name="tracking_awb" placeholder="Tracking / AWB Number" style="flex:1; min-width:160px;" required />
                <button class="btn btn-primary btn-sm" type="submit">Mark Shipped →</button>
              </form>
            ` : ""}

            ${o.status === "Shipped" ? `
              <button class="btn btn-success btn-sm" data-order-act="deliver" data-oid="${o.id}">✓ Mark as Delivered</button>
            ` : ""}
          </div>
        `).join("") : `<p style="color:var(--text-muted); font-size:13px;">No orders in ${escHtml(state.sellerOrderTab)}.</p>`}
      </div>
    </div>
  `;

  container.querySelectorAll("[data-order-stage]").forEach((b) => {
    b.addEventListener("click", () => {
      state.sellerOrderTab = b.dataset.orderStage;
      renderSellerOrders(container, orders, refresh);
    });
  });

  container.querySelectorAll("[data-order-act]").forEach((b) => {
    b.addEventListener("click", async () => {
      await apiFetch(`/api/orders/${b.dataset.oid}/${b.dataset.orderAct}`, { method: "POST" });
      await loadBootstrap();
      showToast(`Order updated!`);
      refresh();
    });
  });

  container.querySelectorAll(".ship-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      await apiFetch(`/api/orders/${form.dataset.shipOid}/ship`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          shipping_service: fd.get("shipping_service"),
          tracking_awb: fd.get("tracking_awb"),
        }),
      });
      await loadBootstrap();
      showToast("Order dispatched & moved to Shipped!");
      refresh();
    });
  });
}

function renderSellerPayouts(container, data) {
  container.innerHTML = `
    <div class="mac-panel" style="padding:18px;">
      <h3 style="margin:0 0 12px;">Payouts</h3>
      <div class="stats-grid" style="margin-bottom:16px;">
        <div class="mac-card stat-card"><span class="stat-label">Pending Payout</span><span class="stat-value" style="color:var(--accent);">${formatINR(data.pending_payout)}</span></div>
        <div class="mac-card stat-card"><span class="stat-label">Total Payouts (All-Time)</span><span class="stat-value" style="color:var(--success);">${formatINR(data.total_payouts)}</span></div>
      </div>
      <div style="display:flex; flex-direction:column; gap:8px;">
        ${data.payouts.map((p) => `
          <div class="mac-card" style="padding:12px; display:flex; justify-content:space-between; align-items:center;">
            <div>
              <strong>${escHtml(p.reference_id)}</strong>
              <div style="font-size:11px; color:var(--text-muted);">${new Date(p.created_at).toLocaleDateString()}</div>
            </div>
            <div style="display:flex; align-items:center; gap:8px;">
              <strong>${formatINR(p.amount)}</strong>
              <span class="pill">${escHtml(p.status)}</span>
            </div>
          </div>
        `).join("")}
      </div>
    </div>
  `;
}

function renderSellerDrops(container, drops, listings, seller, refresh) {
  container.innerHTML = `
    <div class="mac-panel" style="padding:18px; margin-bottom:16px;">
      <h3 style="margin:0 0 12px;">Create Curated Drop / Bundle</h3>
      <form id="dropForm" style="display:flex; flex-direction:column; gap:12px;">
        <div class="form-grid two">
          <div class="field"><label>Drop Title</label><input class="input" name="title" placeholder="e.g. Winter Workwear Drop" required /></div>
          <div class="field">
            <label>Release Mode</label>
            <select class="select" name="release_mode" id="dropReleaseSelect">
              <option value="now">Drop Now (Publish Immediately)</option>
              <option value="schedule">Schedule Future Date/Time</option>
            </select>
          </div>
        </div>
        <div class="field hidden" id="dropScheduleField">
          <label>Scheduled Date &amp; Time</label>
          <input class="input" type="datetime-local" name="scheduled_at" />
        </div>
        <div class="field"><label>Description</label><textarea class="textarea" name="description" rows="2" placeholder="Describe the curated collection..."></textarea></div>
        <div class="field">
          <label>Select Items from Your Listings</label>
          <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(210px, 1fr)); gap:8px;">
            ${listings.map((l) => `
              <label class="mac-card" style="padding:8px; display:flex; align-items:center; gap:8px; cursor:pointer;">
                <input type="checkbox" name="item_ids" value="${l.id}" />
                <span style="font-size:12px; font-weight:700;">${escHtml(l.title)}</span>
              </label>
            `).join("")}
          </div>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn btn-accent" type="submit">Save Drop</button>
          <button class="btn btn-ghost" type="button" id="dropAddNewItemBtn">+ Add New Item Directly</button>
        </div>
      </form>
    </div>

    <div class="mac-panel" style="padding:18px;">
      <h3 style="margin:0 0 12px;">Your Drops (${drops.length})</h3>
      <div style="display:flex; flex-direction:column; gap:10px;">
        ${drops.map((d) => `
          <div class="mac-card" style="padding:12px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <strong>${escHtml(d.title)}</strong>
              <span class="pill">${d.is_published ? "LIVE" : `SCHEDULED: ${escHtml(d.scheduled_at || "")}`}</span>
            </div>
            <p style="margin:4px 0; font-size:12px; color:var(--text-secondary);">${escHtml(d.description)}</p>
            <span style="font-size:11px; color:var(--text-muted);">${d.item_ids.length} items bundled</span>
          </div>
        `).join("")}
      </div>
    </div>
  `;

  document.getElementById("dropReleaseSelect").addEventListener("change", (e) => {
    document.getElementById("dropScheduleField").classList.toggle("hidden", e.target.value !== "schedule");
  });
  document.getElementById("dropAddNewItemBtn").addEventListener("click", () => {
    state.sellerTab = "listings";
    state.editingListingId = "new";
    refresh();
  });
  document.getElementById("dropForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const item_ids = fd.getAll("item_ids").map(Number);
    await apiFetch("/api/drops", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        seller_id: seller.id,
        title: fd.get("title"),
        description: fd.get("description"),
        release_mode: fd.get("release_mode"),
        scheduled_at: fd.get("scheduled_at") || null,
        item_ids,
      }),
    });
    await loadBootstrap();
    showToast("Drop saved!");
    refresh();
  });
}

function renderSellerProfile(container, seller, refresh) {
  container.innerHTML = `
    <div class="mac-panel" style="padding:18px;">
      <h3 style="margin:0 0 12px;">Seller Profile &amp; Payout Bank Details</h3>
      <form id="sellerProfileForm" style="display:flex; flex-direction:column; gap:12px;">
        <div class="form-grid two">
          <div class="field"><label>Store Name</label><input class="input" name="store_name" value="${escHtml(seller.store_name)}" required /></div>
          <div class="field"><label>Phone Number</label><input class="input" name="phone" value="${escHtml(seller.phone)}" /></div>
        </div>
        <div class="field"><label>Bio</label><textarea class="textarea" name="bio" rows="2">${escHtml(seller.bio)}</textarea></div>
        <div class="field"><label>Profile Picture URL (or upload below)</label><input class="input" name="pfp_url" id="sellerPfpInput" value="${escHtml(seller.pfp_url)}" /></div>
        <input type="file" id="sellerPfpFile" accept="image/*" />

        <hr style="border:none; border-top:1px solid var(--border-subtle);" />
        <h4 style="margin:0;">Payout Bank Account Details</h4>
        <div class="form-grid two">
          <div class="field"><label>Bank Account Holder</label><input class="input" name="bank_holder" value="${escHtml(seller.bank_holder)}" required /></div>
          <div class="field"><label>Account Number</label><input class="input" name="account_number" value="${escHtml(seller.account_number)}" required /></div>
          <div class="field"><label>IFSC Code</label><input class="input" name="ifsc_code" value="${escHtml(seller.ifsc_code)}" placeholder="e.g. HDFC0001234" required /></div>
        </div>
        <div style="font-size:12px; color:var(--text-muted);">
          Gateway Adapter: Ready for live RazorpayX / Stripe Connect penny-drop verification.
        </div>
        <button class="btn btn-primary" type="submit" style="align-self:flex-start;">Save Profile &amp; Bank Details</button>
      </form>
    </div>
  `;

  document.getElementById("sellerPfpFile").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("kind", "image");
    fd.append("file", file);
    const res = await apiFetch("/api/upload/media", { method: "POST", body: fd });
    document.getElementById("sellerPfpInput").value = res.url;
    showToast("PFP uploaded! Click Save to apply.");
  });

  document.getElementById("sellerProfileForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const res = await apiFetch(`/api/sellers/${seller.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          store_name: fd.get("store_name"),
          phone: fd.get("phone"),
          bio: fd.get("bio"),
          pfp_url: fd.get("pfp_url"),
          bank_holder: fd.get("bank_holder"),
          account_number: fd.get("account_number"),
          ifsc_code: fd.get("ifsc_code"),
        }),
      });
      await loadBootstrap();
      showToast(res.verification?.message || "Seller profile saved!");
      refresh();
    } catch (err) {
      showToast(err.message);
    }
  });
}
