from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Product
from app.schemas import SearchRequest
from app.services.qdrant import search_catalog_scored

# Cosine similarity below this is treated as "not really a match" and dropped,
# so weak semantic neighbours don't pad out the results. Tuned for MiniLM.
MIN_SCORE = 0.25
# How much a keyword overlap is worth relative to the semantic score, so a
# product that literally contains the query words outranks a loose vector match.
KEYWORD_WEIGHT = 0.3

router = APIRouter(prefix="/search", tags=["search"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _serialize(product: Product) -> dict:
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "category": product.category,
        "description": product.description,
        "price": float(product.price) if product.price is not None else None,
        "quantity": product.quantity,
        "image_url": product.image_url,
    }


@router.post("")
def search(payload: SearchRequest, db: Session = Depends(get_db)):
    query = payload.query.strip()
    if not query:
        return {"results": []}

    hits = search_catalog_scored(query, limit=8)
    if hits:
        ids = [hit_id for hit_id, _text, _score in hits]
        products = db.query(Product).filter(Product.id.in_(ids)).all()
        products_by_id = {product.id: product for product in products}

        query_tokens = {token for token in query.lower().split() if token}
        ranked = []
        for hit_id, _text, score in hits:
            product = products_by_id.get(hit_id)
            if not product:
                continue
            haystack = " ".join(
                filter(None, [product.name, product.brand, product.category, product.description])
            ).lower()
            overlap = sum(1 for token in query_tokens if token in haystack)
            combined = score + KEYWORD_WEIGHT * overlap
            # Keep a product if it's a decent semantic match OR it literally
            # contains query words (so exact matches are never dropped).
            if score >= MIN_SCORE or overlap > 0:
                ranked.append((combined, -product.id, product))

        ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
        results = [_serialize(product) for _combined, _tiebreak, product in ranked]
        if results:
            return {"results": results}

    tokens = [token for token in query.split() if token]
    filters = []
    for token in tokens:
        pattern = f"%{token}%"
        filters.extend(
            [
                Product.name.ilike(pattern),
                Product.brand.ilike(pattern),
                Product.category.ilike(pattern),
                Product.description.ilike(pattern),
            ]
        )
    if not filters:
        return {"results": []}

    products = (
        db.query(Product)
        .filter(or_(*filters))
        .order_by(Product.created_at.desc())
        .limit(8)
        .all()
    )
    return {"results": [_serialize(product) for product in products]}
