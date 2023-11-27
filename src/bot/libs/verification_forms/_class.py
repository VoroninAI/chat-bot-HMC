from ..graph import Node
from telebot import types
from db.crud import *
from ..config import bot_config
from ..utils import utils


def class_verification_form(message: dict, node: Node) -> None:
    """Вывод формы для подтверждения класса текста

    Args:
        message (dict): объект сообщения, полученный из телеграмма

        node (Node): вершина для перехода
    """
    print('class_verification_form')
    bot_config.verification_started = True
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='class_yes'),
        types.InlineKeyboardButton("Нет", callback_data='class_no'))
    
    message_text = f'Вы хотите сообщить о проблеме класса: {node.class_name}?'
    tbl_messages.add(bot_config.session,
                    id_chat = message.chat.id,
                    tg_id_message = message.message_id, 
                    message_text = message_text,
                    last_button_id = node.id,
                    time = utils.message_datatime(message))

    # #включаем чатик
    # tbl_chats.set_status(bot_config.session, message.chat.id, 'EDIT_FORM')

    bot_config.bot.send_message(message.from_user.id, message_text, reply_markup=markup)


def start_after_verification(call, text):
    print('start_after_verification')
    # переход в начальное состояние (/start)
    tbl_messages.add(bot_config.session,
                        id_chat = call.message.chat.id,
                        tg_id_message = call.message.message_id, 
                        message_text = '/start', 
                        last_button_id = bot_config.start_node_id,
                        time = utils.message_datatime(call.message))
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)        
    utils.send_message(call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def start_after_verification_message_object(message, text):
    print('start_after_verification_message_object')
    # переход в начальное состояние (/start)
    tbl_messages.add(bot_config.session,
                        id_chat = message.chat.id,
                        tg_id_message = message.message_id, 
                        message_text = '/start', 
                        last_button_id = bot_config.start_node_id,
                        time = utils.message_datatime(message))
        
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)        
    utils.send_message(message.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)