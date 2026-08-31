from aiogram_dialog import DialogManager
from aiogram.types import FSInputFile, InputMediaPhoto, Message, CallbackQuery
from aiogram_dialog.widgets.input import ManagedTextInput
from aiogram_dialog.widgets.kbd import Button

from dialogs import states

from enums.products import ProductType

from config_data.config import load_config
from database import requests
from handlers.support import exit_support_keyboard
from services.managers import send_manager_message

ROLLER_FABRIC_IMAGES = [
    ("Белый 50%", "assets/images/fabric_white_50.png"),
    ("Бежевый 50%", "assets/images/fabric_beige_50.png"),
    ("Коричневый 50%", "assets/images/fabric_brown_50.png"),
    ("Белый блекаут", "assets/images/fabric_white_blackout.png"),
    ("Бежевый блекаут", "assets/images/fabric_beige_blackout.png"),
    ("Коричневый блекаут", "assets/images/fabric_brown_blackout.png"),
]


async def grid_selection(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    await dialog_manager.start(states.Mosquito_netSG.instruction)


async def selection_curtains(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    await dialog_manager.start(states.Roller_blindSG.instr_selection)


async def my_cart(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    await dialog_manager.start(states.CartSG.all_products)


async def commun_operator(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    user = callback.from_user
    username = f"@{user.username}" if user.username else "без username"
    config = load_config()
    admin_username = config.support.admin_contact_username
    admin_contact_text = "Контакт главного администратора пока не настроен."
    if config.support.admin_contact_id is not None:
        admin_link_text = admin_username or "главному администратору"
        admin_contact_text = (
            "Связаться с главным администратором можно здесь: "
            f'<a href="tg://user?id={config.support.admin_contact_id}">{admin_link_text}</a>'
        )
    elif admin_username:
        clean_username = admin_username.removeprefix("@")
        admin_contact_text = (
            "Связаться с главным администратором можно здесь: "
            f'<a href="https://t.me/{clean_username}">{admin_username}</a>'
        )

    await callback.message.answer(admin_contact_text)

    await send_manager_message(
        callback.bot,
            (
                "Покупатель запросил помощь менеджера\n\n"
                f"Имя: {user.full_name}\n"
                f"Username: {username}\n"
                f"Telegram ID: {user.id}"
            ),
    )

    await callback.message.answer(
        "⚠️ Вы переходите в режим общения с менеджером. "
        "Все ваши последующие сообщения будут пересланы. "
        "Для завершения нажмите кнопку в меню.",
        reply_markup=exit_support_keyboard(),
    )

    state = dialog_manager.middleware_data.get("state")
    if state is not None:
        await dialog_manager.done()
        await state.set_state(states.SupportSG.chatting)


async def about_us(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    await dialog_manager.start(states.InformationSG.about_shop)


async def select_canvas(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    canvas_type = button.widget_id

    dialog_manager.dialog_data['item_added'] = False
    dialog_manager.dialog_data['canvas_type'] = canvas_type

    await dialog_manager.switch_to(state=states.Mosquito_netSG.color_choice)


async def go_to_mosquito_canvas_choice(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    dialog_manager.dialog_data['item_added'] = False
    await dialog_manager.switch_to(state=states.Mosquito_netSG.canvas_choice)


async def select_color(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    color_type = button.widget_id

    dialog_manager.dialog_data['color_type'] = color_type

    await dialog_manager.switch_to(state=states.Mosquito_netSG.enter_dimensions)


async def go_to_roller_fittings(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    dialog_manager.dialog_data['item_added'] = False
    await dialog_manager.switch_to(state=states.Roller_blindSG.select_fittings)


async def select_roller_fittings(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    fittings_type = button.widget_id

    dialog_manager.dialog_data['fittings_type'] = fittings_type

    await dialog_manager.switch_to(state=states.Roller_blindSG.select_chain_side)


async def select_chain_side(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    chain_side = button.widget_id

    dialog_manager.dialog_data['chain_side'] = chain_side

    await callback.answer()

    media = [
        InputMediaPhoto(
            media=FSInputFile(path),
            caption="Образцы тканей для рулонных штор" if index == 0 else None,
        )
        for index, (_, path) in enumerate(ROLLER_FABRIC_IMAGES)
    ]
    await callback.bot.send_media_group(chat_id=callback.from_user.id, media=media)

    await dialog_manager.switch_to(state=states.Roller_blindSG.fabric_choice)


async def select_roller_fabric(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    fabric_type = button.widget_id

    dialog_manager.dialog_data['fabric_type'] = fabric_type

    await dialog_manager.switch_to(state=states.Roller_blindSG.enter_dimensions)


async def on_dimensions_success(message: Message, widget: ManagedTextInput, dialog_manager: DialogManager, value: tuple[float, float]):
    width, height = value

    dialog_manager.dialog_data['width_m'] = width
    dialog_manager.dialog_data['height_m'] = height

    i18n = dialog_manager.middleware_data.get('i18n')

    await message.answer(i18n.size.mesh())

    await dialog_manager.switch_to(state=states.Mosquito_netSG.total_cost_cart)


async def on_dimensions_error(message: Message, widget: ManagedTextInput, dialog_manager: DialogManager, error: ValueError):
    # Достаем i18n для вывода ошибки
    i18n = dialog_manager.middleware_data.get("i18n")

    # Отправляем пользователю предупреждение из локализации
    await message.answer(i18n.error.wrong.size())


async def on_roller_dimensions_success(message: Message, widget: ManagedTextInput, dialog_manager: DialogManager, value: tuple[float, float]):
    width_mm, height_mm = value

    dialog_manager.dialog_data['width_b'] = int(round(width_mm / 10))
    dialog_manager.dialog_data['height_b'] = int(round(height_mm / 10))

    i18n = dialog_manager.middleware_data.get('i18n')

    await message.answer(i18n.size.roller.blind())

    await dialog_manager.switch_to(state=states.Roller_blindSG.total_cost_cart)


async def on_roller_dimensions_error(message: Message, widget: ManagedTextInput, dialog_manager: DialogManager, error: ValueError):
    i18n = dialog_manager.middleware_data.get("i18n")

    await message.answer(i18n.error.wrong.size.roller.blind())


async def add_tovar_to_cart(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    # 1. Извлекаем данные, которые пользователь выбрал/ввел на прошлых шагах
    canvas_type = dialog_manager.dialog_data.get("canvas_type")  # Например: 'classic', 'anticat'
    color = dialog_manager.dialog_data.get("color_type", "white")

    # Извлекаем числа и приводим к int, так как в твоей БД это Integer
    width = int(round(dialog_manager.dialog_data.get("width_m", 0)))
    height = int(round(dialog_manager.dialog_data.get("height_m", 0)))

    # Округляем итоговую стоимость до целых рублей для записи в БД
    total_cost = int(round(dialog_manager.dialog_data.get("total_cost", 0)))

    # 2. Получаем фабрику сессий, переданную при старте бота в main.py
    session_maker = dialog_manager.middleware_data.get("session_maker")
    if not session_maker:
        raise ValueError("session_maker не найден в middleware_data!")

    # 3. Записываем товар в базу данных под текущим пользователем
    async with session_maker() as session:
        await requests.add_tovar_to_cart(
            session=session,
            user_tg_id=callback.from_user.id,
            product_type=ProductType.MOSQUITO_NET,
            item_type=canvas_type,
            color=color,
            width=width,
            height=height,
            price=total_cost,
            quantity=1,
        )

    dialog_manager.dialog_data["item_added"] = True

    # Отправляем alert (всплывающее окошко сверху)
    await callback.answer(
        "🛍 Товар успешно добавлен в корзину!",
        show_alert=False
    )
    await dialog_manager.switch_to(state=states.Mosquito_netSG.total_cost_cart)


async def add_roller_blind_to_cart(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    fabric_type = dialog_manager.dialog_data.get("fabric_type")
    fittings_type = dialog_manager.dialog_data.get("fittings_type")
    chain_side = dialog_manager.dialog_data.get("chain_side", "chain_left")
    color_with_chain_side = f"{fittings_type}|{chain_side}"

    width = int(dialog_manager.dialog_data.get("width_b", 0))
    height = int(dialog_manager.dialog_data.get("height_b", 0))
    total_cost = int(round(dialog_manager.dialog_data.get("total_cost", 0)))

    session_maker = dialog_manager.middleware_data.get("session_maker")
    if not session_maker:
        raise ValueError("session_maker не найден в middleware_data!")

    async with session_maker() as session:
        await requests.add_tovar_to_cart(
            session=session,
            user_tg_id=callback.from_user.id,
            product_type=ProductType.ROLLER_BLIND,
            item_type=fabric_type,
            color=color_with_chain_side,
            width=width,
            height=height,
            price=total_cost,
            quantity=1,
        )

    dialog_manager.dialog_data["item_added"] = True

    await callback.answer(
        "🛍 Рулонная штора успешно добавлена в корзину!",
        show_alert=False
    )
    await dialog_manager.switch_to(state=states.Roller_blindSG.total_cost_cart)


async def go_to_cart(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    await dialog_manager.start(states.CartSG.all_products)


async def back_to_start(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    await dialog_manager.start(state=states.StartSG.start)
