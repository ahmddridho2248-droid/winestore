export function formatIDR(value) {
  const num = Number(value) || 0;
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0
  }).format(num);
}

export function formatScore(score) {
  if (score === undefined || score === null || Number.isNaN(Number(score))) return '0.0000';
  return Number(score).toFixed(4);
}

export function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function highlightTerms(text, terms = []) {
  const safeText = escapeHtml(text);
  if (!terms || terms.length === 0) return safeText;

  // Flatten matched terms (including bigrams) and sort longest first
  const unique = Array.from(
    new Set(
      terms
        .map((t) => (typeof t === 'string' ? t : t?.term || ''))
        .flatMap((t) => (t.includes(' ') ? [t, ...t.split(/\s+/)] : [t]))
        .map((t) => t.trim())
        .filter((t) => t.length >= 2)
    )
  ).sort((a, b) => b.length - a.length);

  if (unique.length === 0) return safeText;

  const escaped = unique.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  const regex = new RegExp(`(${escaped.join('|')})`, 'gi');
  return safeText.replace(regex, '<mark class="kw-highlight">$1</mark>');
}
