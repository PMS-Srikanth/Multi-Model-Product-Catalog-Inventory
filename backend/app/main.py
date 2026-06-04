from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, ingest, products, search, stats
from app.db import Base, engine
from app.seed import seed_if_empty

app = FastAPI(title="Inventory Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    seed_if_empty()

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

app.include_router(ingest.router)
app.include_router(products.router)
app.include_router(search.router)
app.include_router(chat.router)
app.include_router(stats.router)
