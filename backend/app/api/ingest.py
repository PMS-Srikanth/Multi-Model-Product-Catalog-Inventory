from pathlib import Path
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Product
from app.services.ocr import extract_text
from app.services.storage import save_upload
from app.services.catalog import build_product_from_text, index_product
from app.services.vision import classify_image

router = APIRouter(prefix="/ingest", tags=["ingest"])

# Product types we can recognise and the catalog category each maps to.
CATEGORY_MAP = {
    "mouse": "Peripherals",
    "keyboard": "Peripherals",
    "monitor": "Displays",
    "headphones": "Audio",
    "speaker": "Audio",
    "webcam": "Video",
    "router": "Networking",
    "usb hub": "Accessories",
    "laptop stand": "Accessories",
    "chair": "Furniture",
    "desk lamp": "Lighting",
    "power bank": "Power",
    "charger": "Accessories",
    "ssd": "Storage",
    "tripod": "Video",
    "hdmi cable": "Cables",
}
LABELS = list(CATEGORY_MAP.keys())


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def detect_label_from_text(text: str) -> str | None:
    """Find the first known product type mentioned in the text (free, no API)."""
    haystack = text.lower()
    for label in LABELS:
        if label in haystack:
            return label
    return None


@router.post("")
async def ingest(image: UploadFile = File(...), db: Session = Depends(get_db)):
    destination: Path = await save_upload(image)
    ocr_text = extract_text(str(destination))
    fallback_name = destination.stem.replace("_", " ").replace("-", " ").title()
    product_data = build_product_from_text(ocr_text, fallback_name=fallback_name)

    # 1) Keyword detection from OCR text + filename — works with zero API keys.
    detected_label = detect_label_from_text(f"{ocr_text} {fallback_name}")
    detection_source = "text" if detected_label else None

    # 2) Optional refinement via Hugging Face (only if HF_API_TOKEN is set).
    clip_label = None
    clip_score = None
    if not detected_label:
        try:
            clip_label, clip_score = classify_image(str(destination), LABELS)
            detected_label = clip_label
            detection_source = "image"
        except Exception:
            clip_label = None
            clip_score = None

    if detected_label:
        if product_data.get("name") in {"Unknown product", fallback_name}:
            product_data["name"] = detected_label.title()
        if not product_data.get("category"):
            product_data["category"] = CATEGORY_MAP.get(detected_label)
        if not product_data.get("description"):
            product_data["description"] = f"Detected as {detected_label}."

    product_data["attributes"] = {
        "ocr_text": ocr_text,
        "detected_label": detected_label,
        "detection_source": detection_source,
        "clip_label": clip_label,
        "clip_score": clip_score,
    }
    product = Product(**product_data)
    db.add(product)
    db.commit()
    db.refresh(product)

    summary = f"{product.name} {product.brand or ''} {product.category or ''} {product.description or ''}".strip()
    index_product(product.id, summary)
    return {
        "message": "Ingested",
        "file": destination.name,
        "ocr_text": ocr_text,
        "product": {
            "id": product.id,
            "name": product.name,
            "brand": product.brand,
            "category": product.category,
            "description": product.description,
            "price": float(product.price) if product.price is not None else None,
            "quantity": product.quantity,
            "attributes": product.attributes,
        },
    }
