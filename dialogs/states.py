from aiogram.fsm.state import State, StatesGroup


class StartSG(StatesGroup):
    start=State()


class Mosquito_netSG(StatesGroup):
    instruction = State()       # Инструкция по замеру и установке
    canvas_choice = State()     # Выбор полотна
    color_choice = State()      # Выбор цвета
    enter_dimensions = State()  # Ввод ШхВ
    total_cost_cart = State()   # Карточка готовой сетки с кнопкой "В корзину"


class Roller_blindSG(StatesGroup):
    instr_selection = State()
    select_fittings = State()
    select_chain_side = State()
    fabric_choice = State()
    enter_dimensions = State()
    total_cost_cart = State()


class CartSG(StatesGroup):
    all_products = State()      # Список товаров
    request_phone = State()     # Просим нажать кнопку "Отправить телефон" (нужно для менеджеров)
    enter_address = State()     # Просим написать адрес текстом
    payment = State()           # Выдача ссылки Робокассы


class SupportSG(StatesGroup):
    chatting = State()          # Режим диалога с менеджером


class OperatorSG(StatesGroup):
    user_message = State()      # Старое состояние, оставлено для совместимости


class InformationSG(StatesGroup):
    about_shop = State()
