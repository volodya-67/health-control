from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from ..models import Category, Order, Product
from ..schemas.order import OrderRead, OrderStatusUpdate
from ..schemas.product import CategoryCreate, CategoryRead, ProductCreate, ProductRead, ProductUpdate
from ..security import DB, require_admin
from .products import active_product

router = APIRouter(prefix="/api/admin", tags=["Администрирование"], dependencies=[Depends(require_admin)])


def category_or_404(category_id: int, db) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Категория не найдена")
    return category


def save_category(category: Category, db) -> Category:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Такая категория уже есть")
    return category


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED, summary="Создание категории")
def create_category(data: CategoryCreate, db: DB):
    category = Category(name=data.name)
    db.add(category)
    return save_category(category, db)


@router.patch("/categories/{category_id}", response_model=CategoryRead, summary="Изменение категории")
def update_category(category_id: int, data: CategoryCreate, db: DB):
    category = category_or_404(category_id, db)
    category.name = data.name
    return save_category(category, db)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление категории")
def delete_category(category_id: int, db: DB):
    category = category_or_404(category_id, db)
    if db.scalar(select(func.count()).select_from(Product).where(Product.category_id == category_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "В категории есть товары (в том числе в истории заказов)")
    db.delete(category)
    db.commit()


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED, summary="Создание товара")
def create_product(data: ProductCreate, db: DB):
    category_or_404(data.category_id, db)
    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    return product


@router.patch("/products/{product_id}", response_model=ProductRead, summary="Изменение товара")
def update_product(product_id: int, data: ProductUpdate, db: DB):
    product = active_product(db, product_id)
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    if "category_id" in changes:
        category_or_404(changes["category_id"], db)
    for key, value in changes.items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление товара")
def delete_product(product_id: int, db: DB):
    # Логическое удаление: товар может входить в историю заказов.
    active_product(db, product_id).is_active = False
    db.commit()


@router.get("/orders", response_model=list[OrderRead], summary="Все заказы")
def all_orders(db: DB):
    return db.scalars(select(Order).options(selectinload(Order.items)).order_by(Order.id.desc()).limit(200)).all()


@router.patch("/orders/{order_id}", response_model=OrderRead, summary="Изменение статуса заказа")
def update_order(order_id: int, data: OrderStatusUpdate, db: DB):
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Заказ не найден")
    order.status = data.status
    db.commit()
    return order
