# Multi-Modal Product Catalog & Inventory Agent

A local-first, Docker-based inventory system that turns **product images into structured catalog entries** and lets you query that catalog through **semantic search** and a **natural-language chat assistant**.

Upload a photo of a product → the backend runs OCR to read any on-image text, uses a CLIP vision model to classify what the item is, stores a structured record in PostgreSQL, and indexes a text embedding in Qdrant so the product becomes searchable by meaning (not just keywords).

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [How It Works — The Ingestion Pipeline](#how-it-works--the-ingestion-pipeline)
- [Quick Start (Docker)](#quick-start-docker)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Local Development](#local-development)
- [Limitations & Roadmap](#limitations--roadmap)

---

## Features

| Feature | Description |
|---------|-------------|
| **Multi-modal ingestion** | Upload an image; the system extracts text (OCR) **and** classifies the object (CLIP) to auto-build a product record. |
| **Semantic search** | Vector search over product embeddings via Qdrant, with an automatic keyword (`ILIKE`) fallback when no vector match is found. |
| **Inventory chat assistant** | Ask questions in plain English ("how many monitors", "show all monitors", "monitor names", "types of monitors", "low stock") and get intent-aware answers — counts, lists, names, type breakdowns, or low-stock reports. |
| **Catalog management** | List, view, and manually create products through a REST API and UI. |
| **Dashboard & stats** | Total product count and low-stock alerts at a glance, with charts. |
| **Fully local & containerized** | Runs entirely on your machine with `docker compose up` — no cloud APIs or keys required. Models run on CPU. |

---

## Architecture

```
                          ┌─────────────────────────┐
                          │   Frontend (React/Vite)  │
                          │  Dashboard · Catalog ·   │
                          │  Ingest · Search · Chat  │
                          └────────────┬─────────────┘
                                       │ HTTP (VITE_API_URL)
                                       ▼
                          ┌─────────────────────────┐
                          │    Backend (FastAPI)     │
                          │  /ingest /products       │
                          │  /search /chat /stats    │
                          └───┬──────────────┬───────┘
                              │              │
              text embeddings │              │ structured records
                              ▼              ▼
                    ┌──────────────┐   ┌──────────────┐
                    │    Qdrant    │   │  PostgreSQL  │
                    │ (vector DB)  │   │  (catalog)   │
                    └──────────────┘   └──────────────┘

   ML models (run in-process inside the backend, CPU):
   • EasyOCR              → read text from images
   • CLIP (ViT-B/32)      → zero-shot image classification
   • all-MiniLM-L6-v2     → 384-dim text embeddings
```

All four services (`frontend`, `backend`, `postgres`, `qdrant`) are orchestrated by Docker Compose.

---

## Tech Stack

### Backend
| Tool | Version | Purpose |
|------|---------|---------|
| **Python** | 3.11 | Runtime |
| **FastAPI** | 0.112 | REST API framework |
| **Uvicorn** | 0.30 | ASGI server (`--reload` in dev) |
| **SQLAlchemy** | 2.0 | ORM for PostgreSQL |
| **psycopg** | 3.2 | PostgreSQL driver |
| **Pydantic** | 2.8 | Request/response validation |

### Machine Learning
| Tool | Model | Purpose |
|------|-------|---------|
| **EasyOCR** | English | Extract text from product images |
| **Transformers (CLIP)** | `openai/clip-vit-base-patch32` | Zero-shot image classification into product categories |
| **sentence-transformers** | `all-MiniLM-L6-v2` (384-dim) | Text embeddings for semantic search |
| **PyTorch** | 2.4 (CPU build) | ML backend for CLIP |
| **Pillow / NumPy** | — | Image handling & vector math |

> LangChain / langchain-community are included as dependencies to support future LLM-powered metadata extraction (see [Roadmap](#limitations--roadmap)).

### Data Stores
| Tool | Purpose |
|------|---------|
| **PostgreSQL 16** | Source of truth for structured product records |
| **Qdrant** | Vector database storing 384-dim embeddings (cosine distance) in a `products` collection |

### Frontend
| Tool | Version | Purpose |
|------|---------|---------|
| **React** | 18.3 | UI library |
| **Vite** | 5.4 | Dev server & bundler |
| **TypeScript** | 5.5 | Type safety |
| **Tailwind CSS** | 3.4 | Styling |
| **lucide-react** | — | Icons |
| **clsx** | — | Conditional class names |

### Infrastructure
| Tool | Purpose |
|------|---------|
| **Docker & Docker Compose** | Multi-service orchestration and reproducible local setup |

---

## How It Works — The Ingestion Pipeline

When you `POST /ingest` an image, the backend runs this pipeline (`backend/app/api/ingest.py`):

1. **Store** — the uploaded file is saved to the `UPLOAD_DIR` volume (`app/services/storage.py`).
2. **OCR** — EasyOCR reads any text printed on the image (`app/services/ocr.py`).
3. **Draft record** — a product draft is built from the OCR text, falling back to the filename if no text is found (`app/services/catalog.py`).
4. **Vision classification** — CLIP scores the image against a fixed label set (mouse, keyboard, monitor, headphones, etc.) and picks the best match. The match also maps to a category (e.g. `monitor → Displays`). This fills in any fields OCR couldn't (`app/services/vision.py`).
5. **Persist** — the structured `Product` is written to PostgreSQL, with raw OCR text and the CLIP label/score saved in a JSON `attributes` column.
6. **Index** — a text summary of the product is embedded with `all-MiniLM-L6-v2` and upserted into Qdrant, making it semantically searchable (`app/services/qdrant.py`).

**Search** (`/search`) embeds the query, finds nearest neighbors in Qdrant, hydrates the full records from PostgreSQL, and falls back to keyword `ILIKE` matching if the vector search returns nothing.

**Chat** (`/chat`) uses intent detection over the message to decide what to return — a total count, a detailed list, just names, a type/brand breakdown, low-stock items, or the last upload — and falls back to semantic search for free-form questions.

---

## Quick Start (Docker)

**Prerequisites:** Docker and Docker Compose.

1. Copy the environment file:
   ```bash
   cp .env.example .env
   ```

2. Build and start all services:
   ```bash
   docker compose up --build
   ```
   > First run downloads the ML models (CLIP, MiniLM, EasyOCR weights), so it may take a few minutes.

3. Open the apps:
   - **UI:** http://localhost:5173
   - **API:** http://localhost:8000
   - **Interactive API docs (Swagger):** http://localhost:8000/docs

To stop: `docker compose down` (add `-v` to also wipe the database, Qdrant, and uploaded files).

---

## Configuration

All configuration lives in `.env` (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_USER` | `inventory` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `inventory` | PostgreSQL password |
| `POSTGRES_DB` | `inventory` | PostgreSQL database name |
| `DATABASE_URL` | `postgresql+psycopg://inventory:inventory@postgres:5432/inventory` | SQLAlchemy connection string |
| `QDRANT_URL` | `http://qdrant:6333` | Qdrant endpoint |
| `UPLOAD_DIR` | `/data/uploads` | Where uploaded images are stored (mounted volume) |
| `VITE_API_URL` | `http://localhost:8000` | Backend URL the frontend calls |

---

## API Reference

Base URL: `http://localhost:8000`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check (`{"status": "ok"}`). |
| `POST` | `/ingest` | **Multipart** image upload. Runs the full OCR + CLIP + embed pipeline and returns the created product. |
| `GET` | `/products` | List all products (newest first). |
| `POST` | `/products` | Create a product manually (JSON body). |
| `GET` | `/products/{id}` | Fetch a single product by ID. |
| `POST` | `/search` | Semantic search. Body: `{"query": "..."}`. Returns ranked matches. |
| `POST` | `/chat` | Natural-language inventory Q&A. Body: `{"message": "..."}`. Returns `{"answer": "..."}`. |
| `GET` | `/stats` | Total product count and low-stock count (`?low_stock_threshold=5`). |

### Example: chat

```bash
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"message": "show all monitors"}'
```

```json
{ "answer": "Monitor (7 items):\n27-inch Monitor #2 | Dell | Displays | qty: 2 | $229.00\n..." }
```

### Example: ingest

```bash
curl -X POST http://localhost:8000/ingest \
  -F "image=@/path/to/product.jpg"
```

---

## Project Structure

```
ep/
├── docker-compose.yml          # Orchestrates frontend, backend, postgres, qdrant
├── .env / .env.example         # Configuration
├── backend/
│   ├── Dockerfile              # python:3.11-slim
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # FastAPI app, CORS, router registration, table creation
│       ├── db.py               # SQLAlchemy engine & session
│       ├── models.py           # Product ORM model
│       ├── schemas.py          # Pydantic request/response schemas
│       ├── api/                # Route handlers
│       │   ├── ingest.py       #   POST /ingest  (OCR + CLIP pipeline)
│       │   ├── products.py     #   /products CRUD
│       │   ├── search.py       #   POST /search (semantic + keyword fallback)
│       │   ├── chat.py         #   POST /chat  (intent-based assistant)
│       │   └── stats.py        #   GET /stats
│       └── services/           # Business logic
│           ├── ocr.py          #   EasyOCR text extraction
│           ├── vision.py       #   CLIP image classification
│           ├── embeddings.py   #   MiniLM text embeddings
│           ├── qdrant.py       #   Vector upsert/search
│           ├── catalog.py      #   Product drafting + indexing
│           └── storage.py      #   File persistence
└── frontend/
    ├── Dockerfile              # node:20-alpine
    ├── package.json
    └── src/
        ├── App.tsx             # Layout & view routing
        ├── api.ts              # Backend client
        ├── types.ts
        └── components/
            ├── Sidebar.tsx
            ├── Dashboard.tsx   # Stats + charts
            ├── Catalog.tsx     # Product list
            ├── Ingest.tsx      # Image upload
            ├── SearchView.tsx  # Semantic search UI
            ├── ChatView.tsx    # Chat assistant UI
            ├── charts.tsx
            └── ui.tsx
```

---

## Local Development

Both containers run in **dev mode** with hot reload:

- **Backend** — Uvicorn runs with `--reload`; the `./backend` directory is bind-mounted, so Python changes restart the server automatically.
- **Frontend** — Vite dev server with HMR; the `./frontend` directory is bind-mounted.

The database schema is created automatically on backend startup (`Base.metadata.create_all`). The Qdrant `products` collection is created lazily on first use.

Useful commands:
```bash
docker compose logs -f backend     # tail backend logs
docker compose restart backend     # restart after a change
docker compose down -v             # stop and wipe all data/volumes
```

---

## Limitations & Roadmap

The system is functional but intentionally simple in places. Known gaps and planned improvements:

- **Metadata extraction is heuristic** — `build_product_from_text` uses the first OCR line as the name. The code is structured to swap in LLM-powered extraction (LangChain is already a dependency) for richer brand/price/spec parsing.
- **Image embeddings are not wired** — search uses text embeddings only; `embed_image` is a stub for future CLIP-based image-to-image / image-to-text search.
- **Chat is rule/intent-based, not a full LLM/RAG agent** — it handles common inventory questions (counts, lists, names, types, low stock) and falls back to semantic search for everything else. A true LLM agent could handle arbitrary phrasings, price/stock ranking, and multi-step reasoning.
- **No authentication** — CORS is open (`*`) and there is no auth; this is a local-first demo, not production-hardened.
```
