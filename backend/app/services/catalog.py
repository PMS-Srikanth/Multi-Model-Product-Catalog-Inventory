from app.services.qdrant import upsert_product


def build_product_from_text(text: str, fallback_name: str | None = None) -> dict:
    # TODO: Replace with LLM-powered metadata extraction.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        name = lines[0]
    elif fallback_name:
        name = fallback_name
    else:
        name = "Unknown product"
    return {
        "name": name,
        "brand": None,
        "category": None,
        "description": " ".join(lines[:3]),
        "price": None,
        "quantity": 1,
    }


def index_product(product_id: int, summary: str) -> None:
    upsert_product(product_id, summary)
