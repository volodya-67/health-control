from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..models import HealthEntry
from ..schemas.health import METRICS, HealthCreate, HealthRead, HealthUpdate
from ..security import DB, CurrentUser

router = APIRouter(prefix="/api/health", tags=["Дневник здоровья"])


def own_entry(entry_id: int, user: CurrentUser, db: DB) -> HealthEntry:
    """Чужая запись неотличима от несуществующей: в обоих случаях 404."""
    entry = db.get(HealthEntry, entry_id)
    if entry is None or entry.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Запись не найдена")
    return entry


@router.get("", response_model=list[HealthRead], summary="История измерений")
def list_entries(user: CurrentUser, db: DB, date_from: date | None = None, date_to: date | None = None,
                 limit: Annotated[int, Query(ge=1, le=365)] = 365,
                 offset: Annotated[int, Query(ge=0)] = 0):
    query = select(HealthEntry).where(HealthEntry.user_id == user.id)
    if date_from:
        query = query.where(HealthEntry.day >= date_from)
    if date_to:
        query = query.where(HealthEntry.day <= date_to)
    return db.scalars(query.order_by(HealthEntry.day.desc()).limit(limit).offset(offset)).all()


@router.post("", response_model=HealthRead, status_code=status.HTTP_201_CREATED, summary="Создание записи")
def create_entry(data: HealthCreate, user: CurrentUser, db: DB):
    entry = HealthEntry(user_id=user.id, **data.model_dump())
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Запись за эту дату уже есть")
    return entry


@router.get("/{entry_id}", response_model=HealthRead, summary="Просмотр одной записи")
def get_entry(entry_id: int, user: CurrentUser, db: DB):
    return own_entry(entry_id, user, db)


@router.patch("/{entry_id}", response_model=HealthRead, summary="Изменение записи")
def update_entry(entry_id: int, data: HealthUpdate, user: CurrentUser, db: DB):
    entry = own_entry(entry_id, user, db)
    merged = {name: getattr(entry, name) for name in METRICS} | data.model_dump(exclude_unset=True)
    try:
        # Проверяется вся запись целиком, а не только присланные поля.
        checked = HealthCreate(day=entry.day, **merged)
    except ValidationError as exc:
        raise RequestValidationError([{**e, "loc": ("body", *e["loc"])} for e in exc.errors()])
    for name in METRICS:
        setattr(entry, name, getattr(checked, name))
    db.commit()
    return entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление записи")
def delete_entry(entry_id: int, user: CurrentUser, db: DB):
    db.delete(own_entry(entry_id, user, db))
    db.commit()
