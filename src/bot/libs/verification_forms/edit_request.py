from libs.config import bot_config
from libs.utils import utils
from telebot import types
from db.crud import *
from libs.verification_forms.counters import counters_verification_form
import re


def edit_request_field_verification_form(id_user: int, chat_id: int) -> None:
    """Формирование и отправка сообщения в чат для пользователя 
    с кнопками для выбора конкретного поля текущей заявки на редактирование.

    Args:
        id_user (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
        chat_id (int): Идентификатор чата.
        call (object): telegram-response body
    """
    print('select_request_field_display')
    
    # markup = types.InlineKeyboardMarkup()
    request_fields = utils.get_all_request_fields(chat_id)

    tree_in_row = 0
    _list = []
    keyboard = []

    if 'count' in request_fields:
        _list.append(types.InlineKeyboardButton(bot_config.fields_users_names['counter_type'], 
                                                callback_data = 'edit_field_' + 'counter_type'))
        
        del request_fields['counter_type']
        _list.append(types.InlineKeyboardButton(bot_config.fields_users_names['count'], 
                                                callback_data = 'edit_field_' + 'count'))
        
        del request_fields['count']
        keyboard.append(_list)
        _list = []
        for i, field in enumerate(request_fields):
            if field in bot_config.fields_users_names.keys() and \
                not request_fields[field] is None and \
                field != 'subclass':
                
                if tree_in_row < 2:  
                    
                    _list.append(types.InlineKeyboardButton(bot_config.fields_users_names[field], 
                                                callback_data = 'edit_field_' + field))
                    tree_in_row += 1
                else: 
                    #создаем новую строку, чтобы потом добавлять в нее кнопки
                    tree_in_row = 0
                    keyboard.append(_list)
                    _list = []
                    _list.append(types.InlineKeyboardButton(bot_config.fields_users_names[field], 
                                                callback_data = 'edit_field_' + field))
                    tree_in_row += 1
            if i == len(request_fields)-1:
                keyboard.append(_list)
    else:
        for i, field in enumerate(request_fields):
            if field in bot_config.fields_users_names.keys() and \
                not request_fields[field] is None and \
                field != 'subclass':
                
                if tree_in_row < 2:  
                    
                    _list.append(types.InlineKeyboardButton(bot_config.fields_users_names[field], 
                                                callback_data = 'edit_field_' + field))
                    tree_in_row += 1
                else: 
                    #создаем новую строку, чтобы потом добавлять в нее кнопки
                    tree_in_row = 0
                    keyboard.append(_list)
                    _list = []
                    _list.append(types.InlineKeyboardButton(bot_config.fields_users_names[field], 
                                                callback_data = 'edit_field_' + field))
                    tree_in_row += 1
            if i == len(request_fields)-1:
                keyboard.append(_list)
    reply_markup = types.InlineKeyboardMarkup(keyboard)
    reply_message = "Выберите поле которое хотите отредактировать:"
    bot_config.bot.send_message(id_user, reply_message, reply_markup=reply_markup) 


def edit_request_field_verification_answer(call) -> None:
    print('edit_request_field_verification_answer')
    if not call.data.startswith('edit_field_'):
        return None
    
    field = re.sub('edit_field_', '', call.data)

    if field in ['counter_type', 'counter_place']:
        id_chat = call.message.chat.id
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)
        message = call.message
        message.from_user.id = id_chat
        message.chat.id = id_chat

        if 'id_homedata' in request_fields.keys():
            counters_verification_form(id_chat, request_fields['id_homedata'], message)
        else:
            from .choose_address import choose_address_verification_form
            choose_address_verification_form(id_chat, message)
        return

    node_name = bot_config.fields_system_names[field]
    node = bot_config.graph.get_node_by_name(node_name)

    tbl_messages.add(bot_config.session,
                    id_chat = call.message.chat.id,
                    tg_id_message = call.message.message_id, 
                    message_text = node_name, 
                    last_button_id = node.id,
                    time = utils.message_datatime(call.message))
    
    buttons = utils.make_buttons(node)

    utils.send_message(call.from_user.id, node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)