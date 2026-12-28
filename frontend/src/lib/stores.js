import { writable, derived, get } from 'svelte/store';
import { api, getToken, setToken } from './api.js';

// Navigation: 'storefront' | 'orders' | 'irlab'
export const activePage = writable('storefront');

// Auth state
export const authUser = writable(null);
export const tasteProfile = writable({
  wishlist_count: 0,
  order_count: 0,
  wishlist_ids: [],
  ordered_ids: [],
  interacted_wine_ids: [],
  has_taste_profile: false
});
export const authReady = writable(false);

// Modals & Drawers
export const authModalOpen = writable(false);
export const cartDrawerOpen = writable(false);
export const selectedWine = writable(null); // { wine, scrollToSimilar?: boolean }

// Cart & Wishlist state
export const cart = writable({ items: [], item_count: 0, total_qty: 0, subtotal: 0 });
export const wishlistIds = writable(new Set());
export const cartCount = derived(cart, ($c) => $c.total_qty || 0);

// Toast notifications (solid brutalist banner)
export const toasts = writable([]);
let toastSeq = 0;

export function showToast(message, type = 'info') {
  const id = ++toastSeq;
  toasts.update((list) => [...list.slice(-3), { id, message, type }]);
  setTimeout(() => {
    toasts.update((list) => list.filter((t) => t.id !== id));
  }, 3200);
}

// Search state (shared so clicking query history or quick chips works from anywhere)
export const searchState = writable({
  q: '',
  algo: 'hybrid',
  brand: '',
  tier: '',
  sweetness: '',
  min_quality: 3,
  min_alc: 8.4,
  sort: 'relevance',
  top_k: 24
});

export async function refreshUserData() {
  if (!getToken()) {
    cart.set({ items: [], item_count: 0, total_qty: 0, subtotal: 0 });
    wishlistIds.set(new Set());
    tasteProfile.set({
      wishlist_count: 0,
      order_count: 0,
      wishlist_ids: [],
      ordered_ids: [],
      interacted_wine_ids: [],
      has_taste_profile: false
    });
    return;
  }

  try {
    const [meRes, cartRes, wishRes] = await Promise.all([
      api.me(),
      api.getCart(),
      api.getWishlist()
    ]);
    authUser.set(meRes.user);
    tasteProfile.set(meRes.taste_profile);
    cart.set(cartRes);
    wishlistIds.set(new Set((wishRes.items || []).map((w) => w.id)));
  } catch (err) {
    if (err.status === 401) {
      logout(false);
    }
  }
}

export async function initAuth() {
  if (!getToken()) {
    authReady.set(true);
    return;
  }
  await refreshUserData();
  authReady.set(true);
}

export async function applyAuthSession(res) {
  setToken(res.access_token);
  authUser.set(res.user);
  if (res.taste_profile) {
    tasteProfile.set(res.taste_profile);
  }
  await refreshUserData();
}

export function logout(notify = true) {
  setToken('');
  authUser.set(null);
  cart.set({ items: [], item_count: 0, total_qty: 0, subtotal: 0 });
  wishlistIds.set(new Set());
  tasteProfile.set({
    wishlist_count: 0,
    order_count: 0,
    wishlist_ids: [],
    ordered_ids: [],
    interacted_wine_ids: [],
    has_taste_profile: false
  });
  if (get(activePage) === 'orders') {
    activePage.set('storefront');
  }
  if (notify) {
    showToast('Signed out successfully.', 'info');
  }
}

export async function toggleWishlist(wineId) {
  if (!get(authUser)) {
    authModalOpen.set(true);
    showToast('Sign in to save wines and enable Personalized Hybrid Search.', 'warning');
    return;
  }
  const current = get(wishlistIds);
  try {
    if (current.has(wineId)) {
      await api.removeWishlist(wineId);
      showToast('Removed from wishlist.', 'info');
    } else {
      await api.addWishlist(wineId);
      showToast('Added to wishlist — Taste Profile updated.', 'success');
    }
    await refreshUserData();
  } catch (err) {
    showToast(err.message || 'Wishlist update failed.', 'error');
  }
}

export async function addWineToCart(wineId, qty = 1) {
  if (!get(authUser)) {
    authModalOpen.set(true);
    showToast('Sign in to add wines to your cart.', 'warning');
    return;
  }
  try {
    const updated = await api.addToCart(wineId, qty);
    cart.set(updated);
    showToast('Added to cart.', 'success');
  } catch (err) {
    showToast(err.message || 'Could not add to cart.', 'error');
  }
}
