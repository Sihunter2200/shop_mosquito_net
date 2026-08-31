from aiogram_dialog import DialogManager
from aiogram_dialog.api.entities import MediaAttachment
from aiogram.types import User
from aiogram import html
from fluentogram import TranslatorRunner
from aiogram.enums import ContentType
from sqlalchemy import select

from database.db import async_session
from database import requests
from database.models import CartItem


MOSQUITO_CANVAS_IMAGE = "assets/images/mosquito_mesh_types.jpg"
START_IMAGE = "assets/images/start_measurement_installation.png"
ROLLER_BLIND_INSTRUCTION_IMAGE = "assets/images/roller_blind_instruction_with_measurement.jpg"
ROLLER_FITTINGS_IMAGE = "assets/images/roller_fittings_uni_reference.jpg"
ROLLER_FABRICS_IMAGE = "assets/images/roller_fabrics_collage.jpg"


def _price_text(price: int | None) -> str:
    return f"{price} ₽/м²" if price is not None else "цена уточняется"


async def get_hello_selection(dialog_manager: DialogManager,
                            i18n: TranslatorRunner,
                            event_from_user: User,
                            **kwargs) -> dict[str, str]:
    username = html.quote(event_from_user.username or event_from_user.full_name)
    return {
        'start_user': i18n.start.user(username=username),
        'media': MediaAttachment(ContentType.PHOTO, path=START_IMAGE),
    }


async def instr_mosquito(dialog_manager: DialogManager,
                        i18n: TranslatorRunner,
                        **kwargs):
    return {'instruction_mosquito': i18n.instruction.mosquito(),
            'next_mosquito': i18n.next.mosquito()}


async def mosquito_type_choice_getter(dialog_manager: DialogManager,
                                    i18n: TranslatorRunner,
                                    **kwargs):
    async with async_session() as session:
        classic_price = await requests.get_canvas_price_from_db(session, "classic_m")
        anticat_price = await requests.get_canvas_price_from_db(session, "anticat_m")
        antidust_price = await requests.get_canvas_price_from_db(session, "antidust_m")

    mosquito_type_choice = (
        "🦟 Москитная сетка системы «Крыло»\n\n"
        "Расчет идет от 1 м²\n"
        "Доставка стоит 1500 рублей\n\n"
        "🛠 Выберите тип полотна:\n"
        f"🔹 Классика — {_price_text(classic_price)}\n"
        f"🔹 Антикошка — {_price_text(anticat_price)}\n"
        f"🔹 Антипыль — {_price_text(antidust_price)}"
    )

    return {
        'mosquito_type_choice': mosquito_type_choice,
        'classic_m': f"{i18n.classic()} — {_price_text(classic_price)}",
        'anticat_m': f"{i18n.anticat()} — {_price_text(anticat_price)}",
        'antidust_m': f"{i18n.antidust()} — {_price_text(antidust_price)}",
        'media': MediaAttachment(ContentType.PHOTO, path=MOSQUITO_CANVAS_IMAGE),
    }


async def instr_roller_blind(dialog_manager: DialogManager,
                            i18n: TranslatorRunner,
                            **kwargs):
    async with async_session() as session:
        light_price = await requests.get_roller_blind_price_from_db(session, "light_b")
        blackout_price = await requests.get_roller_blind_price_from_db(session, "blackout_b")

    instruction_roller_blind = (
        "Измерьте ширину и высоту по стыку штапика с рамой\n\n"
        "📜 Рулонная штора системы «Уни-2»\n\n"
        "Расчет идет от 1 м²\n"
        "Доставка стоит 1500 рублей\n\n"
        "Стоимость тканей:\n"
        f"🔹 50% светопропускание — {_price_text(light_price)}\n"
        f"🔹 Блэкаут — {_price_text(blackout_price)}\n\n"
        "🛠 Сначала выберите цвет фурнитуры, затем категорию ткани."
    )

    return {
        'instruction_roller_blind': instruction_roller_blind,
        'continue_roller_blind': i18n.next.roller.blind(),
        'media': MediaAttachment(ContentType.PHOTO, path=ROLLER_BLIND_INSTRUCTION_IMAGE),
    }


async def color_choice_getter(dialog_manager: DialogManager,
                            i18n: TranslatorRunner,
                            **kwargs):
    return {'choise_color_m': i18n.choise.color.m(),
            'first_color': i18n.first.color(),
            'second_color': i18n.second.color(),
            'third_color': i18n.third.color()}


async def roller_fittings_getter(dialog_manager: DialogManager,
                                i18n: TranslatorRunner,
                                **kwargs):
    return {'choice_fittings_b': i18n.choice.fittings.b(),
            'fittings_white': i18n.fittings.white(),
            'fittings_brown': i18n.fittings.brown(),
            'fittings_anthracite': i18n.fittings.anthracite(),
            'media': MediaAttachment(ContentType.PHOTO, path=ROLLER_FITTINGS_IMAGE)}


async def roller_chain_side_getter(dialog_manager: DialogManager,
                                i18n: TranslatorRunner,
                                **kwargs):
    return {'choice_chain_side_b': i18n.choice.chain.side.b(),
            'chain_left': i18n.chain.left(),
            'chain_right': i18n.chain.right()}


async def roller_fabric_getter(dialog_manager: DialogManager,
                            i18n: TranslatorRunner,
                            **kwargs):
    return {'choice_fabric_b': i18n.choice.fabric.b(),
            'fabric_white_50': i18n.fabric.white.percent(),
            'fabric_beige_50': i18n.fabric.beige.percent(),
            'fabric_brown_50': i18n.fabric.brown.percent(),
            'fabric_white_blackout': i18n.fabric.white.blackout(),
            'fabric_beige_blackout': i18n.fabric.beige.blackout(),
            'fabric_brown_blackout': i18n.fabric.brown.blackout(),
            'media': MediaAttachment(ContentType.PHOTO, path=ROLLER_FABRICS_IMAGE)}


async def enter_width_length(dialog_manager: DialogManager,
                            i18n: TranslatorRunner,
                            **kwargs):
    return {'enter_width_length': i18n.enter.width.length()}


async def enter_roller_width_length(dialog_manager: DialogManager,
                                    i18n: TranslatorRunner,
                                    **kwargs):
    return {'enter_width_length_roller_blind': i18n.enter.width.length.roller.blind()}


async def get_cart_and_cost(dialog_manager: DialogManager, i18n: TranslatorRunner, **kwargs):
    # 1. Достаем сохраненные размеры (они у нас в см)
    width_cm = dialog_manager.dialog_data.get('width_m', 0)
    height_cm = dialog_manager.dialog_data.get('height_m', 0)
    canvas_type = dialog_manager.dialog_data.get('canvas_type') # 'classic', 'anticat' etc.

    # 2. Переводим в метры и считаем реальную площадь
    width_m = width_cm / 100
    height_m = height_cm / 100
    real_area = width_m * height_m

    # 3. Применяем правило минимальной площади (минимум 1 кв.м.)
    calculated_area = max(real_area, 1.0)

    # 4. Берем цену за кв.м.

    async with async_session() as session:
        price_per_meter = await requests.get_canvas_price_from_db(session, canvas_type)

    # 5. Считаем итоговую стоимость изделия
    product_cost = int(calculated_area * price_per_meter)

    # Сохраняем стоимость в dialog_data, чтобы потом использовать при оформлении заказа
    dialog_manager.dialog_data['total_cost'] = product_cost
    dialog_manager.dialog_data['calculated_area'] = calculated_area

    rounded_area = round(real_area, 2)
    rounded_cost = int(product_cost)

    return {
        "width": width_cm,
        "height": height_cm,
        "area": rounded_area,
        "total_cost": rounded_cost,
        'total_cost_text': i18n.total.cost.text(
            width_cm=width_cm,
            height_cm=height_cm,
            area=rounded_area,
            total_cost=rounded_cost),
        'add_to_cart': i18n.add.to.cart(),
        'go_to_cart': i18n.go.to.cart(),
        'item_added': bool(dialog_manager.dialog_data.get('item_added')),
        'item_not_added': not bool(dialog_manager.dialog_data.get('item_added')),
    }


async def get_roller_blind_cart_and_cost(dialog_manager: DialogManager, i18n: TranslatorRunner, **kwargs):
    width_cm = int(dialog_manager.dialog_data.get('width_b', 0))
    height_cm = int(dialog_manager.dialog_data.get('height_b', 0))
    fabric_type = dialog_manager.dialog_data.get('fabric_type')
    fittings_type = dialog_manager.dialog_data.get('fittings_type')
    chain_side = dialog_manager.dialog_data.get('chain_side', 'chain_left')
    chain_side_text = 'Слева' if chain_side == 'chain_left' else 'Справа'
    tariff_key = f'{fabric_type}_{fittings_type}'

    width_m = width_cm / 100
    height_m = height_cm / 100
    real_area = width_m * height_m
    calculated_area = max(real_area, 1.0)

    async with async_session() as session:
        price_per_meter = await requests.get_roller_blind_price_from_db(session, tariff_key)

    if price_per_meter is None:
        raise ValueError(f"Тариф для рулонной шторы не найден: {tariff_key}")

    product_cost = calculated_area * price_per_meter

    area_text = f'{calculated_area:.2f}'
    rounded_cost = int(round(product_cost))

    dialog_manager.dialog_data['total_cost'] = rounded_cost
    dialog_manager.dialog_data['calculated_area'] = area_text
    dialog_manager.dialog_data['tariff_key'] = tariff_key

    return {
        "width": width_cm,
        "height": height_cm,
        "area": area_text,
        "total_cost": rounded_cost,
        'total_cost_roller_blind_text': i18n.total.cost.roller.blind.text(
            width_cm=width_cm,
            height_cm=height_cm,
            area=area_text,
            total_cost=rounded_cost,
            chain_side=chain_side_text),
        'add_to_cart': i18n.add.to.cart(),
        'go_to_cart': i18n.go.to.cart(),
        'item_added': bool(dialog_manager.dialog_data.get('item_added')),
        'item_not_added': not bool(dialog_manager.dialog_data.get('item_added')),
    }


async def about_us_getter(dialog_manager: DialogManager, i18n: TranslatorRunner, **kwargs):
    return {'about_shop': i18n.about.shop(),
            'back': i18n.back()}


async def cart_getter(dialog_manager: DialogManager, **kwargs):
    # Достаем сессию БД из middleware (обычная практика для aiogram)
    session = dialog_manager.middleware_data.get("session")
    user_id = dialog_manager.event.from_user.id

    # 1. Получаем все товары этого юзера из базы
    stmt = select(CartItem).where(CartItem.user_tg_id == user_id).order_by(CartItem.id)
    result = await session.execute(stmt)
    cart_items = result.scalars().all()

    # 2. Формируем текст корзины и считаем итоговую стоимость
    total_price = 0
    text_lines = []
    items_for_buttons = []

    for idx, item in enumerate(cart_items, 1):
        item_total = item.price * item.quantity
        total_price += item_total

        # Строка для текстового описания корзины
        text_lines.append(
            f"{idx}. {item.item_type} ({item.color}) — {item.width}x{item.height}\n"
            f"   {item.quantity} шт. x {item.price}₽ = {item_total}₽"
        )

        # Данные, которые мы скормим кнопкам "+"
        items_for_buttons.append({
            "id": str(item.id), # aiogram_dialog любит строковые ID для callback_data
            "display_name": f"{item.item_type} ({item.color})",
            "quantity": item.quantity
        })

    # Если корзина пустая — выводим одно, если есть товары — другое
    if text_lines:
        cart_text = "🛒 **Ваша корзина:**\n\n" + "\n\n".join(text_lines)
    else:
        cart_text = "🛒 Ваша корзина пока пуста."

    return {
        "cart_text": cart_text,
        "total_price": total_price,
        "items": items_for_buttons,
        "is_not_empty": len(items_for_buttons) > 0 # Флаг для скрытия кнопок оформления
    }
