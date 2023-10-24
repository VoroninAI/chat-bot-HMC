from utils import utils
from config import bot_config
from db.crud import tbl_users, tbl_messages, tbl_chats, \
                    tbl_requests, tbl_homedata, tbl_counterdata
from telebot import types


def command_help( message : dict) -> None:
    """Обработка кнопки "help". Выводится иноформация 
    о доступных командах

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """

    user_id = message.from_user.id
    text = 'about_company - информация о работе УК\nstart - начать новый диалог\nhelp - информация о доступных командах'
    utils.send_message(bot_config.bot, user_id, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def command_start( message : dict) -> None:
    """Обработка кнопки "start". Выводится приветственное 
    сообщение и кнопки с первым уровнем классификации.

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    chat_id = message.chat.id
    user_id = message.from_user.id
    message_dt = utils.message_datatime(message)
    
    # chat_stage - 0 - номер сценария в графе
    bot_config.add_new_user(user_id, chat_id, 0)

    # запоминаем, последнее сообщение - "start"
    tbl_messages.add(bot_config.session,
                        id_chat = chat_id, 
                        tg_id_message = message.message_id, 
                        message_text = message.text, 
                        last_button_id = bot_config.start_node_id,
                        time = message_dt)

    # получаем классы (кнопки) первого уровня
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)

    utils.send_message(bot_config.bot, user_id, start_node.text, buttons, 
                        bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def command_about_company(self, message : dict) -> None:
    """Обработка кнопки "about_company". Выводится информация 
    о работе управляющей компании.

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """

    user_id = message.from_user.id
    text = 'время работы УК. \n Место работы УК'
    utils.send_message(bot_config.bot, user_id, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def cancel_verification_form(self, message) -> None:
    """Вывод формы для подтверждения завершения диалога

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    user_id = message.from_user.id
    text = 'Диалог завершен'
    utils.send_message(bot_config.bot,  user_id, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='cancel_yes'),
        types.InlineKeyboardButton("Нет", callback_data='cancel_no'))
    
    bot_config.bot.send_message(message.from_user.id, f'Вы действительно хотите завершить диалог?', reply_markup=markup)
    return bot_config.bot.register_next_step_handler(message, self.cancel_verification_answer_handler)


def cancel_verification_answer(self, call):
    """Обработка ответа на форму подтверждения завершения диалога

    Args:
        call (dict): объект сообщения, полученный из телеграмма
    """
    if not hasattr(call, 'data'):
        if call.text == '/start':
            self.start(call)
        else:
            self.message_handeler(call)
        return

    if call.data == 'cancel_yes':
        text = 'Диалог завершен. Начало нового диалога'
        #TODO: добавить завершение заявки
        tbl_requests.close_requests(bot_config.session, call.message.chat.id)
        self.start_after_verification(call, text)


    if call.data == 'cancel_no':
        last_button_id = tbl_messages.get_last_button_id(bot_config.session, call.message.chat.id)
        cur_node = bot_config.graph.get_node_by_id(last_button_id)
        buttons = utils.make_buttons(cur_node)
        text = 'продолжается заполнение заявки. ' + cur_node.text
        utils.send_message(bot_config.bot,  call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
        return

