from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import Message

from config_data.config import load_config


logger = logging.getLogger(__name__)
SUPPORT_REPLY_TARGETS: dict[tuple[int, int], int] = {}


def _manager_targets() -> list[int]:
    config = load_config()
    targets: list[int] = []
    for target in config.support.manager_chat_ids:
        if target not in targets:
            targets.append(target)
    return targets


def has_manager_targets() -> bool:
    return bool(_manager_targets())


def register_support_reply_target(
    manager_chat_id: int,
    manager_message_id: int,
    user_tg_id: int,
) -> None:
    SUPPORT_REPLY_TARGETS[(manager_chat_id, manager_message_id)] = user_tg_id


def get_support_reply_target(
    manager_chat_id: int,
    manager_message_id: int,
) -> int | None:
    return SUPPORT_REPLY_TARGETS.get((manager_chat_id, manager_message_id))


async def send_manager_messages(bot: Bot, text: str) -> list[Message]:
    targets = _manager_targets()
    if not targets:
        return []

    messages: list[Message] = []
    for target in targets:
        try:
            manager_message = await bot.send_message(target, text)
        except (TelegramBadRequest, TelegramForbiddenError) as error:
            logger.warning(
                "Не удалось отправить сообщение менеджерам в chat_id=%s: %s",
                target,
                error,
            )
            continue

        messages.append(manager_message)

    return messages


async def send_manager_message(bot: Bot, text: str) -> bool:
    return bool(await send_manager_messages(bot, text))


async def forward_to_managers(message: Message, user_tg_id: int | None = None) -> bool:
    targets = _manager_targets()
    if not targets:
        return False

    sent = False
    for target in targets:
        try:
            forwarded_message = await message.forward(target)
        except (TelegramBadRequest, TelegramForbiddenError) as error:
            logger.warning(
                "Не удалось переслать сообщение менеджерам в chat_id=%s: %s",
                target,
                error,
            )
            continue

        sent = True
        if user_tg_id is not None:
            register_support_reply_target(
                manager_chat_id=forwarded_message.chat.id,
                manager_message_id=forwarded_message.message_id,
                user_tg_id=user_tg_id,
            )

    return sent
