import logging
import asyncio

from aiogram import Dispatcher, Bot
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram_dialog import setup_dialogs
from fluentogram import TranslatorHub
from aiogram.client.session.aiohttp import AiohttpSession
from aiohttp import web


from config_data.config import Config, load_config
from dialogs import dialog
from dialogs.cart import cart_dialog
from handlers.admin import admin_router, set_bot_commands
from handlers.errors import errors_router
from handlers.payments import create_robokassa_web_app, payments_router
from handlers.support import support_router
from handlers.user_handlers import user_router
from i18n.translator_hub import create_translator_hub
from middlewares.i18n import TranslatorRunnerMiddleware

from database.db import async_session
from database.seed import seed_initial_tariffs

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] #%(levelname)-8s %(filename)s:'
                                                '%(lineno)d - %(name)s - %(message)s')

logger = logging.getLogger(__name__)

async def main():
    logger.info('Бот запускается')

    config: Config = load_config()
    logger.info(
        "Robokassa mode: %s",
        "TEST" if config.payment.robokassa_is_test else "LIVE",
    )

    session = (
        AiohttpSession(proxy=config.network.proxy_url)
        if config.network.proxy_url
        else AiohttpSession()
    )

    bot = Bot(
        token=config.tg_bot.token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    translator_hub: TranslatorHub = create_translator_hub()

    # Подключаем роутеры
    dp.include_router(user_router)
    dp.include_router(admin_router)
    dp.include_router(support_router)
    dp.include_router(payments_router)
    dp.include_router(errors_router)
    dp.include_routers(dialog.start_dialog, dialog.mosquito_dialog, dialog.roller_blind_dialog, dialog.about_us, cart_dialog)

    dp.update.middleware(TranslatorRunnerMiddleware())

    # Важно: setup_dialogs всегда в конце, после регистрации всех роутеров
    setup_dialogs(dp)

    # Наполняем базу данных базовыми товарами перед тем, как бот начнет принимать сообщения
    logger.info('Проверка и наполнение базы данных тарифов...')
    async with async_session() as session:
        await seed_initial_tariffs(session)

    await set_bot_commands(bot)

    robokassa_app = create_robokassa_web_app(
        bot=bot,
        config=config,
        session_maker=async_session,
    )
    robokassa_runner = web.AppRunner(robokassa_app)
    await robokassa_runner.setup()
    robokassa_site = web.TCPSite(
        robokassa_runner,
        host=config.web.host,
        port=config.web.port,
    )
    await robokassa_site.start()
    logger.info(
        "HTTP endpoints Робокассы запущены на %s:%s",
        config.web.host,
        config.web.port,
    )

    try:
        # ИСПРАВЛЕНО: Передаем фабрику сессий БД (session_maker), чтобы ловить её в хэндлерах
        await dp.start_polling(
            bot,
            config=config,
            _translator_hub=translator_hub,
            session_maker=async_session
        )
    finally:
        await robokassa_runner.cleanup()

if __name__ == '__main__':
    asyncio.run(main())
