from db.crud import tbl_homedata, tbl_chats, tbl_requests, tbl_messages
from libs.config import bot_config, Messages
from libs.utils import utils
from telebot import types
from libs.verification_forms.counters import counters_verification_form
from libs.verification_forms.check_request import check_request_verification_form
from libs import logger

def choose_address_verification_form(id_user, message, node = None):
    """Получение адреса по id пользователя. 
    ID отправляется в базу, для него извлекаются все адреса проживания.
    Затем отправляется сообщение в чат бота со списком адресов.
    Args:
        id_user (int): id пользователя
    """
    logger.debug(f'Выбор адреса пользователем {id_user}')
    address = address_search(message.chat.id)

    if not address is None:
        check_class(message.chat.id, id_user, address['id_homedata'])
        return

    addresses = tbl_homedata.get_addresses_for_user(bot_config.session, id_user)

    if len(addresses) < 1:
        logger.debug(f'У пользователя {id_user} нет сохранненых адресов')
        message_time = utils.message_datatime(message)
        # TODO: поменять на transition
        add_adress(id_user, message.chat.id, message.message_id, message_time)
        return

    # if len(addresses) > 5:
    #     addresses = addresses[:5] 

    message_text = Messages.choose_address.value
    buttons = []

    for index, address in enumerate(addresses):
        message_text += str(index + 1) + ') '

        for field in bot_config.address_fields:
            if field in address.keys() and \
                not address[field] is None and address[field] != '':

                message_text += bot_config.prefix[field] + ' ' + address[field] + ', '

        message_text += '\n\n'
        buttons.append(index + 1)

    keyboard = utils.make_markup_buttons(buttons, 'do_choice_')

    keyboard.append([
        types.InlineKeyboardButton(f"удалить", callback_data = 'del_addr'),
        types.InlineKeyboardButton(f"другой", callback_data = 'other_addr')
    ])

    markup = types.InlineKeyboardMarkup()
    markup = types.InlineKeyboardMarkup(keyboard)
    
    bot_config.bot.send_message(id_user, message_text, reply_markup = markup)


def choose_address_verification_answer(call):
    from .delete_address import delete_address_verification_form
    print('choose_address_verification_answer')
    id_chat = call.message.chat.id
    id_user = call.from_user.id
    address = tbl_homedata.get_addresses_for_user(bot_config.session, id_chat)
    message_time = utils.message_datatime(call.message)
    bot_config.bot.edit_message_reply_markup(chat_id=id_chat, message_id=call.message.id, reply_markup=None)

    if call.data.startswith('do_choice_'):
        addres_number = call.data.split('_')[2]
        message_text = Messages.coosen_address.value + str(int(addres_number) + 1)
        utils.send_message(id_chat, message_text, [])
        choosen_address = address[int(addres_number)]

        for field in choosen_address:
            tbl_requests.set_fields(bot_config.session, 
                                    id_chat, 
                                    id_user,
                                    field, 
                                    choosen_address[field])

        check_class(id_chat, id_user, choosen_address['id_homedata'])
        return

    elif call.data =='del_addr':
        delete_address_verification_form(call)

    elif call.data == 'other_addr':
        tbl_requests.clear_fields(bot_config.session, call.from_user.id, bot_config.address_fields)
        add_adress(call.from_user.id, call.message.chat.id, call.message.message_id, message_time)


def check_class(id_chat, id_user, home_id):
    _class = tbl_requests.get_class(bot_config.session, id_chat)
        
    if _class == 5:
        counters_verification_form(id_user, home_id)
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

    utils.send_message(id_user, node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD)


def address_search(id_chat):
    request = tbl_requests.get_fields(bot_config.session, id_chat)

    if ('street' in request.keys() and
       'building' in request.keys() and 
       'apartment' in request.keys()):

        address_fields = {
            'city': None, 
            'street': None, 
            'building': None, 
            'apartment': None
        }

        for field, val in address_fields.items():
            if field not in request.keys():
                return None
            
            if request[field] is not None:
                address_fields[field] = request[field].lower()

        address = tbl_homedata.get_addresses(
            bot_config.session, 
            address_fields['street'], 
            address_fields['building'], 
            address_fields['apartment'], 
            address_fields['city']
        )

        if not address is None:
           tbl_requests.update_fields(bot_config.session, id_chat, address)
           return address

    return None