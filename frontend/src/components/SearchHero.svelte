<script>
  import { createEventDispatcher } from 'svelte';
  import { Search, X, CornerDownLeft, Sparkles } from 'lucide-svelte';
  import { api } from '../lib/api.js';

  export let query = '';
  export let algo = 'hybrid';
  export let totalWines = 1143;
  export let loading = false;
  export let personalized = false;

  const dispatch = createEventDispatcher();

  const quickChips = [
    { label: 'penfolds reserve', desc: 'Brand + Tier' },
    { label: 'manis alkohol tinggi', desc: 'ID → EN Bilingual' },
    { label: 'dry pinot noir', desc: 'Varietal' },
    { label: 'acidic citrus estate', desc: 'Tasting Notes' },
    { label: 'penfold resrve', desc: 'Typo Demo' }
  ];

  const algorithms = [
    { id: 'tfidf', label: 'TF-IDF', hint: 'Cosine · N-gram (1,2)' },
    { id: 'bm25', label: 'BM25', hint: 'Okapi Probabilistic' },
    { id: 'hybrid', label: 'HYBRID', hint: 'BM25 + Quality + Profile' }
  ];

  let suggestions = [];
  let showDropdown = false;
  let activeIndex = -1;
  let suggestTimer = null;

  function onInput() {
    activeIndex = -1;
    clearTimeout(suggestTimer);
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      suggestions = [];
      showDropdown = false;
      return;
    }
    suggestTimer = setTimeout(async () => {
      try {
        const res = await api.suggest(trimmed, 6);
        suggestions = res.suggestions || [];
        showDropdown = suggestions.length > 0;
      } catch {
        suggestions = [];
        showDropdown = false;
      }
    }, 150);
  }

  function submitSearch(customQuery = null) {
    if (customQuery !== null) {
      query = customQuery;
    }
    showDropdown = false;
    activeIndex = -1;
    dispatch('search', { q: query, algo });
  }

  function selectAlgo(newAlgo) {
    algo = newAlgo;
    dispatch('algoChange', { algo });
  }

  function clearQuery() {
    query = '';
    suggestions = [];
    showDropdown = false;
    dispatch('search', { q: '', algo });
  }

  function onKeydown(e) {
    if (!showDropdown || suggestions.length === 0) {
      if (e.key === 'Enter') {
        e.preventDefault();
        submitSearch();
      }
      return;
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      activeIndex = (activeIndex + 1) % suggestions.length;
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      activeIndex = activeIndex <= 0 ? suggestions.length - 1 : activeIndex - 1;
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (activeIndex >= 0 && suggestions[activeIndex]) {
        submitSearch(suggestions[activeIndex].label);
      } else {
        submitSearch();
      }
    } else if (e.key === 'Escape') {
      showDropdown = false;
      activeIndex = -1;
    }
  }

  function handleBlur() {
    setTimeout(() => {
      showDropdown = false;
    }, 160);
  }
</script>

<section class="bg-[#0A0A0A] border-b border-[#2A2A2A]">
  <div class="max-w-[1440px] mx-auto px-4 sm:px-6 py-8 sm:py-10">
    <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-6 mb-6">
      <div>
        <div class="inline-flex items-center gap-2 px-2.5 py-1 mb-3 bg-[#141414] border border-[#2A2A2A] text-[10px] font-mono uppercase tracking-[0.2em] text-[#A3A3A3]">
          <span class="w-1.5 h-1.5 bg-[#DC2626]"></span>
          <span>Information Retrieval Engine · Bilingual ID / EN</span>
        </div>
        <h1 class="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight text-[#F5F5F5] leading-[1.08]">
          Precision Wine Discovery.
        </h1>
        <p class="mt-2.5 text-sm sm:text-base text-[#A3A3A3] max-w-2xl">
          Search <span class="font-mono text-[#F5F5F5]">{totalWines.toLocaleString('en-US')}</span> curated bottles using
          <strong class="text-[#F5F5F5] font-semibold">TF-IDF</strong>,
          <strong class="text-[#F5F5F5] font-semibold">Okapi BM25</strong>, or
          <strong class="text-[#F5F5F5] font-semibold">Hybrid Taste Ranking</strong> — in English or Bahasa Indonesia.
        </p>
      </div>

      <!-- Algorithm Pill Toggle -->
      <div class="shrink-0">
        <div class="text-[10px] font-mono uppercase tracking-[0.18em] text-[#A3A3A3] mb-1.5">
          Retrieval Algorithm
        </div>
        <div class="inline-flex border border-[#2A2A2A] bg-[#141414]" role="group" aria-label="Search Algorithm">
          {#each algorithms as item}
            <button
              type="button"
              on:click={() => selectAlgo(item.id)}
              title={item.hint}
              class="px-4 py-2.5 text-xs font-mono font-semibold uppercase tracking-wider border-r last:border-r-0 border-[#2A2A2A] transition-colors {algo === item.id
                ? 'bg-[#B91C1C] text-[#F5F5F5]'
                : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
            >
              {item.label}
            </button>
          {/each}
        </div>
        {#if algo === 'hybrid'}
          <div class="mt-1.5 text-[10px] font-mono flex items-center gap-1.5 {personalized ? 'text-[#DC2626]' : 'text-[#737373]'}">
            <Sparkles class="w-3 h-3" />
            {#if personalized}
              <span>Personalized: 0.70 Text + 0.15 Quality + 0.15 Profile</span>
            {:else}
              <span>Default: 0.85 Text + 0.15 Quality (Login &amp; wishlist to personalize)</span>
            {/if}
          </div>
        {/if}
      </div>
    </div>

    <!-- Search Input -->
    <div class="relative max-w-4xl">
      <form on:submit|preventDefault={() => submitSearch()} class="flex items-stretch">
        <div class="relative flex-1">
          <Search
            class="w-5 h-5 text-[#737373] absolute left-4 top-1/2 -translate-y-1/2 pointer-events-none"
          />
          <input
            type="text"
            bind:value={query}
            on:input={onInput}
            on:keydown={onKeydown}
            on:focus={() => {
              if (suggestions.length > 0) showDropdown = true;
            }}
            on:blur={handleBlur}
            placeholder='Try "penfolds reserve", "manis alkohol tinggi", or "dry pinot noir"...'
            class="w-full h-14 pl-12 pr-10 bg-[#141414] border border-[#2A2A2A] focus:border-[#DC2626] text-base text-[#F5F5F5] placeholder-[#737373] focus:outline-none rounded-none transition-colors"
            aria-label="Search wines"
          />
          {#if query}
            <button
              type="button"
              on:click={clearQuery}
              class="absolute right-3 top-1/2 -translate-y-1/2 p-1 text-[#737373] hover:text-[#F5F5F5]"
              aria-label="Clear search"
            >
              <X class="w-4 h-4" />
            </button>
          {/if}

          <!-- Autocomplete Dropdown -->
          {#if showDropdown && suggestions.length > 0}
            <ul
              class="absolute left-0 right-0 top-full z-30 bg-[#1E1E1E] border border-t-0 border-[#DC2626] divide-y divide-[#2A2A2A]"
            >
              {#each suggestions as item, idx}
                <li>
                  <button
                    type="button"
                    on:mousedown|preventDefault={() => submitSearch(item.label)}
                    class="w-full px-4 py-2.5 flex items-center justify-between text-left transition-colors {activeIndex === idx
                      ? 'bg-[#450A0A] text-[#F5F5F5]'
                      : 'text-[#F5F5F5] hover:bg-[#141414]'}"
                  >
                    <span class="text-sm truncate">{item.label}</span>
                    <span class="ml-3 shrink-0 px-1.5 py-0.5 text-[10px] font-mono uppercase border border-[#2A2A2A] bg-[#0A0A0A] text-[#A3A3A3]">
                      {item.type}
                    </span>
                  </button>
                </li>
              {/each}
            </ul>
          {/if}
        </div>

        <button
          type="submit"
          disabled={loading}
          class="h-14 px-6 sm:px-8 bg-[#B91C1C] hover:bg-[#DC2626] disabled:opacity-60 text-[#F5F5F5] text-xs font-mono font-bold uppercase tracking-[0.16em] border border-l-0 border-[#DC2626] flex items-center gap-2 transition-colors shrink-0"
        >
          <span>{loading ? 'Searching...' : 'Search'}</span>
          <CornerDownLeft class="w-3.5 h-3.5 hidden sm:inline" />
        </button>
      </form>
    </div>

    <!-- Quick Chips -->
    <div class="mt-4 flex flex-wrap items-center gap-2">
      <span class="text-[10px] font-mono uppercase tracking-[0.18em] text-[#A3A3A3] mr-1">
        Quick Try:
      </span>
      {#each quickChips as chip}
        <button
          type="button"
          on:click={() => submitSearch(chip.label)}
          class="px-2.5 py-1 bg-[#141414] hover:bg-[#450A0A] border border-[#2A2A2A] hover:border-[#DC2626] text-xs text-[#A3A3A3] hover:text-[#F5F5F5] transition-colors flex items-center gap-2"
        >
          <span class="font-mono text-[#F5F5F5]">"{chip.label}"</span>
          <span class="text-[10px] text-[#737373] hidden sm:inline">{chip.desc}</span>
        </button>
      {/each}
    </div>
  </div>
</section>
