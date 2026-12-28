from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from auth import get_current_user_optional
from database import get_db, get_user_interacted_wine_ids
from ir_engine import ir_engine

router = APIRouter(prefix="/api", tags=["Search & IR Lab"])


@router.get("/facets")
def get_facets():
    return ir_engine.get_facets()


@router.get("/search")
def search_wines(
    q: str = Query(default="", description="Search query (EN or ID)"),
    algo: str = Query(default="hybrid", description="tfidf | bm25 | hybrid"),
    brand: Optional[str] = Query(default=None),
    tier: Optional[str] = Query(default=None),
    sweetness: Optional[str] = Query(default=None),
    min_quality: Optional[int] = Query(default=None, ge=1, le=10),
    max_quality: Optional[int] = Query(default=None, ge=1, le=10),
    min_alc: Optional[float] = Query(default=None, ge=0.0, le=30.0),
    max_alc: Optional[float] = Query(default=None, ge=0.0, le=30.0),
    sort: str = Query(default="relevance", description="relevance | highest_quality | lowest_price | highest_price"),
    top_k: int = Query(default=24, ge=1, le=200),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    interacted_ids: Optional[list[int]] = None
    user_id: Optional[int] = None
    if current_user:
        user_id = current_user["id"]
        profile = get_user_interacted_wine_ids(user_id)
        interacted_ids = profile["interacted_wine_ids"]

    result = ir_engine.search(
        query=q,
        algo=algo,
        brand=brand or None,
        tier=tier or None,
        sweetness=sweetness or None,
        min_quality=min_quality,
        max_quality=max_quality,
        min_alc=min_alc,
        max_alc=max_alc,
        sort=sort,
        top_k=top_k,
        interacted_wine_ids=interacted_ids,
    )

    # Log non-empty search queries for analytics and personal history
    cleaned_q = q.strip()
    if cleaned_q:
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO search_logs (user_id, raw_query, expanded_query, algorithm, result_count, latency_ms)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    cleaned_q,
                    result["trace"]["expanded_query"],
                    result["algorithm"],
                    result["total_results"],
                    result["latency_ms"],
                ),
            )

    return result


@router.get("/suggest")
def suggest(
    q: str = Query(default="", description="Autocomplete prefix"),
    limit: int = Query(default=6, ge=1, le=12),
):
    return {"query": q, "suggestions": ir_engine.suggest(q, limit=limit)}


@router.get("/wines/{wine_id}/similar")
def get_similar_wines(
    wine_id: int,
    top_k: int = Query(default=6, ge=1, le=20),
):
    data = ir_engine.get_similar(wine_id, top_k=top_k)
    if data is None:
        raise HTTPException(status_code=404, detail="Wine not found.")
    return data


@router.get("/ir-lab/compare")
def ir_lab_compare(
    q: str = Query(..., min_length=1, description="Query to compare TF-IDF vs BM25"),
    top_k: int = Query(default=10, ge=1, le=50),
):
    return ir_engine.compare_algorithms(query=q, top_k=top_k)


@router.get("/ir-lab/evaluate")
def ir_lab_evaluate():
    return ir_engine.evaluate_benchmarks()
