<script>
  import { Heart, ShoppingBag, GitCompareArrows } from 'lucide-svelte';
  import { formatIDR, formatScore, highlightTerms } from '../lib/format.js';
  import { wishlistIds, toggleWishlist, addWineToCart, selectedWine } from '../lib/stores.js';

  export let wine;
  export let hasQuery = false;

  $: isWishlisted = $wishlistIds.has(wine.id);
  $: isPremium = wine.tier === 'Grand Reserve' || wine.tier === 'Reserve';
  $: highlightedDesc = highlightTerms(wine.description, wine.matched_terms || []);

  function openDetail(scrollToSimilar = false) {
    selectedWine.set({ wine, scrollToSimilar });
  }
</script>

<article
  class="group bg-[#141414] border border-[#2A2A2A] hover:border-[#DC2626] transition-colors flex flex-col justify-between"
>
  <div class="p-4 sm:p-5 flex-1 flex flex-col">
    <!-- Top Meta Strip: Rank + Score + Wishlist -->
    <div class="flex items-center justify-between gap-2 mb-3">
      <div class="flex items-center gap-2">
        <span
          class="px-2 py-0.5 text-[11px] font-mono font-bold {wine.rank <= 3 && hasQuery
            ? 'bg-[#B91C1C] text-[#F5F5F5]'
            : 'bg-[#1E1E1E] text-[#A3A3A3] border border-[#2A2A2A]'}"
        >
          #{wine.rank}
        </span>
        {#if hasQuery}
          <span
            class="px-2 py-0.5 text-[11px] font-mono bg-[#0A0A0A] border border-[#2A2A2A] text-[#F5F5F5]"
            title="Similarity / Relevance Score"
          >
            {formatScore(wine.score)}
          </span>
        {:else}
          <span
            class="px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider bg-[#0A0A0A] border border-[#2A2A2A] text-[#A3A3A3]"
          >
            Catalog
          </span>
        {/if}
      </div>

      <button
        type="button"
        on:click|stopPropagation={() => toggleWishlist(wine.id)}
        title={isWishlisted ? 'Remove from Wishlist' : 'Save to Wishlist (updates Taste Profile)'}
        class="w-8 h-8 flex items-center justify-center border transition-colors {isWishlisted
          ? 'bg-[#450A0A] border-[#DC2626] text-[#DC2626]'
          : 'bg-[#0A0A0A] border-[#2A2A2A] text-[#737373] hover:text-[#DC2626] hover:border-[#DC2626]'}"
      >
        <Heart class="w-4 h-4" fill={isWishlisted ? '#DC2626' : 'none'} />
      </button>
    </div>

    <!-- Brand & Tier -->
    <div class="flex items-center justify-between gap-2 mb-1.5">
      <span class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] truncate">
        {wine.brand}
      </span>
      <span
        class="shrink-0 px-1.5 py-0.5 text-[10px] font-mono uppercase border {isPremium
          ? 'bg-[#450A0A] border-[#DC2626] text-[#F5F5F5]'
          : 'bg-[#1E1E1E] border-[#2A2A2A] text-[#A3A3A3]'}"
      >
        {wine.tier}
      </span>
    </div>

    <!-- Title -->
    <button
      type="button"
      on:click={() => openDetail(false)}
      class="text-left focus:outline-none"
    >
      <h3 class="font-serif text-lg font-bold text-[#F5F5F5] group-hover:text-[#DC2626] transition-colors leading-snug line-clamp-2">
        {wine.wine_name}
      </h3>
    </button>

    <!-- Description with Keyword Highlighting -->
    <div class="mt-2.5 flex-1 overflow-hidden">
      <p class="text-xs text-[#A3A3A3] leading-relaxed line-clamp-3">
        {@html highlightedDesc}
      </p>
    </div>

    <!-- Technical Specs Badges -->
    <div class="mt-4 pt-3 border-t border-[#2A2A2A] grid grid-cols-3 gap-2 text-[10px] font-mono">
      <div class="bg-[#0A0A0A] border border-[#2A2A2A] px-2 py-1">
        <div class="text-[#737373] uppercase">ABV</div>
        <div class="text-[#F5F5F5] font-semibold">{Number(wine.alcohol).toFixed(1)}%</div>
      </div>
      <div class="bg-[#0A0A0A] border border-[#2A2A2A] px-2 py-1">
        <div class="text-[#737373] uppercase">Quality</div>
        <div class="text-[#F5F5F5] font-semibold">{wine.quality}/10</div>
      </div>
      <div class="bg-[#0A0A0A] border border-[#2A2A2A] px-2 py-1">
        <div class="text-[#737373] uppercase">Profile</div>
        <div class="text-[#F5F5F5] font-semibold truncate">{wine.sweetness_level}</div>
      </div>
    </div>
  </div>

  <!-- Footer: Price & Actions -->
  <div class="px-4 sm:px-5 py-3.5 bg-[#0A0A0A] border-t border-[#2A2A2A]">
    <div class="flex items-baseline justify-between mb-3">
      <span class="font-mono text-base font-bold text-[#F5F5F5] tabular-nums">
        {formatIDR(wine.price)}
      </span>
      <span class="text-[10px] font-mono {wine.stock <= 5 ? 'text-[#DC2626]' : 'text-[#A3A3A3]'}">
        Stock: {wine.stock}
      </span>
    </div>

    <div class="flex items-center gap-2">
      <button
        type="button"
        disabled={wine.stock <= 0}
        on:click={() => addWineToCart(wine.id, 1)}
        class="flex-1 h-9 px-3 bg-[#B91C1C] hover:bg-[#DC2626] disabled:bg-[#2A2A2A] disabled:text-[#737373] text-[#F5F5F5] text-[11px] font-mono font-bold uppercase tracking-wider flex items-center justify-center gap-1.5 transition-colors"
      >
        <ShoppingBag class="w-3.5 h-3.5" />
        <span>{wine.stock <= 0 ? 'Out of Stock' : 'Add to Cart'}</span>
      </button>
      <button
        type="button"
        on:click={() => openDetail(true)}
        title="Find Similar Wines by Chemical Profile"
        class="h-9 px-2.5 bg-[#141414] hover:bg-[#1E1E1E] border border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#F5F5F5] text-[11px] font-mono uppercase flex items-center gap-1 transition-colors"
      >
        <GitCompareArrows class="w-3.5 h-3.5" />
        <span>Similar</span>
      </button>
    </div>
  </div>
</article>
