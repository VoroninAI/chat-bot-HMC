from ..config import bot_config
from telebot import types
from db.crud import *


def send_request_verification_form(id_user: int, chat_id: int) -> None:
    """Формирование и отправка сообщения в чат для пользователя
        с целью подтверждения отправки текущей заявки.

    Args:
        id_user (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
        chat_id (int): Идентификатор чата.
    """
    print('send_request_verification_form')
    #выключаем чатик
    tbl_chats.set_status(bot_config.session, 
                                chat_id, 
                                'EDIT_FORM')
    
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='confirm_yes'),
        types.InlineKeyboardButton("Нет", callback_data='confirm_no'))

    reply_message = "Вы уверены, что хотите отправить заявку?"


    bot_config.bot.send_message(id_user, reply_message,
                            reply_markup=markup)