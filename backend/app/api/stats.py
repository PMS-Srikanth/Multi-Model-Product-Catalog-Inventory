from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Product

router = APIRouter(prefix="/stats", tags=["stats"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("")
def stats(db: Session = Depends(get_db), low_stock_threshold: int = Query(5, ge=0)):
    total = db.query(Product).count()
    low_stock = db.query(Product).filter(Product.quantity <= low_stock_threshold).count()
    return {
        "total_products": total,
        "low_stock_threshold": low_stock_threshold,
        "low_stock_count": low_stock,
    }
