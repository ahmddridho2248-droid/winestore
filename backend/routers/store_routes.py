from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from auth import get_current_user
from database import get_db

router = APIRouter(prefix="/api", tags=["Storefront & E-Commerce"])


class WishlistRequest(BaseModel):
    wine_id: int


class CartAddRequest(BaseModel):
    wine_id: int
    qty: int = Field(default=1, ge=1, le=100)


class CartUpdateRequest(BaseModel):
    qty: int = Field(..., ge=1, le=100)


@router.get("/wines/{wine_id}")
def get_wine_detail(wine_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM wines WHERE id = ?", (wine_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Wine not found.")
    return dict(row)


# ---------------- WISHLIST ----------------

@router.get("/wishlist")
def get_wishlist(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT w.*, wl.created_at AS wishlisted_at
            FROM wishlist wl
            JOIN wines w ON w.id = wl.wine_id
            WHERE wl.user_id = ?
            ORDER BY wl.created_at DESC
            """,
            (current_user["id"],),
        ).fetchall()
    return {"items": [dict(r) for r in rows], "count": len(rows)}


@router.post("/wishlist")
def add_to_wishlist(
    payload: WishlistRequest,
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        wine = conn.execute("SELECT id, wine_name FROM wines WHERE id = ?", (payload.wine_id,)).fetchone()
        if not wine:
            raise HTTPException(status_code=404, detail="Wine not found.")
        conn.execute(
            "INSERT OR IGNORE INTO wishlist (user_id, wine_id) VALUES (?, ?)",
            (current_user["id"], payload.wine_id),
        )
        count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM wishlist WHERE user_id = ?",
            (current_user["id"],),
        ).fetchone()["cnt"]
    return {
        "message": "Added to wishlist.",
        "wine_id": payload.wine_id,
        "count": count,
    }


@router.delete("/wishlist/{wine_id}")
def remove_from_wishlist_by_path(
    wine_id: int,
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM wishlist WHERE user_id = ? AND wine_id = ?",
            (current_user["id"], wine_id),
        )
        count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM wishlist WHERE user_id = ?",
            (current_user["id"],),
        ).fetchone()["cnt"]
    return {"message": "Removed from wishlist.", "wine_id": wine_id, "count": count}


@router.delete("/wishlist")
def remove_from_wishlist_by_query(
    wine_id: int = Query(...),
    current_user: dict = Depends(get_current_user),
):
    return remove_from_wishlist_by_path(wine_id=wine_id, current_user=current_user)


# ---------------- CART ----------------

def _build_cart_response(conn, user_id: int) -> dict:
    rows = conn.execute(
        """
        SELECT c.id AS cart_item_id, c.wine_id, c.qty,
               w.wine_name, w.brand, w.tier, w.sweetness_level,
               w.price, w.stock, w.alcohol, w.quality
        FROM cart_items c
        JOIN wines w ON w.id = c.wine_id
        WHERE c.user_id = ?
        ORDER BY c.id DESC
        """,
        (user_id,),
    ).fetchall()
    items = []
    subtotal = 0
    total_qty = 0
    for r in rows:
        item = dict(r)
        line_total = int(item["price"]) * int(item["qty"])
        item["line_total"] = line_total
        subtotal += line_total
        total_qty += int(item["qty"])
        items.append(item)
    return {
        "items": items,
        "item_count": len(items),
        "total_qty": total_qty,
        "subtotal": subtotal,
    }


@router.get("/cart")
def get_cart(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        return _build_cart_response(conn, current_user["id"])


@router.post("/cart")
def add_to_cart(
    payload: CartAddRequest,
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        wine = conn.execute(
            "SELECT id, stock, wine_name FROM wines WHERE id = ?",
            (payload.wine_id,),
        ).fetchone()
        if not wine:
            raise HTTPException(status_code=404, detail="Wine not found.")
        if int(wine["stock"]) <= 0:
            raise HTTPException(status_code=400, detail="This wine is currently out of stock.")

        existing = conn.execute(
            "SELECT id, qty FROM cart_items WHERE user_id = ? AND wine_id = ?",
            (current_user["id"], payload.wine_id),
        ).fetchone()
        new_qty = payload.qty + (int(existing["qty"]) if existing else 0)
        if new_qty > int(wine["stock"]):
            raise HTTPException(
                status_code=400,
                detail=f"Requested quantity exceeds available stock ({wine['stock']}).",
            )

        if existing:
            conn.execute(
                "UPDATE cart_items SET qty = ? WHERE id = ?",
                (new_qty, existing["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO cart_items (user_id, wine_id, qty) VALUES (?, ?, ?)",
                (current_user["id"], payload.wine_id, payload.qty),
            )
        return _build_cart_response(conn, current_user["id"])


@router.patch("/cart/{wine_id}")
def update_cart_item(
    wine_id: int,
    payload: CartUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM cart_items WHERE user_id = ? AND wine_id = ?",
            (current_user["id"], wine_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Item not found in cart.")

        wine = conn.execute("SELECT stock FROM wines WHERE id = ?", (wine_id,)).fetchone()
        if not wine:
            raise HTTPException(status_code=404, detail="Wine not found.")
        if payload.qty > int(wine["stock"]):
            raise HTTPException(
                status_code=400,
                detail=f"Requested quantity exceeds available stock ({wine['stock']}).",
            )

        conn.execute(
            "UPDATE cart_items SET qty = ? WHERE id = ?",
            (payload.qty, existing["id"]),
        )
        return _build_cart_response(conn, current_user["id"])


@router.delete("/cart/{wine_id}")
def remove_cart_item(
    wine_id: int,
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM cart_items WHERE user_id = ? AND wine_id = ?",
            (current_user["id"], wine_id),
        )
        return _build_cart_response(conn, current_user["id"])


@router.delete("/cart")
def clear_or_remove_cart(
    wine_id: Optional[int] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        if wine_id is not None:
            conn.execute(
                "DELETE FROM cart_items WHERE user_id = ? AND wine_id = ?",
                (current_user["id"], wine_id),
            )
        else:
            conn.execute("DELETE FROM cart_items WHERE user_id = ?", (current_user["id"],))
        return _build_cart_response(conn, current_user["id"])


# ---------------- ORDERS ----------------

@router.get("/orders")
def get_orders(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        order_rows = conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (current_user["id"],),
        ).fetchall()

        orders = []
        for o in order_rows:
            item_rows = conn.execute(
                """
                SELECT oi.wine_id, oi.qty, oi.unit_price, w.wine_name, w.brand, w.tier
                FROM order_items oi
                LEFT JOIN wines w ON w.id = oi.wine_id
                WHERE oi.order_id = ?
                """,
                (o["id"],),
            ).fetchall()
            order_dict = dict(o)
            order_dict["items"] = [dict(ir) for ir in item_rows]
            orders.append(order_dict)
    return {"orders": orders, "count": len(orders)}


@router.post("/orders")
def checkout_order(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        cart_rows = conn.execute(
            """
            SELECT c.wine_id, c.qty, w.wine_name, w.price, w.stock
            FROM cart_items c
            JOIN wines w ON w.id = c.wine_id
            WHERE c.user_id = ?
            """,
            (current_user["id"],),
        ).fetchall()

        if not cart_rows:
            raise HTTPException(status_code=400, detail="Your cart is empty.")

        total_price = 0
        for row in cart_rows:
            if int(row["qty"]) > int(row["stock"]):
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {row['wine_name']} (available: {row['stock']}).",
                )
            total_price += int(row["price"]) * int(row["qty"])

        cursor = conn.execute(
            "INSERT INTO orders (user_id, total_price, status) VALUES (?, ?, 'completed')",
            (current_user["id"], total_price),
        )
        order_id = cursor.lastrowid

        order_items = []
        for row in cart_rows:
            conn.execute(
                "INSERT INTO order_items (order_id, wine_id, qty, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, row["wine_id"], row["qty"], row["price"]),
            )
            conn.execute(
                "UPDATE wines SET stock = stock - ? WHERE id = ?",
                (row["qty"], row["wine_id"]),
            )
            order_items.append(
                {
                    "wine_id": row["wine_id"],
                    "wine_name": row["wine_name"],
                    "qty": row["qty"],
                    "unit_price": row["price"],
                    "line_total": int(row["price"]) * int(row["qty"]),
                }
            )

        conn.execute("DELETE FROM cart_items WHERE user_id = ?", (current_user["id"],))
        order_row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()

    result = dict(order_row)
    result["items"] = order_items
    result["message"] = "Order completed successfully. Your taste profile has been updated."
    return result


# ---------------- SEARCH HISTORY ----------------

@router.get("/history")
def get_search_history(
    limit: int = Query(default=30, ge=1, le=200),
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT id, raw_query, expanded_query, algorithm, result_count, latency_ms, created_at
            FROM search_logs
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (current_user["id"], limit),
        ).fetchall()
    return {"history": [dict(r) for r in rows], "count": len(rows)}
