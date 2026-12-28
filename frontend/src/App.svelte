<script>
  import { onMount } from 'svelte';
  import { activePage, initAuth, toasts } from './lib/stores.js';
  import Navbar from './components/Navbar.svelte';
  import WineDetailModal from './components/WineDetailModal.svelte';
  import CartDrawer from './components/CartDrawer.svelte';
  import AuthModal from './components/AuthModal.svelte';
  import Storefront from './pages/Storefront.svelte';
  import OrdersWishlist from './pages/OrdersWishlist.svelte';
  import AdminIRLab from './pages/AdminIRLab.svelte';

  onMount(() => {
    initAuth();
  });
</script>

<div class="min-h-screen bg-[#0A0A0A] text-[#F5F5F5] flex flex-col">
  <Navbar />

  <div class="flex-1">
    {#if $activePage === 'storefront'}
      <Storefront />
    {:else if $activePage === 'orders'}
      <OrdersWishlist />
    {:else if $activePage === 'irlab'}
      <AdminIRLab />
    {/if}
  </div>

  <!-- Footer -->
  <footer class="bg-[#141414] border-t border-[#2A2A2A] mt-12">
    <div class="max-w-[1440px] mx-auto px-4 sm:px-6 py-5 flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] font-mono text-[#737373]">
      <div>
        <span class="font-serif text-sm font-bold text-[#F5F5F5] mr-2">
          WINESTORE<span class="text-[#DC2626]">.QT</span>
        </span>
        Multi-Algorithm IR E-Commerce Engine
      </div>
      <div>TF-IDF · Okapi BM25 · Hybrid Profile Boost · SQLite</div>
    </div>
  </footer>
</div>

<!-- Global Overlays -->
<WineDetailModal />
<CartDrawer />
<AuthModal />

<!-- Solid Toast Stack -->
{#if $toasts.length > 0}
  <div class="fixed bottom-4 right-4 z-[60] flex flex-col gap-2 max-w-sm w-full px-4 sm:px-0 pointer-events-none">
    {#each $toasts as toast (toast.id)}
      <div
        class="pointer-events-auto px-4 py-3 text-xs font-mono border text-[#F5F5F5] {toast.type === 'error'
          ? 'bg-[#450A0A] border-[#DC2626]'
          : toast.type === 'success'
            ? 'bg-[#141414] border-[#DC2626]'
            : 'bg-[#1E1E1E] border-[#2A2A2A]'}"
      >
        {toast.message}
      </div>
    {/each}
  </div>
{/if}
