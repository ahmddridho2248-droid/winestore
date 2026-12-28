<script>
  import { tick } from 'svelte';
  import { X, Heart, ShoppingBag, FlaskConical, GitCompareArrows } from 'lucide-svelte';
  import { api } from '../lib/api.js';
  import { formatIDR, formatScore } from '../lib/format.js';
  import {
    selectedWine,
    wishlistIds,
    toggleWishlist,
    addWineToCart
  } from '../lib/stores.js';

  const CHEMICAL_SPECS = [
    { key: 'fixed_acidity', label: 'Fixed Acidity', max: 16, unit: 'g/L' },
    { key: 'volatile_acidity', label: 'Volatile Acidity', max: 1.6, unit: 'g/L' },
    { key: 'citric_acid', label: 'Citric Acid', max: 1.0, unit: 'g/L' },
    { key: 'residual_sugar', label: 'Residual Sugar', max: 16, unit: 'g/L' },
    { key: 'chlorides', label: 'Chlorides', max: 0.62, unit: 'g/L' },
    { key: 'free_sulfur_dioxide', label: 'Free SO₂', max: 72, unit: 'mg/L' },
    { key: 'total_sulfur_dioxide', label: 'Total SO₂', max: 290, unit: 'mg/L' },
    { key: 'density', label: 'Density', min: 0.99, max: 1.005, unit: 'g/cm³' },
    { key: 'pH', label: 'pH Level', min: 2.7, max: 4.05, unit: '' },
    { key: 'sulphates', label: 'Sulphates', max: 2.0, unit: 'g/L' },
    { key: 'alcohol', label: 'Alcohol (ABV)', min: 8.0, max: 15.0, unit: '%' }
  ];

  let similarWines = [];
  let loadingSimilar = false;
  let lastLoadedId = null;
  let similarSectionEl;
  let modalScrollEl;

  $: payload = $selectedWine;
  $: wine = payload?.wine || null;
  $: isWishlisted = wine ? $wishlistIds.has(wine.id) : false;

  $: if (wine && wine.id !== lastLoadedId) {
    lastLoadedId = wine.id;
    loadSimilar(wine.id, payload?.scrollToSimilar);
  }

  $: if (!wine) {
    lastLoadedId = null;
    similarWines = [];
  }

  async function loadSimilar(wineId, shouldScroll = false) {
    loadingSimilar = true;
    similarWines = [];
    try {
      const res = await api.getSimilar(wineId, 6);
      similarWines = res.similar_wines || [];
    } catch {
      similarWines = [];
    } finally {
      loadingSimilar = false;
    }

    if (shouldScroll) {
      await tick();
      similarSectionEl?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } else if (modalScrollEl) {
      modalScrollEl.scrollTop = 0;
    }
  }

  function close() {
    selectedWine.set(null);
  }

  function getPct(val, spec) {
    const min = spec.min ?? 0;
    const max = spec.max ?? 1;
    return Math.max(2, Math.min(100, ((Number(val) - min) / (max - min)) * 100));
  }

  function maxTermWeight(terms) {
    if (!terms || terms.length === 0) return 1;
    return Math.max(...terms.map((t) => Number(t.weight) || 0.001), 0.001);
  }

  function onKeydown(e) {
    if (e.key === 'Escape' && wine) close();
  }
</script>

<svelte:window on:keydown={onKeydown} />

{#if wine}
  <div
    class="fixed inset-0 z-50 bg-black/85 flex items-center justify-center p-2 sm:p-6"
    on:click|self={close}
    role="dialog"
    aria-modal="true"
    aria-label={wine.wine_name}
  >
    <div
      class="bg-[#141414] border border-[#DC2626] w-full max-w-5xl max-h-[92vh] flex flex-col overflow-hidden"
    >
      <!-- Header -->
      <div class="px-5 sm:px-6 py-4 bg-[#0A0A0A] border-b border-[#2A2A2A] flex items-start justify-between gap-4">
        <div class="min-w-0">
          <div class="flex flex-wrap items-center gap-2 mb-1.5">
            <span class="text-[10px] font-mono uppercase tracking-[0.18em] text-[#A3A3A3]">
              {wine.brand}
            </span>
            <span class="px-1.5 py-0.5 text-[10px] font-mono uppercase bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">
              {wine.tier}
            </span>
            <span class="px-1.5 py-0.5 text-[10px] font-mono uppercase bg-[#1E1E1E] border border-[#2A2A2A] text-[#A3A3A3]">
              {wine.sweetness_level}
            </span>
            {#if wine.rank}
              <span class="px-1.5 py-0.5 text-[10px] font-mono font-bold bg-[#B91C1C] text-[#F5F5F5]">
                RANK #{wine.rank} · {formatScore(wine.score)}
              </span>
            {/if}
          </div>
          <h2 class="font-serif text-xl sm:text-2xl font-bold text-[#F5F5F5] leading-tight">
            {wine.wine_name}
          </h2>
        </div>

        <button
          type="button"
          on:click={close}
          class="shrink-0 w-9 h-9 flex items-center justify-center bg-[#141414] border border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#F5F5F5] transition-colors"
          aria-label="Close modal"
        >
          <X class="w-5 h-5" />
        </button>
      </div>

      <!-- Body -->
      <div bind:this={modalScrollEl} class="overflow-y-auto flex-1 p-5 sm:p-6 space-y-6">
        <!-- Overview + Actions -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div class="md:col-span-2 bg-[#0A0A0A] border border-[#2A2A2A] p-4 sm:p-5">
            <div class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#737373] mb-2">
              Tasting Notes &amp; Profile
            </div>
            <p class="text-sm text-[#F5F5F5] leading-relaxed">{wine.description}</p>
            <div class="mt-4 pt-3 border-t border-[#2A2A2A] grid grid-cols-3 gap-3 font-mono text-xs">
              <div>
                <div class="text-[10px] text-[#737373] uppercase">Quality Score</div>
                <div class="text-base font-bold text-[#F5F5F5]">{wine.quality} / 10</div>
              </div>
              <div>
                <div class="text-[10px] text-[#737373] uppercase">Alcohol (ABV)</div>
                <div class="text-base font-bold text-[#F5F5F5]">{Number(wine.alcohol).toFixed(1)}%</div>
              </div>
              <div>
                <div class="text-[10px] text-[#737373] uppercase">Residual Sugar</div>
                <div class="text-base font-bold text-[#F5F5F5]">{Number(wine.residual_sugar).toFixed(1)} g/L</div>
              </div>
            </div>
          </div>

          <div class="bg-[#0A0A0A] border border-[#2A2A2A] p-4 sm:p-5 flex flex-col justify-between">
            <div>
              <div class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#737373] mb-1">
                Retail Price
              </div>
              <div class="font-mono text-2xl font-bold text-[#F5F5F5] tabular-nums">
                {formatIDR(wine.price)}
              </div>
              <div class="mt-1 text-xs font-mono {wine.stock <= 5 ? 'text-[#DC2626]' : 'text-[#A3A3A3]'}">
                Available Stock: {wine.stock} bottles
              </div>
            </div>

            <div class="mt-5 flex flex-col gap-2">
              <button
                type="button"
                disabled={wine.stock <= 0}
                on:click={() => addWineToCart(wine.id, 1)}
                class="h-10 w-full bg-[#B91C1C] hover:bg-[#DC2626] disabled:bg-[#2A2A2A] disabled:text-[#737373] text-[#F5F5F5] text-xs font-mono font-bold uppercase tracking-widest flex items-center justify-center gap-2 transition-colors"
              >
                <ShoppingBag class="w-4 h-4" />
                <span>{wine.stock <= 0 ? 'Out of Stock' : 'Add to Cart'}</span>
              </button>
              <button
                type="button"
                on:click={() => toggleWishlist(wine.id)}
                class="h-10 w-full border text-xs font-mono font-semibold uppercase tracking-widest flex items-center justify-center gap-2 transition-colors {isWishlisted
                  ? 'bg-[#450A0A] border-[#DC2626] text-[#F5F5F5]'
                  : 'bg-[#141414] border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#F5F5F5]'}"
              >
                <Heart class="w-4 h-4" fill={isWishlisted ? '#DC2626' : 'none'} />
                <span>{isWishlisted ? 'Saved in Wishlist' : 'Save to Wishlist'}</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Score Breakdown (Why #N?) -->
        {#if (wine.matched_terms && wine.matched_terms.length > 0) || wine.score_breakdown}
          <div class="bg-[#0A0A0A] border border-[#2A2A2A] p-4 sm:p-5">
            <div class="flex items-center gap-2 mb-3">
              <FlaskConical class="w-4 h-4 text-[#DC2626]" />
              <h3 class="text-xs font-mono font-bold uppercase tracking-[0.16em] text-[#F5F5F5]">
                Score Breakdown — Explainable Ranking {wine.rank ? `(Why #${wine.rank}?)` : ''}
              </h3>
            </div>

            {#if wine.score_breakdown}
              <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-4 font-mono text-xs">
                <div class="bg-[#141414] border border-[#2A2A2A] p-3">
                  <div class="text-[10px] text-[#737373] uppercase">
                    BM25 Text ({Math.round((wine.score_breakdown.weights?.text ?? 0.85) * 100)}%)
                  </div>
                  <div class="text-base font-bold text-[#F5F5F5]">
                    {formatScore(wine.score_breakdown.text_score)}
                  </div>
                </div>
                <div class="bg-[#141414] border border-[#2A2A2A] p-3">
                  <div class="text-[10px] text-[#737373] uppercase">
                    Quality Norm ({Math.round((wine.score_breakdown.weights?.quality ?? 0.15) * 100)}%)
                  </div>
                  <div class="text-base font-bold text-[#F5F5F5]">
                    {formatScore(wine.score_breakdown.quality_score)}
                  </div>
                </div>
                <div class="bg-[#141414] border {wine.score_breakdown.weights?.profile > 0 ? 'border-[#DC2626]' : 'border-[#2A2A2A]'} p-3">
                  <div class="text-[10px] text-[#737373] uppercase">
                    User Taste Profile ({Math.round((wine.score_breakdown.weights?.profile ?? 0) * 100)}%)
                  </div>
                  <div class="text-base font-bold {wine.score_breakdown.weights?.profile > 0 ? 'text-[#DC2626]' : 'text-[#737373]'}">
                    {formatScore(wine.score_breakdown.profile_score)}
                  </div>
                </div>
              </div>
            {/if}

            {#if wine.matched_terms && wine.matched_terms.length > 0}
              {@const maxW = maxTermWeight(wine.matched_terms)}
              <div class="text-[10px] font-mono uppercase tracking-[0.14em] text-[#737373] mb-2">
                Matched Term Contributions
              </div>
              <div class="space-y-2">
                {#each wine.matched_terms as mt}
                  <div class="grid grid-cols-[120px_1fr_70px] sm:grid-cols-[160px_1fr_80px] items-center gap-3 text-xs font-mono">
                    <span class="px-2 py-0.5 bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5] truncate">
                      {mt.term}
                    </span>
                    <div class="h-2.5 bg-[#1E1E1E] border border-[#2A2A2A]">
                      <div
                        class="h-full bg-[#B91C1C]"
                        style="width: {Math.max(4, Math.min(100, (Number(mt.weight) / maxW) * 100))}%"
                      ></div>
                    </div>
                    <span class="text-right text-[#F5F5F5] tabular-nums">
                      {Number(mt.weight).toFixed(4)}
                    </span>
                  </div>
                {/each}
              </div>
            {/if}
          </div>
        {/if}

        <!-- 11 Chemical Composition Bars -->
        <div class="bg-[#0A0A0A] border border-[#2A2A2A] p-4 sm:p-5">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-xs font-mono font-bold uppercase tracking-[0.16em] text-[#F5F5F5]">
              11 Chemical Composition Parameters
            </h3>
            <span class="text-[10px] font-mono text-[#737373] uppercase">
              Normalized Scale Bars
            </span>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-3">
            {#each CHEMICAL_SPECS as spec}
              {@const val = wine[spec.key]}
              {@const pct = getPct(val, spec)}
              <div>
                <div class="flex justify-between text-[11px] font-mono mb-1">
                  <span class="text-[#A3A3A3]">{spec.label}</span>
                  <span class="text-[#F5F5F5] tabular-nums">
                    {Number(val).toFixed(spec.key === 'density' ? 4 : spec.key === 'chlorides' ? 3 : 2)}
                    {#if spec.unit}
                      <span class="text-[#737373]">{spec.unit}</span>
                    {/if}
                  </span>
                </div>
                <div class="h-2 bg-[#1E1E1E] border border-[#2A2A2A]">
                  <div class="h-full bg-[#DC2626]" style="width: {pct}%"></div>
                </div>
              </div>
            {/each}
          </div>
        </div>

        <!-- Similar Wines by Chemical Profile -->
        <div bind:this={similarSectionEl} class="bg-[#0A0A0A] border border-[#2A2A2A] p-4 sm:p-5">
          <div class="flex items-center justify-between mb-4">
            <div class="flex items-center gap-2">
              <GitCompareArrows class="w-4 h-4 text-[#DC2626]" />
              <h3 class="text-xs font-mono font-bold uppercase tracking-[0.16em] text-[#F5F5F5]">
                Similar Wines by Chemical Profile (Cosine Similarity)
              </h3>
            </div>
            <span class="text-[10px] font-mono text-[#737373]">
              StandardScaler · 12 Features
            </span>
          </div>

          {#if loadingSimilar}
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {#each Array(6) as _}
                <div class="h-28 bg-[#141414] border border-[#2A2A2A] animate-pulse"></div>
              {/each}
            </div>
          {:else if similarWines.length === 0}
            <p class="text-xs text-[#737373]">No similar wines available.</p>
          {:else}
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {#each similarWines as sim}
                <button
                  type="button"
                  on:click={() => selectedWine.set({ wine: sim, scrollToSimilar: false })}
                  class="text-left p-3.5 bg-[#141414] border border-[#2A2A2A] hover:border-[#DC2626] transition-colors flex flex-col justify-between"
                >
                  <div>
                    <div class="flex items-center justify-between gap-2 mb-1.5">
                      <span class="text-[10px] font-mono uppercase text-[#737373] truncate">
                        {sim.brand}
                      </span>
                      <span class="shrink-0 px-1.5 py-0.5 text-[10px] font-mono font-bold bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">
                        {sim.similarity_pct}% MATCH
                      </span>
                    </div>
                    <div class="font-serif text-sm font-bold text-[#F5F5F5] line-clamp-2 leading-snug">
                      {sim.wine_name}
                    </div>
                  </div>
                  <div class="mt-3 pt-2 border-t border-[#2A2A2A] flex items-center justify-between text-[10px] font-mono text-[#A3A3A3]">
                    <span>ABV {Number(sim.alcohol).toFixed(1)}% · Q{sim.quality}</span>
                    <span class="text-[#F5F5F5]">{formatIDR(sim.price)}</span>
                  </div>
                </button>
              {/each}
            </div>
          {/if}
        </div>
      </div>
    </div>
  </div>
{/if}
