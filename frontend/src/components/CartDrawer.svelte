<script>
  import { X, Plus, Minus, Trash2, ShoppingBag, CheckCircle2 } from 'lucide-svelte';
  import { api } from '../lib/api.js';
  import { formatIDR } from '../lib/format.js';
  import {
    cart,
    cartDrawerOpen,
    refreshUserData,
    showToast,
    activePage
  } from '../lib/stores.js';

  let checkingOut = false;
  let updatingId = null;

  function close() {
    cartDrawerOpen.set(false);
  }

  async function updateQty(wineId, nextQty, stock) {
    if (nextQty < 1 || nextQty > stock) return;
    updatingId = wineId;
    try {
      const updated = await api.updateCart(wineId, nextQty);
      cart.set(updated);
    } catch (err) {
      showToast(err.message || 'Could not update quantity.', 'error');
    } finally {
      updatingId = null;
    }
  }

  async function removeItem(wineId) {
    updatingId = wineId;
    try {
      const updated = await api.removeFromCart(wineId);
      cart.set(updated);
      showToast('Item removed from cart.', 'info');
    } catch (err) {
      showToast(err.message || 'Could not remove item.', 'error');
    } finally {
      updatingId = null;
    }
  }

  async function handleCheckout() {
    if (!$cart.items || $cart.items.length === 0) return;
    checkingOut = true;
    try {
      const order = await api.checkout();
      await refreshUserData();
      showToast(`Order #${order.id} completed! Stock & Taste Profile updated.`, 'success');
      cartDrawerOpen.set(false);
      activePage.set('orders');
    } catch (err) {
      showToast(err.message || 'Checkout failed.', 'error');
    } finally {
      checkingOut = false;
    }
  }

  function onKeydown(e) {
    if (e.key === 'Escape' && $cartDrawerOpen) close();
  }
</script>

<svelte:window on:keydown={onKeydown} />

{#if $cartDrawerOpen}
  <div
    class="fixed inset-0 z-50 bg-black/80 flex justify-end"
    on:click|self={close}
    role="dialog"
    aria-modal="true"
    aria-label="Shopping Cart"
  >
    <div class="w-full max-w-md bg-[#141414] border-l border-[#2A2A2A] h-full flex flex-col">
      <!-- Drawer Header -->
      <div class="px-5 py-4 bg-[#0A0A0A] border-b border-[#2A2A2A] flex items-center justify-between">
        <div class="flex items-center gap-2.5">
          <ShoppingBag class="w-4 h-4 text-[#DC2626]" />
          <h2 class="font-mono text-xs font-bold uppercase tracking-[0.18em] text-[#F5F5F5]">
            Your Cart ({$cart.total_qty || 0})
          </h2>
        </div>
        <button
          type="button"
          on:click={close}
          class="w-8 h-8 flex items-center justify-center border border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#F5F5F5] transition-colors"
          aria-label="Close cart"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Items -->
      <div class="flex-1 overflow-y-auto p-5 space-y-3">
        {#if !$cart.items || $cart.items.length === 0}
          <div class="h-full flex flex-col items-center justify-center text-center py-12 border border-dashed border-[#2A2A2A] bg-[#0A0A0A] px-6">
            <ShoppingBag class="w-10 h-10 text-[#2A2A2A] mb-3" />
            <p class="font-serif text-lg text-[#F5F5F5]">Your cellar cart is empty.</p>
            <p class="text-xs text-[#737373] mt-1">
              Add wines from the catalog to simulate checkout and train your personal taste profile.
            </p>
            <button
              type="button"
              on:click={close}
              class="mt-5 px-5 py-2 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono uppercase tracking-wider text-[#F5F5F5]"
            >
              Browse Catalog
            </button>
          </div>
        {:else}
          {#each $cart.items as item (item.wine_id)}
            <div class="p-4 bg-[#0A0A0A] border border-[#2A2A2A]">
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <div class="text-[10px] font-mono uppercase tracking-wider text-[#737373]">
                    {item.brand} · {item.tier}
                  </div>
                  <div class="font-serif text-sm font-bold text-[#F5F5F5] leading-snug mt-0.5">
                    {item.wine_name}
                  </div>
                  <div class="font-mono text-xs text-[#A3A3A3] mt-1">
                    {formatIDR(item.price)} each · Stock {item.stock}
                  </div>
                </div>
                <button
                  type="button"
                  disabled={updatingId === item.wine_id}
                  on:click={() => removeItem(item.wine_id)}
                  class="p-1.5 text-[#737373] hover:text-[#DC2626] transition-colors"
                  aria-label="Remove item"
                >
                  <Trash2 class="w-4 h-4" />
                </button>
              </div>

              <div class="mt-3 pt-3 border-t border-[#2A2A2A] flex items-center justify-between">
                <div class="inline-flex items-center border border-[#2A2A2A]">
                  <button
                    type="button"
                    disabled={item.qty <= 1 || updatingId === item.wine_id}
                    on:click={() => updateQty(item.wine_id, item.qty - 1, item.stock)}
                    class="w-7 h-7 flex items-center justify-center bg-[#141414] hover:bg-[#1E1E1E] disabled:opacity-40 text-[#F5F5F5]"
                  >
                    <Minus class="w-3 h-3" />
                  </button>
                  <span class="w-9 text-center font-mono text-xs text-[#F5F5F5]">
                    {item.qty}
                  </span>
                  <button
                    type="button"
                    disabled={item.qty >= item.stock || updatingId === item.wine_id}
                    on:click={() => updateQty(item.wine_id, item.qty + 1, item.stock)}
                    class="w-7 h-7 flex items-center justify-center bg-[#141414] hover:bg-[#1E1E1E] disabled:opacity-40 text-[#F5F5F5]"
                  >
                    <Plus class="w-3 h-3" />
                  </button>
                </div>
                <span class="font-mono text-sm font-bold text-[#F5F5F5] tabular-nums">
                  {formatIDR(item.line_total)}
                </span>
              </div>
            </div>
          {/each}
        {/if}
      </div>

      <!-- Footer -->
      {#if $cart.items && $cart.items.length > 0}
        <div class="p-5 bg-[#0A0A0A] border-t border-[#2A2A2A] space-y-4">
          <div class="flex items-baseline justify-between">
            <span class="text-xs font-mono uppercase tracking-[0.16em] text-[#A3A3A3]">
              Subtotal
            </span>
            <span class="font-mono text-xl font-bold text-[#F5F5F5] tabular-nums">
              {formatIDR($cart.subtotal)}
            </span>
          </div>
          <p class="text-[11px] text-[#737373]">
            Simulated checkout decrements SQLite stock atomically and feeds your purchased wines into the Hybrid User Profile Vector.
          </p>
          <button
            type="button"
            disabled={checkingOut}
            on:click={handleCheckout}
            class="w-full h-11 bg-[#B91C1C] hover:bg-[#DC2626] disabled:opacity-50 text-[#F5F5F5] text-xs font-mono font-bold uppercase tracking-[0.18em] flex items-center justify-center gap-2 transition-colors"
          >
            <CheckCircle2 class="w-4 h-4" />
            <span>{checkingOut ? 'Processing...' : 'Complete Checkout'}</span>
          </button>
        </div>
      {/if}
    </div>
  </div>
{/if}
