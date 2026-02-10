from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class StoreBase(BaseModel):
    name: str = Field(..., max_length=255)
    location: Optional[str] = Field(default=None, max_length=255)


class StoreCreate(StoreBase):
    # Separate input schema so create-specific rules can be added later.
    pass


class StoreRead(StoreBase):
    id: int

    class Config:
        from_attributes = True


class ProductBase(BaseModel):
    name: str = Field(..., max_length=255)
    category: Optional[str] = Field(default=None, max_length=255)


class ProductCreate(ProductBase):
    store_id: int


class ProductRead(ProductBase):
    id: int
    store_id: int

    class Config:
        from_attributes = True


class SaleCreate(BaseModel):
    store_id: int
    product_id: int
    date: date
    hour: int = Field(..., ge=0, le=23)
    quantity: int = Field(..., ge=0)


class SalesBulkCreate(BaseModel):
    sales: list[SaleCreate]


class ForecastRead(BaseModel):
    store_id: int
    store_name: str
    product_id: int
    product_name: str
    date: date
    hour: int
    predicted_quantity: int

