from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters.exception import ExceptionTypeFilter
from aiogram.types import ErrorEvent
from aiogram_dialog.api.exceptions import UnknownIntent


errors_router = Router()
logger = logging.getLogger(__name__)


@errors_router.errors(ExceptionTypeFilter(UnknownIntent))
async def handle_unknown_intent(event: ErrorEvent) -> bool:
    logger.info("Пользователь нажал кнопку от устаревшего dialog intent: %s", event.exception)

    update = event.update
    callback = update.callback_query
    if callback is not None:
        await callback.answer(
            "Эта кнопка уже устарела. Откройте меню заново через /start.",
            show_alert=True,
        )

    return True
