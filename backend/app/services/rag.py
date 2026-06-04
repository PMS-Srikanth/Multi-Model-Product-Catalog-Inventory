from app.services.qdrant import search_catalog


def answer_inventory_question(message: str) -> str:
    hits = search_catalog(message)
    if not hits:
        return "No matching products found yet."
    context = " | ".join(hits[:3])
    return f"Top matches: {context}"
