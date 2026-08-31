from __future__ import annotations

import logging

from aiogram.enums import ContentType
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram_dialog import Dialog, DialogManager, StartMode, Window
from aiogram_dialog.widgets.input import ManagedTextInput, MessageInput, TextInput
from aiogram_dialog.widgets.kbd import Back, Button, Column, Select, Url
from aiogram_dialog.widgets.text import Const, Format
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from database.models import CartItem
from database.requests import (
    create_order,
    decrement_cart_item_quantity,
    delete_cart_item,
    increment_cart_item_quantity,
)
from dialogs.states import CartSG, StartSG
from services.cart_formatting import format_cart_item, short_cart_item_name
from services.managers import send_manager_message
from services.utils import parse_phone_number
from utils.robokassa import build_payment_url

DELIVERY_PRICE = 1500
ADD_PRODUCT_HINT = "Для добавления нового товара нажмите /start и выберите нужный товар."
logger = logging.getLogger(__name__)


async def _get_cart_items(
    dialog_manager: DialogManager,
    user_id: int,
) -> list[CartItem]:
    session_maker = dialog_manager.middleware_data.get("session_maker")
    if session_maker is None:
        raise RuntimeError("session_maker не найден в middleware_data")

    async with session_maker() as session:
        result = await session.execute(
            select(CartItem)
            .where(CartItem.user_tg_id == user_id)
            .order_by(CartItem.id)
        )
        return list(result.scalars().all())


async def cart_getter(
    dialog_manager: DialogManager,
    event_from_user,
    **kwargs: object,
) -> dict[str, object]:
    cart_items = await _get_cart_items(dialog_manager, event_from_user.id)
    is_delivery = bool(dialog_manager.dialog_data.get("is_delivery", False))

    total_price = sum(item.price * item.quantity for item in cart_items)
    final_price = total_price + (DELIVERY_PRICE if is_delivery and cart_items else 0)

    if cart_items:
        lines = [format_cart_item(index, item) for index, item in enumerate(cart_items, 1)]
        delivery_line = f"\n\nДоставка: {DELIVERY_PRICE} руб." if is_delivery else ""
        cart_text = (
            "🛒 Ваша корзина:\n\n"
            + "\n\n".join(lines)
            + delivery_line
            + f"\n\n{ADD_PRODUCT_HINT}"
        )
    else:
        cart_text = f"🛒 Ваша корзина пока пуста.\n\n{ADD_PRODUCT_HINT}"

    return {
        "cart_text": cart_text,
        "total_price": final_price,
        "items": [
            {
                "id": str(item.id),
                "display_name": short_cart_item_name(item),
                "quantity": item.quantity,
            }
            for item in cart_items
        ],
        "is_not_empty": bool(cart_items),
        "delivery_button_text": (
            "✅ Нужна доставка" if is_delivery else "🚚 Нужна доставка"
        ),
    }


async def payment_getter(
    dialog_manager: DialogManager,
    event_from_user,
    **kwargs: object,
) -> dict[str, object]:
    cart_items = await _get_cart_items(dialog_manager, event_from_user.id)
    is_delivery = bool(dialog_manager.dialog_data.get("is_delivery", False))
    phone = str(dialog_manager.dialog_data.get("phone", "не указан"))
    address = str(dialog_manager.dialog_data.get("address", "самовывоз"))

    products_sum = sum(item.price * item.quantity for item in cart_items)
    total_price = products_sum + (DELIVERY_PRICE if is_delivery and cart_items else 0)
    delivery_line = f"Доставка: {DELIVERY_PRICE} руб." if is_delivery else "Доставка: нет"
    items_text = "\n\n".join(
        format_cart_item(index, item) for index, item in enumerate(cart_items, 1)
    )
    receipt_text = (
        "🧾 Финальный чек:\n\n"
        f"{items_text}\n\n"
        f"Телефон: {phone}\n"
        f"Адрес: {address}\n"
        f"{delivery_line}\n"
        f"Итого: {total_price} руб."
    )

    dialog_manager.dialog_data["payment_total"] = total_price
    dialog_manager.dialog_data["payment_receipt"] = receipt_text
    if cart_items and not dialog_manager.dialog_data.get("order_sent_to_managers"):
        sent = await notify_managers_order_created(
            dialog_manager,
            event_from_user,
            receipt_text,
        )
        if sent:
            dialog_manager.dialog_data["order_sent_to_managers"] = True

    return {
        "receipt_text": receipt_text,
    }


async def on_increment_click(
    callback: CallbackQuery,
    widget: Select,
    dialog_manager: DialogManager,
    item_id: str,
) -> None:
    session_maker = dialog_manager.middleware_data.get("session_maker")
    if session_maker is None:
        raise RuntimeError("session_maker не найден в middleware_data")

    async with session_maker() as session:
        await increment_cart_item_quantity(session, int(item_id))

    await callback.answer("Количество увеличено")
    await dialog_manager.show()


async def on_decrement_click(
    callback: CallbackQuery,
    widget: Select,
    dialog_manager: DialogManager,
    item_id: str,
) -> None:
    session_maker = dialog_manager.middleware_data.get("session_maker")
    if session_maker is None:
        raise RuntimeError("session_maker не найден в middleware_data")

    async with session_maker() as session:
        await decrement_cart_item_quantity(session, int(item_id))

    await callback.answer("Количество уменьшено")
    await dialog_manager.show()


async def on_delete_click(
    callback: CallbackQuery,
    widget: Select,
    dialog_manager: DialogManager,
    item_id: str,
) -> None:
    session_maker = dialog_manager.middleware_data.get("session_maker")
    if session_maker is None:
        raise RuntimeError("session_maker не найден в middleware_data")

    async with session_maker() as session:
        await delete_cart_item(session, int(item_id))

    await callback.answer("Товар удален")
    await dialog_manager.show()


async def on_toggle_delivery(
    callback: CallbackQuery,
    button: Button,
    dialog_manager: DialogManager,
) -> None:
    current_value = bool(dialog_manager.dialog_data.get("is_delivery", False))
    dialog_manager.dialog_data["is_delivery"] = not current_value
    await callback.answer("Доставка включена" if not current_value else "Доставка отключена")
    await dialog_manager.show()


async def on_phone_success(
    message: Message,
    widget: ManagedTextInput,
    dialog_manager: DialogManager,
    phone: str,
) -> None:
    dialog_manager.dialog_data["phone"] = phone
    if dialog_manager.dialog_data.get("is_delivery"):
        await dialog_manager.switch_to(CartSG.enter_address)
    else:
        dialog_manager.dialog_data["address"] = "самовывоз"
        await dialog_manager.switch_to(CartSG.payment)


async def on_phone_error(
    message: Message,
    widget: ManagedTextInput,
    dialog_manager: DialogManager,
    error: ValueError,
) -> None:
    i18n = dialog_manager.middleware_data.get("i18n")
    await message.answer(i18n.error.wrong.phone())


async def on_address_input(
    message: Message,
    widget: MessageInput,
    dialog_manager: DialogManager,
) -> None:
    if not message.text:
        await message.answer("Напишите адрес доставки текстом.")
        return

    dialog_manager.dialog_data["address"] = message.text.strip()
    await dialog_manager.switch_to(CartSG.payment)


async def notify_managers_order_created(
    dialog_manager: DialogManager,
    user,
    receipt_text: str,
) -> bool:
    username = f"@{user.username}" if user.username else "не указан"
    return await send_manager_message(
        dialog_manager.event.bot,
        (
            "🧾 Покупатель оформил заказ\n\n"
            f"Покупатель: {user.full_name}\n"
            f"Username: {username}\n"
            f"Telegram ID: {user.id}\n\n"
            f"{receipt_text}"
        ),
    )


async def on_checkout(
    callback: CallbackQuery,
    button: Button,
    dialog_manager: DialogManager,
) -> None:
    await dialog_manager.switch_to(CartSG.request_phone)


async def on_back_to_start(
    callback: CallbackQuery,
    button: Button,
    dialog_manager: DialogManager,
) -> None:
    await dialog_manager.start(StartSG.start, mode=StartMode.RESET_STACK)


async def on_pay_click(
    callback: CallbackQuery,
    button: Button,
    dialog_manager: DialogManager,
) -> None:
    receipt_text = str(dialog_manager.dialog_data.get("payment_receipt", ""))
    total_price = int(dialog_manager.dialog_data.get("payment_total", 0))
    config = dialog_manager.middleware_data.get("config")
    session_maker = dialog_manager.middleware_data.get("session_maker")

    if config is None:
        await callback.answer("Конфиг не найден", show_alert=True)
        return

    if session_maker is None:
        await callback.answer("Подключение к базе не найдено", show_alert=True)
        return

    if total_price <= 0:
        await callback.answer("Корзина пуста", show_alert=True)
        return

    if not config.payment.robokassa_merchant_login or not config.payment.robokassa_password_1:
        await callback.answer("Реквизиты Робокассы не настроены", show_alert=True)
        return

    if not dialog_manager.dialog_data.get("order_sent_to_managers"):
        sent = await notify_managers_order_created(
            dialog_manager,
            callback.from_user,
            receipt_text,
        )
        if sent:
            dialog_manager.dialog_data["order_sent_to_managers"] = True

    async with session_maker() as session:
        order = await create_order(
            session,
            user_tg_id=callback.from_user.id,
            amount=total_price,
            phone=str(dialog_manager.dialog_data.get("phone", "не указан")),
            address=str(dialog_manager.dialog_data.get("address", "самовывоз")),
            receipt_text=receipt_text,
        )

    payment_url = build_payment_url(
        merchant_login=config.payment.robokassa_merchant_login,
        password_1=config.payment.robokassa_password_1,
        out_sum=order.amount,
        inv_id=order.id,
        description=f"Заказ #{order.id} москитных сеток и рулонных штор",
        is_test=config.payment.robokassa_is_test,
        payment_url=config.payment.robokassa_payment_url,
    )
    logger.info(
        "Robokassa payment URL created for order #%s in %s mode",
        order.id,
        "TEST" if config.payment.robokassa_is_test else "LIVE",
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Перейти к оплате", url=payment_url)],
        ],
    )
    await callback.message.answer(
        (
            f"Заказ #{order.id} создан.\n"
            f"Сумма к оплате: {order.amount} {config.payment.currency}.\n\n"
            "Нажмите кнопку ниже, чтобы оплатить через Робокассу."
        ),
        reply_markup=keyboard,
    )
    await callback.answer("Ссылка на оплату сформирована")


cart_dialog = Dialog(
    Window(
        Format("{cart_text}"),
        Format("\n\n💰 Итого к оплате: {total_price} руб.", when="is_not_empty"),
        Column(
            Select(
                Format("➕ {item[display_name]}"),
                id="inc_cart_item",
                item_id_getter=lambda item: item["id"],
                items="items",
                on_click=on_increment_click,
                when="is_not_empty",
            )
        ),
        Column(
            Select(
                Format("➖ {item[display_name]}"),
                id="dec_cart_item",
                item_id_getter=lambda item: item["id"],
                items="items",
                on_click=on_decrement_click,
                when="is_not_empty",
            )
        ),
        Column(
            Select(
                Format("🗑 {item[display_name]}"),
                id="delete_cart_item",
                item_id_getter=lambda item: item["id"],
                items="items",
                on_click=on_delete_click,
                when="is_not_empty",
            )
        ),
        Button(
            Format("{delivery_button_text}"),
            id="toggle_delivery",
            on_click=on_toggle_delivery,
            when="is_not_empty",
        ),
        Button(Const("💳 Оформить заказ"), id="checkout", on_click=on_checkout, when="is_not_empty"),
        Button(Const("◀️ Назад в меню"), id="cart_back_to_start", on_click=on_back_to_start),
        getter=cart_getter,
        state=CartSG.all_products,
    ),
    Window(
        Const("Введите номер телефона. Он должен начинаться с +7 или 8."),
        TextInput(
            id="phone_input",
            type_factory=parse_phone_number,
            on_success=on_phone_success,
            on_error=on_phone_error,
        ),
        Back(Const("◀️ Назад")),
        state=CartSG.request_phone,
    ),
    Window(
        Const("Напишите адрес доставки."),
        MessageInput(on_address_input, content_types=[ContentType.TEXT]),
        Back(Const("◀️ Назад")),
        state=CartSG.enter_address,
    ),
    Window(
        Format("{receipt_text}"),
        Button(Const("💳 Оплатить"), id="pay_with_robokassa", on_click=on_pay_click),
        Back(Const("◀️ Назад")),
        getter=payment_getter,
        state=CartSG.payment,
    ),
)
