from typing import List

import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover
    SentenceTransformer = None

_text_model = None


def get_text_model():
    global _text_model
    if _text_model is None:
        if SentenceTransformer is None:
            raise RuntimeError("SentenceTransformer is not installed")
        _text_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _text_model


def embed_text(text: str) -> List[float]:
    model = get_text_model()
    vector = model.encode([text])[0]
    return vector.astype(np.float32).tolist()


def embed_image(_image_path: str) -> List[float]:
    raise NotImplementedError("CLIP image embeddings are not wired yet")
