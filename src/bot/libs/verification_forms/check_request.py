from ..config import bot_config, Messages
from ..utils import utils
from db.crud import *
from telebot import types
from .send_request import send_request_verification_form
from ..RK_requests import *
from .edit_request import edit_request_field_verification_form
from .counters import counters_verification_form
from ..RK_requests import *
from bot.libs import logger
from ..RK_requests import send_error_message


def request_confirm_verification_answer(call):
    """Получение ответа от пользователя 
    с подтверждением отправки текущей заявки в Росквартал.

    Args:
        call (object): telegram-response body
    """
    id_user, id_chat = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то отправляем заявку в Росквартал
    if call.data == 'confirm_yes':
        logger.info('Пользователь подтвердил отправку заявки')
        send_request_to_RK_module(id_user , id_chat)

    # Если ответ  "Нет", 
    # то возвращаемся к состоянию редактирования полей заявки
    elif call.data == 'confirm_no':
        logger.info('Пользователь не подтвердил отправку заявки')
        check_request_verification_form(id_user , id_chat)


def check_request_verification_form(id_user, id_chat, message=None) -> None:
    """
    Вывод всех полей заявки, запрос у пользователя
    на подтверждение верности заполненых полей 
    с вариантами ответа “Да”/”Нет”. 
    Если “Да”, отправка в РосКвартал. 
    Если “Нет” предложить редактировать поля заявки.
    В качестве тестового адреса можно использовать
    """
    # TODO: написать проверку на заполнение всех полей заявки
    text = 'Идет проверка введеного адреса. Пожалуйста, подождите'
    bot_config.bot.send_message(id_user, text)

    is_address_correct, is_error_msg_sended = check_address(id_user, id_chat)

    if is_error_msg_sended:
        return

    if not is_address_correct:
        address_keys = ['city', 'locality', 'street', 'building', 
                          'apartment', 'entrance', 'floor']
        address_fields = {}
        for key in address_keys:
            address_fields[key] = None
        
        tbl_requests.update_fields(bot_config.session, id_chat, address_fields)

        text = Messages.incorrect_address.value + Messages.another_address.value
        bot_config.bot.send_message(id_user, text)

        utils.transition_into_node('город', id_chat)
        return

    is_declarant_added, field = add_declarant(id_user, id_chat)
    
    if not is_declarant_added:
        if not field is None:
            text = Messages.incorrect_phone_number.value
            bot_config.bot.send_message(id_user, text)
            node_name = bot_config.fields_system_names[field]
            utils.transition_into_node(node_name, id_chat)
            return
        send_error_message(id_user, id_chat)
        return

    logger.info(f'Подтверждение заполнения полей заявки у пользователя {id_user}')
    _class = tbl_requests.get_class(bot_config.session, id_chat)
    request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

    # не выбран счетчик, переход на выбор счетчиков
    if _class  == 5 and 'counter_type' not in request_fields:
        node = bot_config.graph.get_node_by_class_number(5)
        
        if 'id_homedata' in request_fields.keys():
            id_homedata = request_fields['id_homedata']
        else:
            id_homedata = None

        counters_verification_form(id_user, id_homedata, message, node)
        return

    # не введены показания, переход на ввод показаний
    if _class  == 5 and 'counter_type' in request_fields and 'count' not in request_fields:
        node = bot_config.graph.get_node_by_name(node.class_name)

        tbl_messages.add(bot_config.session,
                id_chat=message.chat.id,
                tg_id_message=message.message_id,
                message_text=node.text,
                last_button_id=node.id,
                time=utils.message_datatime(message))

        utils.send_message(message.chat.id, node.text, [])
        return

    request_fields = utils.get_all_request_fields(id_chat)
    request_text = Messages.check_request.value + Messages.declarant.value
    name_full = ''

    if "last_name" in request_fields:
        name_full += request_fields["last_name"].capitalize() + ' '

    if "first_name" in request_fields:
        name_full += request_fields["first_name"].capitalize() + ' '

    if "first_name" in request_fields:
        name_full += request_fields["middle_name"].capitalize() + ' '

    request_text += name_full + '.\n\n'

    address_full = 'Адрес: '

    addr_prefix = {
        'city': "г. ",
        "street": '',
        "building": "д. ",
        "apartment": "кв. ",
        "entrance": "пд. ",
        "floor": "эт. "
    }

    for db_name, prefix in addr_prefix.items():
        if db_name in request_fields.keys() and not request_fields[db_name] is None:
            address_full += prefix + request_fields[db_name] + ', '

    request_text += address_full + '.\n\n'

    if 'phone_number' in request_fields:
        request_text += "Номер телефона: " + request_fields['phone_number'] +".\n\n"

    if '_class' in request_fields:
        if request_fields['_class'] == 'Передача показаний':
            type_counters = ''

            if request_fields['counter_type'] == 'COLD_WATER':
                type_counters = 'холодной воде'

            if request_fields['counter_type'] == 'HOT_WATER':
                type_counters = 'горячей воде'

            if request_fields['counter_type'] == 'ELECTRICITY':
                type_counters = 'электричеству'

            if 'location' in request_fields and 'location' != '':
                request_text += "Передача показаний по " + type_counters + \
                                ".\nРасположение счетчика: " + request_fields['location'] + \
                                ".\nПоказания по "+ type_counters + \
                                "составляют: " + request_fields["count"]+ '.\n\n'
            else:
                request_text += "Передать показания по " + type_counters + \
                                ".\nПоказания по "+ type_counters + \
                                " составляют: " + request_fields["count"]+ '.\n'
        else:
            request_text += "Класс проблемы: " + request_fields['_class'] + ".\n\n"
    
    if not ('_class' in request_fields and request_fields['_class'] == 'Передача показаний') and \
        ('subclass' in request_fields and not request_fields['subclass'] is None) or \
        ('text' in request_fields and not request_fields['text'] is None):
        request_text += Messages.subclass.value

        if 'subclass' in request_fields and not request_fields['subclass'] is None:
            request_text += request_fields['subclass'] + ". "
        
        if 'keywords' in request_fields:
            request_text += request_fields['keywords'] + "."
        
        request_text += '\n\n'
    
    request_text += Messages.check_request_question.value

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
    id_user , id_chat = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то подтверждаем у пользователя отправку заявки
    if call.data == 'correct_yes':
        logger.info('Пользователь подтвердил правильность заполнения полей заявки')
        send_request_verification_form(id_user , id_chat)

    # Если ответ  "Нет", 
    # то предложить форму с полями завки на редактирование
    elif call.data == 'correct_no':
        logger.info('Пользователь не подтвердил правильность заполнения полей заявки')
        edit_request_field_verification_form(id_user , id_chat)
