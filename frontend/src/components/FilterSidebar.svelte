<script>
  import { createEventDispatcher } from 'svelte';
  import { SlidersHorizontal, RotateCcw } from 'lucide-svelte';

  export let facets = {
    brands: [],
    tiers: ['Grand Reserve', 'Reserve', 'Estate', 'Classic', 'Table Red'],
    sweetness_levels: ['Dry', 'Off-Dry', 'Sweet'],
    quality_range: { min: 3, max: 8 },
    alcohol_range: { min: 8.4, max: 14.9 }
  };

  export let brand = '';
  export let tier = '';
  export let sweetness = '';
  export let min_quality = 3;
  export let min_alc = 8.4;
  export let sort = 'relevance';

  const dispatch = createEventDispatcher();

  const sortOptions = [
    { id: 'relevance', label: 'IR Relevance' },
    { id: 'highest_quality', label: 'Highest Quality' },
    { id: 'lowest_price', label: 'Lowest Price' },
    { id: 'highest_price', label: 'Highest Price' }
  ];

  $: hasActiveFilter =
    brand !== '' ||
    tier !== '' ||
    sweetness !== '' ||
    Number(min_quality) > (facets.quality_range?.min ?? 3) ||
    Number(min_alc) > (facets.alcohol_range?.min ?? 8.4) ||
    sort !== 'relevance';

  function emitChange() {
    dispatch('change', {
      brand,
      tier,
      sweetness,
      min_quality: Number(min_quality),
      min_alc: Number(min_alc),
      sort
    });
  }

  function resetFilters() {
    brand = '';
    tier = '';
    sweetness = '';
    min_quality = facets.quality_range?.min ?? 3;
    min_alc = facets.alcohol_range?.min ?? 8.4;
    sort = 'relevance';
    emitChange();
  }
</script>

<aside class="bg-[#141414] border border-[#2A2A2A] p-5 h-fit lg:sticky lg:top-20">
  <div class="flex items-center justify-between pb-4 mb-5 border-b border-[#2A2A2A]">
    <div class="flex items-center gap-2">
      <SlidersHorizontal class="w-4 h-4 text-[#DC2626]" />
      <h2 class="text-xs font-mono font-bold uppercase tracking-[0.16em] text-[#F5F5F5]">
        Faceted Filters
      </h2>
    </div>
    {#if hasActiveFilter}
      <button
        type="button"
        on:click={resetFilters}
        class="inline-flex items-center gap-1 text-[11px] font-mono text-[#DC2626] hover:text-[#F5F5F5] uppercase tracking-wider transition-colors"
      >
        <RotateCcw class="w-3 h-3" />
        Reset
      </button>
    {/if}
  </div>

  <!-- Sort -->
  <div class="mb-5">
    <label for="filter-sort" class="block text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] mb-2">
      Sort Results
    </label>
    <select
      id="filter-sort"
      bind:value={sort}
      on:change={emitChange}
      class="w-full h-10 px-3 bg-[#1E1E1E] border border-[#2A2A2A] focus:border-[#DC2626] text-xs text-[#F5F5F5] focus:outline-none rounded-none"
    >
      {#each sortOptions as opt}
        <option value={opt.id}>{opt.label}</option>
      {/each}
    </select>
  </div>

  <!-- Brand -->
  <div class="mb-5">
    <label for="filter-brand" class="block text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] mb-2">
      Brand ({facets.brands?.length || 0})
    </label>
    <select
      id="filter-brand"
      bind:value={brand}
      on:change={emitChange}
      class="w-full h-10 px-3 bg-[#1E1E1E] border border-[#2A2A2A] focus:border-[#DC2626] text-xs text-[#F5F5F5] focus:outline-none rounded-none"
    >
      <option value="">All Brands</option>
      {#each facets.brands || [] as b}
        <option value={b}>{b}</option>
      {/each}
    </select>
  </div>

  <!-- Tier -->
  <div class="mb-5">
    <div class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] mb-2">
      Quality Tier
    </div>
    <div class="flex flex-col gap-1.5">
      <button
        type="button"
        on:click={() => {
          tier = '';
          emitChange();
        }}
        class="w-full px-3 py-1.5 text-left text-xs border transition-colors {tier === ''
          ? 'bg-[#450A0A] border-[#DC2626] text-[#F5F5F5]'
          : 'bg-[#0A0A0A] border-[#2A2A2A] text-[#A3A3A3] hover:text-[#F5F5F5]'}"
      >
        All Tiers
      </button>
      {#each facets.tiers || [] as t}
        <button
          type="button"
          on:click={() => {
            tier = tier === t ? '' : t;
            emitChange();
          }}
          class="w-full px-3 py-1.5 text-left text-xs border transition-colors {tier === t
            ? 'bg-[#450A0A] border-[#DC2626] text-[#F5F5F5]'
            : 'bg-[#0A0A0A] border-[#2A2A2A] text-[#A3A3A3] hover:text-[#F5F5F5]'}"
        >
          {t}
        </button>
      {/each}
    </div>
  </div>

  <!-- Sweetness -->
  <div class="mb-6">
    <div class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] mb-2">
      Sweetness Profile
    </div>
    <div class="grid grid-cols-2 gap-1.5">
      <button
        type="button"
        on:click={() => {
          sweetness = '';
          emitChange();
        }}
        class="px-2 py-1.5 text-[11px] font-mono uppercase border transition-colors {sweetness === ''
          ? 'bg-[#B91C1C] border-[#DC2626] text-[#F5F5F5]'
          : 'bg-[#0A0A0A] border-[#2A2A2A] text-[#A3A3A3] hover:text-[#F5F5F5]'}"
      >
        All
      </button>
      {#each facets.sweetness_levels || [] as sw}
        <button
          type="button"
          on:click={() => {
            sweetness = sweetness === sw ? '' : sw;
            emitChange();
          }}
          class="px-2 py-1.5 text-[11px] font-mono uppercase border transition-colors {sweetness === sw
            ? 'bg-[#B91C1C] border-[#DC2626] text-[#F5F5F5]'
            : 'bg-[#0A0A0A] border-[#2A2A2A] text-[#A3A3A3] hover:text-[#F5F5F5]'}"
        >
          {sw}
        </button>
      {/each}
    </div>
  </div>

  <!-- Min Quality Slider -->
  <div class="mb-5 pt-4 border-t border-[#2A2A2A]">
    <div class="flex items-center justify-between mb-2">
      <label for="filter-quality" class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3]">
        Min Quality Rating
      </label>
      <span class="text-xs font-mono font-bold text-[#F5F5F5]">{min_quality}/10</span>
    </div>
    <input
      id="filter-quality"
      type="range"
      min={facets.quality_range?.min ?? 3}
      max={facets.quality_range?.max ?? 8}
      step="1"
      bind:value={min_quality}
      on:change={emitChange}
      class="w-full"
    />
    <div class="flex justify-between mt-1 text-[10px] font-mono text-[#737373]">
      <span>3</span>
      <span>5</span>
      <span>8</span>
    </div>
  </div>

  <!-- Min Alcohol Slider -->
  <div>
    <div class="flex items-center justify-between mb-2">
      <label for="filter-alc" class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3]">
        Min Alcohol (ABV)
      </label>
      <span class="text-xs font-mono font-bold text-[#F5F5F5]">{Number(min_alc).toFixed(1)}%</span>
    </div>
    <input
      id="filter-alc"
      type="range"
      min={facets.alcohol_range?.min ?? 8.4}
      max={facets.alcohol_range?.max ?? 14.9}
      step="0.1"
      bind:value={min_alc}
      on:change={emitChange}
      class="w-full"
    />
    <div class="flex justify-between mt-1 text-[10px] font-mono text-[#737373]">
      <span>{Number(facets.alcohol_range?.min ?? 8.4).toFixed(1)}%</span>
      <span>{Number(facets.alcohol_range?.max ?? 14.9).toFixed(1)}%</span>
    </div>
  </div>
</aside>
