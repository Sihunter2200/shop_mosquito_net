from aiogram_dialog import Dialog, Window
from aiogram_dialog.widgets.text import Format, Const
from aiogram_dialog.widgets.kbd import Button, Back
from aiogram_dialog.widgets.input import TextInput
from aiogram_dialog.widgets.media import DynamicMedia

from dialogs import getters as getter_dialog
from dialogs import states
from dialogs import callbacks as callback_button
from services.utils import parse_dimensions


start_dialog = Dialog(
    Window(Format('{start_user}'),
            DynamicMedia("media"),
            Button(text=Const('🦟 Добавить москитную сетку'), id='mosq_setka', on_click=callback_button.grid_selection),
            Button(text=Const('📜 Добавить рулонную штору'), id='rulon_shtora', on_click=callback_button.selection_curtains),
            Button(text=Const('🛒 Моя корзина'), id='cart', on_click=callback_button.my_cart),
            Button(text=Const('📞 Связаться с оператором'), id='operator', on_click=callback_button.commun_operator),
            Button(text=Const('📍 О нас и контакты'), id='contacts', on_click=callback_button.about_us),
        getter=getter_dialog.get_hello_selection,
        state=states.StartSG.start)
)


mosquito_dialog = Dialog(
    Window(Format('{instruction_mosquito}'),
            Button(Format('{next_mosquito}'), id='next_mosquito', on_click=callback_button.go_to_mosquito_canvas_choice),
        getter=getter_dialog.instr_mosquito,
        state=states.Mosquito_netSG.instruction),

    Window(Format('{mosquito_type_choice}'),
            DynamicMedia("media"),
            Button(Format('{classic_m}'), id='classic_m', on_click=callback_button.select_canvas),
            Button(Format('{anticat_m}'), id='anticat_m', on_click=callback_button.select_canvas),
            Button(Format('{antidust_m}'), id='antidust_m', on_click=callback_button.select_canvas),
        getter=getter_dialog.mosquito_type_choice_getter,
        state=states.Mosquito_netSG.canvas_choice),

    Window(Format('{choise_color_m}'),
            Button(Format('{first_color}'), id='first_color', on_click=callback_button.select_color),
            Button(Format('{second_color}'), id='second_color', on_click=callback_button.select_color),
            Button(Format('{third_color}'), id='third_color', on_click=callback_button.select_color),
        getter=getter_dialog.color_choice_getter,
        state=states.Mosquito_netSG.color_choice
    ),

    Window(Format('{enter_width_length}'),
        TextInput(
            id="dimensions_input",
            type_factory=parse_dimensions,
            on_success=callback_button.on_dimensions_success,
            on_error=callback_button.on_dimensions_error,
    ),
        getter=getter_dialog.enter_width_length,
        state=states.Mosquito_netSG.enter_dimensions
    ),

    Window(Format('{total_cost_text}'),
            Button(Format('{add_to_cart}'), id='add_to_cart', on_click=callback_button.add_tovar_to_cart, when='item_not_added'),
            Button(Format('{go_to_cart}'), id='go_to_cart_after_mosquito', on_click=callback_button.go_to_cart, when='item_added'),
        getter=getter_dialog.get_cart_and_cost,
        state=states.Mosquito_netSG.total_cost_cart
    )
)


roller_blind_dialog = Dialog(
    Window(Format('{instruction_roller_blind}'),
            DynamicMedia("media"),
            Button(Format('{continue_roller_blind}'), id='continue_roller_blind', on_click=callback_button.go_to_roller_fittings),
        getter=getter_dialog.instr_roller_blind,
        state=states.Roller_blindSG.instr_selection),

    Window(Format('{choice_fittings_b}'),
            DynamicMedia("media"),
            Button(Format('{fittings_white}'), id='rb_f_white', on_click=callback_button.select_roller_fittings),
            Button(Format('{fittings_brown}'), id='rb_f_brown', on_click=callback_button.select_roller_fittings),
            Button(Format('{fittings_anthracite}'), id='rb_f_anthracite', on_click=callback_button.select_roller_fittings),
        getter=getter_dialog.roller_fittings_getter,
        state=states.Roller_blindSG.select_fittings
    ),

    Window(Format('{choice_chain_side_b}'),
            Button(Format('{chain_left}'), id='chain_left', on_click=callback_button.select_chain_side),
            Button(Format('{chain_right}'), id='chain_right', on_click=callback_button.select_chain_side),
        getter=getter_dialog.roller_chain_side_getter,
        state=states.Roller_blindSG.select_chain_side
    ),

    Window(Format('{choice_fabric_b}'),
            Button(Format('{fabric_white_50}'), id='rb_white_50', on_click=callback_button.select_roller_fabric),
            Button(Format('{fabric_beige_50}'), id='rb_beige_50', on_click=callback_button.select_roller_fabric),
            Button(Format('{fabric_brown_50}'), id='rb_brown_50', on_click=callback_button.select_roller_fabric),
            Button(Format('{fabric_white_blackout}'), id='rb_white_blackout', on_click=callback_button.select_roller_fabric),
            Button(Format('{fabric_beige_blackout}'), id='rb_beige_blackout', on_click=callback_button.select_roller_fabric),
            Button(Format('{fabric_brown_blackout}'), id='rb_brown_blackout', on_click=callback_button.select_roller_fabric),
        getter=getter_dialog.roller_fabric_getter,
        state=states.Roller_blindSG.fabric_choice
    ),

    Window(Format('{enter_width_length_roller_blind}'),
        TextInput(
            id="roller_dimensions_input",
            type_factory=parse_dimensions,
            on_success=callback_button.on_roller_dimensions_success,
            on_error=callback_button.on_roller_dimensions_error,
    ),
        getter=getter_dialog.enter_roller_width_length,
        state=states.Roller_blindSG.enter_dimensions
    ),

    Window(Format('{total_cost_roller_blind_text}'),
            Button(Format('{add_to_cart}'), id='add_roller_blind_to_cart', on_click=callback_button.add_roller_blind_to_cart, when='item_not_added'),
            Button(Format('{go_to_cart}'), id='go_to_cart_after_roller_blind', on_click=callback_button.go_to_cart, when='item_added'),
        getter=getter_dialog.get_roller_blind_cart_and_cost,
        state=states.Roller_blindSG.total_cost_cart
    )
)


about_us = Dialog(
    Window(Format('{about_shop}'),
            Back(Format('{back}'), id='about_back_to_start', on_click=callback_button.back_to_start),
        getter=getter_dialog.about_us_getter,
        state=states.InformationSG.about_shop)
)
