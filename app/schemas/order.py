from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .product import ProductRead


class CartAdd(BaseModel):
    product_id: int
    quantity: int = Field(1, ge=1, le=99)


class CartUpdate(BaseModel):
    quantity: int = Field(ge=1, le=99)


class CartItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    quantity: int
    product: ProductRead


class CartRead(BaseModel):
    items: list[CartItemRead]
    total: int


class OrderCreate(BaseModel):
    address: str = Field(min_length=5, max_length=200)
    phone: str = Field(pattern=r"^\+?[0-9 ()\-]{10,20}$")


class OrderStatusUpdate(BaseModel):
    status: Literal["новый", "в обработке", "доставлен", "отменён"]


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int
    product_name: str
    unit_price: int
    quantity: int


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    address: str
    phone: str
    total: int
    created_at: datetime
    items: list[OrderItemRead]
