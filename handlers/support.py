from __future__ import annotations

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config_data.config import load_config
from dialogs.states import StartSG, SupportSG
from services.managers import (
    forward_to_managers,
    get_support_reply_target,
    has_manager_targets,
    register_support_reply_target,
    send_manager_messages,
)


support_router = Router()


def exit_support_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Выйти из чата", callback_data="support:exit")]
        ]
    )


def is_manager_support_reply(message: Message) -> bool:
    if message.from_user is None or message.reply_to_message is None:
        return False

    config = load_config()
    if message.from_user.id not in config.support.manager_chat_ids:
        return False

    return (
        get_support_reply_target(
            manager_chat_id=message.chat.id,
            manager_message_id=message.reply_to_message.message_id,
        )
        is not None
    )


@support_router.message(is_manager_support_reply)
async def forward_manager_reply_to_user(message: Message) -> None:
    if message.reply_to_message is None:
        return

    user_tg_id = get_support_reply_target(
        manager_chat_id=message.chat.id,
        manager_message_id=message.reply_to_message.message_id,
    )
    if user_tg_id is None:
        await message.answer("Не удалось определить покупателя для ответа.")
        return

    try:
        await message.copy_to(chat_id=user_tg_id)
    except (TelegramBadRequest, TelegramForbiddenError):
        await message.answer("Не удалось отправить ответ покупателю.")
        return

    await message.answer("Ответ отправлен покупателю.")


@support_router.message(SupportSG.chatting)
async def forward_user_message_to_managers(message: Message) -> None:
    if not has_manager_targets():
        await message.answer("Чат менеджеров пока не настроен.")
        return

    user = message.from_user
    user_label = "неизвестный пользователь"
    if user is not None:
        username = f"@{user.username}" if user.username else "без username"
        user_label = f"{user.full_name} ({username}, id: {user.id})"

    sent_messages = await send_manager_messages(
        message.bot,
        f"Новое сообщение в поддержку от {user_label}",
    )
    sent = bool(sent_messages)

    if user is not None:
        for manager_message in sent_messages:
            register_support_reply_target(
                manager_chat_id=manager_message.chat.id,
                manager_message_id=manager_message.message_id,
                user_tg_id=user.id,
            )

    forwarded = await forward_to_managers(
        message,
        user_tg_id=user.id if user is not None else None,
    )

    if not sent or not forwarded:
        await message.answer(
            "Сообщение принято, но чат менеджеров сейчас недоступен. "
            "Проверьте MANAGER_CHAT_IDS: менеджеры должны сначала запустить бота."
        )


@support_router.callback_query(SupportSG.chatting, F.data == "support:exit")
async def exit_support_chat(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(StartSG.start)
    await callback.message.answer("Вы вышли из режима общения с менеджером.")
    await callback.answer()
