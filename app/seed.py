"""Начальные данные: каталог и администратор. Повторный запуск ничего не дублирует."""
import os
import secrets

from sqlalchemy import select

from .config import ADMIN_CREDENTIALS_FILE, ADMIN_EMAIL
from .models import Category, Product, Profile, User
from .security import hash_password

CATALOG = {
    "Весы": [
        ("Весы напольные электронные", "⚖️", 12900, 15, "Стеклянная платформа, до 180 кг, точность 100 г."),
        ("Весы диагностические", "⚖️", 24900, 8, "Оценка доли жира и воды в организме, до 150 кг."),
        ("Весы кухонные", "🥣", 7900, 20, "До 5 кг, точность 1 г. Удобны для учёта порций."),
    ],
    "Тонометры и приборы": [
        ("Тонометр автоматический", "🩺", 21900, 10, "Манжета на плечо, память на 60 измерений."),
        ("Тонометр на запястье", "⌚", 16900, 7, "Компактная модель для поездок."),
        ("Пульсоксиметр", "🫀", 8900, 12, "Измеряет пульс и насыщение крови кислородом."),
        ("Термометр электронный", "🌡️", 2900, 30, "Измерение за 60 секунд, гибкий наконечник."),
    ],
    "Активность": [
        ("Фитнес-браслет", "⌚", 18900, 14, "Шаги, пульс и сон, до 14 дней без подзарядки."),
        ("Коврик для йоги", "🧘", 9900, 18, "Толщина 6 мм, нескользящая поверхность."),
        ("Скакалка со счётчиком", "🤸", 4900, 25, "Регулируемая длина, счётчик прыжков."),
        ("Набор фитнес-резинок", "💪", 5900, 22, "Пять уровней нагрузки и чехол."),
    ],
    "Питание и вода": [
        ("Бутылка для воды 1 л", "🥤", 4500, 40, "Мерная шкала помогает следить за водным балансом."),
        ("Контейнер для еды", "🍱", 5500, 26, "Три отделения, подходит для микроволновой печи."),
        ("Лента измерительная", "📏", 1500, 50, "Длина 150 см, для контроля объёмов тела."),
    ],
}


def seed(db) -> None:
    if db.scalar(select(Category.id).limit(1)) is None:
        for name, products in CATALOG.items():
            db.add(Category(name=name, products=[
                Product(name=n, icon=i, price=p, stock=s, description=d) for n, i, p, s, d in products]))
    if db.scalar(select(User.id).where(User.role == "admin").limit(1)) is None:
        password = os.getenv("VITALIS_ADMIN_PASSWORD")
        if not password:
            # Пароль случайный и хранится только на этом компьютере (файл в .gitignore).
            password = secrets.token_urlsafe(9)
            ADMIN_CREDENTIALS_FILE.write_text(f"Адрес: {ADMIN_EMAIL}\nПароль: {password}\n", encoding="utf-8")
        db.add(User(email=ADMIN_EMAIL, password_hash=hash_password(password), role="admin",
                    profile=Profile(name="Администратор")))
    db.commit()
