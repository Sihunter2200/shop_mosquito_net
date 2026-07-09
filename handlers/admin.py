from __future__ import annotations

import logging
from html import escape

from aiogram import Bot, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command, CommandObject
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from config_data.config import load_config
from database.models import Tariff
from enums.roles import UserRole
from filters import RoleFilter


admin_router = Router()
logger = logging.getLogger(__name__)


@admin_router.message(Command("set_price"), RoleFilter([UserRole.ADMIN]))
async def set_price_command(
    message: Message,
    command: CommandObject,
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    if not command.args:
        await message.answer("Формат: /set_price &lt;key&gt; &lt;new_price&gt;")
        return

    parts = command.args.split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Формат: /set_price &lt;key&gt; &lt;new_price&gt;")
        return

    tariff_key, raw_price = parts
    try:
        new_price = int(raw_price)
    except ValueError:
        await message.answer("Цена должна быть целым числом.")
        return

    async with session_maker() as session:
        tariff = await session.scalar(select(Tariff).where(Tariff.key == tariff_key))
        if tariff is None:
            await message.answer(
                f"Тариф с ключом <code>{escape(tariff_key)}</code> не найден."
            )
            return

        tariff.price = new_price
        await session.commit()

    await message.answer(
        f"Цена тарифа <code>{escape(tariff_key)}</code> обновлена: {new_price} руб."
    )


@admin_router.message(Command("admin_panel"), RoleFilter([UserRole.ADMIN]))
async def admin_panel_command(
    message: Message,
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        result = await session.execute(select(Tariff).order_by(Tariff.key))
        tariffs = list(result.scalars().all())

    if tariffs:
        tariff_lines = [
            f"<code>{escape(tariff.key)}</code> — {escape(tariff.name)}: {tariff.price} руб."
            for tariff in tariffs
        ]
        tariffs_text = "\n".join(tariff_lines)
    else:
        tariffs_text = "Тарифы пока не заполнены."

    await message.answer(
        "🛠 Админ-панель\n\n"
        "Изменить цену:\n"
        "/set_price &lt;ключ_тарифа&gt; &lt;новая_цена&gt;\n\n"
        "Текущие тарифы:\n"
        f"{tariffs_text}"
    )


async def set_bot_commands(bot: Bot) -> None:
    config = load_config()

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Главное меню"),
            BotCommand(command="cart", description="Моя корзина"),
        ],
        scope=BotCommandScopeDefault(),
    )

    for manager_id in config.support.manager_command_user_ids:
        try:
            await bot.set_my_commands(
                [
                    BotCommand(command="start", description="Главное меню"),
                    BotCommand(command="support_list", description="Обращения покупателей"),
                ],
                scope=BotCommandScopeChat(chat_id=manager_id),
            )
        except (TelegramBadRequest, TelegramForbiddenError) as error:
            logger.warning("Не удалось установить команды менеджеру %s: %s", manager_id, error)

    for admin_id in config.tg_bot.superadmin:
        try:
            await bot.set_my_commands(
                [
                    BotCommand(command="start", description="Главное меню"),
                    BotCommand(command="set_price", description="Изменить цену тарифа"),
                    BotCommand(command="admin_panel", description="Админ-панель"),
                ],
                scope=BotCommandScopeChat(chat_id=admin_id),
            )
        except (TelegramBadRequest, TelegramForbiddenError) as error:
            logger.warning("Не удалось установить команды администратору %s: %s", admin_id, error)
