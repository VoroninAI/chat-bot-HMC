from libs.config import bot_config, Messages
from telebot import types
from libs import logger


def send_request_verification_form(id_user: int) -> None:
    """Формирование и отправка сообщения в чат для пользователя
        с целью подтверждения отправки текущей заявки.

    Args:
        id_user (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
    """
    logger.info(f'Подтверждение отправки заявки пользователем {id_user}')

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='confirm_yes'),
        types.InlineKeyboardButton("Нет", callback_data='confirm_no')
    )

    bot_config.bot.send_message(
        id_user,
        Messages.send_request.value,
        reply_markup = markup
    )