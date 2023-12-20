from libs.config import bot_config, Messages
from libs.utils import utils
from telebot import types
from db.crud import *
from libs.verification_forms.counters import counters_verification_form
import re
from libs import logger


def edit_request_field_verification_form(id_user: int, id_chat: int) -> None:
    """Формирование и отправка сообщения в чат для пользователя 
    с кнопками для выбора конкретного поля текущей заявки на редактирование.

    Args:
        id_user (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
        id_chat (int): Идентификатор чата.
    """
    logger.debug(f'Выбор поля для редактирования пользователем {id_user}')

    request_fields = utils.get_all_request_fields(id_chat)

    # tree_in_row = 0
    buttons = []
    # keyboard = []
    callback_names = []

    if 'counter_1' in request_fields:
        counter_fields = ['counter_type', 'counter_1']

        for field in counter_fields:
            buttons.append(bot_config.fields_users_names[field])
            callback_names.append(field)
        
        if request_fields['tariff_type'] > 1:
            buttons.append(bot_config.fields_users_names['counter_2'])
            callback_names.append('counter_2')
        
        if request_fields['tariff_type'] > 2:
            buttons.append(bot_config.fields_users_names['counter_3'])
            callback_names.append('counter_3')
        
        # buttons.append(types.InlineKeyboardButton(bot_config.fields_users_names['counter_type'], 
        #                                         callback_data = 'edit_field_' + 'counter_type'))
        
        # # del request_fields['counter_type']
        # buttons.append(types.InlineKeyboardButton(bot_config.fields_users_names['count'], 
        #                                         callback_data = 'edit_field_' + 'count'))
        
        # del request_fields['count']
        # keyboard.append(buttons)
        # buttons = []
        # for i, field in enumerate(request_fields):
        #     if field in bot_config.fields_users_names.keys() and \
        #         not request_fields[field] is None and \
        #         field != 'subclass':
                
        #         if tree_in_row < 2:
        #             buttons.append(types.InlineKeyboardButton(bot_config.fields_users_names[field], 
        #                                         callback_data = 'edit_field_' + field))
        #             tree_in_row += 1
        #         else:
        #             #создаем новую строку, чтобы потом добавлять в нее кнопки
        #             tree_in_row = 0
        #             keyboard.append(buttons)
        #             buttons = []
        #             buttons.append(types.InlineKeyboardButton(bot_config.fields_users_names[field], 
        #                                         callback_data = 'edit_field_' + field))
        #             tree_in_row += 1
        #     if i == len(request_fields)-1:
        #         keyboard.append(buttons)
        # edit_fields = bot_config.fields_users_names.keys()

    edit_fields = bot_config.edit_fields

    fields = list(request_fields.keys())

    for field in fields:
        if field in edit_fields:
            buttons.append(bot_config.fields_users_names[field])
            callback_names.append(field)

    keyboard = utils.make_markup_buttons(buttons, 'edit_field_', callback_names = callback_names)

    reply_markup = types.InlineKeyboardMarkup(keyboard)
    bot_config.bot.send_message(id_user, Messages.edit_field.value, reply_markup = reply_markup) 


def edit_request_field_verification_answer(call) -> None:
    field = re.sub('edit_field_', '', call.data)
    id_chat = call.message.chat.id
    bot_config.bot.edit_message_reply_markup(chat_id=id_chat, message_id=call.message.id, reply_markup=None)

    if field in ['city','street','building','apartment']:
        tbl_requests.update_fields(bot_config.session, id_chat, {'counter_type': None})
        # tbl_requests.set_fields(bot_config.session, id_chat, call.message.from_user.id, 'counter_type', None)

    if field in ['counter_type', 'counter_place']:
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)
        message = call.message
        message.from_user.id = id_chat
        message.chat.id = id_chat

        if 'id_homedata' in request_fields.keys():
            counters_verification_form(id_chat, request_fields['id_homedata'])
        else:
            from .choose_address import choose_address_verification_form
            choose_address_verification_form(id_chat, message)
        return

    tbl_requests.update_fields(bot_config.session, id_chat, {field: None})
    node_name = bot_config.fields_system_names[field]
    logger.debug(f'Пользователь {call.message.chat.id} выбрал поле для редактирования {node_name}')
    utils.transition_into_node(node_name, id_chat)