"""Питание, вода, привычки и удаление данных дневника."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from sqlalchemy import delete, select

from ..models import DailyWater, FoodEntry, HabitCheck, HealthEntry
from ..schemas.health import (FoodCreate, FoodRead, HabitsRead, HabitUpdate, WaterRead,
                              WaterUpdate, not_future)
from ..security import DB, CurrentUser

router = APIRouter(prefix="/api", tags=["Питание, вода и привычки"])


def check_day(day: date) -> None:
    try:
        not_future(day)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/food", response_model=list[FoodRead], summary="Дневник питания за дату")
def list_food(user: CurrentUser, db: DB, day: Annotated[date, Query(alias="date")]):
    return db.scalars(select(FoodEntry).where(FoodEntry.user_id == user.id, FoodEntry.day == day)
                      .order_by(FoodEntry.id)).all()


@router.post("/food", response_model=FoodRead, status_code=status.HTTP_201_CREATED, summary="Добавление продукта")
def add_food(data: FoodCreate, user: CurrentUser, db: DB):
    item = FoodEntry(user_id=user.id, **data.model_dump())
    db.add(item)
    db.commit()
    return item


@router.delete("/food/{food_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление продукта")
def delete_food(food_id: int, user: CurrentUser, db: DB):
    item = db.get(FoodEntry, food_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Продукт не найден")
    db.delete(item)
    db.commit()


def water_row(user_id: int, day: date, db) -> DailyWater | None:
    return db.scalar(select(DailyWater).where(DailyWater.user_id == user_id, DailyWater.day == day))


@router.get("/water/{day}", response_model=WaterRead, summary="Объём воды за дату")
def get_water(day: date, user: CurrentUser, db: DB):
    row = water_row(user.id, day, db)
    return WaterRead(day=day, amount_ml=row.amount_ml if row else 0)


@router.put("/water/{day}", response_model=WaterRead, summary="Установка объёма воды")
def set_water(day: date, data: WaterUpdate, user: CurrentUser, db: DB):
    check_day(day)
    row = water_row(user.id, day, db)
    if row is None:
        row = DailyWater(user_id=user.id, day=day)
        db.add(row)
    row.amount_ml = data.amount_ml
    db.commit()
    return WaterRead(day=day, amount_ml=row.amount_ml)


def habits_read(user_id: int, day: date, db) -> HabitsRead:
    codes = db.scalars(select(HabitCheck.habit_code).where(HabitCheck.user_id == user_id, HabitCheck.day == day)
                       .order_by(HabitCheck.habit_code)).all()
    return HabitsRead(day=day, completed=list(codes))


@router.get("/habits/{day}", response_model=HabitsRead, summary="Выполненные привычки за дату")
def get_habits(day: date, user: CurrentUser, db: DB):
    return habits_read(user.id, day, db)


@router.put("/habits/{day}/{code}", response_model=HabitsRead, summary="Изменение отметки привычки")
def set_habit(day: date, code: Annotated[int, Path(ge=0, le=5)], data: HabitUpdate, user: CurrentUser, db: DB):
    check_day(day)
    row = db.scalar(select(HabitCheck).where(HabitCheck.user_id == user.id, HabitCheck.day == day,
                                             HabitCheck.habit_code == code))
    if data.done and row is None:
        db.add(HabitCheck(user_id=user.id, day=day, habit_code=code))
    elif not data.done and row is not None:
        db.delete(row)
    db.commit()
    return habits_read(user.id, day, db)


@router.delete("/diary", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление всех данных дневника")
def clear_diary(user: CurrentUser, db: DB):
    for model in (HealthEntry, FoodEntry, DailyWater, HabitCheck):
        db.execute(delete(model).where(model.user_id == user.id))
    db.commit()
