from libs.utils import utils
from libs.config import bot_config
from db.crud import tbl_messages, tbl_requests, tbl_users, tbl_chats
from telebot import types
from libs.verification_forms._class import start_after_verification_message_object


def command_help(message : dict) -> None:
    """Обработка кнопки "help". Выводится иноформация 
    о доступных командах

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    print('command_help')
    if is_timeout_expired(message):
        return
    id_user = message.from_user.id
    text = '/about_company - информация об управляющей компании\n\n' + \
           '/start - начать новый диалог\n\n' + \
           '/help - информация о командах командах\n\n' + \
           '/cancel - завершить диалог'
    utils.send_message(id_user, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def command_start(message : dict) -> None:
    """Обработка кнопки "start". Выводится приветственное 
    сообщение и кнопки с первым уровнем классификации.

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    print('command_start')
    chat_id = message.chat.id
    id_user = message.from_user.id
    message_dt = utils.message_datatime(message)

    #включаем чат
    tbl_chats.set_status(bot_config.session, message.chat.id, 'SMART_REQUEST')

    # chat_stage - 0 - номер сценария в графе
    utils.add_new_user(id_user, chat_id, 0)

    tbl_requests.close_requests(bot_config.session, chat_id)
    user_data = tbl_users.get_user_data(bot_config.session, id_user)
    tbl_requests.update_fields(bot_config.session, id_user, user_data)

    # запоминаем, последнее сообщение - "start"
    tbl_messages.add(bot_config.session,
                        id_chat = chat_id, 
                        tg_id_message = message.message_id, 
                        message_text = message.text, 
                        last_button_id = bot_config.start_node_id,
                        time = message_dt)

    #TODO поменять на TIMEOUT после обновления миграции
    # tbl_chats.set_status(bot_config.session, 
    #                         message.chat.id, 
    #                         'SMART_REQUEST')
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)

    utils.send_message(id_user, start_node.text, buttons, 
                        bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def command_about_company(message : dict) -> None:
    """Обработка кнопки "about_company". Выводится информация 
    о работе управляющей компании.

    Args:
        message (dict): объект сообщения, полученный из телеграмма
    """
    print('command_about_company')
    if is_timeout_expired(message):
        return
    id_user = message.from_user.id
    text = 'Тестовая управляющая компания\n\n' + \
            '<b>Часы работы:</b> \n\n' + \
            '             понедельник  09:00–18:00\n' + \
            '             вторник         09:00–18:00\n' + \
            '             среда            09:00–18:00\n' + \
            '             четверг         09:00–18:00\n' + \
            '             пятница         09:00–18:00\n' + \
            '             суббота         Закрыто\n' + \
            '             воскресенье  Закрыто\n\n' + \
            '<b>Адрес:</b> 185035, г. Петрозаводск, ул. Шотмана, д. 13, офис 20.\n\n' + \
            '<b>Телефон:</b> +7 900-900-90-90\n\n' + \
            '<b>Сайт:</b> <a>https://roskvartal.ru/</a>'
    markup = types.InlineKeyboardMarkup()
    # button = types.InlineKeyboardButton(text='Открыть сайт', url='https://roskvartal.ru/')
    # markup.add(button)
    bot_config.bot.send_message(id_user, text, reply_markup=markup, parse_mode="HTML")
    # utils.send_message(id_user, text, [], reply_markup=markup)


# def cancel_verification_form(message) -> None:
#     """Вывод формы для подтверждения завершения диалога

#     Args:
#         message (dict): объект сообщения, полученный из телеграмма
#     """
#     print('cancel_verification_form')

#     markup = types.InlineKeyboardMarkup()
#     markup.add(
#         types.InlineKeyboardButton("Да", callback_data='cancel_yes'),
#         types.InlineKeyboardButton("Нет", callback_data='cancel_no'))
    
#     bot_config.bot.send_message(message.from_user.id, f'Вы действительно хотите завершить диалог?', reply_markup=markup)
#     return bot_config.bot.register_next_step_handler(message, cancel_verification_answer)


# def cancel_verification_answer(call):
#     """Обработка ответа на форму подтверждения завершения диалога

#     Args:
#         call (dict): объект сообщения, полученный из телеграмма
#     """
#     print('cancel_verification_answer')
#     if not hasattr(call, 'data'):
#         if call.text == '/start':
#             command_start(call)
#         else:
#             message_handeler(call)
#         return

#     if call.data == 'cancel_yes':
#         text = 'Диалог завершен. Начало нового диалога'
#         #TODO: добавить завершение заявки
#         tbl_requests.close_requests(bot_config.session, call.message.chat.id)
#         from .verification_forms import start_after_verification
#         call.message.from_user.id = call.message.chat.id
#         command_start(call.message)
#         return

#     if call.data == 'cancel_no':
#         last_button_id = tbl_messages.get_last_button_id(bot_config.session, call.message.chat.id)
#         cur_node = bot_config.graph.get_node_by_id(last_button_id)
#         buttons = utils.make_buttons(cur_node)
#         text = 'продолжается заполнение заявки. ' + cur_node.text
#         utils.send_message(call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
#         return


def is_timeout_expired(message):
    if not tbl_messages.is_recent_message(bot_config.session, message.chat.id):
        tbl_requests.close_requests(bot_config.session, message.chat.id, 'TIMEOUT')
        start_after_verification_message_object(message, 'Время ожидание превышено. Начало нового диалога.')
        return True
    
    return False