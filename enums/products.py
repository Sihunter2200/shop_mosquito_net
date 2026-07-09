from enum import Enum


# Перечисление для типов товаров
class ProductType(str, Enum):
    MOSQUITO_NET = "mosquito_net"  # Москитная сетка
    ROLLER_BLIND = "roller_blind"  # Рулонная штора
