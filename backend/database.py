import csv
import os
import random
import sqlite3
from contextlib import contextmanager
from typing import Generator, Optional

import bcrypt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "winestore.db")
CSV_PATH = os.path.join(BASE_DIR, "data", "WineQT_enriched.csv")

CHEMICAL_COLUMNS = [
    "fixed_acidity",
    "volatile_acidity",
    "citric_acid",
    "residual_sugar",
    "chlorides",
    "free_sulfur_dioxide",
    "total_sulfur_dioxide",
    "density",
    "pH",
    "sulphates",
    "alcohol",
]


def derive_tier(quality: int) -> str:
    if quality >= 8:
        return "Grand Reserve"
    if quality == 7:
        return "Reserve"
    if quality == 6:
        return "Estate"
    if quality == 5:
        return "Classic"
    return "Table Red"


def derive_sweetness(residual_sugar: float, wine_name: str = "") -> str:
    # Prefer exact wine_name label when present, else derive from residual sugar
    if "Off-Dry" in wine_name:
        return "Off-Dry"
    if "Sweet" in wine_name:
        return "Sweet"
    if "Dry" in wine_name:
        return "Dry"
    if residual_sugar >= 4.0:
        return "Sweet"
    if residual_sugar >= 2.5:
        return "Off-Dry"
    return "Dry"


def generate_price_and_stock(quality: int, rng: random.Random) -> tuple[int, int]:
    """Deterministically generate price (IDR, rounded to Rp 5.000) and stock by quality."""
    if quality >= 8:
        price_steps = rng.randint(1_800_000 // 5_000, 2_500_000 // 5_000)
        stock = rng.randint(5, 15)
    elif quality == 7:
        price_steps = rng.randint(950_000 // 5_000, 1_600_000 // 5_000)
        stock = rng.randint(10, 25)
    elif quality == 6:
        price_steps = rng.randint(450_000 // 5_000, 850_000 // 5_000)
        stock = rng.randint(15, 40)
    elif quality == 5:
        price_steps = rng.randint(250_000 // 5_000, 420_000 // 5_000)
        stock = rng.randint(20, 60)
    else:
        price_steps = rng.randint(150_000 // 5_000, 240_000 // 5_000)
        stock = rng.randint(30, 80)
    return price_steps * 5_000, stock


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('customer', 'admin')) DEFAULT 'customer',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS wines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            wine_name TEXT NOT NULL,
            description TEXT NOT NULL,
            tier TEXT NOT NULL,
            sweetness_level TEXT NOT NULL,
            price INTEGER NOT NULL,
            stock INTEGER NOT NULL,
            fixed_acidity REAL NOT NULL,
            volatile_acidity REAL NOT NULL,
            citric_acid REAL NOT NULL,
            residual_sugar REAL NOT NULL,
            chlorides REAL NOT NULL,
            free_sulfur_dioxide REAL NOT NULL,
            total_sulfur_dioxide REAL NOT NULL,
            density REAL NOT NULL,
            pH REAL NOT NULL,
            sulphates REAL NOT NULL,
            alcohol REAL NOT NULL,
            quality INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS search_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
            raw_query TEXT NOT NULL,
            expanded_query TEXT,
            algorithm TEXT NOT NULL,
            result_count INTEGER NOT NULL,
            latency_ms REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            wine_id INTEGER NOT NULL REFERENCES wines(id) ON DELETE CASCADE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, wine_id)
        );

        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            wine_id INTEGER NOT NULL REFERENCES wines(id) ON DELETE CASCADE,
            qty INTEGER NOT NULL DEFAULT 1 CHECK(qty > 0),
            UNIQUE(user_id, wine_id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            total_price INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'completed',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            wine_id INTEGER NOT NULL REFERENCES wines(id) ON DELETE CASCADE,
            qty INTEGER NOT NULL,
            unit_price INTEGER NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_wines_brand ON wines(brand);
        CREATE INDEX IF NOT EXISTS idx_wines_tier ON wines(tier);
        CREATE INDEX IF NOT EXISTS idx_wines_sweetness ON wines(sweetness_level);
        CREATE INDEX IF NOT EXISTS idx_wines_quality ON wines(quality);
        CREATE INDEX IF NOT EXISTS idx_search_logs_user ON search_logs(user_id);
        CREATE INDEX IF NOT EXISTS idx_search_logs_created ON search_logs(created_at);
        """
    )


def seed_users(conn: sqlite3.Connection) -> None:
    demo_accounts = [
        ("Demo Customer", "customer@winestore.test", "demo123", "customer"),
        ("Store Admin", "admin@winestore.test", "admin123", "admin"),
    ]
    for name, email, password, role in demo_accounts:
        exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (name, email, hash_password(password), role),
            )


def seed_wines(conn: sqlite3.Connection, csv_path: Optional[str] = None) -> int:
    count = conn.execute("SELECT COUNT(*) AS cnt FROM wines").fetchone()["cnt"]
    if count > 0:
        return count

    target_csv = csv_path or CSV_PATH
    if not os.path.exists(target_csv):
        raise FileNotFoundError(f"Dataset CSV not found at {target_csv}")

    rng = random.Random(42)
    rows_to_insert = []

    with open(target_csv, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            quality = int(float(row["quality"]))
            residual_sugar = float(row["residual sugar"])
            wine_name = row["wine_name"].strip()
            brand = row["brand"].strip()
            description = row["description"].strip()
            tier = derive_tier(quality)
            sweetness_level = derive_sweetness(residual_sugar, wine_name)
            price, stock = generate_price_and_stock(quality, rng)

            rows_to_insert.append(
                (
                    brand,
                    wine_name,
                    description,
                    tier,
                    sweetness_level,
                    price,
                    stock,
                    float(row["fixed acidity"]),
                    float(row["volatile acidity"]),
                    float(row["citric acid"]),
                    residual_sugar,
                    float(row["chlorides"]),
                    float(row["free sulfur dioxide"]),
                    float(row["total sulfur dioxide"]),
                    float(row["density"]),
                    float(row["pH"]),
                    float(row["sulphates"]),
                    float(row["alcohol"]),
                    quality,
                )
            )

    conn.executemany(
        """
        INSERT INTO wines (
            brand, wine_name, description, tier, sweetness_level, price, stock,
            fixed_acidity, volatile_acidity, citric_acid, residual_sugar,
            chlorides, free_sulfur_dioxide, total_sulfur_dioxide, density,
            pH, sulphates, alcohol, quality
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows_to_insert,
    )
    return len(rows_to_insert)


def init_db() -> dict:
    with get_db() as conn:
        init_schema(conn)
        seed_users(conn)
        wine_count = seed_wines(conn)
        user_count = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
    return {"wines": wine_count, "users": user_count, "db_path": DB_PATH}


def fetch_all_wines() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM wines ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]


def get_user_interacted_wine_ids(user_id: int) -> dict:
    with get_db() as conn:
        wish_rows = conn.execute(
            "SELECT wine_id FROM wishlist WHERE user_id = ?", (user_id,)
        ).fetchall()
        order_rows = conn.execute(
            """
            SELECT DISTINCT oi.wine_id
            FROM order_items oi
            JOIN orders o ON o.id = oi.order_id
            WHERE o.user_id = ?
            """,
            (user_id,),
        ).fetchall()
        order_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM orders WHERE user_id = ?", (user_id,)
        ).fetchone()["cnt"]

    wishlist_ids = {int(r["wine_id"]) for r in wish_rows}
    ordered_ids = {int(r["wine_id"]) for r in order_rows}
    all_ids = sorted(wishlist_ids | ordered_ids)
    return {
        "wishlist_count": len(wishlist_ids),
        "order_count": int(order_count),
        "wishlist_ids": sorted(wishlist_ids),
        "ordered_ids": sorted(ordered_ids),
        "interacted_wine_ids": all_ids,
        "has_taste_profile": len(all_ids) > 0,
    }
