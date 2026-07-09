from enums.roles import UserRole
from database.db import Base

from sqlalchemy import BigInteger, String, ForeignKey, DateTime, func, Integer, Enum, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from enums.products import ProductType
from enums.roles import UserRole


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    username: Mapped[str | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name='user_roles', values_callable=lambda enum_cls: [item.value for item in enum_cls],), default=UserRole.USER, nullable=False)


class CartItem(Base):
    __tablename__ = 'cart_items'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_tg_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.telegram_id', ondelete='CASCADE'), nullable=False) # Привязка к пользователю (если вдруг решишь делать удаление пользователя, каскадом удалится и корзина)
    product_type: Mapped[ProductType] = mapped_column(Enum(ProductType), nullable=False) # 1. ТИП ТОВАРА: сетка или штора
    item_type: Mapped[str] = mapped_column(String(100), nullable=False) # 2. ВАРИАНТ ПОЛOTНА / ТКАНИ; Для сетки сюда запишется: "Классика", "Антикошка" или "Антипыль"; Для рулонной шторы: название категории или ткани
    color: Mapped[str] = mapped_column(String(50), nullable=False)
    width: Mapped[int] = mapped_column(Integer ,nullable=False)
    height: Mapped[int] = mapped_column(Integer ,nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False) # 6. РАССЧИТАННАЯ СТОИМОСТЬ


class Order(Base):
    __tablename__ = 'orders'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_tg_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.telegram_id', ondelete='CASCADE'), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    address: Mapped[str] = mapped_column(String(512), nullable=False)
    receipt_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default='pending')
    robokassa_out_sum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Tariff(Base):
    __tablename__ = 'tariffs'

    key: Mapped[str] = mapped_column(String(50), primary_key=True)

    name: Mapped[str] = mapped_column(String(100), nullable=False)

    price: Mapped[int] = mapped_column(Integer, nullable=False)
