from .utils import utils
from .config import bot_config
from db.crud import tbl_messages, tbl_requests, tbl_users
from telebot import types
from .verification_forms import *
from .RK_requests import get_user_info
from bot.libs import logger


def command_help(message : dict) -> None:
    """Обработка кнопки "help". Выводится иноформация 
    о доступных командах

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    logger.info(f'Введена команда /help пользователем {message.from_user.id}')

    if is_timeout_expired(message):
        return

    id_user = message.from_user.id
    text = 'about_company - информация о работе УК\nstart - начать новый диалог\nhelp - информация о доступных командах'
    utils.send_message(id_user, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def command_start(message : dict) -> None:
    """Обработка команды "/start". Выводится приветственное 
    сообщение и кнопки с первым уровнем классификации.

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    logger.info(f'Введена команда /start пользователем {message.from_user.id}')

    id_chat = message.chat.id
    id_user = message.from_user.id
    message_dt = utils.message_datatime(message)
    
    utils.add_new_user(id_user, id_chat, 0)

    phone_number = tbl_users.get_phone_number(bot_config.session, id_user)

    if phone_number is None:        
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        if not request_fields is None and 'phone_number' in request_fields.keys():
            phone_number = request_fields['phone_number']

    if phone_number is None:
        get_phone_number(message)
        return

    logger.info(f'Заполнение информациио пользователе из БД в tbl_requests')
    tbl_requests.close_requests(bot_config.session, id_chat)
    user_data = tbl_users.get_user_data(bot_config.session, id_user)

    if (not user_data is None and 
       (not 'phone_number' in user_data.keys() or user_data['phone_number'] is None)):

        user_data['phone_number'] = phone_number

    tbl_requests.update_fields(bot_config.session, id_user, user_data)

    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)

    tbl_messages.add(bot_config.session,
                id_chat = id_chat, 
                tg_id_message = message.message_id, 
                message_text = start_node.text, 
                last_button_id = bot_config.start_node_id,
                time = message_dt)

    utils.send_message(id_user, start_node.text, buttons, 
                        bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def get_phone_number(message):
    logger.info(f'Получение контакта пользователя {message.from_user.id}')

    tbl_messages.add(bot_config.session,
                    id_chat = message.chat.id, 
                    tg_id_message = message.message_id, 
                    message_text = Messages.start.value, 
                    last_button_id = bot_config.start_node_id,
                    time = utils.message_datatime(message))

    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    key = types.KeyboardButton('Поделиться своим номером телефона', request_contact=True)
    markup.add(key)
    bot_config.bot.send_message(message.from_user.id, Messages.start.value, reply_markup=markup)


def contact_handler(message):
    bot_config.bot.send_message(message.from_user.id, Messages.waiting_phone_check.value)

    tbl_requests.set_fields(bot_config.session, message.chat.id, 
                            message.from_user.id, 'phone_number', message.contact.phone_number)

    
    is_user_info_received = get_user_info(message.from_user.id, 
                                          message.chat.id, message.contact.phone_number)

    if not is_user_info_received:
        tbl_requests.update_fields(
                    bot_config.session, id_chat, {'phone_number': phone_number})

    message.text = '/start'
    command_start(message)


def command_about_company(message : dict) -> None:
    """Обработка команды "/about_company". Выводится информация 
    о работе управляющей компании.

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    logger.info(f'Введена команда /about_company пользователем {message.from_user.id}')

    if is_timeout_expired(message):
        return

    id_user = message.from_user.id
    text = 'время работы УК. \n Место работы УК'
    utils.send_message(id_user, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def is_timeout_expired(message):
    if not tbl_messages.is_recent_message(bot_config.session, message.chat.id):

        logger.info(f'Сессия с пользователем {message.chat.id} закрыта по таймауту')
        tbl_requests.close_requests(bot_config.session, message.chat.id, 'TIMEOUT')

        text = 'Предыдущий диалог завершен, поскольку было превышено время ожидания.\n' + \
               'Для начала нового диалога введите команду /start'

        start_after_verification_message_object(message, text)
        return True
    
    return False