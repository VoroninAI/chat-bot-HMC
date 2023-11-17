from ..config import bot_config
from ..utils import utils
from db.crud import *
from telebot import types
from .send_request import send_request_verification_form
from ..send_request import send_request_to_RK_module
from .edit_request import edit_request_field_verification_form
from .counters import counters_verification_form


def request_confirm_verification_answer(call):
    """Получение ответа от пользователя 
    с подтверждением отправки текущей заявки в Росквартал.

    Args:
        call (object): telegram-response body
    """
    print('request_confirm_verification_answer')
    id_user, chat_id = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то отправляем заявку
    # в Росквартал
    if call.data == 'confirm_yes':
        send_request_to_RK_module(id_user , chat_id)

    # Если ответ  "Нет", 
    # то возвращаемся к состоянию
    # редактирования полей заявки
    elif call.data == 'confirm_no':
        check_request_verification_form(id_user , chat_id)


def check_request_verification_form(id_user, chat_id, message=None) -> None:
    """
    Вывод всех полей заявки, запрос у пользователя
    на подтверждение верности заполненых полей 
    с вариантами ответа “Да”/”Нет”. 
    Если “Да”, отправка в РосКвартал. 
    Если “Нет” предложить редактировать поля заявки.
    """
    print('check_request_verification_form')

    class_cur = tbl_requests.get_class(bot_config.session, chat_id)
    cur_dict_ner = tbl_requests.get_fields(bot_config.session, chat_id)

    # не выбран счетчик, переход на выбор счетчиков
    if  class_cur  == 5 and 'counter_type' not in cur_dict_ner:
        node = bot_config.graph.get_node_by_class_number(5)
        counters_verification_form(id_user, cur_dict_ner['id_homedata'], node)
        return

    # не введены показания, переход на ввод показаний
    if class_cur  == 5 and 'counter_type' in cur_dict_ner and 'count' not in cur_dict_ner:
        node = bot_config.graph.get_node_by_name(node.class_name)
        tbl_messages.add(bot_config.session,
                id_chat=message.chat.id,
                tg_id_message=message.message_id,
                message_text=node.text,
                last_button_id=node.id,
                time=utils.message_datatime(message))

        utils.send_message(message.chat.id, node.text, [])
        return

    request_text = ''    
    request_fields = utils.get_all_request_fields(chat_id)
    
    # TODO: полностью заполнять
    fields = ['', '']
    for field in request_fields.keys():
        if field in bot_config.fields_users_names.keys() and \
            not request_fields[field] is None:

            request_text += bot_config.fields_users_names[field]
            field_text = str(request_fields[field])
            request_text += ': ' + field_text + '\n'
    
    request_text += 'Корректно ли заполнены все поля?'

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='correct_yes'),
        types.InlineKeyboardButton("Нет", callback_data='correct_no'))

    bot_config.bot.send_message(id_user, request_text, reply_markup=markup)


def check_request_verification_answer(call) -> None:
    """Получение ответа от пользователя с подтверждением корректности
    введённых данных для формируемой заявки.

    Args:
        call (object): telegram-response body
    """
    print('check_request_verification_answer')
    id_user , chat_id = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то подтверждаем у пользователя
    # отправку заявки
    if call.data == 'correct_yes':
        send_request_verification_form(id_user , chat_id)

    # Если ответ  "Нет", 
    # то предложить форму с полями завки
    # на редактирование
    elif call.data == 'correct_no':
        edit_request_field_verification_form(id_user , chat_id)