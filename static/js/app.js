/**
 * Main application entrypoint: Hold-Logo gesture, Search/Filters, Mode Switcher, and Routing.
 */

import { loadBootstrap, showToast, state } from "./api.js";
import { openCustomerAccountDrawer, renderCustomerHome } from "./customer.js";
import { openBagDrawer, renderItemDetail } from "./detail.js";
import { renderSellerWorkspace } from "./seller.js";

const mainView = document.getElementById("mainView");
const modeCustomerBtn = document.getElementById("modeCustomerBtn");
const modeSellerBtn = document.getElementById("modeSellerBtn");

function syncFilterDropdowns() {
  const { config } = state.bootstrap;
  const genderSel = document.getElementById("filterGender");
  const catSel = document.getElementById("filterCategory");
  const sizeSel = document.getElementById("filterSize");

  const g = genderSel.value;
  const cats = g === "Men"
    ? config.mens_categories
    : g === "Women"
      ? config.womens_categories
      : [...new Set([...config.mens_categories, ...config.womens_categories])];

  const prevCat = catSel.value;
  catSel.innerHTML = `<option value="">Category</option>` + cats.map((c) => `<option value="${c}">${c}</option>`).join("");
  if (cats.includes(prevCat)) catSel.value = prevCat;

  const allSizes = [...new Set([...config.sizes.top, ...config.sizes.bottom, ...config.sizes.shoe, ...config.sizes.accessory])];
  const prevSize = sizeSel.value;
  sizeSel.innerHTML = `<option value="">Size</option>` + allSizes.map((s) => `<option value="${s}">${s}</option>`).join("");
  if (allSizes.includes(prevSize)) sizeSel.value = prevSize;
}

function render() {
  modeCustomerBtn.classList.toggle("active", state.mode === "customer");
  modeSellerBtn.classList.toggle("active", state.mode === "seller");

  if (state.mode === "seller") {
    renderSellerWorkspace(mainView, (sellerId) => {
      state.mode = "customer";
      state.selectedSellerId = sellerId;
      state.customerView = "seller-store";
      render();
    });
    return;
  }

  if (state.customerView === "detail" && state.selectedListingId) {
    renderItemDetail(mainView, state.selectedListingId, () => {
      state.customerView = "home";
      state.selectedListingId = null;
      render();
    });
    return;
  }

  renderCustomerHome(mainView, (view, opts = {}) => {
    state.customerView = view;
    if (opts.listingId) state.selectedListingId = opts.listingId;
    window.scrollTo({ top: 0, behavior: "smooth" });
    render();
  });
}

function setupHoldLogoGesture() {
  const btn = document.getElementById("logoHoldBtn");
  const circle = document.getElementById("logoRingCircle");
  const circumference = 126;
  const holdMs = 520;
  let rafId = null;
  let startTs = 0;
  let triggered = false;

  const resetRing = () => {
    cancelAnimationFrame(rafId);
    circle.style.strokeDashoffset = String(circumference);
  };

  const step = (ts) => {
    const elapsed = ts - startTs;
    const progress = Math.min(1, elapsed / holdMs);
    circle.style.strokeDashoffset = String(circumference * (1 - progress));
    if (progress >= 1 && !triggered) {
      triggered = true;
      resetRing();
      openCustomerAccountDrawer();
      return;
    }
    if (!triggered) rafId = requestAnimationFrame(step);
  };

  btn.addEventListener("pointerdown", (e) => {
    if (e.altKey) {
      openCustomerAccountDrawer();
      return;
    }
    triggered = false;
    startTs = performance.now();
    rafId = requestAnimationFrame(step);
  });

  btn.addEventListener("pointerup", () => {
    if (!triggered) {
      resetRing();
      state.mode = "customer";
      state.customerView = "home";
      render();
      showToast("Tip: Press & hold logo to open Account Drawer");
    }
  });
  btn.addEventListener("pointerleave", resetRing);
  btn.addEventListener("pointercancel", resetRing);
}

async function init() {
  await loadBootstrap();
  syncFilterDropdowns();
  setupHoldLogoGesture();

  // Check URL deep links (?item=ID or /@slug)
  const params = new URLSearchParams(window.location.search);
  if (params.get("item")) {
    state.customerView = "detail";
    state.selectedListingId = Number(params.get("item"));
  } else if (window.location.pathname.startsWith("/@")) {
    const slug = window.location.pathname.slice(2);
    const found = state.bootstrap.sellers.find((s) => s.slug === slug);
    if (found) {
      state.selectedSellerId = found.id;
      state.customerView = "seller-store";
    }
  }

  // Search & 3 Filters
  const searchInput = document.getElementById("globalSearchInput");
  const genderSel = document.getElementById("filterGender");
  const catSel = document.getElementById("filterCategory");
  const sizeSel = document.getElementById("filterSize");

  const applySearch = () => {
    state.mode = "customer";
    state.search = {
      q: searchInput.value.trim(),
      gender: genderSel.value,
      category: catSel.value,
      size: sizeSel.value,
    };
    state.customerView = "home";
    render();
  };

  searchInput.addEventListener("input", applySearch);
  genderSel.addEventListener("change", () => {
    syncFilterDropdowns();
    applySearch();
  });
  catSel.addEventListener("change", applySearch);
  sizeSel.addEventListener("change", applySearch);

  modeCustomerBtn.addEventListener("click", () => {
    state.mode = "customer";
    render();
  });
  modeSellerBtn.addEventListener("click", () => {
    state.mode = "seller";
    render();
  });

  document.getElementById("openBagBtn").addEventListener("click", () => {
    openBagDrawer(() => render());
  });

  document.getElementById("footerHelpBtn").addEventListener("click", () => {
    openCustomerAccountDrawer();
  });

  render();
}

init();
