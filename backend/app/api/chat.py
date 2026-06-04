from fastapi import APIRouter, Depends
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Product
from app.schemas import ChatRequest

router = APIRouter(prefix="/chat", tags=["chat"])

LOW_STOCK_THRESHOLD = 5
STOPWORDS = {
    "the", "a", "an", "do", "does", "i", "we", "you", "my", "our", "is", "are",
    "have", "has", "in", "of", "to", "me", "show", "list", "all", "what", "which",
    "any", "and", "with", "for", "got", "there", "many", "much", "how",
}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _any(message: str, keywords: list[str]) -> bool:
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


# --- Intent detectors -------------------------------------------------------

def _is_greeting(message: str) -> bool:
    greetings = {
        "hi", "hii", "hello", "helo", "hey", "heya", "yo", "hola", "sup",
        "good morning", "good afternoon", "good evening", "greetings", "namaste",
    }
    if message in greetings:
        return True
    first = message.split()[0] if message.split() else ""
    return first in {"hi", "hii", "hello", "hey", "heya", "yo", "hola", "namaste"}


def _is_help(message: str) -> bool:
    return _any(message, ["help", "what can you do", "what can you help", "how do you work", "commands", "what do you do"])


def _is_thanks(message: str) -> bool:
    return _any(message, ["thank", "thanks", "thx", "appreciate"])


def _wants_category_breakdown(message: str) -> bool:
    return _any(message, [
        "by category", "per category", "each category", "category wise",
        "categorywise", "category breakdown", "stock by category",
        "categories", "group by", "breakdown",
    ])


def _wants_inventory_summary(message: str) -> bool:
    return _any(message, [
        "what do i have", "what do we have", "whats in my inventory",
        "what's in my inventory", "what is in my inventory", "in my inventory",
        "inventory summary", "summary", "overview", "what products",
        "everything", "whole inventory", "entire inventory",
    ])


def _wants_total_count(message: str) -> bool:
    return _any(message, ["how many products", "total products", "number of products", "total items", "total inventory", "inventory count"])


def _wants_low_stock(message: str) -> bool:
    return _any(message, ["low stock", "low on stock", "low inventory", "running low", "out of stock", "running out"])


def _wants_count_intent(message: str) -> bool:
    return _any(message, ["how many", "count", "number of", "total", "qty", "no of", "no. of"])


def _wants_names_intent(message: str) -> bool:
    return _any(message, ["name", "names", "called", "what are they"])


def _wants_types_intent(message: str) -> bool:
    return _any(message, ["type", "types", "kind", "kinds", "variety", "varieties", "models", "model", "options", "different"])


def _wants_list_intent(message: str) -> bool:
    return _any(message, ["list", "show", "all", "display", "give me", "which", "available", "details", "detail"])


def _wants_list_with_quantity(message: str) -> bool:
    return _any(message, ["list", "all products", "show products", "quantity", "stock", "everything"])


def _extract_count_terms(message: str) -> list[str]:
    normalized = " ".join(message.replace("?", " ").replace(".", " ").split())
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
        "charger": ["charger", "chargers"],
        "power bank": ["power bank", "powerbank", "power banks"],
    }
    matched = []
    for canonical, variants in known_terms.items():
        if any(variant in normalized for variant in variants):
            matched.append(canonical.strip())
    return list(dict.fromkeys(matched))


# --- Response builders -------------------------------------------------------

CAPABILITIES = (
    "I'm your inventory assistant. I can tell you about:\n"
    "• Totals — \"how many products do I have?\"\n"
    "• Stock by category — \"stock by category\"\n"
    "• A specific type — \"how many keyboards?\"\n"
    "• Low stock — \"which products are low on stock?\"\n"
    "• The full list — \"list all products with quantity\"\n"
    "Ask me anything along those lines."
)


def _greeting_reply(db: Session) -> str:
    total = db.query(Product).count()
    return (
        f"Hi! 👋 I'm your inventory assistant. You currently have {total} products in the catalog.\n\n"
        + CAPABILITIES
    )


def _category_breakdown(db: Session) -> str:
    rows = (
        db.query(
            Product.category,
            func.coalesce(func.sum(Product.quantity), 0),
            func.count(Product.id),
        )
        .group_by(Product.category)
        .all()
    )
    if not rows:
        return "Your inventory is empty, so there's no stock to break down yet."
    ordered = sorted(rows, key=lambda r: r[1], reverse=True)
    lines = ["Stock by category:"]
    total_units = 0
    for category, units, count in ordered:
        label = category or "Uncategorized"
        units = int(units)
        total_units += units
        lines.append(f"• {label} — {units} units across {count} product(s)")
    lines.append(f"\nTotal: {total_units} units in {len(ordered)} categories.")
    return "\n".join(lines)


def _inventory_summary(db: Session) -> str:
    total = db.query(Product).count()
    if total == 0:
        return "Your inventory is empty. Add products via the catalog or image ingest to get started."
    units = int(db.query(func.coalesce(func.sum(Product.quantity), 0)).scalar() or 0)
    categories = [c for (c,) in db.query(Product.category).distinct().all()]
    cat_count = len({c or "Uncategorized" for c in categories})
    low = db.query(Product).filter(Product.quantity <= LOW_STOCK_THRESHOLD).count()
    lines = [
        f"Here's your inventory at a glance:",
        f"• {total} products",
        f"• {units} units in stock",
        f"• {cat_count} categories",
    ]
    if low:
        lines.append(f"• ⚠️ {low} product(s) low on stock (≤ {LOW_STOCK_THRESHOLD})")
    lines.append("\nAsk \"stock by category\" or \"list all products\" for the details.")
    return "\n".join(lines)


def _fallback(db: Session, raw_message: str) -> str:
    """Targeted keyword lookup — never random. Falls back to a help message."""
    tokens = [t for t in raw_message.lower().replace("?", " ").split() if len(t) > 2 and t not in STOPWORDS]
    if tokens:
        filters = []
        for token in tokens:
            pattern = f"%{token}%"
            filters.extend([
                Product.name.ilike(pattern),
                Product.brand.ilike(pattern),
                Product.category.ilike(pattern),
                Product.description.ilike(pattern),
            ])
        products = (
            db.query(Product)
            .filter(or_(*filters))
            .order_by(Product.name.asc())
            .limit(8)
            .all()
        )
        if products:
            header = f"Found {len(products)} matching product(s):"
            return "\n".join([header] + [_format_product_line(p) for p in products])

    return "I didn't quite catch that. " + CAPABILITIES


# --- Endpoint ----------------------------------------------------------------

@router.post("")
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    raw_message = payload.message.strip()
    message = raw_message.lower()

    # Conversational intents first — so greetings never hit a product search.
    if _is_greeting(message):
        return {"answer": _greeting_reply(db)}
    if _is_help(message):
        return {"answer": CAPABILITIES}
    if _is_thanks(message):
        return {"answer": "You're welcome! Ask me anything else about your inventory."}

    # Specific product-type counts (e.g. "how many keyboards?").
    count_terms = _extract_count_terms(message)
    if count_terms:
        filters = []
        for term in count_terms:
            pattern = f"%{term}%"
            filters.extend([
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
                Product.category.ilike(pattern),
            ])
        products = (
            db.query(Product)
            .filter(or_(*filters))
            .order_by(Product.name.asc(), Product.id.asc())
            .all()
        )
        label = ", ".join(sorted(set(count_terms)))
        if not products:
            return {"answer": f"No {label} products found."}
        if _wants_count_intent(message) and not (
            _wants_names_intent(message) or _wants_types_intent(message) or _wants_list_intent(message)
        ):
            return {"answer": f"Total {label} products: {len(products)}"}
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
        if _wants_names_intent(message):
            lines = [f"{label.capitalize()} names ({len(products)}):"]
            lines.extend(p.name for p in products)
            return {"answer": "\n".join(lines)}
        if _wants_list_intent(message):
            lines = [f"{label.capitalize()} ({len(products)} items):"]
            lines.extend(_format_product_line(p) for p in products)
            return {"answer": "\n".join(lines)}
        preview = "\n".join(_format_product_line(p) for p in products[:5])
        more = "" if len(products) <= 5 else f"\n…and {len(products) - 5} more"
        return {"answer": f"Total {label} products: {len(products)}\n{preview}{more}"}

    # Aggregate views.
    if _wants_category_breakdown(message):
        return {"answer": _category_breakdown(db)}
    if _wants_total_count(message):
        return {"answer": f"Total products: {db.query(Product).count()}"}
    if _wants_low_stock(message):
        products = (
            db.query(Product)
            .filter(Product.quantity <= LOW_STOCK_THRESHOLD)
            .order_by(Product.quantity.asc(), Product.id.asc())
            .all()
        )
        if not products:
            return {"answer": "No products are low on stock. Everything is well stocked. 🎉"}
        lines = ["Low on stock:"] + [f"• {p.name} — {p.quantity} left" for p in products]
        return {"answer": "\n".join(lines)}
    if _wants_inventory_summary(message):
        return {"answer": _inventory_summary(db)}
    if _wants_list_with_quantity(message):
        products = db.query(Product).order_by(Product.id.asc()).all()
        if not products:
            return {"answer": "No products found yet."}
        lines = ["All products:"] + [f"• {p.name} — {p.quantity}" for p in products]
        return {"answer": "\n".join(lines)}

    # No random vector fallback — targeted lookup or a helpful prompt.
    return {"answer": _fallback(db, raw_message)}
