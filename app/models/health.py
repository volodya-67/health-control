from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class HealthEntry(Base):
    """Измерения за день. На одну дату у пользователя одна запись."""
    __tablename__ = "health_entries"
    __table_args__ = (UniqueConstraint("user_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[date]
    weight: Mapped[float | None]
    height: Mapped[float | None]
    pulse: Mapped[int | None]
    sys: Mapped[int | None]
    dia: Mapped[int | None]
    sleep: Mapped[float | None]
    steps: Mapped[int | None]
    mood: Mapped[str | None] = mapped_column(String(20))


class FoodEntry(Base):
    __tablename__ = "food_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(index=True)
    name: Mapped[str] = mapped_column(String(100))
    meal: Mapped[str] = mapped_column(String(20))
    calories: Mapped[float]
    protein: Mapped[float] = mapped_column(default=0)
    fat: Mapped[float] = mapped_column(default=0)
    carbs: Mapped[float] = mapped_column(default=0)


class DailyWater(Base):
    __tablename__ = "daily_water"
    __table_args__ = (UniqueConstraint("user_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[date]
    amount_ml: Mapped[int] = mapped_column(default=0)


class HabitCheck(Base):
    """Отметка выполненной привычки. Нет записи — привычка не выполнена."""
    __tablename__ = "habit_checks"
    __table_args__ = (UniqueConstraint("user_id", "day", "habit_code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[date]
    habit_code: Mapped[int]
