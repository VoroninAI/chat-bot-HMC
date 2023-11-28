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

    # chat_stage - 0 - номер сценария в графе
    utils.add_new_user(id_user, id_chat, 0)
    declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)

    if declarant_id is None:
        get_phone_number(message)
        return

    logger.info(f'Заполнение информациио пользователе из БД в tbl_requests')
    tbl_requests.close_requests(bot_config.session, id_chat)
    user_data = tbl_users.get_user_data(bot_config.session, id_user)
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
    tbl_requests.set_fields(bot_config.session, message.chat.id, 
                            message.from_user.id, 'phone_number', message.contact.phone_number)
    get_user_info(message.from_user.id, message.chat.id, message.contact.phone_number)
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