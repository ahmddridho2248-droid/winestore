from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from ir_engine import ir_engine
from routers import admin_routes, auth_routes, search_routes, store_routes


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_info = init_db()
    index_info = ir_engine.reindex()
    app.state.db_info = db_info
    app.state.index_info = index_info
    print(
        f"[WineStoreQT] Ready — {db_info['wines']} wines seeded, "
        f"{db_info['users']} users, IR indexed in {index_info['reindex_ms']} ms "
        f"(vocab={index_info['vocab_size']}, tfidf_features={index_info['tfidf_features']})."
    )
    yield


app = FastAPI(
    title="WineStoreQT API",
    description="Smart Wine E-Commerce & Multi-Algorithm Information Retrieval Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(search_routes.router)
app.include_router(store_routes.router)
app.include_router(admin_routes.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "WineStoreQT API",
        "wines_indexed": len(ir_engine.wines),
        "vocab_size": len(ir_engine.vocab_terms),
    }


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "WineStoreQT Backend is running.",
        "docs": "/docs",
        "health": "/api/health",
    }
