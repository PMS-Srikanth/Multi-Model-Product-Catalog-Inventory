"""Optional zero-shot image classification via the Hugging Face Inference API.

Replaces the in-process CLIP model (the main cause of the 512MB OOM crash).
Only used when HF_API_TOKEN is set; otherwise it raises and ingest falls back
to keyword detection from the OCR text + filename. Best-effort by design.
"""
import os
from typing import List, Tuple

import requests

HF_MODEL = os.getenv("HF_VISION_MODEL", "openai/clip-vit-base-patch32")
HF_API_URL = f"https://api-inference.huggingface.co/models/{HF_MODEL}"
HF_API_TOKEN = os.getenv("HF_API_TOKEN")


def classify_image(image_path: str, labels: List[str]) -> Tuple[str, float]:
    if not HF_API_TOKEN:
        raise RuntimeError("HF_API_TOKEN not set; image classification disabled")

    with open(image_path, "rb") as image_file:
        image_bytes = image_file.read()

    response = requests.post(
        HF_API_URL,
        headers={"Authorization": f"Bearer {HF_API_TOKEN}"},
        data=image_bytes,
        params={"candidate_labels": ",".join(labels)},
        timeout=30,
    )
    response.raise_for_status()
    predictions = response.json()
    # Zero-shot image classification returns [{"label": ..., "score": ...}, ...].
    if not isinstance(predictions, list) or not predictions:
        raise RuntimeError("Unexpected classification response")
    best = max(predictions, key=lambda item: float(item.get("score", 0.0)))
    return str(best["label"]), float(best.get("score", 0.0))
