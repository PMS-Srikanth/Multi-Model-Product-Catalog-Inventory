"""Text extraction via the OCR.space API.

Replaces the in-process EasyOCR model (which OOM-killed the 512MB Render
instance). Nothing heavy is loaded in the backend; we just POST the image to
a free hosted OCR endpoint. Best-effort: any failure returns "" and ingest
falls back to the filename.
"""
import os
from typing import List

import requests

OCR_API_URL = "https://api.ocr.space/parse/image"
# "helloworld" is OCR.space's public demo key (rate-limited, ~1MB files) so
# ingest works with no setup. Set OCR_SPACE_API_KEY to your own free key from
# https://ocr.space/ocrapi for higher limits.
OCR_API_KEY = os.getenv("OCR_SPACE_API_KEY", "helloworld")


def extract_text(image_path: str) -> str:
    try:
        with open(image_path, "rb") as image_file:
            response = requests.post(
                OCR_API_URL,
                files={"file": image_file},
                data={
                    "apikey": OCR_API_KEY,
                    "language": "eng",
                    "OCREngine": "2",
                    "isOverlayRequired": "false",
                },
                timeout=30,
            )
        response.raise_for_status()
        payload = response.json()
        if payload.get("IsErroredOnProcessing"):
            return ""
        results: List[dict] = payload.get("ParsedResults") or []
        texts = [(result.get("ParsedText") or "").strip() for result in results]
        return "\n".join(text for text in texts if text).strip()
    except Exception:
        # OCR is best-effort; ingest falls back to the filename if this fails.
        return ""
