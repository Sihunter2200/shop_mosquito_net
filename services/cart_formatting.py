from __future__ import annotations

from database.models import CartItem


PRODUCT_TYPE_NAMES = {
    "mosquito_net": "Москитная сетка",
    "roller_blind": "Рулонная штора",
}

ITEM_TYPE_NAMES = {
    "classic_m": "Классика",
    "anticat_m": "Антикошка",
    "antidust_m": "Антипыль",
    "rb_white_50": "Белый 50%",
    "rb_beige_50": "Бежевый 50%",
    "rb_brown_50": "Коричневый 50%",
    "rb_white_blackout": "Белый блекаут",
    "rb_beige_blackout": "Бежевый блекаут",
    "rb_brown_blackout": "Коричневый блекаут",
}

COLOR_NAMES = {
    "first_color": "Белый",
    "second_color": "Коричневый",
    "third_color": "Антрацит",
    "white": "Белый",
    "brown": "Коричневый",
    "anthracite": "Антрацит",
    "rb_f_white": "Белый",
    "rb_f_brown": "Коричневый",
    "rb_f_anthracite": "Антрацит",
}

CHAIN_SIDE_NAMES = {
    "chain_left": "слева",
    "chain_right": "справа",
}


def product_type_name(product_type: object) -> str:
    value = getattr(product_type, "value", str(product_type))
    return PRODUCT_TYPE_NAMES.get(value, value)


def item_type_name(item_type: str) -> str:
    return ITEM_TYPE_NAMES.get(item_type, item_type)


def color_name(color: str) -> str:
    fittings_color, _ = split_color_and_chain_side(color)
    return COLOR_NAMES.get(fittings_color, fittings_color)


def split_color_and_chain_side(color: str) -> tuple[str, str | None]:
    fittings_color, separator, chain_side = color.partition("|")
    return fittings_color, chain_side if separator else None


def chain_side_name(chain_side: str | None) -> str | None:
    if chain_side is None:
        return None

    return CHAIN_SIDE_NAMES.get(chain_side, chain_side)


def format_cart_item(index: int, item: CartItem) -> str:
    item_total = item.price * item.quantity
    product_name = product_type_name(item.product_type)
    item_name = item_type_name(item.item_type)
    color = color_name(item.color)
    chain_side = chain_side_name(split_color_and_chain_side(item.color)[1])
    chain_side_line = f"\n   Сторона цепочки: {chain_side}" if chain_side else ""

    return (
        f"{index}. Продукт: {product_name} ({item_name})\n"
        f"   Цвет/фурнитура: {color}{chain_side_line}\n"
        f"   Размер: {item.width}x{item.height} см\n"
        f"   {item.quantity} шт. x {item.price} руб. = {item_total} руб."
    )


def short_cart_item_name(item: CartItem) -> str:
    return (
        f"{product_type_name(item.product_type)} "
        f"({item_type_name(item.item_type)}), {item.width}x{item.height}"
    )
