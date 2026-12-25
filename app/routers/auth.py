from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..models import Profile, User
from ..schemas.user import ProfileRead, ProfileUpdate, Token, UserCreate, UserRead
from ..security import DB, CurrentUser, create_token, hash_password, verify_password

router = APIRouter(prefix="/api", tags=["Пользователи"])


@router.post("/auth/register", response_model=UserRead, status_code=status.HTTP_201_CREATED,
             summary="Регистрация")
def register(data: UserCreate, db: DB):
    # Роль всегда «customer»: назначить себя администратором нельзя.
    user = User(email=data.email.lower(), password_hash=hash_password(data.password),
                role="customer", profile=Profile(name=data.name))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Этот адрес уже зарегистрирован")
    return user


@router.post("/auth/token", response_model=Token, summary="Вход и получение JWT")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DB):
    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    if user is None or not verify_password(form.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неверный адрес или пароль",
                            headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=create_token(user))


def profile_read(user: User) -> ProfileRead:
    p = user.profile
    return ProfileRead(email=user.email, role=user.role, name=p.name, water_goal=p.water_goal,
                       step_goal=p.step_goal, sleep_goal=p.sleep_goal,
                       calorie_goal=p.calorie_goal, theme=p.theme)


@router.get("/profile", response_model=ProfileRead, summary="Профиль текущего пользователя")
def get_profile(user: CurrentUser):
    return profile_read(user)


@router.patch("/profile", response_model=ProfileRead, summary="Изменение настроек")
def update_profile(data: ProfileUpdate, user: CurrentUser, db: DB):
    for key, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(user.profile, key, value)
    db.commit()
    return profile_read(user)
