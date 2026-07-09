from __future__ import annotations

from collections.abc import Sequence

from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from config_data.config import load_config
from database.requests import get_user_role
from enums.roles import UserRole


class RoleFilter(BaseFilter):
    def __init__(self, allowed_roles: Sequence[UserRole]) -> None:
        self.allowed_roles = set(allowed_roles)

    async def __call__(
        self,
        event: Message | CallbackQuery,
        session_maker: async_sessionmaker[AsyncSession] | None = None,
        **data: object,
    ) -> bool:
        user = event.from_user
        if user is None:
            return False

        config = load_config()
        if UserRole.ADMIN in self.allowed_roles and user.id in config.tg_bot.superadmin:
            return True

        session_factory = session_maker or data.get("session_maker")
        if session_factory is None:
            return False

        async with session_factory() as session:
            user_role = await get_user_role(session, user.id)

        return user_role in self.allowed_roles
