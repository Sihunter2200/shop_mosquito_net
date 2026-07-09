from aiogram import Router, F
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram_dialog import DialogManager, StartMode
from dialogs import states
from aiogram_dialog.widgets.input import MessageInput
import logging
from fluentogram import TranslatorRunner
from aiogram_dialog.widgets.kbd import Button
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from database.requests import add_user
from enums.roles import UserRole


logger = logging.getLogger(__name__)

user_router = Router()


@user_router.message(CommandStart())
async def start_command(message: Message,
                        dialog_manager: DialogManager,
                        session_maker: async_sessionmaker[AsyncSession]):
    logger.info('Запуск хэндлера команды start')

    async with session_maker() as session:
        await add_user(
            session=session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
        )

    await dialog_manager.start(state=states.StartSG.start, mode=StartMode.RESET_STACK)


@user_router.message(Command("cart"))
async def cart_command(message: Message, dialog_manager: DialogManager) -> None:
    await dialog_manager.start(state=states.CartSG.all_products, mode=StartMode.RESET_STACK)


#@user_router.callback_query(F.data == 'mosq_setka')
#async def mosquito_setka(callback_query: CallbackQuery,
#                        dialog_manager: DialogManager):
#    await callback_query.answer()
#
#    await dialog_manager.start(state=states.Mosquito_netSG.canvas_choice)
