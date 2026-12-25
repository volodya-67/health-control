from math import ceil
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import String, func, select
from sqlalchemy.orm import Session, joinedload

from ..models import Category, Product
from ..schemas.product import CategoryRead, ProductPage, ProductRead
from ..security import DB

router = APIRouter(prefix="/api", tags=["Каталог"])
Sort = Literal["name", "price_asc", "price_desc"]


def find_products(db: Session, q: str = "", category_id: int | None = None, min_price: int | None = None,
                  max_price: int | None = None, sort: str = "name", page: int = 1, page_size: int = 6) -> dict:
    """Общий поиск для REST API и HTML-страницы каталога."""
    query = select(Product).where(Product.is_active)
    if category_id is not None:
        query = query.where(Product.category_id == category_id)
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    order = {"price_asc": Product.price, "price_desc": Product.price.desc()}.get(sort, Product.name)
    if needle := q.strip():
        # casefold в SQLite не работает с кириллицей, поэтому функция регистрируется в приложении.
        query = query.where(func.casefold(Product.name, type_=String).contains(needle.casefold(), autoescape=True))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    pages = max(1, ceil(total / page_size))
    items = db.scalars(query.options(joinedload(Product.category)).order_by(order, Product.id)
                       .offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": items, "total": total, "page": page, "pages": pages}


def active_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Товар не найден")
    return product


@router.get("/categories", response_model=list[CategoryRead], summary="Категории")
def list_categories(db: DB):
    return db.scalars(select(Category).order_by(Category.name)).all()


@router.get("/products", response_model=ProductPage, summary="Поиск, фильтры, сортировка и пагинация")
def list_products(db: DB, q: Annotated[str, Query(max_length=100)] = "", category_id: int | None = None,
                  min_price: Annotated[int | None, Query(ge=0)] = None,
                  max_price: Annotated[int | None, Query(ge=0)] = None, sort: Sort = "name",
                  page: Annotated[int, Query(ge=1, le=10000)] = 1,
                  page_size: Annotated[int, Query(ge=1, le=50)] = 6):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(422, "Минимальная цена больше максимальной")
    return find_products(db, q, category_id, min_price, max_price, sort, page, page_size)


@router.get("/products/{product_id}", response_model=ProductRead, summary="Карточка товара")
def get_product(product_id: int, db: DB):
    return active_product(db, product_id)
