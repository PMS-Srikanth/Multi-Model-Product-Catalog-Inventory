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


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("")
async def ingest(image: UploadFile = File(...), db: Session = Depends(get_db)):
    destination: Path = await save_upload(image)
    ocr_text = extract_text(str(destination))
    fallback_name = destination.stem.replace("_", " ").replace("-", " ").title()
    product_data = build_product_from_text(ocr_text, fallback_name=fallback_name)

    labels = [
        "mouse",
        "keyboard",
        "monitor",
        "headphones",
        "speaker",
        "webcam",
        "router",
        "usb hub",
        "laptop stand",
        "chair",
        "desk lamp",
        "power bank",
        "charger",
        "ssd",
        "tripod",
        "hdmi cable",
    ]
    category_map = {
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

    clip_label = None
    clip_score = None
    try:
        clip_label, clip_score = classify_image(str(destination), labels)
    except Exception:
        clip_label = None
        clip_score = None

    if clip_label:
        if product_data.get("name") in {"Unknown product", fallback_name}:
            product_data["name"] = clip_label.title()
        if not product_data.get("category"):
            product_data["category"] = category_map.get(clip_label)
        if not product_data.get("description"):
            product_data["description"] = f"Image classified as {clip_label}."

    product_data["attributes"] = {
        "ocr_text": ocr_text,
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
