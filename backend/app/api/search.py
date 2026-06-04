from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Product
from app.schemas import SearchRequest
from app.services.qdrant import search_catalog_ids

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

    ids = search_catalog_ids(query, limit=8)
    if ids:
        products = db.query(Product).filter(Product.id.in_(ids)).all()
        products_by_id = {product.id: product for product in products}
        ordered = [products_by_id.get(product_id) for product_id in ids]
        results = [_serialize(product) for product in ordered if product]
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
