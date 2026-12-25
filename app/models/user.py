from datetime import datetime

from sqlalchemy import ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(10), default="customer")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    profile: Mapped["Profile"] = relationship(back_populates="user", cascade="all, delete-orphan")


class Profile(Base):
    """Личные настройки: связь «один к одному» с пользователем."""
    __tablename__ = "profiles"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    name: Mapped[str] = mapped_column(String(40))
    water_goal: Mapped[int] = mapped_column(default=2000)
    step_goal: Mapped[int] = mapped_column(default=8000)
    sleep_goal: Mapped[float] = mapped_column(default=8)
    calorie_goal: Mapped[int] = mapped_column(default=2200)
    theme: Mapped[str] = mapped_column(String(5), default="light")

    user: Mapped[User] = relationship(back_populates="profile")
