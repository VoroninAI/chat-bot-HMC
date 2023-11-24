from db.crud import *
from ..config import bot_config
from ..utils import utils
from telebot import types
import telebot
from .choose_address import choose_address_verification_form

def delete_address_verification_form(call):
    """
    Отправка пользователю сообщения с кнопками об удалении адреса
    Нажатие на соответствующую копку будет обработано декаратором
    """
    id_user = call.from_user.id
    node = bot_config.graph.get_node_by_class_number(5)
    list_of_address_for_user = tbl_homedata.get_addresses_for_user(bot_config.session, id_user)

    if len(list_of_address_for_user) < 1:
        return None

    dict_addresses = {}
    addr_number = len(list_of_address_for_user)

    for index, addr_dict in enumerate(list_of_address_for_user):
        dict_addresses[index] = 'Адрес: город ' + str(addr_dict['city']) + \
                                ', улица ' + str(addr_dict['street']) + \
                                ', дом '        + str(addr_dict['building']) + \
                                ', квартира '   + str(addr_dict['apartment'])
    
    message_text = 'Выберите адрес, который хотите удалить. После выбора адреса, он будет удален. '

    for key, _ in enumerate(dict_addresses):
        message_text+= f'\n {key+1}) {dict_addresses[key]}.'

    tree_in_row = 0
    _list = []
    keyboard = []
    # print(addr_number)
    for i in range(addr_number):
        #добавляем в одну строку кнопки (максимум 2 в строке)
        if tree_in_row < 2:         
           _list.append(types.InlineKeyboardButton(f"{i+1}", callback_data=f'do_del_{i}'))
           tree_in_row += 1
        else: 
            #создаем новую строку, чтобы потом добавлять в нее кнопки
            tree_in_row = 0
            keyboard.append(_list)
            _list = []
            _list.append(types.InlineKeyboardButton(f"{i+1}", callback_data=f'do_del_{i}'))
            tree_in_row += 1
        if i == addr_number-1:
            keyboard.append(_list)

    _list = []
    _list.append(types.InlineKeyboardButton(f"Отмена", callback_data='cancel_del_addr'))
    keyboard.append(_list)

    reply_markup = types.InlineKeyboardMarkup(keyboard)

    # меняем статус чата 
    tbl_chats.set_status(bot_config.session, 
                                call.message.chat.id, 
                                'EDIT_FORM')
    tbl_messages.add(bot_config.session,
                    id_chat = call.message.chat.id,
                    tg_id_message = call.message.message_id, 
                    message_text = message_text,
                    last_button_id = node.id,
                    time = utils.message_datatime(call.message))
    
    bot_config.bot.send_message(id_user, message_text, reply_markup=reply_markup)
    bot_config.bot.register_callback_query_handler(call.message, delete_address_verification_answer)


def delete_address_verification_answer(call):
    """
    Делает адрес неактивым для пользователя (disable)
    Определяется по кнопке, какой адрес хочет удалить пользователь
    Получается id выбранного адреса, и по id в таблице homedata деактивируется адрес
    """
    id_chat = call.message.chat.id
    list_of_address_for_user = tbl_homedata.get_addresses_for_user(bot_config.session,id_chat)
    #включаем чатик
    tbl_chats.set_status(bot_config.session, 
                        id_chat, 
                        'SMART_REQUEST')
    if call.data.startswith('do_del_'):
        choice = call.data.split('_')[2]
        
        if choice:
            int_choice = int(choice)
            remove_home_id = list_of_address_for_user[int_choice]['id_homedata']
            tbl_homedata.deactivate_addr_by_id(bot_config.session,remove_home_id)

            markup = telebot.types.ReplyKeyboardRemove()
            bot_config.bot.send_message(id_chat, f'Адрес был удален.', reply_markup = markup)

    choose_address_verification_form(call.from_user.id, call.message)