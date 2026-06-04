from datetime import datetime
from sqlalchemy import JSON, Column, DateTime, Integer, Numeric, String, Text

from app.db import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(256), nullable=False)
    brand = Column(String(128), nullable=True)
    category = Column(String(128), nullable=True)
    description = Column(Text, nullable=True)
    price = Column(Numeric(10, 2), nullable=True)
    quantity = Column(Integer, default=0)
    image_url = Column(String(512), nullable=True)
    attributes = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
