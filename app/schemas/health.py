from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

METRICS = ("weight", "height", "pulse", "sys", "dia", "sleep", "steps", "mood")


def not_future(value: date) -> date:
    if value > date.today():
        raise ValueError("Дата не может быть в будущем")
    return value


class HealthUpdate(BaseModel):
    weight: float | None = Field(None, ge=20, le=400)
    height: float | None = Field(None, ge=80, le=250)
    pulse: int | None = Field(None, ge=20, le=250)
    sys: int | None = Field(None, ge=40, le=300)
    dia: int | None = Field(None, ge=20, le=200)
    sleep: float | None = Field(None, ge=0, le=24)
    steps: int | None = Field(None, ge=0, le=200000)
    mood: Literal["Отличное", "Хорошее", "Обычное", "Плохое"] | None = None


class HealthCreate(HealthUpdate):
    day: date

    _day = field_validator("day")(not_future)

    @model_validator(mode="after")
    def check_record(self):
        if all(getattr(self, name) is None for name in METRICS):
            raise ValueError("Укажите хотя бы один показатель")
        if (self.sys is None) != (self.dia is None):
            raise ValueError("Укажите оба значения давления")
        if self.sys is not None and self.sys <= self.dia:
            raise ValueError("Верхнее давление должно быть больше нижнего")
        return self


class HealthRead(BaseModel):
    """Схема ответа без повторной проверки: данные уже проверены при записи."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    day: date
    weight: float | None
    height: float | None
    pulse: int | None
    sys: int | None
    dia: int | None
    sleep: float | None
    steps: int | None
    mood: str | None


class FoodCreate(BaseModel):
    day: date
    name: str = Field(min_length=1, max_length=100)
    meal: Literal["Завтрак", "Обед", "Ужин", "Перекус"]
    calories: float = Field(ge=0, le=10000)
    protein: float = Field(0, ge=0, le=1000)
    fat: float = Field(0, ge=0, le=1000)
    carbs: float = Field(0, ge=0, le=1000)

    _day = field_validator("day")(not_future)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Введите название продукта")
        return value.strip()


class FoodRead(FoodCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class WaterUpdate(BaseModel):
    amount_ml: int = Field(ge=0, le=20000)


class WaterRead(BaseModel):
    day: date
    amount_ml: int


class HabitUpdate(BaseModel):
    done: bool


class HabitsRead(BaseModel):
    day: date
    completed: list[int]
