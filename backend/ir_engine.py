import difflib
import math
import re
import threading
import time
from typing import Any, Callable, Optional

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler

from database import CHEMICAL_COLUMNS, fetch_all_wines

NUMERIC_FEATURES = CHEMICAL_COLUMNS + ["quality"]

# Keep domain words (dry, off, sweet, high, low, strong, light, full, red, old, new) OUT of stopwords!
STOPWORDS_EN_ID = {
    # English basic stopwords
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "as", "is", "was", "are", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "this", "that", "these", "those",
    "it", "its", "they", "them", "their", "we", "our", "you", "your", "me", "my",
    "so", "if", "then", "than", "too", "very", "just", "about", "into", "over",
    "under", "between", "through", "during", "before", "after", "above", "below",
    # Indonesian basic stopwords
    "yang", "dan", "atau", "di", "ke", "dari", "untuk", "pada", "dengan", "ini",
    "itu", "adalah", "sebagai", "ada", "akan", "bisa", "juga", "sudah", "belum",
    "lebih", "sangat", "tidak", "tanpa", "bagi", "oleh", "dalam", "saat", "saya",
    "aku", "kamu", "cari", "carikan", "tolong", "mau", "ingin", "rekomendasi",
    "wine", "anggur", "rasa", "kadar", "level", "tipe", "jenis", "botol", "minuman",
}

# Bilingual Query Expansion dictionary (Indonesian -> English domain terms)
# Keep hyphenated terms aligned with corpus tokenization so "off-dry" doesn't collide with "dry"
BILINGUAL_EXPANSION: dict[str, list[str]] = {
    "manis": ["sweet", "off-dry"],
    "asam": ["acidic", "acidity", "tangy", "citrus"],
    "kecut": ["acidic", "acidity", "tangy", "citrus"],
    "segar": ["acidic", "acidity", "tangy", "citrus", "freshness"],
    "kering": ["dry", "crisp"],
    "sepat": ["dry", "crisp"],
    "keras": ["high", "alcohol", "full-bodied", "bold"],
    "kuat": ["high", "alcohol", "full-bodied", "bold"],
    "tinggi": ["high", "alcohol", "full-bodied", "bold"],
    "ringan": ["light-bodied", "low", "alcohol", "smooth", "mellow"],
    "lembut": ["light-bodied", "low", "alcohol", "smooth", "mellow"],
    "halus": ["smooth", "refined", "clean"],
    "mahal": ["premium", "reserve", "grand", "high-quality"],
    "mewah": ["premium", "reserve", "grand", "high-quality"],
    "bagus": ["premium", "reserve", "grand", "high-quality"],
    "terbaik": ["premium", "reserve", "grand", "high-quality"],
    "murah": ["budget", "entry-level", "table"],
    "ekonomis": ["budget", "entry-level", "table"],
    "alkohol": ["alcohol", "abv"],
    "seimbang": ["balanced", "medium-bodied"],
    "buah": ["fruity", "berry", "fruit"],
    "tanah": ["earthy", "rustic"],
    "tajam": ["sharp", "bold"],
    "rendah": ["low"],
    "sedang": ["medium-bodied", "balanced"],
    "standar": ["standard", "everyday", "classic"],
    "merah": ["red"],
    "kualitas": ["quality"],
}

# Lightweight English morphological/domain aliases so "acidic" matches corpus "acidity"
DOMAIN_SYNONYMS: dict[str, list[str]] = {
    "acidic": ["acidity", "tangy"],
}

KNOWN_VARIETALS = [
    "Pinot Noir",
    "Barbera",
    "Grenache",
    "Gamay",
    "Tempranillo",
    "Merlot",
    "Zinfandel",
    "Cabernet Sauvignon",
    "Syrah",
    "Shiraz",
    "Malbec",
    "Sangiovese",
]


def tokenize_text(text: str) -> list[str]:
    """Lowercase and extract alphanumeric tokens, preserving internal hyphens (e.g., off-dry)."""
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())


class WineIREngine:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.wines: list[dict] = []
        self.wine_id_to_idx: dict[int, int] = {}
        self.corpus_docs: list[str] = []
        self.corpus_tokens: list[list[str]] = []
        self.tfidf_vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self.tfidf_vocab: dict[str, int] = {}
        self.tfidf_feature_names: np.ndarray = np.array([])
        self.bm25: Optional[BM25Okapi] = None
        self.vocab_terms: set[str] = set()
        self.typo_candidates: list[str] = []
        self.scaled_matrix: Optional[np.ndarray] = None
        self.scaler: Optional[StandardScaler] = None
        self.brands: list[str] = []
        self.tiers: list[str] = []
        self.sweetness_levels: list[str] = []
        self.varietals: list[str] = []
        self.wine_names: list[str] = []
        self.last_indexed_at: Optional[float] = None

    def reindex(self, wines: Optional[list[dict]] = None) -> dict:
        """Build or rebuild TF-IDF, BM25, vocabulary, and numeric StandardScaler indexes."""
        start = time.perf_counter()
        if wines is None:
            wines = fetch_all_wines()

        corpus_docs: list[str] = []
        corpus_tokens: list[list[str]] = []
        vocab_terms: set[str] = set()

        brands_set: set[str] = set()
        tiers_set: set[str] = set()
        sweet_set: set[str] = set()
        varietals_set: set[str] = set()
        wine_names_set: set[str] = set()

        numeric_rows: list[list[float]] = []

        for w in wines:
            wine_name = str(w["wine_name"])
            brand = str(w["brand"])
            tier = str(w["tier"])
            description = str(w["description"])
            sweetness = str(w["sweetness_level"])

            # Document Representation: wine_name (2x) + brand (2x) + tier + description
            doc = f"{wine_name} {wine_name} {brand} {brand} {tier} {description}"
            corpus_docs.append(doc)

            tokens = [t for t in tokenize_text(doc) if t not in STOPWORDS_EN_ID]
            corpus_tokens.append(tokens)
            vocab_terms.update(tokens)

            brands_set.add(brand)
            tiers_set.add(tier)
            sweet_set.add(sweetness)
            wine_names_set.add(wine_name)
            for v in KNOWN_VARIETALS:
                if v.lower() in wine_name.lower():
                    varietals_set.add(v)

            numeric_rows.append([float(w[col]) for col in NUMERIC_FEATURES])

        tfidf_vectorizer: Optional[TfidfVectorizer] = None
        tfidf_matrix = None
        tfidf_vocab: dict[str, int] = {}
        tfidf_feature_names = np.array([])
        bm25: Optional[BM25Okapi] = None
        scaler: Optional[StandardScaler] = None
        scaled_matrix: Optional[np.ndarray] = None

        if wines:
            tfidf_vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                sublinear_tf=True,
                tokenizer=self._index_tokenizer,
                token_pattern=None,
                lowercase=True,
            )
            tfidf_matrix = tfidf_vectorizer.fit_transform(corpus_docs)
            tfidf_vocab = tfidf_vectorizer.vocabulary_
            tfidf_feature_names = tfidf_vectorizer.get_feature_names_out()

            bm25 = BM25Okapi(corpus_tokens)

            raw_matrix = np.array(numeric_rows, dtype=np.float64)
            scaler = StandardScaler()
            scaled_matrix = scaler.fit_transform(raw_matrix)

        # Typo candidate list: single corpus tokens (len >= 3) + bilingual expansion keys
        typo_candidates = sorted(
            {t for t in vocab_terms if len(t) >= 3} | set(BILINGUAL_EXPANSION.keys())
        )

        # Custom tier ordering
        tier_order = ["Grand Reserve", "Reserve", "Estate", "Classic", "Table Red"]
        sorted_tiers = sorted(
            tiers_set, key=lambda t: tier_order.index(t) if t in tier_order else 99
        )
        sweet_order = ["Dry", "Off-Dry", "Sweet"]
        sorted_sweet = sorted(
            sweet_set, key=lambda s: sweet_order.index(s) if s in sweet_order else 99
        )

        with self._lock:
            self.wines = wines
            self.wine_id_to_idx = {int(w["id"]): idx for idx, w in enumerate(wines)}
            self.corpus_docs = corpus_docs
            self.corpus_tokens = corpus_tokens
            self.tfidf_vectorizer = tfidf_vectorizer
            self.tfidf_matrix = tfidf_matrix
            self.tfidf_vocab = tfidf_vocab
            self.tfidf_feature_names = tfidf_feature_names
            self.bm25 = bm25
            self.vocab_terms = vocab_terms
            self.typo_candidates = typo_candidates
            self.scaler = scaler
            self.scaled_matrix = scaled_matrix
            self.brands = sorted(brands_set)
            self.tiers = sorted_tiers
            self.sweetness_levels = sorted_sweet
            self.varietals = sorted(varietals_set)
            self.wine_names = sorted(wine_names_set)
            self.last_indexed_at = time.time()

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "documents_indexed": len(wines),
            "vocab_size": len(vocab_terms),
            "tfidf_features": int(len(tfidf_feature_names)),
            "reindex_ms": elapsed_ms,
        }

    @staticmethod
    def _index_tokenizer(text: str) -> list[str]:
        return [t for t in tokenize_text(text) if t not in STOPWORDS_EN_ID]

    def preprocess_query(self, raw_query: str) -> dict[str, Any]:
        """Run full preprocessing pipeline and return complete trace for UI/IR Lab."""
        raw = raw_query or ""
        case_folded = raw.lower().strip()
        # Normalize common spaced phrase "off dry" -> "off-dry" before tokenizing
        normalized = re.sub(r"\boff\s+dry\b", "off-dry", case_folded)
        normalized = re.sub(r"\blight\s+bodied\b", "light-bodied", normalized)
        normalized = re.sub(r"\bmedium\s+bodied\b", "medium-bodied", normalized)
        normalized = re.sub(r"\bfull\s+bodied\b", "full-bodied", normalized)
        normalized = re.sub(r"\bhigh\s+quality\b", "high-quality", normalized)
        normalized = re.sub(r"\bentry\s+level\b", "entry-level", normalized)

        tokenized = tokenize_text(normalized)
        removed_stopwords = [t for t in tokenized if t in STOPWORDS_EN_ID]
        after_stopwords = [t for t in tokenized if t not in STOPWORDS_EN_ID]

        # If query consists solely of stopwords (unlikely), fall back to tokenized
        if not after_stopwords and tokenized:
            after_stopwords = list(tokenized)

        expansions: list[dict[str, Any]] = []
        final_terms: list[str] = []
        seen: set[str] = set()

        for tok in after_stopwords:
            if tok not in seen:
                final_terms.append(tok)
                seen.add(tok)
            if tok in BILINGUAL_EXPANSION:
                exp_words = BILINGUAL_EXPANSION[tok]
                expansions.append({"source": tok, "expanded_to": exp_words})
                for ew in exp_words:
                    if ew not in seen:
                        final_terms.append(ew)
                        seen.add(ew)
            elif tok in DOMAIN_SYNONYMS:
                exp_words = DOMAIN_SYNONYMS[tok]
                expansions.append({"source": tok, "expanded_to": exp_words})
                for ew in exp_words:
                    if ew not in seen:
                        final_terms.append(ew)
                        seen.add(ew)

        expanded_query = " ".join(final_terms)
        return {
            "raw_query": raw,
            "case_folded": case_folded,
            "tokenized": tokenized,
            "removed_stopwords": removed_stopwords,
            "after_stopword_removal": after_stopwords,
            "expansions": expansions,
            "expanded_query": expanded_query,
            "final_terms": final_terms,
        }

    def _compute_did_you_mean(self, trace: dict[str, Any]) -> Optional[str]:
        tokens = trace["after_stopword_removal"]
        if not tokens:
            return None

        suggested_tokens: list[str] = []
        changed = False
        for tok in tokens:
            if len(tok) < 3 or tok in self.vocab_terms or tok in BILINGUAL_EXPANSION:
                suggested_tokens.append(tok)
                continue
            matches = difflib.get_close_matches(tok, self.typo_candidates, n=1, cutoff=0.75)
            if matches and matches[0] != tok:
                suggested_tokens.append(matches[0])
                changed = True
            else:
                suggested_tokens.append(tok)

        if not changed:
            return None
        return " ".join(suggested_tokens)

    def _score_tfidf(self, expanded_query: str) -> tuple[np.ndarray, Any]:
        q_vec = self.tfidf_vectorizer.transform([expanded_query])
        scores = cosine_similarity(q_vec, self.tfidf_matrix).ravel()
        return scores, q_vec

    def _tfidf_breakdown(self, doc_idx: int, q_vec) -> list[dict[str, Any]]:
        doc_row = self.tfidf_matrix.getrow(doc_idx)
        q_coo = q_vec.tocoo()
        doc_map = dict(zip(doc_row.indices, doc_row.data))
        matched = []
        for col_idx, q_val in zip(q_coo.col, q_coo.data):
            if col_idx in doc_map:
                term = str(self.tfidf_feature_names[col_idx])
                contrib = float(q_val * doc_map[col_idx])
                matched.append({"term": term, "weight": round(contrib, 4)})
        matched.sort(key=lambda x: x["weight"], reverse=True)
        return matched[:8]

    def _score_bm25(self, query_terms: list[str]) -> tuple[np.ndarray, np.ndarray]:
        if not query_terms:
            zeros = np.zeros(len(self.wines), dtype=np.float64)
            return zeros, zeros
        raw_scores = np.array(self.bm25.get_scores(query_terms), dtype=np.float64)
        max_s = float(np.max(raw_scores)) if raw_scores.size else 0.0
        norm_scores = raw_scores / max_s if max_s > 0 else np.zeros_like(raw_scores)
        return norm_scores, raw_scores

    def _bm25_breakdown(self, doc_idx: int, query_terms: list[str]) -> list[dict[str, Any]]:
        bm25 = self.bm25
        doc_freqs = bm25.doc_freqs[doc_idx]
        doc_len = bm25.doc_len[doc_idx]
        avgdl = bm25.avgdl if bm25.avgdl > 0 else 1.0
        k1 = bm25.k1
        b = bm25.b
        matched = []
        seen = set()
        for term in query_terms:
            if term in seen:
                continue
            seen.add(term)
            tf = doc_freqs.get(term, 0)
            if tf <= 0:
                continue
            idf = bm25.idf.get(term, 0.0)
            denom = tf + k1 * (1.0 - b + b * (doc_len / avgdl))
            weight = float(idf * (tf * (k1 + 1.0)) / denom)
            matched.append({"term": term, "weight": round(weight, 4), "tf": int(tf)})
        matched.sort(key=lambda x: x["weight"], reverse=True)
        return matched[:8]

    def _compute_user_profile_scores(self, interacted_wine_ids: Optional[list[int]]) -> tuple[np.ndarray, bool]:
        n = len(self.wines)
        if not interacted_wine_ids or self.scaled_matrix is None:
            return np.zeros(n, dtype=np.float64), False

        valid_indices = [
            self.wine_id_to_idx[wid]
            for wid in interacted_wine_ids
            if wid in self.wine_id_to_idx
        ]
        if not valid_indices:
            return np.zeros(n, dtype=np.float64), False

        centroid = np.mean(self.scaled_matrix[valid_indices], axis=0, keepdims=True)
        norm = np.linalg.norm(centroid)
        if norm == 0:
            return np.zeros(n, dtype=np.float64), False

        cos_sim = cosine_similarity(centroid, self.scaled_matrix).ravel()
        # Map cosine similarity [-1, 1] -> [0, 1]
        s_profile = np.clip((cos_sim + 1.0) / 2.0, 0.0, 1.0)
        return s_profile, True

    def _passes_filters(
        self,
        wine: dict,
        brand: Optional[str] = None,
        tier: Optional[str] = None,
        sweetness: Optional[str] = None,
        min_quality: Optional[int] = None,
        max_quality: Optional[int] = None,
        min_alc: Optional[float] = None,
        max_alc: Optional[float] = None,
    ) -> bool:
        if brand and wine["brand"].lower() != brand.strip().lower():
            return False
        if tier and wine["tier"].lower() != tier.strip().lower():
            return False
        if sweetness and wine["sweetness_level"].lower() != sweetness.strip().lower():
            return False
        if min_quality is not None and int(wine["quality"]) < min_quality:
            return False
        if max_quality is not None and int(wine["quality"]) > max_quality:
            return False
        if min_alc is not None and float(wine["alcohol"]) < min_alc:
            return False
        if max_alc is not None and float(wine["alcohol"]) > max_alc:
            return False
        return True

    def search(
        self,
        query: str = "",
        algo: str = "hybrid",
        brand: Optional[str] = None,
        tier: Optional[str] = None,
        sweetness: Optional[str] = None,
        min_quality: Optional[int] = None,
        max_quality: Optional[int] = None,
        min_alc: Optional[float] = None,
        max_alc: Optional[float] = None,
        sort: str = "relevance",
        top_k: int = 24,
        interacted_wine_ids: Optional[list[int]] = None,
    ) -> dict[str, Any]:
        start = time.perf_counter()
        algo_norm = (algo or "hybrid").strip().lower()
        if algo_norm not in {"tfidf", "bm25", "hybrid"}:
            algo_norm = "hybrid"

        sort_norm = (sort or "relevance").strip().lower()
        top_k = max(1, min(int(top_k), 200))

        with self._lock:
            n = len(self.wines)
            if n == 0:
                return {
                    "query": query,
                    "algorithm": algo_norm,
                    "sort": sort_norm,
                    "total_results": 0,
                    "returned_count": 0,
                    "latency_ms": 0.0,
                    "did_you_mean": None,
                    "personalized": False,
                    "hybrid_weights": None,
                    "trace": self.preprocess_query(query),
                    "results": [],
                }

            trace = self.preprocess_query(query)
            has_query = bool(trace["final_terms"])

            quality_norms = np.array(
                [max(0.0, min(1.0, (float(w["quality"]) - 3.0) / 5.0)) for w in self.wines],
                dtype=np.float64,
            )

            profile_scores, has_profile = self._compute_user_profile_scores(interacted_wine_ids)
            hybrid_weights: Optional[dict[str, float]] = None

            q_vec = None
            raw_text_scores = np.zeros(n, dtype=np.float64)
            bm25_raw = np.zeros(n, dtype=np.float64)

            if has_query:
                if algo_norm == "tfidf":
                    final_scores, q_vec = self._score_tfidf(trace["expanded_query"])
                    raw_text_scores = final_scores
                elif algo_norm == "bm25":
                    final_scores, bm25_raw = self._score_bm25(trace["final_terms"])
                    raw_text_scores = final_scores
                else:
                    s_text, bm25_raw = self._score_bm25(trace["final_terms"])
                    raw_text_scores = s_text
                    if has_profile:
                        hybrid_weights = {"text": 0.70, "quality": 0.15, "profile": 0.15}
                        final_scores = (
                            0.70 * s_text
                            + 0.15 * quality_norms
                            + 0.15 * profile_scores
                        )
                    else:
                        hybrid_weights = {"text": 0.85, "quality": 0.15, "profile": 0.0}
                        final_scores = 0.85 * s_text + 0.15 * quality_norms
            else:
                if algo_norm == "hybrid" and has_profile:
                    hybrid_weights = {"text": 0.0, "quality": 0.50, "profile": 0.50}
                    final_scores = 0.50 * quality_norms + 0.50 * profile_scores
                else:
                    final_scores = quality_norms

            # Filter candidates
            candidates: list[int] = []
            max_text_score = 0.0
            for idx, wine in enumerate(self.wines):
                if has_query:
                    if float(raw_text_scores[idx]) <= 0.0:
                        continue
                    if float(raw_text_scores[idx]) > max_text_score:
                        max_text_score = float(raw_text_scores[idx])
                if not self._passes_filters(
                    wine, brand, tier, sweetness, min_quality, max_quality, min_alc, max_alc
                ):
                    continue
                candidates.append(idx)

            # Typo tolerance check on unfiltered max text score if query present
            did_you_mean = None
            if has_query:
                overall_max_text = float(np.max(raw_text_scores)) if n > 0 else 0.0
                if len(candidates) == 0 or overall_max_text < 0.08:
                    did_you_mean = self._compute_did_you_mean(trace)

            # Sort candidates
            if sort_norm == "highest_quality":
                candidates.sort(
                    key=lambda i: (self.wines[i]["quality"], final_scores[i], self.wines[i]["alcohol"]),
                    reverse=True,
                )
            elif sort_norm == "lowest_price":
                candidates.sort(
                    key=lambda i: (self.wines[i]["price"], -final_scores[i])
                )
            elif sort_norm == "highest_price":
                candidates.sort(
                    key=lambda i: (self.wines[i]["price"], final_scores[i]),
                    reverse=True,
                )
            else:
                # Relevance
                candidates.sort(
                    key=lambda i: (final_scores[i], self.wines[i]["quality"], -self.wines[i]["price"]),
                    reverse=True,
                )

            total_results = len(candidates)
            selected = candidates[:top_k]

            results: list[dict[str, Any]] = []
            for rank, idx in enumerate(selected, start=1):
                w = self.wines[idx]
                if has_query:
                    if algo_norm == "tfidf" and q_vec is not None:
                        matched_terms = self._tfidf_breakdown(idx, q_vec)
                    else:
                        matched_terms = self._bm25_breakdown(idx, trace["final_terms"])
                else:
                    matched_terms = []

                item = dict(w)
                item["rank"] = rank
                item["score"] = round(float(final_scores[idx]), 4)
                item["matched_terms"] = matched_terms
                if algo_norm == "bm25" and has_query:
                    item["raw_bm25_score"] = round(float(bm25_raw[idx]), 4)
                if algo_norm == "hybrid":
                    item["score_breakdown"] = {
                        "text_score": round(float(raw_text_scores[idx]), 4),
                        "quality_score": round(float(quality_norms[idx]), 4),
                        "profile_score": round(float(profile_scores[idx]), 4) if has_profile else 0.0,
                        "weights": hybrid_weights,
                    }
                results.append(item)

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "query": query,
            "algorithm": algo_norm,
            "sort": sort_norm,
            "total_results": total_results,
            "returned_count": len(results),
            "latency_ms": latency_ms,
            "did_you_mean": did_you_mean,
            "personalized": bool(algo_norm == "hybrid" and has_profile),
            "hybrid_weights": hybrid_weights,
            "trace": trace,
            "results": results,
        }

    def suggest(self, query: str, limit: int = 6) -> list[dict[str, str]]:
        """Return up to 6 fast autocomplete suggestions across brands, varietals, and wine names."""
        q = (query or "").strip().lower()
        limit = max(1, min(limit, 12))
        if not q:
            return []

        with self._lock:
            prefix_matches: list[dict[str, str]] = []
            contains_matches: list[dict[str, str]] = []
            seen: set[str] = set()

            def _add(label: str, kind: str) -> None:
                key = label.lower()
                if key in seen:
                    return
                if key.startswith(q):
                    seen.add(key)
                    prefix_matches.append({"label": label, "type": kind})
                elif q in key:
                    seen.add(key)
                    contains_matches.append({"label": label, "type": kind})

            for b in self.brands:
                _add(b, "brand")
            for v in self.varietals:
                _add(v, "varietal")
            for wn in self.wine_names:
                _add(wn, "wine")

        return (prefix_matches + contains_matches)[:limit]

    def get_similar(self, wine_id: int, top_k: int = 6) -> Optional[dict[str, Any]]:
        """Compute Top-K most chemically similar wines using StandardScaler + Cosine Similarity."""
        with self._lock:
            if wine_id not in self.wine_id_to_idx or self.scaled_matrix is None:
                return None

            idx = self.wine_id_to_idx[wine_id]
            target_vec = self.scaled_matrix[idx : idx + 1]
            sims = cosine_similarity(target_vec, self.scaled_matrix).ravel()
            sims[idx] = -2.0  # exclude self

            order = np.argsort(sims)[::-1][:top_k]
            similar_wines: list[dict[str, Any]] = []
            for rank, s_idx in enumerate(order, start=1):
                w = dict(self.wines[int(s_idx)])
                # Map cosine sim [-1, 1] -> display similarity (or raw clamped cosine)
                raw_cos = float(sims[int(s_idx)])
                w["rank"] = rank
                w["similarity_score"] = round(raw_cos, 4)
                w["similarity_pct"] = round(max(0.0, raw_cos) * 100, 1)
                similar_wines.append(w)

            return {
                "target_wine_id": wine_id,
                "target_wine_name": self.wines[idx]["wine_name"],
                "features_used": NUMERIC_FEATURES,
                "similar_wines": similar_wines,
            }

    def compare_algorithms(self, query: str, top_k: int = 10) -> dict[str, Any]:
        """Run TF-IDF and BM25 side-by-side and compute ranking overlap metrics."""
        top_k = max(1, min(int(top_k), 50))
        tfidf_res = self.search(query=query, algo="tfidf", top_k=top_k)
        bm25_res = self.search(query=query, algo="bm25", top_k=top_k)

        tfidf_ids = [r["id"] for r in tfidf_res["results"]]
        bm25_ids = [r["id"] for r in bm25_res["results"]]
        tfidf_set = set(tfidf_ids)
        bm25_set = set(bm25_ids)
        common_ids = [wid for wid in tfidf_ids if wid in bm25_set]
        denom = max(len(tfidf_set), len(bm25_set), 1)
        overlap_pct = round((len(common_ids) / denom) * 100, 1)

        return {
            "query": query,
            "top_k": top_k,
            "trace": tfidf_res["trace"],
            "did_you_mean": tfidf_res["did_you_mean"] or bm25_res["did_you_mean"],
            "overlap_count": len(common_ids),
            "overlap_pct": overlap_pct,
            "common_wine_ids": common_ids,
            "tfidf_only_ids": [wid for wid in tfidf_ids if wid not in bm25_set],
            "bm25_only_ids": [wid for wid in bm25_ids if wid not in tfidf_set],
            "tfidf": {
                "latency_ms": tfidf_res["latency_ms"],
                "total_results": tfidf_res["total_results"],
                "results": tfidf_res["results"],
            },
            "bm25": {
                "latency_ms": bm25_res["latency_ms"],
                "total_results": bm25_res["total_results"],
                "results": bm25_res["results"],
            },
        }

    def evaluate_benchmarks(self) -> dict[str, Any]:
        """Evaluate TF-IDF vs BM25 using Precision@5, Precision@10, and latency on benchmark queries."""
        benchmarks: list[dict[str, Any]] = [
            {
                "query": "penfolds reserve",
                "rule_description": "brand == 'Penfolds' AND quality >= 7",
                "is_relevant": lambda w: w["brand"] == "Penfolds" and int(w["quality"]) >= 7,
            },
            {
                "query": "sweet high alcohol",
                "rule_description": "residual_sugar >= 4.0 AND alcohol >= 11.5",
                "is_relevant": lambda w: float(w["residual_sugar"]) >= 4.0 and float(w["alcohol"]) >= 11.5,
            },
            {
                "query": "manis alkohol tinggi",
                "rule_description": "Bilingual ID->EN (sweet/off-dry): residual_sugar >= 2.5 AND alcohol >= 11.5",
                "is_relevant": lambda w: float(w["residual_sugar"]) >= 2.5 and float(w["alcohol"]) >= 11.5,
            },
            {
                "query": "dry pinot noir",
                "rule_description": "sweetness_level == 'Dry' AND 'Pinot Noir' in wine_name",
                "is_relevant": lambda w: w["sweetness_level"] == "Dry" and "pinot noir" in w["wine_name"].lower(),
            },
            {
                "query": "acidic citrus estate",
                "rule_description": "tier == 'Estate' AND pH <= 3.25 AND citric_acid >= 0.35",
                "is_relevant": lambda w: (
                    w["tier"] == "Estate"
                    and float(w["pH"]) <= 3.25
                    and float(w["citric_acid"]) >= 0.35
                ),
            },
            {
                "query": "grand reserve premium",
                "rule_description": "quality == 8 (Grand Reserve)",
                "is_relevant": lambda w: int(w["quality"]) == 8,
            },
        ]

        def precision_at_k(results: list[dict], rule_fn: Callable[[dict], bool], k: int) -> float:
            top = results[:k]
            if not top:
                return 0.0
            hits = sum(1 for item in top if rule_fn(item))
            return round(hits / k, 4)

        rows: list[dict[str, Any]] = []
        tfidf_p5_list, tfidf_p10_list, tfidf_lat_list = [], [], []
        bm25_p5_list, bm25_p10_list, bm25_lat_list = [], [], []

        with self._lock:
            wines_snapshot = list(self.wines)

        for bm in benchmarks:
            q = bm["query"]
            rule_fn = bm["is_relevant"]
            relevant_count = sum(1 for w in wines_snapshot if rule_fn(w))

            tfidf_res = self.search(query=q, algo="tfidf", top_k=10)
            bm25_res = self.search(query=q, algo="bm25", top_k=10)

            tp5 = precision_at_k(tfidf_res["results"], rule_fn, 5)
            tp10 = precision_at_k(tfidf_res["results"], rule_fn, 10)
            bp5 = precision_at_k(bm25_res["results"], rule_fn, 5)
            bp10 = precision_at_k(bm25_res["results"], rule_fn, 10)

            tfidf_p5_list.append(tp5)
            tfidf_p10_list.append(tp10)
            tfidf_lat_list.append(tfidf_res["latency_ms"])

            bm25_p5_list.append(bp5)
            bm25_p10_list.append(bp10)
            bm25_lat_list.append(bm25_res["latency_ms"])

            rows.append(
                {
                    "query": q,
                    "rule_description": bm["rule_description"],
                    "relevant_docs_in_corpus": relevant_count,
                    "tfidf": {
                        "precision_at_5": tp5,
                        "precision_at_10": tp10,
                        "latency_ms": tfidf_res["latency_ms"],
                        "total_matched": tfidf_res["total_results"],
                    },
                    "bm25": {
                        "precision_at_5": bp5,
                        "precision_at_10": bp10,
                        "latency_ms": bm25_res["latency_ms"],
                        "total_matched": bm25_res["total_results"],
                    },
                }
            )

        def avg(vals: list[float]) -> float:
            return round(sum(vals) / len(vals), 4) if vals else 0.0

        return {
            "benchmark_count": len(rows),
            "summary": {
                "tfidf": {
                    "avg_precision_at_5": avg(tfidf_p5_list),
                    "avg_precision_at_10": avg(tfidf_p10_list),
                    "avg_latency_ms": avg(tfidf_lat_list),
                },
                "bm25": {
                    "avg_precision_at_5": avg(bm25_p5_list),
                    "avg_precision_at_10": avg(bm25_p10_list),
                    "avg_latency_ms": avg(bm25_lat_list),
                },
            },
            "queries": rows,
        }

    def get_facets(self) -> dict[str, Any]:
        with self._lock:
            if not self.wines:
                return {
                    "brands": [],
                    "tiers": [],
                    "sweetness_levels": [],
                    "varietals": [],
                    "quality_range": {"min": 3, "max": 8},
                    "alcohol_range": {"min": 8.0, "max": 15.0},
                    "price_range": {"min": 0, "max": 0},
                    "total_wines": 0,
                }
            qualities = [int(w["quality"]) for w in self.wines]
            alcohols = [float(w["alcohol"]) for w in self.wines]
            prices = [int(w["price"]) for w in self.wines]
            return {
                "brands": list(self.brands),
                "tiers": list(self.tiers),
                "sweetness_levels": list(self.sweetness_levels),
                "varietals": list(self.varietals),
                "quality_range": {"min": min(qualities), "max": max(qualities)},
                "alcohol_range": {"min": round(min(alcohols), 1), "max": round(max(alcohols), 1)},
                "price_range": {"min": min(prices), "max": max(prices)},
                "total_wines": len(self.wines),
                "vocab_size": len(self.vocab_terms),
                "tfidf_features": int(len(self.tfidf_feature_names)),
                "bilingual_dictionary_size": len(BILINGUAL_EXPANSION),
            }


# Singleton IR engine instance used across FastAPI routers
ir_engine = WineIREngine()
