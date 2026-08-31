from __future__ import annotations

import logging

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
from database import requests


admin_router = Router()
logger = logging.getLogger(__name__)


@admin_router.message(Command("set_price"), RoleFilter([UserRole.ADMIN]))
async def set_price_command(
    message: Message,
    command: CommandObject,
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    if not command.args:
        await message.answer("Формат: /set_price [key] [new_price]")
        return

    parts = command.args.split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Формат: /set_price [key] [new_price]")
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
            await message.answer(f"Тариф с ключом `{tariff_key}` не найден.")
            return

        tariff.price = new_price
        await session.commit()

    await message.answer(f"Цена тарифа `{tariff_key}` обновлена: {new_price} руб.")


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
            f"{tariff.key} — {tariff.name}: {tariff.price} руб."
            for tariff in tariffs
        ]
        tariffs_text = "\n".join(tariff_lines)
    else:
        tariffs_text = "Тарифы пока не заполнены."

    await message.answer(
        "🛠 Админ-панель\n\n"
        "Изменить цену:\n"
        "/set_price [ключ_тарифа] [новая_цена]\n\n"
        "Текущие тарифы:\n"
        f"{tariffs_text}"
    )


@admin_router.message(Command('stats'), RoleFilter([UserRole.ADMIN]))
async def stats_command(message: Message, session_maker: async_sessionmaker[AsyncSession]):
    async with session_maker() as session:
        total_count = await requests.get_count_users(session=session)
        today_count = await requests.get_users_today(session=session)
        week_count = await requests.get_users_week(session=session)
        pay_all_time, pay_week, pay_today = await requests.get_count_paying_users(session=session)

    await message.answer(f'Всего пользователей в базе данных: {total_count}\n'
                        f'Новых пользователей за сегодня: {today_count}\n'
                        f'Новых пользователей за неделю: {week_count}\n'
                        f'Пользователи, оплатившие покупку за всё время: {pay_all_time}\n'
                        f'Пользователи, оплатившие покупку в течение недели: {pay_week}\n'
                        f'Пользователи, оплатившие покупку в течение дня: {pay_today}\n')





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
                    BotCommand(command='stats', description='Вывод статистика о кол-во пользоватей')
                ],
                scope=BotCommandScopeChat(chat_id=admin_id),
            )
        except (TelegramBadRequest, TelegramForbiddenError) as error:
            logger.warning("Не удалось установить команды администратору %s: %s", admin_id, error)
