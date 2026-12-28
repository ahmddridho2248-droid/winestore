<script>
  import { ShoppingBag, User, LogOut, FlaskConical, Heart, ShieldCheck, Wine } from 'lucide-svelte';
  import {
    activePage,
    authUser,
    tasteProfile,
    cartCount,
    authModalOpen,
    cartDrawerOpen,
    logout
  } from '../lib/stores.js';

  function navigate(page) {
    if (page === 'orders' && !$authUser) {
      authModalOpen.set(true);
      return;
    }
    activePage.set(page);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
</script>

<header class="sticky top-0 z-40 bg-[#141414] border-b border-[#2A2A2A]">
  <div class="max-w-[1440px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
    <!-- Brand -->
    <button
      type="button"
      on:click={() => navigate('storefront')}
      class="flex items-center gap-2 group focus:outline-none shrink-0"
    >
      <span class="w-7 h-7 bg-[#B91C1C] flex items-center justify-center border border-[#DC2626]">
        <Wine class="w-4 h-4 text-[#F5F5F5]" strokeWidth={2} />
      </span>
      <span class="font-serif text-xl sm:text-2xl font-bold tracking-tight text-[#F5F5F5]">
        WINESTORE<span class="text-[#DC2626]">.QT</span>
      </span>
    </button>

    <!-- Primary Nav -->
    <nav class="hidden md:flex items-center h-full">
      <button
        type="button"
        on:click={() => navigate('storefront')}
        class="h-full px-5 text-xs font-semibold uppercase tracking-[0.14em] border-b-2 transition-colors {$activePage === 'storefront'
          ? 'border-[#DC2626] text-[#F5F5F5] bg-[#1E1E1E]'
          : 'border-transparent text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
      >
        Catalog
      </button>
      <button
        type="button"
        on:click={() => navigate('irlab')}
        class="h-full px-5 text-xs font-semibold uppercase tracking-[0.14em] border-b-2 transition-colors flex items-center gap-2 {$activePage === 'irlab'
          ? 'border-[#DC2626] text-[#F5F5F5] bg-[#1E1E1E]'
          : 'border-transparent text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
      >
        <FlaskConical class="w-3.5 h-3.5 text-[#DC2626]" />
        <span>IR Lab</span>
        {#if $authUser?.role === 'admin'}
          <span class="px-1.5 py-0.5 text-[10px] font-mono bg-[#450A0A] text-[#F5F5F5] border border-[#DC2626]">
            ADMIN
          </span>
        {/if}
      </button>
      <button
        type="button"
        on:click={() => navigate('orders')}
        class="h-full px-5 text-xs font-semibold uppercase tracking-[0.14em] border-b-2 transition-colors flex items-center gap-2 {$activePage === 'orders'
          ? 'border-[#DC2626] text-[#F5F5F5] bg-[#1E1E1E]'
          : 'border-transparent text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
      >
        <Heart class="w-3.5 h-3.5" />
        <span>Orders &amp; Wishlist</span>
      </button>
    </nav>

    <!-- Actions -->
    <div class="flex items-center gap-2 sm:gap-3 shrink-0">
      {#if $authUser && $tasteProfile.has_taste_profile}
        <div
          class="hidden xl:flex items-center gap-1.5 px-2.5 py-1 bg-[#450A0A] border border-[#DC2626] text-[10px] font-mono uppercase tracking-wider text-[#F5F5F5]"
          title="Personalized Hybrid Search active (0.70 Text + 0.15 Quality + 0.15 Taste Profile)"
        >
          <span class="w-1.5 h-1.5 bg-[#DC2626]"></span>
          <span>Profile Active ({$tasteProfile.interacted_wine_ids.length})</span>
        </div>
      {/if}

      <!-- Cart Button -->
      <button
        type="button"
        on:click={() => ($authUser ? cartDrawerOpen.set(true) : authModalOpen.set(true))}
        class="relative flex items-center gap-2 h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] hover:border-[#DC2626] text-xs font-semibold uppercase tracking-wider text-[#F5F5F5] transition-colors"
      >
        <ShoppingBag class="w-4 h-4" />
        <span class="hidden sm:inline">Cart</span>
        <span
          class="min-w-[20px] h-5 px-1 flex items-center justify-center text-[11px] font-mono font-bold {$cartCount > 0
            ? 'bg-[#B91C1C] text-[#F5F5F5]'
            : 'bg-[#2A2A2A] text-[#A3A3A3]'}"
        >
          {$cartCount}
        </span>
      </button>

      <!-- Auth / Profile -->
      {#if $authUser}
        <div class="flex items-center gap-2">
          <button
            type="button"
            on:click={() => navigate($authUser.role === 'admin' ? 'irlab' : 'orders')}
            class="flex items-center gap-2 h-9 px-3 bg-[#0A0A0A] border border-[#2A2A2A] hover:border-[#DC2626] text-xs text-[#F5F5F5] transition-colors"
          >
            {#if $authUser.role === 'admin'}
              <ShieldCheck class="w-4 h-4 text-[#DC2626]" />
            {:else}
              <User class="w-4 h-4 text-[#A3A3A3]" />
            {/if}
            <span class="hidden sm:inline max-w-[120px] truncate font-medium">
              {$authUser.name}
            </span>
          </button>
          <button
            type="button"
            on:click={() => logout(true)}
            title="Sign Out"
            class="h-9 w-9 flex items-center justify-center bg-[#0A0A0A] border border-[#2A2A2A] hover:border-[#DC2626] hover:text-[#DC2626] text-[#A3A3A3] transition-colors"
          >
            <LogOut class="w-4 h-4" />
          </button>
        </div>
      {:else}
        <button
          type="button"
          on:click={() => authModalOpen.set(true)}
          class="h-9 px-4 bg-[#B91C1C] hover:bg-[#DC2626] text-[#F5F5F5] text-xs font-semibold uppercase tracking-widest border border-[#DC2626] transition-colors"
        >
          Login
        </button>
      {/if}
    </div>
  </div>

  <!-- Mobile Nav -->
  <div class="md:hidden flex border-t border-[#2A2A2A] bg-[#0A0A0A]">
    <button
      type="button"
      on:click={() => navigate('storefront')}
      class="flex-1 py-2.5 text-[11px] font-semibold uppercase tracking-wider border-r border-[#2A2A2A] {$activePage === 'storefront'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3]'}"
    >
      Catalog
    </button>
    <button
      type="button"
      on:click={() => navigate('irlab')}
      class="flex-1 py-2.5 text-[11px] font-semibold uppercase tracking-wider border-r border-[#2A2A2A] {$activePage === 'irlab'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3]'}"
    >
      IR Lab
    </button>
    <button
      type="button"
      on:click={() => navigate('orders')}
      class="flex-1 py-2.5 text-[11px] font-semibold uppercase tracking-wider {$activePage === 'orders'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3]'}"
    >
      Orders
    </button>
  </div>
</header>
