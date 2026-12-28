<script>
  import { X, ShieldCheck, User } from 'lucide-svelte';
  import { api } from '../lib/api.js';
  import { authModalOpen, applyAuthSession, showToast } from '../lib/stores.js';

  let mode = 'login'; // 'login' | 'register'
  let name = '';
  let email = '';
  let password = '';
  let error = '';
  let submitting = false;

  function close() {
    authModalOpen.set(false);
    error = '';
  }

  function fillCustomer() {
    mode = 'login';
    email = 'customer@winestore.test';
    password = 'demo123';
    error = '';
  }

  function fillAdmin() {
    mode = 'login';
    email = 'admin@winestore.test';
    password = 'admin123';
    error = '';
  }

  async function submit() {
    error = '';
    submitting = true;
    try {
      const res =
        mode === 'login'
          ? await api.login(email, password)
          : await api.register(name, email, password);
      await applyAuthSession(res);
      showToast(
        mode === 'login'
          ? `Welcome back, ${res.user.name}.`
          : `Account created. Welcome, ${res.user.name}!`,
        'success'
      );
      close();
    } catch (err) {
      error = err.message || 'Authentication failed.';
    } finally {
      submitting = false;
    }
  }

  function onKeydown(e) {
    if (e.key === 'Escape' && $authModalOpen) close();
  }
</script>

<svelte:window on:keydown={onKeydown} />

{#if $authModalOpen}
  <div
    class="fixed inset-0 z-50 bg-black/85 flex items-center justify-center p-4"
    on:click|self={close}
    role="dialog"
    aria-modal="true"
    aria-label="Authentication"
  >
    <div class="w-full max-w-md bg-[#141414] border border-[#DC2626]">
      <!-- Header -->
      <div class="px-6 py-4 bg-[#0A0A0A] border-b border-[#2A2A2A] flex items-center justify-between">
        <div>
          <div class="font-serif text-xl font-bold text-[#F5F5F5]">
            WINESTORE<span class="text-[#DC2626]">.QT</span>
          </div>
          <div class="text-[10px] font-mono uppercase tracking-[0.18em] text-[#737373]">
            Account &amp; Personalized IR Profile
          </div>
        </div>
        <button
          type="button"
          on:click={close}
          class="w-8 h-8 flex items-center justify-center border border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#F5F5F5]"
          aria-label="Close modal"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Tabs -->
      <div class="grid grid-cols-2 border-b border-[#2A2A2A]">
        <button
          type="button"
          on:click={() => {
            mode = 'login';
            error = '';
          }}
          class="py-3 text-xs font-mono font-bold uppercase tracking-[0.16em] border-r border-[#2A2A2A] transition-colors {mode === 'login'
            ? 'bg-[#B91C1C] text-[#F5F5F5]'
            : 'bg-[#0A0A0A] text-[#A3A3A3] hover:text-[#F5F5F5]'}"
        >
          Sign In
        </button>
        <button
          type="button"
          on:click={() => {
            mode = 'register';
            error = '';
          }}
          class="py-3 text-xs font-mono font-bold uppercase tracking-[0.16em] transition-colors {mode === 'register'
            ? 'bg-[#B91C1C] text-[#F5F5F5]'
            : 'bg-[#0A0A0A] text-[#A3A3A3] hover:text-[#F5F5F5]'}"
        >
          Register
        </button>
      </div>

      <form on:submit|preventDefault={submit} class="p-6 space-y-4">
        {#if error}
          <div class="p-3 bg-[#450A0A] border border-[#DC2626] text-xs font-mono text-[#F5F5F5]">
            {error}
          </div>
        {/if}

        {#if mode === 'register'}
          <div>
            <label for="auth-name" class="block text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] mb-1.5">
              Full Name
            </label>
            <input
              id="auth-name"
              type="text"
              required
              bind:value={name}
              placeholder="e.g. Arya Pratama"
              class="w-full h-11 px-3.5 bg-[#1E1E1E] border border-[#2A2A2A] focus:border-[#DC2626] text-sm text-[#F5F5F5] placeholder-[#737373] focus:outline-none rounded-none"
            />
          </div>
        {/if}

        <div>
          <label for="auth-email" class="block text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] mb-1.5">
            Email Address
          </label>
          <input
            id="auth-email"
            type="email"
            required
            bind:value={email}
            placeholder="name@example.com"
            class="w-full h-11 px-3.5 bg-[#1E1E1E] border border-[#2A2A2A] focus:border-[#DC2626] text-sm text-[#F5F5F5] placeholder-[#737373] focus:outline-none rounded-none"
          />
        </div>

        <div>
          <label for="auth-password" class="block text-[10px] font-mono uppercase tracking-[0.16em] text-[#A3A3A3] mb-1.5">
            Password
          </label>
          <input
            id="auth-password"
            type="password"
            required
            minlength="6"
            bind:value={password}
            placeholder="••••••••"
            class="w-full h-11 px-3.5 bg-[#1E1E1E] border border-[#2A2A2A] focus:border-[#DC2626] text-sm text-[#F5F5F5] placeholder-[#737373] focus:outline-none rounded-none"
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          class="w-full h-11 bg-[#B91C1C] hover:bg-[#DC2626] disabled:opacity-50 text-[#F5F5F5] text-xs font-mono font-bold uppercase tracking-[0.18em] transition-colors"
        >
          {submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Account'}
        </button>

        <!-- Quick-Fill Demo Buttons -->
        <div class="pt-4 border-t border-[#2A2A2A]">
          <div class="text-[10px] font-mono uppercase tracking-[0.16em] text-[#737373] mb-2.5 text-center">
            Quick-Fill Demo Accounts
          </div>
          <div class="grid grid-cols-2 gap-2">
            <button
              type="button"
              on:click={fillCustomer}
              class="h-10 px-2 bg-[#0A0A0A] hover:bg-[#1E1E1E] border border-[#2A2A2A] hover:border-[#DC2626] text-[11px] font-mono text-[#F5F5F5] flex items-center justify-center gap-1.5 transition-colors"
            >
              <User class="w-3.5 h-3.5 text-[#A3A3A3]" />
              <span>Fill Demo Customer</span>
            </button>
            <button
              type="button"
              on:click={fillAdmin}
              class="h-10 px-2 bg-[#0A0A0A] hover:bg-[#450A0A] border border-[#2A2A2A] hover:border-[#DC2626] text-[11px] font-mono text-[#F5F5F5] flex items-center justify-center gap-1.5 transition-colors"
            >
              <ShieldCheck class="w-3.5 h-3.5 text-[#DC2626]" />
              <span>Fill Demo Admin</span>
            </button>
          </div>
        </div>
      </form>
    </div>
  </div>
{/if}
