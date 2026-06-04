from typing import Any, Optional
from pydantic import BaseModel

class ProductCreate(BaseModel):
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    quantity: int = 0
    image_url: Optional[str] = None
    attributes: dict[str, Any] = {}

class ProductRead(ProductCreate):
    id: int

class SearchRequest(BaseModel):
    query: str

class ChatRequest(BaseModel):
    message: str
