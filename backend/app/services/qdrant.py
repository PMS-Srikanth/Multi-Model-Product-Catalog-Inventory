import os
from typing import List

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams

from app.services.embeddings import embed_text

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION = "products"

_client = QdrantClient(url=QDRANT_URL)


def ensure_collection():
    collections = _client.get_collections().collections
    if not any(col.name == COLLECTION for col in collections):
        _client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE),
        )


def upsert_product(product_id: int, text: str) -> None:
    ensure_collection()
    vector = embed_text(text)
    _client.upsert(
        collection_name=COLLECTION,
        points=[PointStruct(id=product_id, vector=vector, payload={"text": text})],
    )


def search_catalog_ids(query: str, limit: int = 5) -> List[int]:
    ensure_collection()
    vector = embed_text(query)
    hits = _client.search(collection_name=COLLECTION, query_vector=vector, limit=limit)
    return [int(hit.id) for hit in hits]


def search_catalog(query: str, limit: int = 5) -> List[str]:
    ensure_collection()
    vector = embed_text(query)
    hits = _client.search(collection_name=COLLECTION, query_vector=vector, limit=limit)
    return [hit.payload.get("text", "") for hit in hits]
