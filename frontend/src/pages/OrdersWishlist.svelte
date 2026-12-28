<script>
  import { onMount } from 'svelte';
  import { Heart, Package, History, Sparkles, ShoppingBag, Trash2, Search } from 'lucide-svelte';
  import { api } from '../lib/api.js';
  import { formatIDR } from '../lib/format.js';
  import {
    authUser,
    tasteProfile,
    activePage,
    searchState,
    selectedWine,
    addWineToCart,
    toggleWishlist,
    refreshUserData
  } from '../lib/stores.js';

  let tab = 'orders'; // 'orders' | 'wishlist' | 'history'
  let orders = [];
  let wishlist = [];
  let history = [];
  let loading = false;

  async function loadAll() {
    if (!$authUser) return;
    loading = true;
    try {
      const [ordRes, wishRes, histRes] = await Promise.all([
        api.getOrders(),
        api.getWishlist(),
        api.getHistory(40)
      ]);
      orders = ordRes.orders || [];
      wishlist = wishRes.items || [];
      history = histRes.history || [];
    } catch {
      // keep existing
    } finally {
      loading = false;
    }
  }

  async function removeWish(wineId) {
    await toggleWishlist(wineId);
    await loadAll();
  }

  function rerunQuery(q, algo) {
    searchState.update((s) => ({
      ...s,
      q,
      algo: algo || s.algo,
      top_k: 24,
      _fromExternal: true
    }));
    activePage.set('storefront');
  }

  onMount(async () => {
    await refreshUserData();
    await loadAll();
  });
</script>

<main class="max-w-[1440px] mx-auto px-4 sm:px-6 py-8 sm:py-10">
  <!-- Header & Taste Profile Status -->
  <div class="pb-6 mb-6 border-b border-[#2A2A2A] flex flex-col lg:flex-row lg:items-end justify-between gap-4">
    <div>
      <div class="text-[10px] font-mono uppercase tracking-[0.2em] text-[#DC2626] mb-1">
        Customer Account
      </div>
      <h1 class="font-serif text-3xl sm:text-4xl font-bold text-[#F5F5F5]">
        Orders, Wishlist &amp; History
      </h1>
      <p class="mt-1.5 text-sm text-[#A3A3A3]">
        Signed in as <span class="text-[#F5F5F5] font-medium">{$authUser?.name}</span> ({$authUser?.email})
      </p>
    </div>

    <div class="p-4 bg-[#141414] border {$tasteProfile.has_taste_profile ? 'border-[#DC2626]' : 'border-[#2A2A2A]'} flex items-center gap-4">
      <div class="w-10 h-10 bg-[#450A0A] border border-[#DC2626] flex items-center justify-center shrink-0">
        <Sparkles class="w-5 h-5 text-[#DC2626]" />
      </div>
      <div>
        <div class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#F5F5F5] font-bold">
          Personalized Taste Profile Vector
        </div>
        {#if $tasteProfile.has_taste_profile}
          <div class="text-xs font-mono text-[#A3A3A3] mt-0.5">
            ACTIVE · {$tasteProfile.wishlist_count} wishlist + {$tasteProfile.order_count} orders ({$tasteProfile.interacted_wine_ids.length} unique wines)
          </div>
        {:else}
          <div class="text-xs font-mono text-[#737373] mt-0.5">
            INACTIVE · Wishlist or checkout a wine to enable 15% Hybrid Boost
          </div>
        {/if}
      </div>
    </div>
  </div>

  <!-- Tabs -->
  <div class="flex border border-[#2A2A2A] bg-[#141414] w-fit mb-6">
    <button
      type="button"
      on:click={() => (tab = 'orders')}
      class="px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-r border-[#2A2A2A] flex items-center gap-2 transition-colors {tab === 'orders'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
    >
      <Package class="w-3.5 h-3.5" />
      <span>Orders ({orders.length})</span>
    </button>
    <button
      type="button"
      on:click={() => (tab = 'wishlist')}
      class="px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-r border-[#2A2A2A] flex items-center gap-2 transition-colors {tab === 'wishlist'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
    >
      <Heart class="w-3.5 h-3.5" />
      <span>Wishlist ({wishlist.length})</span>
    </button>
    <button
      type="button"
      on:click={() => (tab = 'history')}
      class="px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 transition-colors {tab === 'history'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
    >
      <History class="w-3.5 h-3.5" />
      <span>Search History ({history.length})</span>
    </button>
  </div>

  {#if loading}
    <div class="h-48 bg-[#141414] border border-[#2A2A2A] animate-pulse"></div>
  {:else if tab === 'orders'}
    {#if orders.length === 0}
      <div class="p-12 bg-[#141414] border border-[#2A2A2A] text-center">
        <p class="font-serif text-xl text-[#F5F5F5]">No Orders Yet</p>
        <p class="text-xs text-[#737373] mt-1">Checkout items from your cart to see order records here.</p>
      </div>
    {:else}
      <div class="space-y-4">
        {#each orders as order}
          <div class="bg-[#141414] border border-[#2A2A2A]">
            <div class="px-5 py-3.5 bg-[#0A0A0A] border-b border-[#2A2A2A] flex flex-wrap items-center justify-between gap-2 font-mono text-xs">
              <div class="flex items-center gap-3">
                <span class="font-bold text-[#F5F5F5]">ORDER #{order.id}</span>
                <span class="px-2 py-0.5 text-[10px] uppercase bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">
                  {order.status}
                </span>
              </div>
              <div class="flex items-center gap-4">
                <span class="text-[#737373]">{order.created_at}</span>
                <span class="text-base font-bold text-[#F5F5F5]">{formatIDR(order.total_price)}</span>
              </div>
            </div>
            <div class="divide-y divide-[#2A2A2A]">
              {#each order.items || [] as item}
                <div class="px-5 py-3 flex items-center justify-between text-sm">
                  <div>
                    <span class="text-[#F5F5F5] font-medium">{item.wine_name || `Wine #${item.wine_id}`}</span>
                    <span class="ml-2 text-[11px] font-mono text-[#737373]">× {item.qty}</span>
                  </div>
                  <span class="font-mono text-xs text-[#A3A3A3]">
                    {formatIDR(item.unit_price * item.qty)}
                  </span>
                </div>
              {/each}
            </div>
          </div>
        {/each}
      </div>
    {/if}
  {:else if tab === 'wishlist'}
    {#if wishlist.length === 0}
      <div class="p-12 bg-[#141414] border border-[#2A2A2A] text-center">
        <p class="font-serif text-xl text-[#F5F5F5]">Your Wishlist Is Empty</p>
        <p class="text-xs text-[#737373] mt-1">Click the heart icon on any wine card to save it and train your Taste Profile.</p>
      </div>
    {:else}
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {#each wishlist as wine}
          <div class="bg-[#141414] border border-[#2A2A2A] p-5 flex flex-col justify-between">
            <div>
              <div class="flex items-center justify-between text-[10px] font-mono text-[#737373] mb-1">
                <span class="uppercase">{wine.brand}</span>
                <span class="px-1.5 py-0.5 border border-[#2A2A2A] bg-[#0A0A0A] text-[#F5F5F5]">{wine.tier}</span>
              </div>
              <button
                type="button"
                on:click={() => selectedWine.set({ wine, scrollToSimilar: false })}
                class="text-left"
              >
                <h3 class="font-serif text-lg font-bold text-[#F5F5F5] hover:text-[#DC2626] transition-colors">
                  {wine.wine_name}
                </h3>
              </button>
              <div class="mt-2 font-mono text-xs text-[#A3A3A3]">
                {wine.sweetness_level} · ABV {Number(wine.alcohol).toFixed(1)}% · Quality {wine.quality}/10
              </div>
              <div class="mt-2 font-mono text-base font-bold text-[#F5F5F5]">
                {formatIDR(wine.price)}
              </div>
            </div>
            <div class="mt-4 pt-3 border-t border-[#2A2A2A] flex gap-2">
              <button
                type="button"
                on:click={() => addWineToCart(wine.id, 1)}
                class="flex-1 h-9 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono font-bold uppercase text-[#F5F5F5] flex items-center justify-center gap-1.5"
              >
                <ShoppingBag class="w-3.5 h-3.5" />
                Add
              </button>
              <button
                type="button"
                on:click={() => removeWish(wine.id)}
                class="h-9 px-3 bg-[#0A0A0A] border border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#DC2626]"
                aria-label="Remove from wishlist"
              >
                <Trash2 class="w-4 h-4" />
              </button>
            </div>
          </div>
        {/each}
      </div>
    {/if}
  {:else if tab === 'history'}
    {#if history.length === 0}
      <div class="p-12 bg-[#141414] border border-[#2A2A2A] text-center">
        <p class="font-serif text-xl text-[#F5F5F5]">No Search History Recorded</p>
        <p class="text-xs text-[#737373] mt-1">Searches you run while signed in appear here.</p>
      </div>
    {:else}
      <div class="bg-[#141414] border border-[#2A2A2A] overflow-x-auto">
        <table class="w-full text-left font-mono text-xs">
          <thead class="bg-[#0A0A0A] border-b border-[#2A2A2A] text-[#737373] uppercase text-[10px]">
            <tr>
              <th class="px-4 py-3">Query</th>
              <th class="px-4 py-3">Expanded</th>
              <th class="px-4 py-3">Algo</th>
              <th class="px-4 py-3 text-right">Results</th>
              <th class="px-4 py-3 text-right">Latency</th>
              <th class="px-4 py-3">Time</th>
              <th class="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#2A2A2A]">
            {#each history as h}
              <tr class="hover:bg-[#1E1E1E]">
                <td class="px-4 py-3 text-[#F5F5F5] font-bold">"{h.raw_query}"</td>
                <td class="px-4 py-3 text-[#A3A3A3] max-w-xs truncate">{h.expanded_query || '—'}</td>
                <td class="px-4 py-3 uppercase">
                  <span class="px-1.5 py-0.5 bg-[#0A0A0A] border border-[#2A2A2A] text-[#F5F5F5]">{h.algorithm}</span>
                </td>
                <td class="px-4 py-3 text-right text-[#F5F5F5]">{h.result_count}</td>
                <td class="px-4 py-3 text-right text-[#A3A3A3]">{Number(h.latency_ms).toFixed(2)} ms</td>
                <td class="px-4 py-3 text-[#737373] whitespace-nowrap">{h.created_at}</td>
                <td class="px-4 py-3 text-right">
                  <button
                    type="button"
                    on:click={() => rerunQuery(h.raw_query, h.algorithm)}
                    class="inline-flex items-center gap-1 px-2.5 py-1 bg-[#450A0A] hover:bg-[#B91C1C] border border-[#DC2626] text-[#F5F5F5] text-[10px] uppercase"
                  >
                    <Search class="w-3 h-3" />
                    Run
                  </button>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {/if}
  {/if}
</main>
