"""HTML-страницы, которые сервер формирует через Jinja2."""
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from ..models import Category
from ..security import DB
from .products import active_product, find_products

router = APIRouter(include_in_schema=False, default_response_class=HTMLResponse)
templates = Jinja2Templates(directory=Path(__file__).resolve().parent.parent / "templates")
templates.env.filters["money"] = lambda value: f"{value:,}".replace(",", " ") + " ₸"


def number(value: str) -> int | None:
    """Пустые и нечисловые значения из формы фильтра не применяются."""
    return int(value) if value.isascii() and value.isdigit() and len(value) < 10 else None


@router.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse(request, "dashboard.html", {"active": "dashboard"})


@router.get("/catalog")
def catalog(request: Request, db: DB, q: str = "", category_id: str = "", min_price: str = "",
            max_price: str = "", sort: str = "name", page: str = "1"):
    filters = {"q": q[:100], "category_id": category_id, "min_price": min_price,
               "max_price": max_price, "sort": sort}
    result = find_products(db, filters["q"], number(category_id), number(min_price), number(max_price),
                           sort, max(1, number(page) or 1))
    return templates.TemplateResponse(request, "catalog.html", {
        "active": "catalog", "filters": filters, "result": result,
        "categories": db.scalars(select(Category).order_by(Category.name)).all(),
        "query": urlencode({k: v for k, v in filters.items() if v})})


@router.get("/product/{product_id}")
def product_page(request: Request, product_id: int, db: DB):
    return templates.TemplateResponse(request, "product.html",
                                      {"active": "catalog", "product": active_product(db, product_id)})


@router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {"active": "login"})


@router.get("/cart")
def cart_page(request: Request):
    return templates.TemplateResponse(request, "cart.html", {"active": "cart"})


@router.get("/orders")
def orders_page(request: Request):
    return templates.TemplateResponse(request, "orders.html", {"active": "orders"})


@router.get("/admin")
def admin_page(request: Request):
    return templates.TemplateResponse(request, "admin.html", {"active": "admin"})
