from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation
from html import escape
from typing import Any

from aiohttp import web
from aiogram import Bot, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from config_data.config import Config
from database.requests import get_order_by_id, mark_order_paid
from services.managers import send_manager_message
from utils.robokassa import verify_result_signature


logger = logging.getLogger(__name__)
payments_router = Router()


def _as_dict(data: Any) -> dict[str, str]:
    return {str(key): str(value) for key, value in data.items()}


async def _request_params(request: web.Request) -> dict[str, str]:
    if request.method == "POST":
        return _as_dict(await request.post())
    return _as_dict(request.query)


def _get_param(params: dict[str, str], name: str) -> str | None:
    for key, value in params.items():
        if key.lower() == name.lower():
            return value
    return None


def _shp_params(params: dict[str, str]) -> dict[str, str]:
    return {
        key: value
        for key, value in params.items()
        if key.lower().startswith("shp_")
    }


def _amounts_match(order_amount: int, robokassa_sum: str) -> bool:
    try:
        received = Decimal(robokassa_sum).quantize(Decimal("0.01"))
    except InvalidOperation:
        return False

    expected = Decimal(order_amount).quantize(Decimal("0.01"))
    return received == expected


async def robokassa_result(request: web.Request) -> web.Response:
    params = await _request_params(request)
    out_sum = _get_param(params, "OutSum")
    inv_id_raw = _get_param(params, "InvId")
    signature = _get_param(params, "SignatureValue")

    if not out_sum or not inv_id_raw or not signature:
        return web.Response(text="missing required payment params", status=400)

    try:
        inv_id = int(inv_id_raw)
    except ValueError:
        return web.Response(text="invalid InvId", status=400)

    config: Config = request.app["config"]
    if not config.payment.robokassa_password_2:
        logger.error("ROBOKASSA_PASSWORD_2 is not configured")
        return web.Response(text="payment verification is not configured", status=500)

    if not verify_result_signature(
        out_sum=out_sum,
        inv_id=inv_id,
        received_signature=signature,
        password_2=config.payment.robokassa_password_2,
        shp_params=_shp_params(params),
    ):
        logger.warning("Invalid Robokassa signature for order %s", inv_id)
        return web.Response(text="invalid signature", status=400)

    bot: Bot = request.app["bot"]
    session_maker: async_sessionmaker[AsyncSession] = request.app["session_maker"]

    async with session_maker() as session:
        order = await get_order_by_id(session, inv_id)
        if order is None:
            return web.Response(text="order not found", status=404)

        if not _amounts_match(order.amount, out_sum):
            logger.warning(
                "Robokassa amount mismatch for order %s: expected %s, received %s",
                inv_id,
                order.amount,
                out_sum,
            )
            return web.Response(text="amount mismatch", status=400)

        if order.status != "paid":
            await mark_order_paid(session, order=order, robokassa_out_sum=out_sum)
            await _notify_paid_order(bot, order_id=order.id, order=order)

    return web.Response(text=f"OK{inv_id}", content_type="text/plain")


async def robokassa_success(request: web.Request) -> web.Response:
    params = await _request_params(request)
    inv_id = escape(_get_param(params, "InvId") or "")
    return web.Response(
        text=(
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>Оплата прошла</title></head><body>"
            f"<h1>Оплата прошла успешно</h1><p>Заказ {inv_id} передан менеджеру.</p>"
            "<p>Можно вернуться в Telegram-бот.</p>"
            "</body></html>"
        ),
        content_type="text/html",
    )


async def robokassa_fail(request: web.Request) -> web.Response:
    params = await _request_params(request)
    inv_id = escape(_get_param(params, "InvId") or "")
    return web.Response(
        text=(
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>Оплата не завершена</title></head><body>"
            f"<h1>Оплата не завершена</h1><p>Заказ {inv_id} не был оплачен.</p>"
            "<p>Вернитесь в Telegram-бот, чтобы попробовать снова.</p>"
            "</body></html>"
        ),
        content_type="text/html",
    )


async def _notify_paid_order(bot: Bot, *, order_id: int, order: Any) -> None:
    await send_manager_message(
        bot,
        (
            "✅ Оплачен новый заказ\n\n"
            f"Номер заказа: {order_id}\n"
            f"Telegram ID: {order.user_tg_id}\n"
            f"Сумма: {order.amount} руб.\n\n"
            f"{order.receipt_text}"
        ),
    )

    try:
        await bot.send_message(
            order.user_tg_id,
            (
                "Спасибо! Оплата прошла успешно.\n"
                f"Заказ #{order_id} передан менеджеру."
            ),
        )
    except (TelegramBadRequest, TelegramForbiddenError) as error:
        logger.warning(
            "Не удалось отправить покупателю подтверждение оплаты order_id=%s: %s",
            order_id,
            error,
        )


def create_robokassa_web_app(
    *,
    bot: Bot,
    config: Config,
    session_maker: async_sessionmaker[AsyncSession],
) -> web.Application:
    app = web.Application()
    app["bot"] = bot
    app["config"] = config
    app["session_maker"] = session_maker
    app.router.add_route("*", "/robokassa/result", robokassa_result)
    app.router.add_route("*", "/robokassa/success", robokassa_success)
    app.router.add_route("*", "/robokassa/fail", robokassa_fail)
    return app
