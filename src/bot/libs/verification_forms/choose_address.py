from db.crud import *
from ..config import bot_config
from ..utils import utils
from telebot import types
from .counters import counters_verification_form
from .check_request import check_request_verification_form


def choose_address_verification_form(id_user, message, node = None):
    """Получение адреса по id пользователя. 
    ID отправляется в базу, для него извлекаются все адреса проживания.
    Затем отправляется сообщение в чат бота со списком адресов.
    Args:
        id_user (int): id пользователя
    """
    print('choose_address_verification_form')


    # получаем и выводим список адресов
    address = address_search(message.chat.id)

    if not address is None:
        check_class(message.chat.id, id_user, address['id_homedata'], message)
        return

    list_of_address_for_user = tbl_homedata.get_addresses_for_user(bot_config.session, id_user)
    message_time = utils.message_datatime(message)

    if len(list_of_address_for_user) < 1:
        add_adress(id_user, message.chat.id, message.message_id, message_time)
        return
    
    if len(list_of_address_for_user) > 5:
        list_of_address_for_user = list_of_address_for_user[:5] 

    dict_addresses = {}
    addr_number = len(list_of_address_for_user)
    
    for index, addr_dict in enumerate(list_of_address_for_user):
        dict_addresses[index] = 'Адрес: город ' + str(addr_dict['city']) + \
                                ', улица ' + str(addr_dict['street']) + \
                                ', дом '        + str(addr_dict['building']) + \
                                ', квартира '   + str(addr_dict['apartment'])

    message_text = 'Выберите один из существующих адресов: '
    
    for key in dict_addresses.keys():
        message_text+= f'\n {key + 1}) {dict_addresses[key]}.'
    
    tree_in_row = 0
    _list = []
    keyboard = []
    print(addr_number)
    for i in range(addr_number):
        #добавляем в одну строку кнопки (максимум 2 в строке)

        if tree_in_row < 2:         
           _list.append(types.InlineKeyboardButton(f"{i + 1}", callback_data=f'do_choice_{i}'))
           tree_in_row += 1
        else: 
            #создаем новую строку, чтобы потом добавлять в нее кнопки
            tree_in_row = 0
            keyboard.append(_list)
            _list = []
            _list.append(types.InlineKeyboardButton(f"{i + 1}", callback_data=f'do_choice_{i}'))
            tree_in_row += 1

        if i == addr_number-1:
            keyboard.append(_list)

    _list = []
    _list.append(types.InlineKeyboardButton(f"удалить", callback_data='del_addr'))
    _list.append(types.InlineKeyboardButton(f"другой", callback_data='other_addr'))
    keyboard.append(_list)

    # меняем статус чата 
    tbl_chats.set_status(bot_config.session, 
                                message.chat.id, 
                                'EDIT_FORM')
    
    reply_markup = types.InlineKeyboardMarkup(keyboard)
    
    bot_config.bot.send_message(id_user, message_text, reply_markup=reply_markup)


def choose_address_verification_answer(call):
    from .delete_address import delete_address_verification_form
    id_chat = call.message.chat.id
    #включаем чатик
    tbl_chats.set_status(bot_config.session, 
                        id_chat, 
                        'SMART_REQUEST')
    print('choose_address_verification_answer')
   
    id_user = call.from_user.id
    address = tbl_homedata.get_addresses_for_user(
                                bot_config.session, id_chat)
    message_time = utils.message_datatime(call.message)

    if call.data.startswith('do_choice_'):
        addres_number = call.data.split('_')[2]
        message_text = f'вы выбрали адрес {int(addres_number) + 1}'
        utils.send_message(id_chat, message_text, [])
        choosen_address = address[int(addres_number)]

        for field in choosen_address:
            tbl_requests.set_fields(bot_config.session, 
                                    id_chat, 
                                    id_user,
                                    field, 
                                    choosen_address[field])

        check_class(id_chat, id_user, choosen_address['id_homedata'], call.message)
        return

    elif call.data =='del_addr':
        delete_address_verification_form(call)

    elif call.data == 'other_addr':
        address_fields = ['city', 'street', 'building', 'apartment', 'entrance', 'floor']
        tbl_requests.clear_fields(bot_config.session, call.from_user.id, address_fields)
        add_adress(call.from_user.id, call.message.chat.id, call.message.message_id, message_time)


def check_class(id_chat, id_user, home_id, message):
    _class = tbl_requests.get_class(bot_config.session, id_chat)
        
    if _class == 5:
        node = bot_config.graph.get_node_by_class_number(5)
        counters_verification_form(id_user, home_id, message, node)
    else:
        check_request_verification_form(id_user, id_chat)


def add_adress(id_user, id_chat, id_message, time):
    node = bot_config.graph.get_node_by_name('город')
    
    tbl_messages.add(bot_config.session,
        id_chat = id_chat,
        tg_id_message = id_message, 
        message_text = node.text, 
        last_button_id = node.id,
        time = time)

    buttons = utils.make_buttons(node)

    utils.send_message(id_user, node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def address_search(id_chat):
    print('address_search')
    fields = tbl_requests.get_fields(bot_config.session, id_chat)

    if ('street' in fields.keys() and
       'building' in fields.keys() and 
       'apartment' in fields.keys()):

        city = None
        if 'city' in fields.keys():
           city = fields['city'].lower()

        address = tbl_homedata.get_addresses(bot_config.session, fields['street'].lower(), 
                                             fields['building'].lower(), fields['apartment'].lower(), city)

        if not address is None:
           tbl_requests.update_fields(bot_config.session, id_chat, address)
           return address

    return None