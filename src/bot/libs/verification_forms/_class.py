from libs.graph.graph import Node
from telebot import types
from db.crud import tbl_messages
from libs.config import bot_config, Messages
from libs.utils import utils
from libs import logger


def class_verification_form(message: dict, _class: int) -> None:
    """Вывод формы для подтверждения класса текста

    Args:
        message (dict): объект сообщения, полученный из телеграмма

        _class (int): класс вершины для перехода
    """
    node = bot_config.graph.get_node_by_class_number(_class)
    
    logger.info(f'Подтверждение класса заявки {node.class_name} у пользователя {message.from_user.id}')
    
    bot_config.verification_started = True
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='class_yes'),
        types.InlineKeyboardButton("Нет", callback_data='class_no'))
    
    message_text = Messages.class_verification.value + node.class_name + '?'
    tbl_messages.add(bot_config.session,
                    id_chat = message.chat.id,
                    tg_id_message = message.message_id, 
                    message_text = message_text,
                    last_button_id = node.id,
                    time = utils.message_datatime(message))

    bot_config.bot.send_message(message.from_user.id, message_text, reply_markup=markup)


def start_after_verification(call, text):
    print('start_after_verification')
    # переход в начальное состояние (/start)
    tbl_messages.add(bot_config.session,
                        id_chat = call.message.chat.id,
                        tg_id_message = call.message.message_id, 
                        message_text = Messages.start_command.value, 
                        last_button_id = bot_config.start_node_id,
                        time = utils.message_datatime(call.message))
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)        
    utils.send_message(call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD)


def start_after_verification_message_object(message, text):
    print('start_after_verification_message_object')
    # переход в начальное состояние (/start)
    tbl_messages.add(bot_config.session,
                        id_chat = message.chat.id,
                        tg_id_message = message.message_id, 
                        message_text = Messages.start_command.value, 
                        last_button_id = bot_config.start_node_id,
                        time = utils.message_datatime(message))
        
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)        
    utils.send_message(message.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD)