from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import joinedload, selectinload

from ..models import CartItem, Order, OrderItem, Product
from ..schemas.order import CartAdd, CartRead, CartUpdate, OrderCreate, OrderRead
from ..security import DB, CurrentUser
from .products import active_product

router = APIRouter(prefix="/api", tags=["Корзина и заказы"])


def cart_items(user_id: int, db) -> list[CartItem]:
    return list(db.scalars(select(CartItem).join(Product).where(CartItem.user_id == user_id, Product.is_active)
                           .options(joinedload(CartItem.product)).order_by(CartItem.id)))


def cart_read(user_id: int, db) -> dict:
    items = cart_items(user_id, db)
    return {"items": items, "total": sum(i.quantity * i.product.price for i in items)}


def check_stock(product: Product, quantity: int) -> None:
    if quantity > product.stock:
        raise HTTPException(status.HTTP_409_CONFLICT, f"«{product.name}»: на складе {product.stock} шт.")


def own_item(item_id: int, user, db) -> CartItem:
    item = db.get(CartItem, item_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Позиция не найдена")
    return item


@router.get("/cart", response_model=CartRead, summary="Просмотр корзины")
def get_cart(user: CurrentUser, db: DB):
    return cart_read(user.id, db)


@router.post("/cart/items", response_model=CartRead, status_code=status.HTTP_201_CREATED, summary="Добавление товара")
def add_item(data: CartAdd, user: CurrentUser, db: DB):
    product = active_product(db, data.product_id)
    item = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product.id))
    quantity = data.quantity + (item.quantity if item else 0)
    check_stock(product, quantity)
    if item:
        item.quantity = quantity
    else:
        db.add(CartItem(user_id=user.id, product_id=product.id, quantity=quantity))
    db.commit()
    return cart_read(user.id, db)


@router.patch("/cart/items/{item_id}", response_model=CartRead, summary="Изменение количества")
def update_item(item_id: int, data: CartUpdate, user: CurrentUser, db: DB):
    item = own_item(item_id, user, db)
    check_stock(item.product, data.quantity)
    item.quantity = data.quantity
    db.commit()
    return cart_read(user.id, db)


@router.delete("/cart/items/{item_id}", response_model=CartRead, summary="Удаление товара")
def delete_item(item_id: int, user: CurrentUser, db: DB):
    db.delete(own_item(item_id, user, db))
    db.commit()
    return cart_read(user.id, db)


@router.post("/orders", response_model=OrderRead, status_code=status.HTTP_201_CREATED, summary="Оформление заказа")
def create_order(data: OrderCreate, user: CurrentUser, db: DB):
    """Списание остатков, создание заказа и очистка корзины — одна транзакция."""
    items = cart_items(user.id, db)
    if not items:
        raise HTTPException(status.HTTP_409_CONFLICT, "Корзина пуста")
    order = Order(user_id=user.id, address=data.address, phone=data.phone, total=0)
    for item in items:
        product = item.product
        # Условие в самом UPDATE не даёт продать больше, чем есть на складе.
        done = db.execute(update(Product).where(Product.id == product.id, Product.is_active,
                                                Product.stock >= item.quantity)
                          .values(stock=Product.stock - item.quantity)
                          .execution_options(synchronize_session=False))
        if done.rowcount == 0:
            db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, f"Недостаточно товара «{product.name}»")
        order.items.append(OrderItem(product_id=product.id, product_name=product.name,
                                     unit_price=product.price, quantity=item.quantity))
        order.total += product.price * item.quantity
        db.delete(item)
    db.add(order)
    db.commit()
    return order


@router.get("/orders", response_model=list[OrderRead], summary="История заказов")
def list_orders(user: CurrentUser, db: DB):
    return db.scalars(select(Order).where(Order.user_id == user.id).options(selectinload(Order.items))
                      .order_by(Order.id.desc())).all()
