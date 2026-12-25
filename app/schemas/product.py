from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=60)


class CategoryRead(CategoryCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ProductCreate(BaseModel):
    category_id: int
    name: str = Field(min_length=2, max_length=120)
    description: str = Field("", max_length=2000)
    icon: str = Field("📦", min_length=1, max_length=8)
    price: int = Field(gt=0, le=10_000_000, description="Цена в тенге")
    stock: int = Field(0, ge=0, le=100_000)


class ProductUpdate(BaseModel):
    category_id: int | None = None
    name: str | None = Field(None, min_length=2, max_length=120)
    description: str | None = Field(None, max_length=2000)
    icon: str | None = Field(None, min_length=1, max_length=8)
    price: int | None = Field(None, gt=0, le=10_000_000)
    stock: int | None = Field(None, ge=0, le=100_000)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    icon: str
    price: int
    stock: int
    category: CategoryRead


class ProductPage(BaseModel):
    items: list[ProductRead]
    total: int
    page: int
    pages: int
