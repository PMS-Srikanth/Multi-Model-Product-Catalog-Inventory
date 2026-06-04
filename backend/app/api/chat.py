from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Product
from app.schemas import ChatRequest
from app.services.rag import answer_inventory_question

router = APIRouter(prefix="/chat", tags=["chat"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _wants_total_count(message: str) -> bool:
    keywords = [
        "how many",
        "count",
        "total products",
        "number of products",
        "inventory count",
        "total entries",
        "total inventory",
    ]
    return any(key in message for key in keywords)


def _wants_count_intent(message: str) -> bool:
    keywords = ["how many", "count", "number of", "total", "qty", "no of", "no. of"]
    return any(key in message for key in keywords)


def _wants_names_intent(message: str) -> bool:
    keywords = ["name", "names", "called", "what are they"]
    return any(key in message for key in keywords)


def _wants_types_intent(message: str) -> bool:
    keywords = ["type", "types", "kind", "kinds", "variety", "varieties", "models", "model", "options", "different"]
    return any(key in message for key in keywords)


def _wants_list_intent(message: str) -> bool:
    keywords = ["list", "show", "all", "display", "give me", "which", "what", "available", "details", "detail"]
    return any(key in message for key in keywords)


def _format_product_line(product) -> str:
    parts = [product.name]
    if product.brand:
        parts.append(product.brand)
    if product.category:
        parts.append(product.category)
    parts.append(f"qty: {product.quantity}")
    if product.price is not None:
        parts.append(f"${product.price}")
    return " | ".join(parts)


def _wants_list_with_quantity(message: str) -> bool:
    keywords = ["list", "all products", "show products", "quantity", "stock"]
    return any(key in message for key in keywords)


def _wants_low_stock(message: str) -> bool:
    keywords = ["low stock", "low on stock", "low inventory"]
    return any(key in message for key in keywords)


def _wants_last_upload(message: str) -> bool:
    keywords = ["image i uploaded", "image i have uploaded", "last upload", "last uploaded"]
    return any(key in message for key in keywords)


def _extract_count_terms(message: str) -> list[str]:
    normalized = message.replace("?", " ").replace(".", " ")
    normalized = " ".join(normalized.split())
    known_terms = {
        "mouse": ["mouse", "mice"],
        "keyboard": ["keyboard", "keyboards"],
        "monitor": ["monitor", "monitors"],
        "headphones": ["headphone", "headphones"],
        "speaker": ["speaker", "speakers"],
        "router": ["router", "routers"],
        "hub": ["hub", "hubs"],
        "ssd": ["ssd", "drive", "drives"],
        "webcam": ["webcam", "webcams"],
        "lamp": ["lamp", "lamps"],
        "chair": ["chair", "chairs"],
        "tripod": ["tripod", "tripods"],
        "switch": ["switch", "switches"],
        "charger": ["charger", "chargers"],
        "power bank": ["power bank", "powerbank", "power banks"],
    }

    matched = []
    for canonical, variants in known_terms.items():
        if any(variant in normalized for variant in variants):
            matched.append(canonical)
    return matched

@router.post("")
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    message = payload.message.lower().strip()

    count_terms = _extract_count_terms(message)
    if count_terms:
        filters = []
        for term in count_terms:
            pattern = f"%{term}%"
            filters.append(Product.name.ilike(pattern))
            filters.append(Product.description.ilike(pattern))
            filters.append(Product.category.ilike(pattern))
        products = (
            db.query(Product)
            .filter(or_(*filters))
            .order_by(Product.name.asc(), Product.id.asc())
            .all()
        )
        label = ", ".join(sorted(set(count_terms)))

        if not products:
            return {"answer": f"No {label} products found."}

        # Pure count question -> just the number.
        if _wants_count_intent(message) and not (
            _wants_names_intent(message)
            or _wants_types_intent(message)
            or _wants_list_intent(message)
        ):
            return {"answer": f"Total {label} products: {len(products)}"}

        # "types"/"kinds" -> breakdown by brand and category.
        if _wants_types_intent(message):
            brands = sorted({p.brand for p in products if p.brand})
            categories = sorted({p.category for p in products if p.category})
            lines = [f"{label.capitalize()} ({len(products)} items):"]
            if brands:
                lines.append("Brands: " + ", ".join(brands))
            if categories:
                lines.append("Categories: " + ", ".join(categories))
            lines.append("")
            lines.extend(_format_product_line(p) for p in products)
            return {"answer": "\n".join(lines)}

        # "names" -> just the product names.
        if _wants_names_intent(message):
            lines = [f"{label.capitalize()} names ({len(products)}):"]
            lines.extend(p.name for p in products)
            return {"answer": "\n".join(lines)}

        # "show / list / all / which / what" -> detailed list.
        if _wants_list_intent(message):
            lines = [f"{label.capitalize()} ({len(products)} items):"]
            lines.extend(_format_product_line(p) for p in products)
            return {"answer": "\n".join(lines)}

        # Bare term with no clear verb -> count + a short preview.
        preview = "\n".join(_format_product_line(p) for p in products[:5])
        more = "" if len(products) <= 5 else f"\n…and {len(products) - 5} more"
        return {"answer": f"Total {label} products: {len(products)}\n{preview}{more}"}

    if _wants_total_count(message):
        total = db.query(Product).count()
        return {"answer": f"Total products: {total}"}

    if _wants_low_stock(message):
        products = (
            db.query(Product)
            .filter(Product.quantity <= 5)
            .order_by(Product.quantity.asc(), Product.id.asc())
            .all()
        )
        if not products:
            return {"answer": "No low stock products."}
        lines = [f"{product.name} - {product.quantity}" for product in products]
        return {"answer": "\n".join(lines)}

    if _wants_last_upload(message):
        product = db.query(Product).order_by(Product.created_at.desc()).first()
        if not product:
            return {"answer": "No uploads found yet."}
        detail = (
            f"Last uploaded: {product.name}"
            f" | category: {product.category or 'n/a'}"
            f" | quantity: {product.quantity}"
        )
        return {"answer": detail}

    if _wants_list_with_quantity(message):
        products = db.query(Product).order_by(Product.id.asc()).all()
        if not products:
            return {"answer": "No products found yet."}
        lines = [f"{product.name} - {product.quantity}" for product in products]
        return {"answer": "\n".join(lines)}

    answer = answer_inventory_question(payload.message)
    return {"answer": answer}
