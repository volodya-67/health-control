"""VITALIS: точка входа FastAPI-приложения."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import event

from .database import DATABASE_URL, Base, SessionLocal, engine
from .routers import admin, auth, health, orders, pages, products, tracker
from .seed import seed

if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def add_casefold(connection, _record):
        connection.create_function("casefold", 1, lambda s: s.casefold() if s else s, deterministic=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="VITALIS API", version="1.0.0", lifespan=lifespan,
              description="Контроль массы тела и показателей здоровья, магазин товаров для самоконтроля.")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
for module in (auth, health, tracker, products, orders, admin, pages):
    app.include_router(module.router)

MESSAGES = {
    "missing": "Обязательное поле",
    "greater_than_equal": "Значение должно быть не меньше {ge}",
    "less_than_equal": "Значение должно быть не больше {le}",
    "greater_than": "Значение должно быть больше {gt}",
    "string_too_short": "Минимальная длина: {min_length}",
    "string_too_long": "Максимальная длина: {max_length}",
    "string_pattern_mismatch": "Неверный формат",
    "int_parsing": "Нужно целое число",
    "float_parsing": "Нужно число",
    "literal_error": "Допустимые значения: {expected}",
    "date_from_datetime_parsing": "Неверная дата",
}


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    """Ответ 422 в стандартном формате FastAPI, но с понятной причиной на русском."""
    errors = []
    for error in exc.errors():
        message = error["msg"].removeprefix("Value error, ")
        if error["type"] in MESSAGES:
            message = MESSAGES[error["type"]].format(**error.get("ctx", {}))
        elif "email" in message.lower():
            message = "Неверный адрес электронной почты"
        errors.append({"loc": error["loc"], "msg": message, "type": error["type"]})
    return JSONResponse(status_code=422, content=jsonable_encoder({"detail": errors}))
