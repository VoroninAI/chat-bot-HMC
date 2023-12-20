from libs.config import bot_config, Messages, Buttons
from libs.utils import utils
from db.crud import tbl_requests
from telebot import types
from libs import logger
from libs.verification_forms.send_request import send_request_verification_form
from libs.RK_requests.add_declarant import add_declarant
from libs.RK_requests.procces_response import send_error_message
from libs.verification_forms.edit_request import edit_request_field_verification_form
from libs.verification_forms.counters import counters_verification_form
from libs.RK_requests.check_address import check_address
from libs.RK_requests.send_request_to_RK import send_request_to_RK_module


def send_request_verification_answer(call):
    """Получение ответа от пользователя 
    с подтверждением отправки текущей заявки в Росквартал.

    Args:
        call (object): telegram-response body
    """
    id_user, id_chat = call.from_user.id, call.json['message']['chat']['id']
    bot_config.bot.edit_message_reply_markup(call.from_user.id, call.message.id, reply_markup = None)

    # Если ответ "Да", то отправляем заявку в Росквартал
    if call.data == 'confirm_yes':
        logger.info(f'Пользователь {id_user} подтвердил отправку заявки')
        send_request_to_RK_module(id_user , id_chat)

    # Если ответ "Нет", то возвращаемся к редактированию заявки
    elif call.data == 'confirm_no':
        logger.info(f'Пользователь {id_user} не подтвердил отправку заявки')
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
    bot_config.bot.send_message(id_user, Messages.check_address.value)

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

        logger.info('Адрес заполнен не корректно. ' + \
                    f'Переход на выбор адреса. Пользователь {id_user}')
        from libs.verification_forms.choose_address import choose_address_verification_form
        choose_address_verification_form(id_user, message)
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

    _class = tbl_requests.get_class(bot_config.session, id_chat)
    request_fields = utils.get_all_request_fields(id_chat)

    if _class == 5:
        is_counters_correct = check_counters(request_fields, id_user)
        if not is_counters_correct:
            return

    logger.info(f'Подтверждение заявки класса {_class} у пользователя {id_chat}')
    request_text = make_request_text(request_fields)
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='correct_yes'),
        types.InlineKeyboardButton("Нет", callback_data='correct_no'))

    bot_config.bot.send_message(id_user, request_text, reply_markup=markup)


def check_counters(request_fields: dict, id_user: int) -> bool:
    logger.info(f'Проверка заполнения данных по счетчикам у пользователя {id_user}')
    print('----------------------туты')
    print(request_fields)
    # не выбран счетчик, переход на выбор счетчиков
    if 'counter_type' not in request_fields or request_fields['counter_type'] is None:
        print('----------------------туты')
        id_homedata = None

        if 'id_homedata' in request_fields.keys():
            id_homedata = request_fields['id_homedata']

        logger.info(f'Не выбран счетчик, переход на выбор счетчика. Пользователь {id_user}')
        counters_verification_form(id_user, id_homedata)
        return False

    # проверка ввода показаний
    counts_fields = {
        'counter_1': 'question_counters_1', 
        'counter_2': 'question_counters_2', 
        'counter_3': 'question_counters_3'
    }

    for field, node_name in counts_fields.items():
        if field not in request_fields.keys() or\
           request_fields[field] is None:

            logger.info('Не все показания введены, переход на ввод показаний.' + \
                        f'Пользователь {id_user}')
            utils.transition_into_node(node_name, id_user)
            return False

    # TODO: переписать сравнение для многотарифных счетчиков
    # if float(request_fields['count']) < prev_value:

    #     node = bot_config.graph.get_node_by_class_number(5)
    #     node = bot_config.graph.get_node_by_name(node.class_name)

    #     tbl_messages.add(bot_config.session,
    #             id_chat=message.chat.id,
    #             tg_id_message=message.message_id,
    #             message_text=node.text,
    #             last_button_id=node.id,
    #             time=utils.message_datatime(message))
        
    #     text = Messages.prev_count_prefix.value + prev_value + Messages.prev_count_postfix.value
    #     bot_config.bot.send_message(message.chat.id, text)

    #     logger.info('Введенные данные по счетчику меньше предыдущих.' + \
    #                 f'Переход на ввод показаний. Пользователь {id_user}')
    #     return False

    logger.info(f'Даные счетчика заполнены корректно. Пользователь {id_user}')
    return True


def make_request_text(request_fields: dict) -> str:
    request_text = Messages.check_request.value + Messages.declarant.value

    for field in bot_config.name_fields:
        if field in request_fields:
            if field == 'phone_number':
                continue
            request_text += request_fields[field].capitalize() + ' '

    request_text += '.\n\nАдрес: '

    for db_name, prefix in bot_config.prefix.items():
        if db_name in request_fields.keys() and not request_fields[db_name] is None:
            request_text += prefix + request_fields[db_name] + ', '

    request_text += '.\n\n'
   
    if 'phone_number' in request_fields:
        request_text += bot_config.fields_users_names['phone_number'] + ": " + \
                        request_fields['phone_number'] + ".\n\n"

    if '_class' in request_fields:
        if request_fields['_class'] == Buttons.counters_text.value:
            if request_fields['tariff_type'] == 1:
                for field in bot_config.counter_fields:
                    if field in request_fields.keys() and \
                    request_fields[field] is not None and \
                    request_fields[field] != '':
                            
                        if field == 'counter_2' or field == 'counter_3':
                            continue
                        if field == 'counter_1':
                            request_text +=  bot_config.fields_users_names['count'] + \
                                        ': ' + str(request_fields[field]) + '\n'
                        else:
                            request_text +=  bot_config.fields_users_names[field] + \
                                            ': ' + str(request_fields[field]) + '\n'
                request_text += '\n'
            else:
                for field in bot_config.counter_fields:
                    
                    if field in request_fields.keys() and \
                    request_fields[field] is not None and \
                    request_fields[field] != '':
                        print(field, request_fields[field])
                        # if field == 'counter_1' and request_fields['tariff_type'] == 1:
                            
                        if field == 'counter_2' and int(request_fields['tariff_type']) < 2 or \
                            field == 'counter_3' and int(request_fields['tariff_type']) < 3 :
                            continue

                        request_text +=  bot_config.fields_users_names[field] + \
                                        ': ' + str(request_fields[field]) + '\n'
                request_text += '\n'
        else:
            request_text += bot_config.fields_users_names['_class'] + \
                            ': ' + request_fields['_class'] + ".\n\n"

            fields = ['subclass', 'keywords', 'text']
            description = ''

            for field in fields:
                if field in request_fields.keys() and \
                   not request_fields[field] is None and \
                   request_fields[field] != '':

                    description += request_fields[field] + '. '

            request_text += Messages.request_description.value + description + '\n\n'
    
    request_text += Messages.check_request_question.value
    return request_text


def check_request_verification_answer(call) -> None:
    """Получение ответа от пользователя с подтверждением корректности
    введённых данных для формируемой заявки.

    Args:
        call (object): telegram-response body
    """
    id_user, id_chat = call.from_user.id, call.json['message']['chat']['id']
    bot_config.bot.edit_message_reply_markup(
        call.from_user.id, 
        call.message.id, 
        reply_markup = None
    )

    # Если ответ "Да", то подтверждаем у пользователя отправку заявки
    if call.data == 'correct_yes':
        logger.info('Пользователь подтвердил правильность заполнения полей заявки')
        send_request_verification_form(id_user)

    # Если ответ "Нет", то редактирование заявки
    elif call.data == 'correct_no':
        logger.info('Пользователь не подтвердил правильность заполнения полей заявки')
        edit_request_field_verification_form(id_user , id_chat)