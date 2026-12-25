from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Имя не может быть пустым")
        return value.strip()

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Пароль слишком длинный: не более 72 байт")
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=40)
    water_goal: int | None = Field(None, ge=200, le=6000)
    step_goal: int | None = Field(None, ge=100, le=50000)
    sleep_goal: float | None = Field(None, ge=5, le=12)
    calorie_goal: int | None = Field(None, ge=1200, le=6000)
    theme: Literal["light", "dark"] | None = None


class ProfileRead(BaseModel):
    email: EmailStr
    role: str
    name: str
    water_goal: int
    step_goal: int
    sleep_goal: float
    calorie_goal: int
    theme: str
