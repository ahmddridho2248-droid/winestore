# Product Requirements Document (PRD): WineStoreQT

**Project Name:** WineStoreQT — Smart Wine E-Commerce & Information Retrieval Engine  
**Version:** 1.0  
**Target Environment:** Local-first Web Application (Built via Antigravity IDE)  
**Primary Dataset:** `WineQT_enriched.csv` (1,143 rows, 16 columns)

---

## 1. Product Overview & Objectives

**WineStoreQT** adalah aplikasi web e-commerce katalog wine yang mengintegrasikan mesin **Information Retrieval (IR)** sebagai fitur inti. Aplikasi ini menggabungkan pengalaman belanja toko wine modern (browsing, filtering, wishlist, cart, checkout, autentikasi) dengan kemampuan pencarian tingkat lanjut berbasis teks dan vektor fitur kimiawi.

**Tujuan Utama:**
1. Menghadirkan mesin pencari multi-algoritma (**TF-IDF**, **Okapi BM25**, dan **Hybrid Search**) yang cepat, akurat, dan transparan.
2. Menghubungkan sistem **Login/User Account** secara langsung dengan IR melalui *Search History*, *Query Logging*, dan *Personalized Relevance Feedback* (User Profile Vector).
3. Menyediakan modul **IR Lab** untuk mendemonstrasikan pipeline IR, perbandingan algoritma *side-by-side*, *score breakdown*, dan evaluasi metrik (`Precision@K`).

---

## 2. Design System & Visual Guardrails (Strict Black & Red)

Desain mengusung gaya **Editorial Brutalist-Luxury**: tajam, solid, kontras tinggi, maskulin, dan bersih tanpa elemen dekoratif berlebihan.

### 2.1 Color Palette (Solid Hex Only)

| Token Name | Hex Code | Usage |
| :--- | :--- | :--- |
| `--bg-primary` | `#0A0A0A` | Latar belakang utama halaman (Matte Jet Black) |
| `--bg-surface` | `#141414` | Kartu produk, panel sidebar, modal, navbar |
| `--bg-elevated` | `#1E1E1E` | Input field, hover state, dropdown, badge netral |
| `--border-subtle` | `#2A2A2A` | Garis pemisah tipis (`1px solid`) |
| `--border-active` | `#DC2626` | Border aktif, fokus input, aksen kartu terpilih |
| `--accent-red` | `#B91C1C` | Primary CTA button, highlight aktif, brand accent (Wine Crimson) |
| `--accent-red-hover` | `#DC2626` | Hover state tombol merah & badge penting |
| `--accent-red-muted` | `#450A0A` | Background badge/tag kategori & keyword highlight |
| `--text-primary` | `#F5F5F5` | Judul utama, nama wine, harga |
| `--text-secondary` | `#A3A3A3` | Deskripsi, metadata, label filter |
| `--text-muted` | `#737373` | Placeholder, timestamp, caption |

### 2.2 Strict Anti-Gradient & Styling Rules (Wajib Dipatuhi Agent)
* **ZERO GRADIENTS:** Dilarang keras menggunakan `linear-gradient`, `radial-gradient`, `conic-gradient`, atau class Tailwind `bg-gradient-*`, `from-*`, `via-*`, `to-*` di seluruh codebase (termasuk tombol, hero banner, overlay gambar, maupun teks).
* **NO NEON / GLOW BLOBS:** Tidak ada efek *blur blob*, *glassmorphism* buram, atau *drop-shadow* warna-warni.
* **Sharp Geometry:** Gunakan sudut tegas (`rounded-none` atau maksimal `rounded-sm` / `2px–4px`) dengan border solid `1px` untuk memisahkan hierarki antar elemen.
* **Typography:**
  * Heading / Brand / Wine Title: Serif tegas (`Playfair Display` atau `Cormorant Garamond` via Google Fonts).
  * Body / UI / Data Angka: Sans-serif bersih (`Inter`) + Monospace (`JetBrains Mono`) khusus untuk skor similarity, latency (`ms`), dan data teknis di IR Lab.

---

## 3. Tech Stack & Project Architecture

| Layer | Teknologi | Keterangan |
| :--- | :--- | :--- |
| **Backend** | Python 3.13 + **FastAPI** + Uvicorn | REST API + IR Engine |
| **IR & Data** | `pandas`, `numpy`, `scikit-learn`, `rank-bm25` | TF-IDF, BM25, Cosine Similarity, Scaling |
| **Database** | **SQLite** (`winestore.db`) | Zero-config, offline-ready |
| **Auth** | `bcrypt` (atau `passlib`) + `PyJWT` | Password hashing + JWT Bearer Token |
| **Frontend** | **Svelte + Vite + Tailwind CSS** | SPA ringan, cepat, komponen modular |

### Struktur Folder (`WineStoreQT`)
```text
WineStoreQT/
├── PRD.md
├── backend/
│   ├── main.py                # Entry point FastAPI & CORS setup
│   ├── database.py            # Koneksi SQLite, init schema, auto-seeder dari CSV
│   ├── auth.py                # Register, login, JWT verify, role guard
│   ├── ir_engine.py           # TF-IDF, BM25, Hybrid, Similar, Expansion, Typo, Eval
│   ├── routers/
│   │   ├── auth_routes.py
│   │   ├── search_routes.py   # /search, /suggest, /similar, /compare, /ir-lab
│   │   ├── store_routes.py    # /wines, /wishlist, /cart, /orders
│   │   └── admin_routes.py    # CRUD wine (+ auto re-index), query analytics
│   ├── data/
│   │   └── WineQT_enriched.csv
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── tailwind.config.js
    └── src/
        ├── lib/
        │   ├── api.js         # Fetch wrapper + JWT header
        │   └── stores.js      # Auth state, cart count, search state
        ├── components/
        │   ├── Navbar.svelte
        │   ├── SearchHero.svelte
        │   ├── FilterSidebar.svelte
        │   ├── WineCard.svelte
        │   ├── WineDetailModal.svelte
        │   ├── CartDrawer.svelte
        │   └── AuthModal.svelte
        └── pages/
            ├── Storefront.svelte
            ├── OrdersWishlist.svelte
            └── AdminIRLab.svelte
```

---

## 4. Dataset & Database Schema

Saat backend pertama kali dijalankan, `database.py` otomatis membaca `backend/data/WineQT_enriched.csv` (1.143 baris) dan melakukan *seeding* ke tabel `wines` jika tabel masih kosong.

### 4.1 Auto-Generated Store Columns (Saat Seeding)
Karena CSV asli belum memiliki harga dan stok, generator menentukan nilai secara deterministik (pakai `seed=42`) berdasarkan `quality`:
* **Quality 8 (`Grand Reserve`):** Harga `Rp 1.800.000 – Rp 2.500.000`, Stok `5 – 15`
* **Quality 7 (`Reserve`):** Harga `Rp 950.000 – Rp 1.600.000`, Stok `10 – 25`
* **Quality 6 (`Estate`):** Harga `Rp 450.000 – Rp 850.000`, Stok `15 – 40`
* **Quality 5 (`Classic`):** Harga `Rp 250.000 – Rp 420.000`, Stok `20 – 60`
* **Quality 3–4 (`Table Red`):** Harga `Rp 150.000 – Rp 240.000`, Stok `30 – 80`

### 4.2 SQLite Schema
1. **`users`**: `id`, `name`, `email (UNIQUE)`, `password_hash`, `role ('customer' | 'admin')`, `created_at`
   * *Default Seed Accounts:*
     * Customer: `customer@winestore.test` / `demo123`
     * Admin: `admin@winestore.test` / `admin123`
2. **`wines`**: `id`, `brand`, `wine_name`, `description`, `tier`, `sweetness_level`, `price`, `stock`, `fixed_acidity`, `volatile_acidity`, `citric_acid`, `residual_sugar`, `chlorides`, `free_sulfur_dioxide`, `total_sulfur_dioxide`, `density`, `pH`, `sulphates`, `alcohol`, `quality`
3. **`search_logs`**: `id`, `user_id (NULLABLE)`, `raw_query`, `expanded_query`, `algorithm`, `result_count`, `latency_ms`, `created_at`
4. **`wishlist`**: `id`, `user_id`, `wine_id`, `created_at` *(UNIQUE `user_id, wine_id`)*
5. **`cart_items`**: `id`, `user_id`, `wine_id`, `qty` *(UNIQUE `user_id, wine_id`)*
6. **`orders`**: `id`, `user_id`, `total_price`, `status`, `created_at`
7. **`order_items`**: `id`, `order_id`, `wine_id`, `qty`, `unit_price`

---

## 5. Information Retrieval (IR) Engine Specification

Semua logika pencarian diisolasi di `backend/ir_engine.py` dan di-load ke memory saat startup (serta menyediakan method `reindex()` yang otomatis dipanggil saat Admin menambah/mengedit/menghapus produk).

### 5.1 Corpus & Preprocessing Pipeline
* **Document Representation:** Gabungan `wine_name` (bobot 2x dengan pengulangan token) + `brand` (2x) + `tier` + `description`.
* **Pipeline Stages (disimpan & dikembalikan untuk fitur Trace):**
  1. `Raw Query`
  2. `Case Folding & Regex Tokenization` (hapus karakter non-alfanumerik)
  3. `Stopword Removal` (English + Indonesian basic stopwords)
  4. `Bilingual Query Expansion` (dictionary mapping Indo -> Inggris)
  5. `Final Query Terms`

### 5.2 Bilingual Query Expansion (ID -> EN)
Contoh kamus ekspansi bawaan:
* `manis` -> `sweet off-dry`
* `asam` / `kecut` / `segar` -> `acidic acidity tangy citrus`
* `kering` / `sepat` -> `dry crisp`
* `keras` / `kuat` / `tinggi` -> `high alcohol full-bodied bold`
* `ringan` / `lembut` -> `light-bodied low alcohol smooth mellow`
* `mahal` / `mewah` / `bagus` -> `premium reserve grand high-quality`
* `murah` / `ekonomis` -> `budget entry-level table`

### 5.3 Search Algorithms
1. **TF-IDF (`tfidf`)**: `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` + `cosine_similarity`.
2. **Okapi BM25 (`bm25`)**: Menggunakan `BM25Okapi` atas token korpus. Skor dinormalisasi `0.0 – 1.0` saat ditampilkan agar mudah dibandingkan.
3. **Hybrid Search (`hybrid`)**:
   * Menggabungkan skor teks BM25 (`S_text`) dengan skor profil numerik (`S_quality_norm`) dan (jika user login serta punya wishlist/order) **User Profile Vector Boost** (`S_profile`).
   * Formula default: `Score_hybrid = 0.70 * S_text + 0.15 * S_quality_norm + 0.15 * S_profile`
   * Jika user belum login atau belum punya riwayat interaksi, bobot otomatis menjadi `0.85 * S_text + 0.15 * S_quality_norm`.

### 5.4 Advanced IR Features
* **Find Similar Wines (`/similar/{wine_id}`):** Menormalisasi 11 fitur numerik kimiawi (`fixed_acidity` s.d. `alcohol` + `quality`) dengan `StandardScaler`, lalu menghitung **Cosine Similarity** untuk mengembalikan Top-6 wine paling identik secara komposisi kimiawi.
* **Typo Tolerance (*Did You Mean?*):** Jika hasil pencarian `0` atau skor maksimal `< 0.08`, bandingkan token query dengan vocabulary korpus menggunakan `difflib.get_close_matches` (cutoff `0.75`) dan kirim field `did_you_mean` di response JSON.
* **Score Breakdown (Explainability):** Untuk setiap dokumen hasil, kembalikan list `matched_terms` beserta bobot TF-IDF/BM25 per term agar user bisa melihat alasan ranking.
* **Live Autocomplete (`/suggest?q=`):** Mengembalikan maksimal 6 saran cepat gabungan dari nama brand, varietal, dan *wine_name*.
* **Evaluation Suite (`/ir-lab/evaluate`):** Berisi minimal 5 *benchmark test queries* dengan aturan *ground-truth relevance* berbasis atribut dataset (misal query `"penfolds reserve"` relevan jika `brand == 'Penfolds'` dan `quality >= 7`; query `"sweet high alcohol"` relevan jika `residual_sugar >= 4.0` dan `alcohol >= 11.5`), lalu menghitung **Precision@5**, **Precision@10**, dan rata-rata latency untuk **TF-IDF vs BM25**.

---

## 6. Functional Requirements & User Flows

### 6.1 Role Access Matrix

| Fitur | Guest | Customer | Admin |
| :--- | :---: | :---: | :---: |
| Search (TF-IDF / BM25 / Hybrid), Filter, Sort, Similar Wines | Ya | Ya | Ya |
| Lihat Detail Wine & Score Breakdown ("Why #1?") | Ya | Ya | Ya |
| Search History Pribadi & Personalized Hybrid Boost | Tidak | Ya | Ya |
| Wishlist, Cart, & Simulasi Checkout | Redirect Login | Ya | Ya |
| **IR Lab** (Compare TF-IDF vs BM25, Trace Pipeline, Precision@K) | View-Only (Opsional) | View-Only (Opsional) | Full Access |
| **Admin Panel** (CRUD Wine + Auto Re-index, Query Analytics) | Tidak | Tidak | Ya |

### 6.2 Key Pages & UI Components
1. **Storefront (Home):**
   * **Top Navbar:** Logo `WINESTORE.QT` (serif, aksen titik merah), link *Catalog*, *IR Lab*, tombol *Cart* (dengan counter merah), tombol *Login / Profile*.
   * **Search Hero:** Search bar besar dengan border `1px solid #2A2A2A` (fokus `#DC2626`), dropdown *Live Autocomplete*, toggle pill algoritma (`TF-IDF` | `BM25` | `HYBRID`), dan quick-chip contoh query (`"penfolds reserve"`, `"manis alkohol tinggi"`, `"dry pinot noir"`).
   * **Pipeline Strip (Collapsible):** Menampilkan ringkas latency (`ms`), jumlah dokumen ditemukan, *Did you mean?* (jika typo), dan tombol *"Lihat Trace Preprocessing"*.
   * **Sidebar Filter (Faceted Search):** Brand, Tier, Sweetness (`Dry`, `Off-Dry`, `Sweet`), Range Quality (`3–8`), Range Alcohol (`%`), dan Sort (`Relevance`, `Highest Quality`, `Lowest Price`, `Highest Price`).
   * **Product Grid:** Kartu hitam (`#141414`) berborder tipis, menampilkan rank badge (`#1`), skor similarity (`0.8421` monospace), nama wine, highlight kata yang cocok di deskripsi, harga (Rp), badge `ABV` & `Quality`, tombol `Add to Cart`, ikon `Wishlist`, dan tombol `Similar`.
2. **Wine Detail Modal:**
   * Menampilkan 11 parameter kimiawi dalam visualisasi horizontal bar solid merah-abu, bagian **"Score Breakdown (Matched Terms)"**, serta grid **"Similar Wines by Chemical Profile"**.
3. **Auth Modal (Login & Register):**
   * Form bersih hitam-merah, dilengkapi **2 tombol Quick-Fill** di bawah form: `[Fill Demo Customer]` dan `[Fill Demo Admin]` untuk mempercepat demo presentasi.
4. **Cart Drawer & Orders/Wishlist Page:**
   * Slide-over drawer kanan untuk atur qty, subtotal, dan tombol **Checkout** (mengurangi stok di SQLite & mencatat order baru).
5. **IR Lab & Admin Dashboard:**
   * **Tab 1 — Side-by-Side Comparison:** 1 input query menampilkan hasil Top-10 **TF-IDF** (kiri) vs **BM25** (kanan), lengkap dengan *Overlap Percentage* dan *Latency*.
   * **Tab 2 — Evaluation Metrics:** Tabel otomatis perbandingan `Precision@5` & `Precision@10` antara TF-IDF vs BM25 pada benchmark queries.
   * **Tab 3 — Query Analytics:** Menampilkan *Top Searched Queries* dan *Zero-Result Queries* dari tabel `search_logs`.
   * **Tab 4 — Catalog Management:** Form tambah/edit/hapus wine yang langsung men-trigger `ir_engine.reindex()`.

---

## 7. API Endpoints Contract

| Method | Endpoint | Auth | Deskripsi |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Daftar akun customer baru |
| `POST` | `/api/auth/login` | Public | Login & return JWT + user info |
| `GET` | `/api/auth/me` | Bearer | Info user aktif + status profil selera |
| `GET` | `/api/search` | Optional Bearer | Params: `q`, `algo`, `brand`, `tier`, `sweetness`, `min_quality`, `min_alc`, `sort`, `top_k` |
| `GET` | `/api/suggest` | Public | Autocomplete dropdown (`q`) |
| `GET` | `/api/wines/{id}` | Public | Detail 1 wine lengkap |
| `GET` | `/api/wines/{id}/similar` | Public | Top-6 wine mirip berdasarkan 11 fitur numerik |
| `GET` | `/api/ir-lab/compare` | Public | Perbandingan TF-IDF vs BM25 + overlap + trace |
| `GET` | `/api/ir-lab/evaluate` | Public | Hitung `Precision@5` & `Precision@10` benchmark |
| `GET/POST/DELETE` | `/api/wishlist` | Customer/Admin | Kelola wishlist (memengaruhi User Profile Vector) |
| `GET/POST/PATCH/DELETE` | `/api/cart` | Customer/Admin | Kelola keranjang belanja |
| `GET/POST` | `/api/orders` | Customer/Admin | Checkout & riwayat pesanan |
| `GET` | `/api/history` | Customer/Admin | Riwayat pencarian user yang sedang login |
| `POST/PUT/DELETE` | `/api/admin/wines` | Admin | CRUD produk + trigger `ir_engine.reindex()` |
| `GET` | `/api/admin/analytics` | Admin | Top queries, zero-result queries, distribusi algoritma |

---

## 8. Execution Plan (Urutan Kerja untuk Antigravity Agent)

1. **Phase 1 — Backend Core & Data Seeding:** Setup FastAPI, `requirements.txt`, SQLite schema, dan auto-seeder dari `WineQT_enriched.csv` (termasuk generate harga, stok, dan akun demo).
2. **Phase 2 — IR Engine Implementation:** Bangun `ir_engine.py` (Preprocessing Trace, Bilingual Query Expansion, TF-IDF, BM25, Hybrid + User Profile Vector, Numeric Cosine Similarity, Typo Tolerance, dan Benchmark Evaluator).
3. **Phase 3 — Auth & E-Commerce Endpoints:** Implementasikan JWT Auth, Wishlist, Cart, Checkout, Search Logging, dan Admin CRUD + Auto Re-index.
4. **Phase 4 — Frontend Setup & Design System:** Inisialisasi Svelte + Vite + Tailwind CSS dengan palet **strict Black & Red (Zero Gradients)** sesuai Section 2.
5. **Phase 5 — Storefront, Modal, & Auth UI:** Bangun Search Hero, Autocomplete, Faceted Sidebar, Product Grid dengan keyword highlighting, Wine Detail Modal (chemical bars + similar wines), Cart Drawer, dan Auth Modal + quick-fill buttons.
6. **Phase 6 — IR Lab & Admin Panel:** Bangun halaman Side-by-Side Comparison, Evaluation Metrics, Query Analytics, dan CRUD Catalog.
7. **Phase 7 — Verification:** Uji semua endpoint API, pastikan tidak ada gradient CSS di seluruh file frontend, dan verifikasi alur penuh (Search -> Typo -> Login -> Wishlist -> Personalized Hybrid Search -> Checkout -> IR Lab).
