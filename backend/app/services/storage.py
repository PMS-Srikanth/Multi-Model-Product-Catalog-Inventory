import os
from pathlib import Path
from fastapi import UploadFile

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/data/uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

async def save_upload(file: UploadFile) -> Path:
    # Strip any path components so a crafted filename (e.g. "../x") cannot
    # escape UPLOAD_DIR.
    safe_name = Path(file.filename or "upload").name
    destination = UPLOAD_DIR / safe_name
    content = await file.read()
    destination.write_bytes(content)
    return destination
