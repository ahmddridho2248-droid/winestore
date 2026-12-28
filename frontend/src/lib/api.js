const API_BASE = '/api';
const TOKEN_KEY = 'winestoreqt_jwt';

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || '';
  } catch {
    return '';
  }
}

export function setToken(token) {
  try {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {})
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers
  });

  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (!res.ok) {
    const err = new Error(data?.detail || data?.message || `HTTP ${res.status}`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  // Auth
  register: (name, email, password) =>
    request('/auth/register', { method: 'POST', body: JSON.stringify({ name, email, password }) }),
  login: (email, password) =>
    request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: () => request('/auth/me'),

  // Search & Discovery
  facets: () => request('/facets'),
  search: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') {
        qs.set(k, String(v));
      }
    });
    return request(`/search?${qs.toString()}`);
  },
  suggest: (q, limit = 6) => request(`/suggest?q=${encodeURIComponent(q)}&limit=${limit}`),
  getWine: (id) => request(`/wines/${id}`),
  getSimilar: (id, topK = 6) => request(`/wines/${id}/similar?top_k=${topK}`),

  // IR Lab
  compare: (q, topK = 10) =>
    request(`/ir-lab/compare?q=${encodeURIComponent(q)}&top_k=${topK}`),
  evaluate: () => request('/ir-lab/evaluate'),

  // Wishlist
  getWishlist: () => request('/wishlist'),
  addWishlist: (wineId) =>
    request('/wishlist', { method: 'POST', body: JSON.stringify({ wine_id: wineId }) }),
  removeWishlist: (wineId) => request(`/wishlist/${wineId}`, { method: 'DELETE' }),

  // Cart
  getCart: () => request('/cart'),
  addToCart: (wineId, qty = 1) =>
    request('/cart', { method: 'POST', body: JSON.stringify({ wine_id: wineId, qty }) }),
  updateCart: (wineId, qty) =>
    request(`/cart/${wineId}`, { method: 'PATCH', body: JSON.stringify({ qty }) }),
  removeFromCart: (wineId) => request(`/cart/${wineId}`, { method: 'DELETE' }),
  clearCart: () => request('/cart', { method: 'DELETE' }),

  // Orders & History
  getOrders: () => request('/orders'),
  checkout: () => request('/orders', { method: 'POST' }),
  getHistory: (limit = 30) => request(`/history?limit=${limit}`),

  // Admin
  adminListWines: (q = '', limit = 50, offset = 0) =>
    request(`/admin/wines?q=${encodeURIComponent(q)}&limit=${limit}&offset=${offset}`),
  adminCreateWine: (payload) =>
    request('/admin/wines', { method: 'POST', body: JSON.stringify(payload) }),
  adminUpdateWine: (id, payload) =>
    request(`/admin/wines/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  adminDeleteWine: (id) => request(`/admin/wines/${id}`, { method: 'DELETE' }),
  adminAnalytics: () => request('/admin/analytics')
};
