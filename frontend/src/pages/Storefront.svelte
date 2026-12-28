<script>
  import { onMount } from 'svelte';
  import { ChevronDown, ChevronUp, AlertTriangle, Clock, FileSearch, Sparkles, ArrowRight } from 'lucide-svelte';
  import { api } from '../lib/api.js';
  import { searchState, authUser, tasteProfile } from '../lib/stores.js';
  import SearchHero from '../components/SearchHero.svelte';
  import FilterSidebar from '../components/FilterSidebar.svelte';
  import WineCard from '../components/WineCard.svelte';

  let facets = {
    brands: [],
    tiers: ['Grand Reserve', 'Reserve', 'Estate', 'Classic', 'Table Red'],
    sweetness_levels: ['Dry', 'Off-Dry', 'Sweet'],
    quality_range: { min: 3, max: 8 },
    alcohol_range: { min: 8.4, max: 14.9 },
    total_wines: 1143
  };

  let results = [];
  let totalResults = 0;
  let latencyMs = 0;
  let didYouMean = null;
  let personalized = false;
  let trace = null;
  let showTrace = false;
  let loading = false;
  let errorMsg = '';

  let state = { ...$searchState };
  let lastAuthSig = '';
  let mounted = false;

  // Keep synced if another page (e.g. Search History) updates searchState
  $: if (mounted && $searchState.q !== state.q && $searchState._fromExternal) {
    state = { ...$searchState };
    searchState.update((s) => ({ ...s, _fromExternal: false }));
    runSearch();
  }

  // Re-run search when auth user or taste profile changes (for live Personalized Hybrid Boost)
  $: authSig = `${$authUser?.id || 'guest'}:${($tasteProfile?.interacted_wine_ids || []).join(',')}`;
  $: if (mounted && authSig !== lastAuthSig) {
    lastAuthSig = authSig;
    if (state.algo === 'hybrid') {
      runSearch();
    }
  }

  async function loadFacets() {
    try {
      facets = await api.facets();
    } catch {
      // keep defaults
    }
  }

  async function runSearch() {
    loading = true;
    errorMsg = '';
    searchState.set({ ...state });
    try {
      const res = await api.search({
        q: state.q,
        algo: state.algo,
        brand: state.brand,
        tier: state.tier,
        sweetness: state.sweetness,
        min_quality: state.min_quality > 3 ? state.min_quality : undefined,
        min_alc: state.min_alc > 8.4 ? state.min_alc : undefined,
        sort: state.sort,
        top_k: state.top_k
      });
      results = res.results || [];
      totalResults = res.total_results || 0;
      latencyMs = res.latency_ms ?? 0;
      didYouMean = res.did_you_mean || null;
      personalized = Boolean(res.personalized);
      trace = res.trace || null;
    } catch (err) {
      errorMsg = err.message || 'Failed to execute search.';
      results = [];
      totalResults = 0;
    } finally {
      loading = false;
    }
  }

  function handleSearch(e) {
    state.q = e.detail.q;
    state.algo = e.detail.algo;
    state.top_k = 24;
    runSearch();
  }

  function handleAlgoChange(e) {
    state.algo = e.detail.algo;
    runSearch();
  }

  function handleFilterChange(e) {
    state = { ...state, ...e.detail, top_k: 24 };
    runSearch();
  }

  function applySuggestion(suggested) {
    state.q = suggested;
    runSearch();
  }

  function loadMore() {
    state.top_k = Math.min(state.top_k + 24, 144);
    runSearch();
  }

  onMount(async () => {
    await loadFacets();
    lastAuthSig = `${$authUser?.id || 'guest'}:${($tasteProfile?.interacted_wine_ids || []).join(',')}`;
    mounted = true;
    await runSearch();
  });
</script>

<SearchHero
  bind:query={state.q}
  bind:algo={state.algo}
  totalWines={facets.total_wines || 1143}
  {loading}
  {personalized}
  on:search={handleSearch}
  on:algoChange={handleAlgoChange}
/>

<!-- Collapsible IR Pipeline Strip -->
<section class="bg-[#141414] border-b border-[#2A2A2A]">
  <div class="max-w-[1440px] mx-auto px-4 sm:px-6 py-3">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-wrap items-center gap-3 text-xs font-mono">
        <span class="inline-flex items-center gap-1.5 text-[#F5F5F5]">
          <FileSearch class="w-3.5 h-3.5 text-[#DC2626]" />
          <strong>{totalResults.toLocaleString('en-US')}</strong>
          <span class="text-[#737373]">documents</span>
        </span>
        <span class="text-[#2A2A2A]">|</span>
        <span class="inline-flex items-center gap-1.5 text-[#F5F5F5]">
          <Clock class="w-3.5 h-3.5 text-[#A3A3A3]" />
          <span>{Number(latencyMs).toFixed(2)} ms</span>
        </span>
        <span class="text-[#2A2A2A]">|</span>
        <span class="px-1.5 py-0.5 text-[10px] uppercase bg-[#0A0A0A] border border-[#2A2A2A] text-[#F5F5F5]">
          {state.algo}
        </span>
        {#if personalized}
          <span class="inline-flex items-center gap-1 px-2 py-0.5 text-[10px] uppercase bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">
            <Sparkles class="w-3 h-3 text-[#DC2626]" />
            Personalized Boost
          </span>
        {/if}
      </div>

      <button
        type="button"
        on:click={() => (showTrace = !showTrace)}
        class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[#0A0A0A] hover:bg-[#1E1E1E] border border-[#2A2A2A] hover:border-[#DC2626] text-[11px] font-mono uppercase tracking-wider text-[#F5F5F5] transition-colors"
      >
        <span>View Preprocessing Trace</span>
        {#if showTrace}
          <ChevronUp class="w-3.5 h-3.5" />
        {:else}
          <ChevronDown class="w-3.5 h-3.5" />
        {/if}
      </button>
    </div>

    <!-- Did You Mean Banner -->
    {#if didYouMean}
      <div class="mt-3 px-4 py-2.5 bg-[#450A0A] border border-[#DC2626] flex flex-wrap items-center gap-2 text-xs font-mono text-[#F5F5F5]">
        <AlertTriangle class="w-4 h-4 text-[#DC2626] shrink-0" />
        <span>Did you mean:</span>
        <button
          type="button"
          on:click={() => applySuggestion(didYouMean)}
          class="underline font-bold text-[#F5F5F5] hover:text-[#DC2626] transition-colors"
        >
          "{didYouMean}"
        </button>
        <span class="text-[#A3A3A3]">? (Click to re-search corrected query)</span>
      </div>
    {/if}

    <!-- Expanded Preprocessing Trace -->
    {#if showTrace && trace}
      <div class="mt-3 p-4 bg-[#0A0A0A] border border-[#2A2A2A] grid grid-cols-1 md:grid-cols-5 gap-3 text-xs font-mono">
        <div class="p-3 bg-[#141414] border border-[#2A2A2A]">
          <div class="text-[10px] text-[#737373] uppercase mb-1.5">1. Raw Query</div>
          <div class="text-[#F5F5F5] break-words">{trace.raw_query || '— (browse mode)'}</div>
        </div>
        <div class="p-3 bg-[#141414] border border-[#2A2A2A]">
          <div class="text-[10px] text-[#737373] uppercase mb-1.5">2. Tokenized</div>
          <div class="flex flex-wrap gap-1">
            {#if trace.tokenized?.length}
              {#each trace.tokenized as tok}
                <span class="px-1.5 py-0.5 bg-[#1E1E1E] border border-[#2A2A2A] text-[#F5F5F5]">{tok}</span>
              {/each}
            {:else}
              <span class="text-[#737373]">—</span>
            {/if}
          </div>
        </div>
        <div class="p-3 bg-[#141414] border border-[#2A2A2A]">
          <div class="text-[10px] text-[#737373] uppercase mb-1.5">3. Stopwords Removed</div>
          <div class="flex flex-wrap gap-1">
            {#if trace.removed_stopwords?.length}
              {#each trace.removed_stopwords as sw}
                <span class="px-1.5 py-0.5 bg-[#0A0A0A] border border-[#2A2A2A] text-[#737373] line-through">{sw}</span>
              {/each}
            {:else}
              <span class="text-[#737373]">None</span>
            {/if}
          </div>
        </div>
        <div class="p-3 bg-[#141414] border border-[#2A2A2A]">
          <div class="text-[10px] text-[#737373] uppercase mb-1.5">4. Bilingual Expansion</div>
          <div class="space-y-1">
            {#if trace.expansions?.length}
              {#each trace.expansions as exp}
                <div class="flex flex-wrap items-center gap-1 text-[11px]">
                  <span class="text-[#DC2626] font-bold">{exp.source}</span>
                  <ArrowRight class="w-3 h-3 text-[#737373]" />
                  <span class="text-[#F5F5F5]">{exp.expanded_to.join(', ')}</span>
                </div>
              {/each}
            {:else}
              <span class="text-[#737373]">No expansion triggered</span>
            {/if}
          </div>
        </div>
        <div class="p-3 bg-[#141414] border border-[#DC2626]">
          <div class="text-[10px] text-[#DC2626] uppercase mb-1.5">5. Final Query Terms</div>
          <div class="flex flex-wrap gap-1">
            {#if trace.final_terms?.length}
              {#each trace.final_terms as ft}
                <span class="px-1.5 py-0.5 bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">{ft}</span>
              {/each}
            {:else}
              <span class="text-[#737373]">—</span>
            {/if}
          </div>
        </div>
      </div>
    {/if}
  </div>
</section>

<!-- Main Catalog Layout -->
<main class="max-w-[1440px] mx-auto px-4 sm:px-6 py-8">
  <div class="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-6">
    <FilterSidebar
      {facets}
      bind:brand={state.brand}
      bind:tier={state.tier}
      bind:sweetness={state.sweetness}
      bind:min_quality={state.min_quality}
      bind:min_alc={state.min_alc}
      bind:sort={state.sort}
      on:change={handleFilterChange}
    />

    <div>
      {#if errorMsg}
        <div class="p-4 bg-[#450A0A] border border-[#DC2626] text-xs font-mono text-[#F5F5F5] mb-6">
          Error: {errorMsg}
        </div>
      {/if}

      {#if loading}
        <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {#each Array(6) as _}
            <div class="h-80 bg-[#141414] border border-[#2A2A2A] animate-pulse"></div>
          {/each}
        </div>
      {:else if results.length === 0}
        <div class="py-16 px-6 bg-[#141414] border border-[#2A2A2A] text-center">
          <h3 class="font-serif text-2xl font-bold text-[#F5F5F5]">No Matching Wines Found</h3>
          <p class="mt-2 text-sm text-[#A3A3A3]">
            {#if didYouMean}
              Try searching for
              <button
                type="button"
                on:click={() => applySuggestion(didYouMean)}
                class="font-mono text-[#DC2626] underline font-bold"
              >
                "{didYouMean}"
              </button>
              instead.
            {:else}
              Try broadening your search terms or clearing active sidebar filters.
            {/if}
          </p>
        </div>
      {:else}
        <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {#each results as wine (wine.id)}
            <WineCard {wine} hasQuery={Boolean(state.q.trim())} />
          {/each}
        </div>

        {#if results.length < totalResults}
          <div class="mt-8 flex flex-col items-center gap-2">
            <div class="text-[11px] font-mono text-[#737373]">
              Showing {results.length} of {totalResults.toLocaleString('en-US')} matched bottles
            </div>
            <button
              type="button"
              on:click={loadMore}
              class="px-8 py-3 bg-[#141414] hover:bg-[#B91C1C] border border-[#2A2A2A] hover:border-[#DC2626] text-xs font-mono font-bold uppercase tracking-[0.18em] text-[#F5F5F5] transition-colors"
            >
              Load More Results
            </button>
          </div>
        {/if}
      {/if}
    </div>
  </div>
</main>
