/**
 * Shared API client, global reactive state, and UI helpers.
 */

export const state = {
  bootstrap: null,
  mode: "customer", // 'customer' | 'seller'
  customerView: "home", // 'home' | 'gender' | 'detail' | 'search' | 'sellers' | 'seller-store'
  selectedGender: "Men",
  selectedCategory: "",
  selectedListingId: null,
  selectedSellerId: 1,
  sellerTab: "dashboard", // 'dashboard' | 'listings' | 'orders' | 'payouts' | 'drops' | 'profile'
  sellerOrderTab: "Pending",
  editingListingId: null,
  search: { q: "", gender: "", category: "", size: "" },
  bag: JSON.parse(localStorage.getItem("gc_bag") || "[]"),
  wishlist: JSON.parse(localStorage.getItem("gc_wishlist") || "[]"),
};

export function saveBag() {
  localStorage.setItem("gc_bag", JSON.stringify(state.bag));
  const el = document.getElementById("bagCount");
  if (el) {
    el.textContent = String(state.bag.reduce((sum, item) => sum + item.quantity, 0));
  }
}

export function toggleWishlist(listingId) {
  const idx = state.wishlist.indexOf(listingId);
  if (idx >= 0) state.wishlist.splice(idx, 1);
  else state.wishlist.push(listingId);
  localStorage.setItem("gc_wishlist", JSON.stringify(state.wishlist));
  return idx < 0;
}

export function addItemToBag(item) {
  const existing = state.bag.find((b) => b.listing_id === item.id);
  if (existing) {
    return; // one-of-one piece: already in the bag, never add a second copy
  } else {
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
}

export function lockBodyScroll(locked) {
  document.body.style.overflow = locked ? "hidden" : "";
}

export function isWishlisted(listingId) {
  return state.wishlist.includes(listingId);
}

export function formatINR(amount) {
  return `₹${Number(amount || 0).toLocaleString("en-IN")}`;
}

export function showToast(msg) {
  const el = document.getElementById("toastRoot");
  if (!el) return;
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(window.__gcToastTimer);
  window.__gcToastTimer = setTimeout(() => el.classList.add("hidden"), 2800);
}

export async function apiFetch(url, options = {}) {
  const res = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

export async function loadBootstrap() {
  state.bootstrap = await apiFetch(`/api/bootstrap?seller_id=${state.selectedSellerId}`);
  // Show the Seller switch only to sellers. Customers and signed-out visitors never see it.
  const isSeller = Boolean(state.bootstrap.viewer?.is_seller);
  const sellerBtn = document.getElementById("modeSellerBtn");
  if (sellerBtn) sellerBtn.style.display = isSeller ? "" : "none";
  if (!isSeller && state.mode === "seller") state.mode = "customer";
  saveBag();
  return state.bootstrap;
}

export function escHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
