from libs.utils import utils
from libs.config import bot_config, Messages
from db.crud import tbl_messages, tbl_requests, tbl_users, tbl_chats
from telebot import types
from libs.verification_forms._class import start_after_verification_message_object
from libs import logger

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
    utils.send_message(id_user, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD)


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


def command_about_company(message: dict) -> None:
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
    utils.send_message(id_user, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD)


def is_timeout_expired(message):
    if not tbl_messages.is_recent_message(bot_config.session, message.chat.id):

        logger.info(f'Сессия с пользователем {message.chat.id} закрыта по таймауту')
        tbl_requests.close_requests(bot_config.session, message.chat.id, 'TIMEOUT')

        # TODO: вынести сообщение
        text = 'Предыдущий диалог завершен, поскольку было превышено время ожидания.\n' + \
               'Для начала нового диалога введите команду /start'

        start_after_verification_message_object(message, text)
        return True
    
    return False