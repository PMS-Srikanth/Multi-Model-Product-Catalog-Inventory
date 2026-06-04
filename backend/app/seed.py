"""Idempotent database seeding.

Runs on application startup: if the products table is empty, it inserts the
sample catalog (app/seed_data.py) into Postgres and indexes each product into
Qdrant so search and chat work out of the box. Once the table has any rows the
function is a no-op, so it is safe to run on every deploy.
"""
import logging

from app.db import SessionLocal
from app.models import Product
from app.seed_data import SAMPLE_PRODUCTS

logger = logging.getLogger("uvicorn.error")


def seed_if_empty() -> None:
    db = SessionLocal()
    try:
        if db.query(Product).count() > 0:
            return

        logger.info("Seeding empty database with %d sample products", len(SAMPLE_PRODUCTS))
        products = [Product(**data) for data in SAMPLE_PRODUCTS]
        db.add_all(products)
        db.commit()
        for product in products:
            db.refresh(product)

        # Index into Qdrant. Imported lazily so a Qdrant/embeddings hiccup never
        # prevents the products themselves from being saved to Postgres.
        try:
            from app.services.catalog import index_product

            for product in products:
                summary = (
                    f"{product.name} {product.brand or ''} "
                    f"{product.category or ''} {product.description or ''}"
                ).strip()
                index_product(product.id, summary)
            logger.info("Indexed %d sample products into Qdrant", len(products))
        except Exception:  # pragma: no cover - best effort, search degrades gracefully
            logger.exception("Failed to index sample products into Qdrant; products saved to Postgres only")
    except Exception:  # pragma: no cover - never block startup on seeding
        logger.exception("Database seeding failed")
        db.rollback()
    finally:
        db.close()
