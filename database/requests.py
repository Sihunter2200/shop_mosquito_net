from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy import delete, select, update, func

from database.models import Tariff, User, CartItem, Order
from enums.roles import UserRole


async def add_user(session: AsyncSession, telegram_id: int, username: str | None):
    stmt = (
        pg_insert(User)
        .values(telegram_id=telegram_id, username=username)
        .on_conflict_do_update(
            index_elements=[User.telegram_id],
            set_={'username': username},
        )
    )

    await session.execute(stmt)
    await session.commit()


async def get_canvas_price_from_db(session: AsyncSession, canvas_type: str):
    stmt = select(Tariff.price).where(Tariff.key==canvas_type)

    return await session.scalar(stmt)


async def get_roller_blind_price_from_db(session: AsyncSession, tariff_key: str):
    stmt = select(Tariff.price).where(Tariff.key==tariff_key)

    return await session.scalar(stmt)


async def add_tovar_to_cart(session: AsyncSession, user_tg_id: int, product_type, item_type: str,
    color: str,
    width: int,
    height: int,
    price: int,
    quantity: int = 1):

    # 1. Ищем точно такую же позицию в корзине этого пользователя
    stmt = select(CartItem).where(
        CartItem.user_tg_id == user_tg_id,
        CartItem.product_type == product_type,
        CartItem.item_type == item_type,
        CartItem.color == color,
        CartItem.width == width,
        CartItem.height == height,
        CartItem.price == price
    )

    result = await session.scalar(stmt)

    if result:
        # 2. Если товар с такими же характеристиками уже есть, просто плюсуем количество
        result.quantity += quantity
    else:
        # 3. Если такого товара нет, создаем новую запись в БД
        new_item = CartItem(
            user_tg_id=user_tg_id,
            product_type=product_type,
            item_type=item_type,
            color=color,
            width=width,
            height=height,
            price=price,
            quantity=quantity
        )
        session.add(new_item)

    # Сохраняем изменения
    await session.commit()


async def get_user_cart(session: AsyncSession, user_tg_id: int) -> list[CartItem]:

    # Получает все товары в корзине конкретного пользователя.

    stmt = select(CartItem).where(CartItem.user_tg_id == user_tg_id)
    result = await session.execute(stmt)

    # Возвращаем список всех объектов CartItem для этого юзера
    return list(result.scalars().all())


async def increment_cart_item_quantity(session: AsyncSession, item_id: int):
    """Увеличивает количество товара в корзине на 1"""
    stmt = (
        update(CartItem)
        .where(CartItem.id == item_id)
        .values(quantity=CartItem.quantity + 1)
    )
    await session.execute(stmt)
    await session.commit()


async def decrement_cart_item_quantity(session: AsyncSession, item_id: int):
    item = await session.scalar(select(CartItem).where(CartItem.id == item_id))
    if item is None:
        return

    if item.quantity <= 1:
        await session.execute(delete(CartItem).where(CartItem.id == item_id))
    else:
        await session.execute(
            update(CartItem)
            .where(CartItem.id == item_id)
            .values(quantity=CartItem.quantity - 1)
        )

    await session.commit()


async def delete_cart_item(session: AsyncSession, item_id: int):
    await session.execute(delete(CartItem).where(CartItem.id == item_id))
    await session.commit()


async def get_user_role(session: AsyncSession, user_id: int) -> UserRole:
    stmt = select(User.role).where(User.telegram_id == user_id)
    role = await session.scalar(stmt)
    return role or UserRole.USER


async def create_order(
    session: AsyncSession,
    *,
    user_tg_id: int,
    amount: int,
    phone: str,
    address: str,
    receipt_text: str,
) -> Order:
    order = Order(
        user_tg_id=user_tg_id,
        amount=amount,
        phone=phone,
        address=address,
        receipt_text=receipt_text,
    )
    session.add(order)
    await session.flush()
    await session.commit()
    return order


async def get_order_by_id(session: AsyncSession, order_id: int) -> Order | None:
    return await session.scalar(select(Order).where(Order.id == order_id))


async def mark_order_paid(
    session: AsyncSession,
    *,
    order: Order,
    robokassa_out_sum: str,
) -> None:
    order.status = 'paid'
    order.robokassa_out_sum = robokassa_out_sum
    order.paid_at = datetime.now(UTC)
    await session.execute(delete(CartItem).where(CartItem.user_tg_id == order.user_tg_id))
    await session.commit()


async def get_count_users(session: AsyncSession) -> int:
    stmt = select(func.count(User.id))
    return await session.scalar(stmt) or 0


async def get_users_today(session: AsyncSession) -> int:
    tz = ZoneInfo('Europe/Moscow')
    now = datetime.now(tz)
    start_of_today = datetime.combine(now.date(), time.min, tzinfo=tz)

    stmt = select(func.count(User.id)).where(User.created_at>=start_of_today)

    today_count = await session.scalar(stmt)

    return today_count or 0


async def get_users_week(session: AsyncSession) -> int:
    tz = ZoneInfo('Europe/Moscow')
    now = datetime.now(tz)
    start_of_today = datetime.combine(now.date(), time.min, tzinfo=tz)

    start_week_ago = start_of_today - timedelta(days=7)

    stmt = select(func.count(User.id)).where(User.created_at>=start_week_ago)

    week_count = await session.scalar(stmt)

    return week_count or 0


async def get_count_paying_users(session: AsyncSession) -> int:
    tz = ZoneInfo("Europe/Moscow")
    now = datetime.now(tz)

    start_of_today = datetime.combine(now.date(), time.min, tzinfo=tz)
    start_of_week_ago = start_of_today - timedelta(days=7)


    stmt_all = select(func.count(func.distinct(Order.user_tg_id))).where(Order.status=='paid')

    all_time_count = await session.scalar(stmt_all) or 0


    stmt_today = (select(func.count(func.distinct(Order.user_tg_id))).where(
        and_(
            Order.status=='paid',
            Order.paid_at>=start_of_today
            )
        )
    )
    today_count = await session.scalar(stmt_today) or 0


    stmt_week = (
        select(func.count(func.distinct(Order.user_tg_id)))
        .where(
            and_(
                Order.status == 'paid',
                Order.paid_at >= start_of_week_ago
            )
        )
    )
    week_count = await session.scalar(stmt_week) or 0

    return all_time_count, week_count, today_count
