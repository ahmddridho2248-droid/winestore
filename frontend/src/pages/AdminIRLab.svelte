<script>
  import { onMount } from 'svelte';
  import {
    FlaskConical,
    BarChart3,
    Activity,
    Database,
    Search,
    Plus,
    Pencil,
    Trash2,
    ShieldCheck,
    X
  } from 'lucide-svelte';
  import { api } from '../lib/api.js';
  import { formatIDR, formatScore } from '../lib/format.js';
  import { authUser, authModalOpen, showToast } from '../lib/stores.js';

  let activeTab = 'compare'; // 'compare' | 'evaluate' | 'analytics' | 'catalog'

  // Tab 1: Side-by-Side Comparison
  let compareQuery = 'penfolds reserve';
  let compareData = null;
  let compareLoading = false;

  // Tab 2: Evaluation Metrics
  let evalData = null;
  let evalLoading = false;

  // Tab 3: Admin Analytics
  let analytics = null;
  let analyticsLoading = false;

  // Tab 4: Admin Catalog Management
  let catalogQuery = '';
  let catalogItems = [];
  let catalogTotal = 0;
  let catalogLoading = false;
  let editingId = null; // null = closed, 'new' = create, number = edit
  let form = emptyForm();

  function emptyForm() {
    return {
      brand: '',
      wine_name: '',
      description: '',
      price: 550000,
      stock: 20,
      quality: 6,
      alcohol: 11.5,
      residual_sugar: 2.0,
      fixed_acidity: 7.4,
      volatile_acidity: 0.45,
      citric_acid: 0.3,
      chlorides: 0.08,
      free_sulfur_dioxide: 15.0,
      total_sulfur_dioxide: 45.0,
      density: 0.9965,
      pH: 3.3,
      sulphates: 0.65
    };
  }

  $: isAdmin = $authUser?.role === 'admin';

  async function runCompare() {
    if (!compareQuery.trim()) return;
    compareLoading = true;
    try {
      compareData = await api.compare(compareQuery.trim(), 10);
    } catch (err) {
      showToast(err.message || 'Comparison failed.', 'error');
    } finally {
      compareLoading = false;
    }
  }

  async function runEvaluate() {
    evalLoading = true;
    try {
      evalData = await api.evaluate();
    } catch (err) {
      showToast(err.message || 'Evaluation failed.', 'error');
    } finally {
      evalLoading = false;
    }
  }

  async function loadAnalytics() {
    if (!isAdmin) return;
    analyticsLoading = true;
    try {
      analytics = await api.adminAnalytics();
    } catch (err) {
      showToast(err.message || 'Could not load analytics.', 'error');
    } finally {
      analyticsLoading = false;
    }
  }

  async function loadCatalog() {
    if (!isAdmin) return;
    catalogLoading = true;
    try {
      const res = await api.adminListWines(catalogQuery, 40, 0);
      catalogItems = res.items || [];
      catalogTotal = res.total || 0;
    } catch (err) {
      showToast(err.message || 'Could not load catalog.', 'error');
    } finally {
      catalogLoading = false;
    }
  }

  function openCreate() {
    form = emptyForm();
    editingId = 'new';
  }

  function openEdit(wine) {
    form = {
      brand: wine.brand,
      wine_name: wine.wine_name,
      description: wine.description,
      price: wine.price,
      stock: wine.stock,
      quality: wine.quality,
      alcohol: wine.alcohol,
      residual_sugar: wine.residual_sugar,
      fixed_acidity: wine.fixed_acidity,
      volatile_acidity: wine.volatile_acidity,
      citric_acid: wine.citric_acid,
      chlorides: wine.chlorides,
      free_sulfur_dioxide: wine.free_sulfur_dioxide,
      total_sulfur_dioxide: wine.total_sulfur_dioxide,
      density: wine.density,
      pH: wine.pH,
      sulphates: wine.sulphates
    };
    editingId = wine.id;
  }

  async function saveWine() {
    try {
      const payload = {
        ...form,
        price: Number(form.price),
        stock: Number(form.stock),
        quality: Number(form.quality),
        alcohol: Number(form.alcohol),
        residual_sugar: Number(form.residual_sugar),
        fixed_acidity: Number(form.fixed_acidity),
        volatile_acidity: Number(form.volatile_acidity),
        citric_acid: Number(form.citric_acid),
        chlorides: Number(form.chlorides),
        free_sulfur_dioxide: Number(form.free_sulfur_dioxide),
        total_sulfur_dioxide: Number(form.total_sulfur_dioxide),
        density: Number(form.density),
        pH: Number(form.pH),
        sulphates: Number(form.sulphates)
      };
      if (editingId === 'new') {
        const res = await api.adminCreateWine(payload);
        showToast(
          `Created! IR re-indexed (${res.reindex.documents_indexed} docs in ${res.reindex.reindex_ms} ms).`,
          'success'
        );
      } else {
        const res = await api.adminUpdateWine(editingId, payload);
        showToast(
          `Updated! IR re-indexed (${res.reindex.documents_indexed} docs in ${res.reindex.reindex_ms} ms).`,
          'success'
        );
      }
      editingId = null;
      await loadCatalog();
    } catch (err) {
      showToast(err.message || 'Save failed.', 'error');
    }
  }

  async function deleteWine(wine) {
    if (!confirm(`Delete "${wine.wine_name}" and re-index the IR engine?`)) return;
    try {
      const res = await api.adminDeleteWine(wine.id);
      showToast(
        `Deleted! IR re-indexed (${res.reindex.documents_indexed} docs in ${res.reindex.reindex_ms} ms).`,
        'info'
      );
      await loadCatalog();
    } catch (err) {
      showToast(err.message || 'Delete failed.', 'error');
    }
  }

  function switchTab(tab) {
    activeTab = tab;
    if (tab === 'evaluate' && !evalData) runEvaluate();
    if (tab === 'analytics' && isAdmin) loadAnalytics();
    if (tab === 'catalog' && isAdmin) loadCatalog();
  }

  onMount(() => {
    runCompare();
  });
</script>

<main class="max-w-[1440px] mx-auto px-4 sm:px-6 py-8 sm:py-10">
  <!-- Header -->
  <div class="pb-6 mb-6 border-b border-[#2A2A2A] flex flex-col lg:flex-row lg:items-end justify-between gap-4">
    <div>
      <div class="inline-flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.2em] text-[#DC2626] mb-1.5">
        <FlaskConical class="w-3.5 h-3.5" />
        <span>Information Retrieval Laboratory &amp; Administration</span>
      </div>
      <h1 class="font-serif text-3xl sm:text-4xl font-bold text-[#F5F5F5]">
        IR Lab &amp; Admin Console
      </h1>
      <p class="mt-1.5 text-sm text-[#A3A3A3] max-w-2xl">
        Compare <strong>TF-IDF</strong> vs <strong>Okapi BM25</strong> side-by-side, inspect automated
        <code class="font-mono text-[#F5F5F5]">Precision@K</code> benchmarks, analyze search logs, and manage catalog documents with live re-indexing.
      </p>
    </div>

    {#if isAdmin}
      <div class="px-3 py-1.5 bg-[#450A0A] border border-[#DC2626] text-[11px] font-mono uppercase tracking-wider text-[#F5F5F5] flex items-center gap-2 w-fit">
        <ShieldCheck class="w-4 h-4 text-[#DC2626]" />
        <span>Admin Full Access Enabled</span>
      </div>
    {/if}
  </div>

  <!-- Tab Bar -->
  <div class="flex flex-wrap border border-[#2A2A2A] bg-[#141414] w-fit mb-6">
    <button
      type="button"
      on:click={() => switchTab('compare')}
      class="px-4 sm:px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-r border-[#2A2A2A] flex items-center gap-2 transition-colors {activeTab === 'compare'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
    >
      <FlaskConical class="w-3.5 h-3.5" />
      <span>1. Side-by-Side</span>
    </button>
    <button
      type="button"
      on:click={() => switchTab('evaluate')}
      class="px-4 sm:px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-r border-[#2A2A2A] flex items-center gap-2 transition-colors {activeTab === 'evaluate'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
    >
      <BarChart3 class="w-3.5 h-3.5" />
      <span>2. Precision@K Eval</span>
    </button>
    <button
      type="button"
      on:click={() => switchTab('analytics')}
      class="px-4 sm:px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-r border-[#2A2A2A] flex items-center gap-2 transition-colors {activeTab === 'analytics'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
    >
      <Activity class="w-3.5 h-3.5" />
      <span>3. Query Analytics</span>
    </button>
    <button
      type="button"
      on:click={() => switchTab('catalog')}
      class="px-4 sm:px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 transition-colors {activeTab === 'catalog'
        ? 'bg-[#B91C1C] text-[#F5F5F5]'
        : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1E1E1E]'}"
    >
      <Database class="w-3.5 h-3.5" />
      <span>4. Catalog CRUD</span>
    </button>
  </div>

  <!-- TAB 1: Side-by-Side Comparison -->
  {#if activeTab === 'compare'}
    <div class="space-y-6">
      <form on:submit|preventDefault={runCompare} class="flex flex-col sm:flex-row gap-2 max-w-3xl">
        <div class="relative flex-1">
          <Search class="w-4 h-4 text-[#737373] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            bind:value={compareQuery}
            placeholder="Enter query to compare TF-IDF vs BM25..."
            class="w-full h-12 pl-10 pr-4 bg-[#141414] border border-[#2A2A2A] focus:border-[#DC2626] text-sm text-[#F5F5F5] placeholder-[#737373] focus:outline-none rounded-none"
          />
        </div>
        <button
          type="submit"
          disabled={compareLoading}
          class="h-12 px-6 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono font-bold uppercase tracking-widest text-[#F5F5F5] border border-[#DC2626]"
        >
          {compareLoading ? 'Comparing...' : 'Run Comparison'}
        </button>
      </form>

      {#if compareData}
        <!-- Summary Metrics -->
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 font-mono">
          <div class="p-4 bg-[#141414] border border-[#DC2626]">
            <div class="text-[10px] text-[#737373] uppercase">Top-10 Overlap</div>
            <div class="text-2xl font-bold text-[#F5F5F5] mt-1">
              {compareData.overlap_pct}%
            </div>
            <div class="text-[11px] text-[#A3A3A3]">
              {compareData.overlap_count} shared documents
            </div>
          </div>
          <div class="p-4 bg-[#141414] border border-[#2A2A2A]">
            <div class="text-[10px] text-[#737373] uppercase">TF-IDF Latency</div>
            <div class="text-2xl font-bold text-[#F5F5F5] mt-1">
              {Number(compareData.tfidf.latency_ms).toFixed(2)} ms
            </div>
            <div class="text-[11px] text-[#A3A3A3]">
              {compareData.tfidf.total_results} total matched
            </div>
          </div>
          <div class="p-4 bg-[#141414] border border-[#2A2A2A]">
            <div class="text-[10px] text-[#737373] uppercase">BM25 Latency</div>
            <div class="text-2xl font-bold text-[#DC2626] mt-1">
              {Number(compareData.bm25.latency_ms).toFixed(2)} ms
            </div>
            <div class="text-[11px] text-[#A3A3A3]">
              {compareData.bm25.total_results} total matched
            </div>
          </div>
          <div class="p-4 bg-[#141414] border border-[#2A2A2A]">
            <div class="text-[10px] text-[#737373] uppercase">Expanded Terms</div>
            <div class="text-xs text-[#F5F5F5] mt-1.5 break-words leading-relaxed">
              {compareData.trace?.expanded_query || '—'}
            </div>
          </div>
        </div>

        <!-- Side-by-Side Columns -->
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <!-- Left: TF-IDF -->
          <div class="bg-[#141414] border border-[#2A2A2A]">
            <div class="px-5 py-3.5 bg-[#0A0A0A] border-b border-[#2A2A2A] flex items-center justify-between">
              <div>
                <h2 class="font-mono text-sm font-bold uppercase tracking-wider text-[#F5F5F5]">
                  TF-IDF (Cosine Similarity)
                </h2>
                <div class="text-[10px] font-mono text-[#737373]">N-gram (1,2) · Sublinear TF</div>
              </div>
              <span class="px-2 py-0.5 text-[11px] font-mono bg-[#1E1E1E] border border-[#2A2A2A] text-[#F5F5F5]">
                {Number(compareData.tfidf.latency_ms).toFixed(2)} ms
              </span>
            </div>
            <div class="divide-y divide-[#2A2A2A]">
              {#each compareData.tfidf.results as item}
                {@const isShared = compareData.common_wine_ids.includes(item.id)}
                <div class="p-4 flex items-start justify-between gap-3 {isShared ? 'bg-[#141414]' : 'bg-[#0A0A0A]'}">
                  <div class="min-w-0">
                    <div class="flex items-center gap-2 mb-1">
                      <span class="px-1.5 py-0.5 text-[10px] font-mono font-bold bg-[#1E1E1E] border border-[#2A2A2A] text-[#F5F5F5]">
                        #{item.rank}
                      </span>
                      {#if isShared}
                        <span class="px-1.5 py-0.5 text-[9px] font-mono uppercase bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">
                          Overlap
                        </span>
                      {:else}
                        <span class="px-1.5 py-0.5 text-[9px] font-mono uppercase bg-[#1E1E1E] border border-[#2A2A2A] text-[#737373]">
                          TF-IDF Only
                        </span>
                      {/if}
                    </div>
                    <div class="font-serif text-sm font-bold text-[#F5F5F5]">{item.wine_name}</div>
                    <div class="text-[10px] font-mono text-[#737373] mt-0.5">
                      {item.sweetness_level} · ABV {Number(item.alcohol).toFixed(1)}% · Quality {item.quality}/10
                    </div>
                  </div>
                  <span class="shrink-0 font-mono text-xs font-bold text-[#F5F5F5] bg-[#0A0A0A] px-2 py-1 border border-[#2A2A2A]">
                    {formatScore(item.score)}
                  </span>
                </div>
              {/each}
            </div>
          </div>

          <!-- Right: BM25 -->
          <div class="bg-[#141414] border border-[#DC2626]">
            <div class="px-5 py-3.5 bg-[#0A0A0A] border-b border-[#2A2A2A] flex items-center justify-between">
              <div>
                <h2 class="font-mono text-sm font-bold uppercase tracking-wider text-[#F5F5F5]">
                  Okapi BM25
                </h2>
                <div class="text-[10px] font-mono text-[#737373]">Probabilistic Ranking · Normalized 0–1</div>
              </div>
              <span class="px-2 py-0.5 text-[11px] font-mono bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">
                {Number(compareData.bm25.latency_ms).toFixed(2)} ms
              </span>
            </div>
            <div class="divide-y divide-[#2A2A2A]">
              {#each compareData.bm25.results as item}
                {@const isShared = compareData.common_wine_ids.includes(item.id)}
                <div class="p-4 flex items-start justify-between gap-3 {isShared ? 'bg-[#141414]' : 'bg-[#0A0A0A]'}">
                  <div class="min-w-0">
                    <div class="flex items-center gap-2 mb-1">
                      <span class="px-1.5 py-0.5 text-[10px] font-mono font-bold bg-[#B91C1C] text-[#F5F5F5]">
                        #{item.rank}
                      </span>
                      {#if isShared}
                        <span class="px-1.5 py-0.5 text-[9px] font-mono uppercase bg-[#450A0A] border border-[#DC2626] text-[#F5F5F5]">
                          Overlap
                        </span>
                      {:else}
                        <span class="px-1.5 py-0.5 text-[9px] font-mono uppercase bg-[#1E1E1E] border border-[#2A2A2A] text-[#737373]">
                          BM25 Only
                        </span>
                      {/if}
                    </div>
                    <div class="font-serif text-sm font-bold text-[#F5F5F5]">{item.wine_name}</div>
                    <div class="text-[10px] font-mono text-[#737373] mt-0.5">
                      {item.sweetness_level} · ABV {Number(item.alcohol).toFixed(1)}% · Quality {item.quality}/10
                    </div>
                  </div>
                  <span class="shrink-0 font-mono text-xs font-bold text-[#F5F5F5] bg-[#0A0A0A] px-2 py-1 border border-[#2A2A2A]">
                    {formatScore(item.score)}
                  </span>
                </div>
              {/each}
            </div>
          </div>
        </div>
      {/if}
    </div>

  <!-- TAB 2: Evaluation Metrics -->
  {:else if activeTab === 'evaluate'}
    <div class="space-y-6">
      <div class="flex items-center justify-between">
        <p class="text-sm text-[#A3A3A3]">
          Automated evaluation over <strong class="text-[#F5F5F5]">6 benchmark queries</strong> with deterministic ground-truth dataset rules.
        </p>
        <button
          type="button"
          on:click={runEvaluate}
          disabled={evalLoading}
          class="px-4 py-2 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono font-bold uppercase tracking-wider text-[#F5F5F5]"
        >
          {evalLoading ? 'Evaluating...' : 'Re-run Benchmark'}
        </button>
      </div>

      {#if evalData}
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 font-mono">
          <div class="p-5 bg-[#141414] border border-[#2A2A2A]">
            <div class="text-xs uppercase tracking-widest text-[#A3A3A3] mb-3">TF-IDF Average</div>
            <div class="grid grid-cols-3 gap-3">
              <div>
                <div class="text-[10px] text-[#737373]">Avg P@5</div>
                <div class="text-2xl font-bold text-[#F5F5F5]">{evalData.summary.tfidf.avg_precision_at_5.toFixed(4)}</div>
              </div>
              <div>
                <div class="text-[10px] text-[#737373]">Avg P@10</div>
                <div class="text-2xl font-bold text-[#F5F5F5]">{evalData.summary.tfidf.avg_precision_at_10.toFixed(4)}</div>
              </div>
              <div>
                <div class="text-[10px] text-[#737373]">Latency</div>
                <div class="text-2xl font-bold text-[#A3A3A3]">{evalData.summary.tfidf.avg_latency_ms.toFixed(2)}ms</div>
              </div>
            </div>
          </div>

          <div class="p-5 bg-[#141414] border border-[#DC2626]">
            <div class="text-xs uppercase tracking-widest text-[#DC2626] mb-3">Okapi BM25 Average</div>
            <div class="grid grid-cols-3 gap-3">
              <div>
                <div class="text-[10px] text-[#737373]">Avg P@5</div>
                <div class="text-2xl font-bold text-[#F5F5F5]">{evalData.summary.bm25.avg_precision_at_5.toFixed(4)}</div>
              </div>
              <div>
                <div class="text-[10px] text-[#737373]">Avg P@10</div>
                <div class="text-2xl font-bold text-[#F5F5F5]">{evalData.summary.bm25.avg_precision_at_10.toFixed(4)}</div>
              </div>
              <div>
                <div class="text-[10px] text-[#737373]">Latency</div>
                <div class="text-2xl font-bold text-[#DC2626]">{evalData.summary.bm25.avg_latency_ms.toFixed(2)}ms</div>
              </div>
            </div>
          </div>
        </div>

        <div class="bg-[#141414] border border-[#2A2A2A] overflow-x-auto">
          <table class="w-full text-left font-mono text-xs">
            <thead class="bg-[#0A0A0A] border-b border-[#2A2A2A] text-[#737373] uppercase text-[10px]">
              <tr>
                <th class="px-4 py-3">Benchmark Query</th>
                <th class="px-4 py-3">Ground-Truth Rule</th>
                <th class="px-4 py-3 text-right">Rel. Docs</th>
                <th class="px-4 py-3 text-right">TF-IDF P@5</th>
                <th class="px-4 py-3 text-right">TF-IDF P@10</th>
                <th class="px-4 py-3 text-right text-[#DC2626]">BM25 P@5</th>
                <th class="px-4 py-3 text-right text-[#DC2626]">BM25 P@10</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[#2A2A2A]">
              {#each evalData.queries as q}
                <tr class="hover:bg-[#1E1E1E]">
                  <td class="px-4 py-3 text-[#F5F5F5] font-bold">"{q.query}"</td>
                  <td class="px-4 py-3 text-[#A3A3A3] text-[11px]">{q.rule_description}</td>
                  <td class="px-4 py-3 text-right text-[#F5F5F5]">{q.relevant_docs_in_corpus}</td>
                  <td class="px-4 py-3 text-right text-[#F5F5F5]">{q.tfidf.precision_at_5.toFixed(2)}</td>
                  <td class="px-4 py-3 text-right text-[#F5F5F5]">{q.tfidf.precision_at_10.toFixed(2)}</td>
                  <td class="px-4 py-3 text-right font-bold {q.bm25.precision_at_5 >= q.tfidf.precision_at_5 ? 'text-[#DC2626]' : 'text-[#F5F5F5]'}">
                    {q.bm25.precision_at_5.toFixed(2)}
                  </td>
                  <td class="px-4 py-3 text-right font-bold {q.bm25.precision_at_10 >= q.tfidf.precision_at_10 ? 'text-[#DC2626]' : 'text-[#F5F5F5]'}">
                    {q.bm25.precision_at_10.toFixed(2)}
                  </td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      {/if}
    </div>

  <!-- TAB 3: Query Analytics (Admin Only) -->
  {:else if activeTab === 'analytics'}
    {#if !isAdmin}
      <div class="p-10 bg-[#141414] border border-[#DC2626] text-center max-w-xl mx-auto">
        <ShieldCheck class="w-10 h-10 text-[#DC2626] mx-auto mb-3" />
        <h2 class="font-serif text-2xl font-bold text-[#F5F5F5]">Admin Access Required</h2>
        <p class="text-sm text-[#A3A3A3] mt-2">
          Sign in with the demo Admin account (<code class="font-mono text-[#F5F5F5]">admin@winestore.test</code>) to inspect query logs and store analytics.
        </p>
        <button
          type="button"
          on:click={() => authModalOpen.set(true)}
          class="mt-5 px-6 py-2.5 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono font-bold uppercase tracking-widest text-[#F5F5F5]"
        >
          Open Login Modal
        </button>
      </div>
    {:else if analyticsLoading}
      <div class="h-48 bg-[#141414] border border-[#2A2A2A] animate-pulse"></div>
    {:else if analytics}
      <div class="space-y-6">
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 font-mono">
          <div class="p-4 bg-[#141414] border border-[#2A2A2A]">
            <div class="text-[10px] text-[#737373] uppercase">Total Searches</div>
            <div class="text-2xl font-bold text-[#F5F5F5] mt-1">{analytics.total_searches}</div>
          </div>
          <div class="p-4 bg-[#141414] border border-[#2A2A2A]">
            <div class="text-[10px] text-[#737373] uppercase">Avg Latency</div>
            <div class="text-2xl font-bold text-[#F5F5F5] mt-1">{analytics.avg_latency_ms} ms</div>
          </div>
          <div class="p-4 bg-[#141414] border border-[#DC2626]">
            <div class="text-[10px] text-[#737373] uppercase">Zero-Result Queries</div>
            <div class="text-2xl font-bold text-[#DC2626] mt-1">{analytics.zero_result_count}</div>
          </div>
          <div class="p-4 bg-[#141414] border border-[#2A2A2A]">
            <div class="text-[10px] text-[#737373] uppercase">Orders / Revenue</div>
            <div class="text-lg font-bold text-[#F5F5F5] mt-1">
              {analytics.store_stats.total_orders} · {formatIDR(analytics.store_stats.total_revenue)}
            </div>
          </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div class="bg-[#141414] border border-[#2A2A2A]">
            <div class="px-5 py-3 bg-[#0A0A0A] border-b border-[#2A2A2A] text-xs font-mono font-bold uppercase tracking-wider text-[#F5F5F5]">
              Top Searched Queries
            </div>
            <div class="divide-y divide-[#2A2A2A] font-mono text-xs">
              {#if analytics.top_queries.length === 0}
                <div class="p-5 text-[#737373]">No queries logged yet.</div>
              {:else}
                {#each analytics.top_queries as row}
                  <div class="px-5 py-2.5 flex items-center justify-between">
                    <span class="text-[#F5F5F5]">"{row.query}"</span>
                    <span class="text-[#A3A3A3]">{row.count}× · avg {row.avg_results} docs</span>
                  </div>
                {/each}
              {/if}
            </div>
          </div>

          <div class="bg-[#141414] border border-[#2A2A2A]">
            <div class="px-5 py-3 bg-[#0A0A0A] border-b border-[#2A2A2A] text-xs font-mono font-bold uppercase tracking-wider text-[#DC2626]">
              Zero-Result Queries (Typo / Gap Signals)
            </div>
            <div class="divide-y divide-[#2A2A2A] font-mono text-xs">
              {#if analytics.zero_result_queries.length === 0}
                <div class="p-5 text-[#737373]">No zero-result queries recorded.</div>
              {:else}
                {#each analytics.zero_result_queries as row}
                  <div class="px-5 py-2.5 flex items-center justify-between">
                    <span class="text-[#F5F5F5]">"{row.query}"</span>
                    <span class="text-[#DC2626] font-bold">{row.count}×</span>
                  </div>
                {/each}
              {/if}
            </div>
          </div>
        </div>

        <div class="bg-[#141414] border border-[#2A2A2A] p-5">
          <div class="text-xs font-mono font-bold uppercase tracking-wider text-[#F5F5F5] mb-3">
            Algorithm Usage Distribution
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 font-mono text-xs">
            {#each analytics.algorithm_distribution as dist}
              <div class="p-3 bg-[#0A0A0A] border border-[#2A2A2A] flex justify-between items-center">
                <span class="uppercase font-bold text-[#F5F5F5]">{dist.algorithm}</span>
                <span class="text-[#A3A3A3]">{dist.count} runs ({dist.avg_latency_ms} ms)</span>
              </div>
            {/each}
          </div>
        </div>
      </div>
    {/if}

  <!-- TAB 4: Catalog Management (Admin Only) -->
  {:else if activeTab === 'catalog'}
    {#if !isAdmin}
      <div class="p-10 bg-[#141414] border border-[#DC2626] text-center max-w-xl mx-auto">
        <ShieldCheck class="w-10 h-10 text-[#DC2626] mx-auto mb-3" />
        <h2 class="font-serif text-2xl font-bold text-[#F5F5F5]">Admin Access Required</h2>
        <p class="text-sm text-[#A3A3A3] mt-2">
          Sign in as Admin to add, edit, or delete wine records. Every change automatically calls <code class="font-mono text-[#F5F5F5]">ir_engine.reindex()</code>.
        </p>
        <button
          type="button"
          on:click={() => authModalOpen.set(true)}
          class="mt-5 px-6 py-2.5 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono font-bold uppercase tracking-widest text-[#F5F5F5]"
        >
          Open Login Modal
        </button>
      </div>
    {:else}
      <div class="space-y-5">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <form on:submit|preventDefault={loadCatalog} class="flex gap-2 flex-1 max-w-md">
            <input
              type="text"
              bind:value={catalogQuery}
              placeholder="Filter catalog by name or brand..."
              class="flex-1 h-10 px-3 bg-[#141414] border border-[#2A2A2A] focus:border-[#DC2626] text-xs text-[#F5F5F5] focus:outline-none rounded-none"
            />
            <button
              type="submit"
              class="h-10 px-4 bg-[#1E1E1E] hover:bg-[#2A2A2A] border border-[#2A2A2A] text-xs font-mono uppercase text-[#F5F5F5]"
            >
              Filter
            </button>
          </form>

          <button
            type="button"
            on:click={openCreate}
            class="h-10 px-5 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono font-bold uppercase tracking-wider text-[#F5F5F5] flex items-center gap-2 w-fit"
          >
            <Plus class="w-4 h-4" />
            Add New Wine
          </button>
        </div>

        {#if editingId !== null}
          <form on:submit|preventDefault={saveWine} class="p-5 bg-[#141414] border border-[#DC2626] space-y-4">
            <div class="flex items-center justify-between pb-3 border-b border-[#2A2A2A]">
              <h3 class="font-mono text-xs font-bold uppercase tracking-widest text-[#F5F5F5]">
                {editingId === 'new' ? 'Create New Wine Record (+ Auto Re-index)' : `Edit Wine #${editingId} (+ Auto Re-index)`}
              </h3>
              <button type="button" on:click={() => (editingId = null)} class="text-[#A3A3A3] hover:text-[#F5F5F5]">
                <X class="w-4 h-4" />
              </button>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              <div>
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Brand</label>
                <input required bind:value={form.brand} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] text-[#F5F5F5] focus:border-[#DC2626] focus:outline-none" />
              </div>
              <div class="md:col-span-2">
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Wine Name</label>
                <input required bind:value={form.wine_name} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] text-[#F5F5F5] focus:border-[#DC2626] focus:outline-none" />
              </div>
              <div class="md:col-span-3">
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Description</label>
                <textarea required rows="2" bind:value={form.description} class="w-full p-3 bg-[#1E1E1E] border border-[#2A2A2A] text-[#F5F5F5] focus:border-[#DC2626] focus:outline-none"></textarea>
              </div>
              <div>
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Price (IDR)</label>
                <input type="number" required min="0" bind:value={form.price} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] font-mono text-[#F5F5F5]" />
              </div>
              <div>
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Stock</label>
                <input type="number" required min="0" bind:value={form.stock} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] font-mono text-[#F5F5F5]" />
              </div>
              <div>
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Quality (3–8)</label>
                <input type="number" required min="3" max="8" bind:value={form.quality} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] font-mono text-[#F5F5F5]" />
              </div>
              <div>
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Alcohol (%)</label>
                <input type="number" step="0.1" required bind:value={form.alcohol} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] font-mono text-[#F5F5F5]" />
              </div>
              <div>
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">Residual Sugar (g/L)</label>
                <input type="number" step="0.1" required bind:value={form.residual_sugar} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] font-mono text-[#F5F5F5]" />
              </div>
              <div>
                <label class="block text-[10px] font-mono uppercase text-[#737373] mb-1">pH</label>
                <input type="number" step="0.01" required bind:value={form.pH} class="w-full h-9 px-3 bg-[#1E1E1E] border border-[#2A2A2A] font-mono text-[#F5F5F5]" />
              </div>
            </div>

            <div class="flex justify-end gap-2 pt-2">
              <button type="button" on:click={() => (editingId = null)} class="px-4 py-2 bg-[#0A0A0A] border border-[#2A2A2A] text-xs font-mono uppercase text-[#A3A3A3]">
                Cancel
              </button>
              <button type="submit" class="px-6 py-2 bg-[#B91C1C] hover:bg-[#DC2626] text-xs font-mono font-bold uppercase text-[#F5F5F5]">
                Save &amp; Re-index
              </button>
            </div>
          </form>
        {/if}

        <div class="text-[11px] font-mono text-[#737373]">
          Showing {catalogItems.length} of {catalogTotal.toLocaleString('en-US')} catalog records
        </div>

        <div class="bg-[#141414] border border-[#2A2A2A] overflow-x-auto">
          <table class="w-full text-left font-mono text-xs">
            <thead class="bg-[#0A0A0A] border-b border-[#2A2A2A] text-[#737373] uppercase text-[10px]">
              <tr>
                <th class="px-4 py-3">ID</th>
                <th class="px-4 py-3">Wine</th>
                <th class="px-4 py-3">Tier</th>
                <th class="px-4 py-3 text-right">Q</th>
                <th class="px-4 py-3 text-right">ABV</th>
                <th class="px-4 py-3 text-right">Stock</th>
                <th class="px-4 py-3 text-right">Price</th>
                <th class="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[#2A2A2A]">
              {#each catalogItems as wine}
                <tr class="hover:bg-[#1E1E1E]">
                  <td class="px-4 py-2.5 text-[#737373]">#{wine.id}</td>
                  <td class="px-4 py-2.5">
                    <div class="text-[#F5F5F5] font-sans font-semibold">{wine.wine_name}</div>
                    <div class="text-[10px] text-[#737373]">{wine.brand}</div>
                  </td>
                  <td class="px-4 py-2.5 text-[#A3A3A3]">{wine.tier}</td>
                  <td class="px-4 py-2.5 text-right text-[#F5F5F5]">{wine.quality}</td>
                  <td class="px-4 py-2.5 text-right text-[#A3A3A3]">{Number(wine.alcohol).toFixed(1)}%</td>
                  <td class="px-4 py-2.5 text-right {wine.stock <= 5 ? 'text-[#DC2626]' : 'text-[#F5F5F5]'}">{wine.stock}</td>
                  <td class="px-4 py-2.5 text-right text-[#F5F5F5]">{formatIDR(wine.price)}</td>
                  <td class="px-4 py-2.5 text-right whitespace-nowrap">
                    <button
                      type="button"
                      on:click={() => openEdit(wine)}
                      class="p-1.5 mr-1 bg-[#0A0A0A] border border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#F5F5F5]"
                      title="Edit Wine"
                    >
                      <Pencil class="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      on:click={() => deleteWine(wine)}
                      class="p-1.5 bg-[#0A0A0A] border border-[#2A2A2A] hover:border-[#DC2626] text-[#A3A3A3] hover:text-[#DC2626]"
                      title="Delete Wine"
                    >
                      <Trash2 class="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      </div>
    {/if}
  {/if}
</main>
