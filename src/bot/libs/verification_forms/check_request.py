from libs.config import bot_config, Messages
from libs.utils import utils
from db.crud import tbl_requests, tbl_messages, tbl_users, tbl_homedata
from telebot import types
from libs import logger
import uuid
from libs.verification_forms.send_request import send_request_verification_form
from libs.RK_requests.add_declarant import add_declarant
from libs.RK_requests.procces_response import send_error_message
from libs.RK_requests.send_request_to_RK import send_request_to_RK_module
from libs.verification_forms.edit_request import edit_request_field_verification_form
from libs.verification_forms.counters import counters_verification_form
from libs.RK_requests.check_address import check_address


def request_confirm_verification_answer(call):
    """Получение ответа от пользователя 
    с подтверждением отправки текущей заявки в Росквартал.

    Args:
        call (object): telegram-response body
    """
    id_user, id_chat = call.from_user.id, call.json['message']['chat']['id']
    bot_config.bot.edit_message_reply_markup(chat_id=call.from_user.id, message_id=call.message.id, reply_markup=None)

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

        # utils.transition_into_node('город', id_chat)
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
    request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

    logger.info(f'Подтверждение заявки класса {_class} у пользователя {id_chat}')
    # не выбран счетчик, переход на выбор счетчиков
    if _class  == 5 and 'counter_type' not in request_fields:
        node = bot_config.graph.get_node_by_class_number(5)
        
        if 'id_homedata' in request_fields.keys():
            id_homedata = request_fields['id_homedata']
        else:
            id_homedata = None

        

        counters_verification_form(id_user, id_homedata)
        return

    # не введены показания, переход на ввод показаний
    if _class == 5 and 'counter_type' in request_fields and 'count' not in request_fields:
        node = bot_config.graph.get_node_by_name(node.class_name)

        tbl_messages.add(bot_config.session,
                id_chat=message.chat.id,
                tg_id_message=message.message_id,
                message_text=node.text,
                last_button_id=node.id,
                time=utils.message_datatime(message))

        utils.send_message(message.chat.id, node.text, [])
        return
    
    if _class == 5 and 'counter_type' in request_fields and 'count' in request_fields:
        if 'id_house' in request_fields.keys():
                id_house = request_fields['id_house']

        phone_number = tbl_users.get_user_data(bot_config.session, id_user)['phone_number']
        # print('телефон для получения данных:', phone_number)

        data = {
            'ticket_id': str(uuid.uuid4()),
            'request_type': 'getDeclarant',
            'request_data': {
                'PhoneNumber': phone_number,
            }
        }

        output = bot_config.RK(data)


        houses_premises_meters = get_houses_premises_meters(output['output']['addresses'])

        real_house, real_premise, _ = tbl_homedata.get_house_premise_ids(bot_config.session, id_user, {'id_house': id_house}) 

        # print(request_fields)
        
        for house, premise, meters in houses_premises_meters:
            if house == real_house and real_premise == premise:
                for meter in meters:
                    
                    if (meter['name'] == request_fields['name']):
                        # print(request_fields['name'], meter['name'])
                        # print(request_fields['count'], meter['values'][0]['previousValue'])
                        prev_value = float(meter['values'][0]['previousValue'])

        if float(request_fields['count']) < prev_value:

            node = bot_config.graph.get_node_by_class_number(5)
            node = bot_config.graph.get_node_by_name(node.class_name)

            tbl_messages.add(bot_config.session,
                    id_chat=message.chat.id,
                    tg_id_message=message.message_id,
                    message_text=node.text,
                    last_button_id=node.id,
                    time=utils.message_datatime(message))

            utils.send_message(message.chat.id, f'Предыдущие показания по этому счетчику составляют {prev_value}.\nВведенные показания не должны быть меньше предыдущих, пожалуйста, укажите верные показания:', [])

            logger.error('последние данные по счетчику в базе больше, чем полученные сейчас')
            return


    request_fields = utils.get_all_request_fields(id_chat)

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
        if request_fields['_class'] == 'Передача показаний':
            for field in bot_config.counter_fields:
                if field in request_fields.keys() and \
                not request_fields[field] is None and request_fields[field] != '':
        
                    request_text +=  bot_config.fields_users_names[field] + ': ' + request_fields[field] + '\n'
            request_text += '\n'
        else:
            request_text += bot_config.fields_users_names['_class'] + ': ' + request_fields['_class'] + ".\n\n"

            fields = ['subclass', 'keywords', 'text']
            description = ''

            for field in fields:
                if field in request_fields.keys() and \
                   not request_fields[field] is None and request_fields[field] != '':

                    description += request_fields[field] + '. '

            request_text += 'Краткое описание заявки: ' + description + '\n\n'
    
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
    id_user, id_chat = call.from_user.id, call.json['message']['chat']['id']
    bot_config.bot.edit_message_reply_markup(chat_id=call.from_user.id, message_id=call.message.id, reply_markup=None)

    # Если ответ "Да",
    # то подтверждаем у пользователя отправку заявки
    if call.data == 'correct_yes':
        logger.info('Пользователь подтвердил правильность заполнения полей заявки')
        send_request_verification_form(id_user)

    # Если ответ  "Нет", 
    # то предложить форму с полями завки на редактирование
    elif call.data == 'correct_no':
        logger.info('Пользователь не подтвердил правильность заполнения полей заявки')
        edit_request_field_verification_form(id_user , id_chat)

def get_houses_premises_meters(data: list) -> list:
    output = []
    for item in data:
        if 'houseId' in item.keys()\
            and 'premiseId' in item.keys()\
            and 'meters' in item.keys()\
            and len(item['meters']) != 0:
            output.append([
                item['houseId'],
                item['premiseId'],
                item['meters']]
            )

    return output