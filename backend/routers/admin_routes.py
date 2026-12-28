from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from auth import require_admin
from database import derive_sweetness, derive_tier, get_db
from ir_engine import ir_engine

router = APIRouter(prefix="/api/admin", tags=["Admin"])


class WinePayload(BaseModel):
    brand: str = Field(..., min_length=1)
    wine_name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    tier: Optional[str] = None
    sweetness_level: Optional[str] = None
    price: int = Field(..., ge=0)
    stock: int = Field(..., ge=0)
    fixed_acidity: float = 7.4
    volatile_acidity: float = 0.5
    citric_acid: float = 0.25
    residual_sugar: float = 2.0
    chlorides: float = 0.08
    free_sulfur_dioxide: float = 15.0
    total_sulfur_dioxide: float = 45.0
    density: float = 0.9965
    pH: float = 3.3
    sulphates: float = 0.65
    alcohol: float = 10.5
    quality: int = Field(default=6, ge=3, le=8)


@router.get("/wines")
def list_wines_admin(
    q: str = Query(default=""),
    limit: int = Query(default=50, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    _admin: dict = Depends(require_admin),
):
    with get_db() as conn:
        if q.strip():
            like_q = f"%{q.strip()}%"
            total = conn.execute(
                "SELECT COUNT(*) AS cnt FROM wines WHERE wine_name LIKE ? OR brand LIKE ?",
                (like_q, like_q),
            ).fetchone()["cnt"]
            rows = conn.execute(
                """
                SELECT * FROM wines
                WHERE wine_name LIKE ? OR brand LIKE ?
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (like_q, like_q, limit, offset),
            ).fetchall()
        else:
            total = conn.execute("SELECT COUNT(*) AS cnt FROM wines").fetchone()["cnt"]
            rows = conn.execute(
                "SELECT * FROM wines ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
    return {"total": total, "items": [dict(r) for r in rows]}


@router.post("/wines")
def create_wine(
    payload: WinePayload,
    _admin: dict = Depends(require_admin),
):
    tier = payload.tier.strip() if payload.tier else derive_tier(payload.quality)
    sweetness = (
        payload.sweetness_level.strip()
        if payload.sweetness_level
        else derive_sweetness(payload.residual_sugar, payload.wine_name)
    )

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO wines (
                brand, wine_name, description, tier, sweetness_level, price, stock,
                fixed_acidity, volatile_acidity, citric_acid, residual_sugar,
                chlorides, free_sulfur_dioxide, total_sulfur_dioxide, density,
                pH, sulphates, alcohol, quality
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.brand.strip(),
                payload.wine_name.strip(),
                payload.description.strip(),
                tier,
                sweetness,
                payload.price,
                payload.stock,
                payload.fixed_acidity,
                payload.volatile_acidity,
                payload.citric_acid,
                payload.residual_sugar,
                payload.chlorides,
                payload.free_sulfur_dioxide,
                payload.total_sulfur_dioxide,
                payload.density,
                payload.pH,
                payload.sulphates,
                payload.alcohol,
                payload.quality,
            ),
        )
        wine_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM wines WHERE id = ?", (wine_id,)).fetchone()

    reindex_stats = ir_engine.reindex()
    return {"wine": dict(row), "reindex": reindex_stats}


@router.put("/wines/{wine_id}")
def update_wine(
    wine_id: int,
    payload: WinePayload,
    _admin: dict = Depends(require_admin),
):
    tier = payload.tier.strip() if payload.tier else derive_tier(payload.quality)
    sweetness = (
        payload.sweetness_level.strip()
        if payload.sweetness_level
        else derive_sweetness(payload.residual_sugar, payload.wine_name)
    )

    with get_db() as conn:
        existing = conn.execute("SELECT id FROM wines WHERE id = ?", (wine_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Wine not found.")

        conn.execute(
            """
            UPDATE wines SET
                brand = ?, wine_name = ?, description = ?, tier = ?, sweetness_level = ?,
                price = ?, stock = ?, fixed_acidity = ?, volatile_acidity = ?,
                citric_acid = ?, residual_sugar = ?, chlorides = ?,
                free_sulfur_dioxide = ?, total_sulfur_dioxide = ?, density = ?,
                pH = ?, sulphates = ?, alcohol = ?, quality = ?
            WHERE id = ?
            """,
            (
                payload.brand.strip(),
                payload.wine_name.strip(),
                payload.description.strip(),
                tier,
                sweetness,
                payload.price,
                payload.stock,
                payload.fixed_acidity,
                payload.volatile_acidity,
                payload.citric_acid,
                payload.residual_sugar,
                payload.chlorides,
                payload.free_sulfur_dioxide,
                payload.total_sulfur_dioxide,
                payload.density,
                payload.pH,
                payload.sulphates,
                payload.alcohol,
                payload.quality,
                wine_id,
            ),
        )
        row = conn.execute("SELECT * FROM wines WHERE id = ?", (wine_id,)).fetchone()

    reindex_stats = ir_engine.reindex()
    return {"wine": dict(row), "reindex": reindex_stats}


@router.delete("/wines/{wine_id}")
def delete_wine(
    wine_id: int,
    _admin: dict = Depends(require_admin),
):
    with get_db() as conn:
        existing = conn.execute("SELECT id, wine_name FROM wines WHERE id = ?", (wine_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Wine not found.")
        conn.execute("DELETE FROM wines WHERE id = ?", (wine_id,))

    reindex_stats = ir_engine.reindex()
    return {
        "message": f"Deleted '{existing['wine_name']}'.",
        "deleted_id": wine_id,
        "reindex": reindex_stats,
    }


@router.get("/analytics")
def get_query_analytics(_admin: dict = Depends(require_admin)):
    with get_db() as conn:
        totals = conn.execute(
            """
            SELECT
                COUNT(*) AS total_searches,
                ROUND(AVG(latency_ms), 2) AS avg_latency_ms,
                SUM(CASE WHEN result_count = 0 THEN 1 ELSE 0 END) AS zero_result_count
            FROM search_logs
            """
        ).fetchone()

        top_queries = conn.execute(
            """
            SELECT LOWER(TRIM(raw_query)) AS query, COUNT(*) AS count,
                   ROUND(AVG(result_count), 1) AS avg_results,
                   ROUND(AVG(latency_ms), 2) AS avg_latency_ms
            FROM search_logs
            GROUP BY LOWER(TRIM(raw_query))
            ORDER BY count DESC, query ASC
            LIMIT 15
            """
        ).fetchall()

        zero_queries = conn.execute(
            """
            SELECT LOWER(TRIM(raw_query)) AS query, COUNT(*) AS count,
                   MAX(created_at) AS last_searched_at
            FROM search_logs
            WHERE result_count = 0
            GROUP BY LOWER(TRIM(raw_query))
            ORDER BY count DESC, last_searched_at DESC
            LIMIT 15
            """
        ).fetchall()

        algo_dist = conn.execute(
            """
            SELECT algorithm, COUNT(*) AS count,
                   ROUND(AVG(latency_ms), 2) AS avg_latency_ms
            FROM search_logs
            GROUP BY algorithm
            ORDER BY count DESC
            """
        ).fetchall()

        recent_logs = conn.execute(
            """
            SELECT sl.id, sl.raw_query, sl.expanded_query, sl.algorithm,
                   sl.result_count, sl.latency_ms, sl.created_at,
                   COALESCE(u.email, 'guest') AS user_email
            FROM search_logs sl
            LEFT JOIN users u ON u.id = sl.user_id
            ORDER BY sl.created_at DESC, sl.id DESC
            LIMIT 25
            """
        ).fetchall()

        store_stats = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM wines) AS total_wines,
                (SELECT COUNT(*) FROM users) AS total_users,
                (SELECT COUNT(*) FROM orders) AS total_orders,
                (SELECT COALESCE(SUM(total_price), 0) FROM orders) AS total_revenue
            """
        ).fetchone()

    return {
        "store_stats": dict(store_stats),
        "total_searches": int(totals["total_searches"] or 0),
        "avg_latency_ms": float(totals["avg_latency_ms"] or 0.0),
        "zero_result_count": int(totals["zero_result_count"] or 0),
        "top_queries": [dict(r) for r in top_queries],
        "zero_result_queries": [dict(r) for r in zero_queries],
        "algorithm_distribution": [dict(r) for r in algo_dist],
        "recent_logs": [dict(r) for r in recent_logs],
    }
