import json
import time
from libs import logger
from uuid import uuid4
from typing import Union, Any
from .config import bot_config
from .utils import utils
from db.crud import *
from .config import bot_config
import datetime


# -----
# типы запросов:
# 'getDeclarant' (информация о жильце),
# 'checkAddress' (проверка существования адреса у компании),
# 'addDeclarant' (добавление жильца),
# 'addAppeal' (отправка заявки о проблеме),
# 'addMeteringDevicesRecord' (передача показаний)
# -----
# тело запроса
# https://gitlab-ai.petrsu.ru/potapova/chatbot/-/issues/66#note_9690
# -----
# тело ответа от РК
# TODO (Никита)


def send_request_to_RK_module(id_user , id_chat):
    print('send_request_to_RK_module')
    
    # обновление данных о пользователе в БД
    request = utils.get_all_request_fields(id_chat)
    user_fields = ['first_name', 'last_name', 'middle_name', 'phone_number']

    for key in user_fields:
        if key in request.keys():
            tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
    home_fields = ['city', 'street', 'building', 'apartment', 'entrance', 'floor']

    for key in home_fields:
        if key in request.keys():
            tbl_homedata.update_field(bot_config.session, id_user, key, request[key])
    
    # TODO: добавить историю сообщений в словарь
    # message_history = utils.get_messages(id_chat)

    text = 'Отправка заявки в RK модуль'
    utils.send_message(id_user, text, [])
    
    request_type = 'addAppeal'

    if request['_class'] == 5:
        request_type = 'addMeteringDevicesRecord'

    homedata = tbl_homedata.get_addresses(bot_config.session, request['city'], request['street'],
                                          request['building'], request['apartment'],
                                          request['entrance'], request['floor'])

    declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)

    rk_request = {
        'HouseId' : int(homedata['id_house']),
        'PremiseId' : int(homedata['id_premise']),
        'IsResidental' : homedata['is_residential'],
        'DeclarantId' : int(declarant_id),
        'PhoneNumber' : request['phone_number'],
        'Description' : '', # TODO: записать историю сообщений.

        'AiDescription' : '',
        'AppealWorkGroupName' : request['_class'],
        'AppealWorkName' : request['subclass'],
    }

    for key, value in rk_request.items():
        if value is None:
            # TODO: возвращать на заполнение поля
            ...

    response = cur_rk_handler(request_type, rk_request)

    if not is_response_correct(response, id_user, id_chat):
        start_after_RK(id_chat, id_user)
        return
    
    data = response['output']

    tbl_requests.set_fields(bot_config.session, id_chat, id_user, 'AppealNumber', data['AppealNumber'])
    tbl_requests.close_requests(bot_config.session, id_chat, 'ACCEPTED')
    
    message_text = 'Заявка успешно отправлена в управляющую компанию!\n' + \
                   'Номер заявки: ' + str(data['AppealNumber']) + '.\n'

    bot_config.bot.send_message(id_user, message_text)
    start_after_RK(id_chat, id_user)


def add_user_RK_module(id_user , id_chat):
    tbl_users.get_phone_number(bot_config.session, id_user)

    


def is_response_correct(response, id_user, id_chat):
    if response is None or \
       not 'ret_status' in response.keys() or \
       response['ret_status'] != 200 or \
       not 'output' in response.keys() or \
       response['output'] == {}:

        message_text = 'При отправке заявки в управляющую компанию возникла ошибка.\n' + \
                       'Информация об ошибке отправлена в РосКвартал.\n\n' + \
                       'Для отправки заявки обратитесь в управляющую компанию по номеру: +7900...'

        tbl_requests.close_requests(bot_config.session, id_chat, 'ERROR')

        bot_config.bot.send_message(id_user, message_text)
        return False
    return True


def start_after_RK(id_chat, id_user):
    tbl_messages.add(bot_config.session,
                            id_chat = id_chat,
                            tg_id_message = 1, 
                            message_text = '/start', 
                            last_button_id = bot_config.start_node_id,
                            time = datetime.datetime.now())
            
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)        
    utils.send_message(id_user, start_node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def rk_handler(r_type, r_data) -> None:
    print('rk_handler')
    # уникальный id запроса в rabbitmq
    ticket_uuid = uuid4()

    # тело запроса для кролика
    request_body = {
        'ticket_id': str(uuid4()),
        'request_type': r_type,
        'request_data': r_data
    }

    # Отправка сформированных запросов в РК модуль
    print('отправка запроса')
    logger.debug(f'Отправка запроса (uuid = {ticket_uuid} в модуль РК)')
    bot_config.rmq.publish_data(
        bot_config.rmq.REQUEST_E_NAME,
        bot_config.rmq.RK_REQUEST_K_NAME,
        json.dumps(request_body))

    # Получение ответа на запрос
    response = None
    timeout = 100
    start = time.time()

    print('ожидание ответа')
    logger.debug(f'Ожидание ответа от модуля РК (uuid = {ticket_uuid})')
    for method, properties, body in bot_config.rmq.channel.consume(
        bot_config.rmq.RK_REQUEST_Q_NAME, auto_ack=False, exclusive=True):
        # Превышен таймаут ответа от РК
        if time.time() - start > timeout:
            print(f'Ожидание ответа от модуля РК превысило таймаут в {timeout} секунд (uuid = {ticket_uuid}) ')
            logger.warning(f'Ожидание ответа от модуля РК превысило таймаут в {timeout} секунд (uuid = {ticket_uuid}) ')
            break

        # Валидация 1: получен json-ответ
        formated_body = None
        try:
            formated_body = json.loads(body.decode('utf-8'))
            if type(formated_body) is not dict:
                raise TypeError
        except (json.JSONDecodeError, TypeError) as e:
            print(f'Ошибка при валидации ответа RK модуля {e}')
            logger.debug(f'Ошибка при валидации ответа RK модуля {e}')
            bot_config.rmq.acknowledge(
                method, 'nack', {'multiple':False, 'requeue':False})

        # Валидация 2: в ответе присутствуют все поля
        expected_keys = set(['ticket_id', 'output', 'ret_status', 'msg'])
        if len(expected_keys.difference(set(formated_body.keys()))) > 0:
            bot_config.rmq.acknowledge(
                method, 'nack', {'multiple':False, 'requeue':False})
        
        # Валидация 3: в ответе указан ожидаемый тикет
        if formated_body['ticket_id'] != ticket_uuid:
            bot_config.rmq.acknowledge(
                method, 'nack', {'multiple':False, 'requeue':False})
        else:
            # Сохраняем валидный ответ
            bot_config.rmq.acknowledge(method, 'ack')
            response = formated_body
            bot_config.rmq.channel.stop_consuming()
            break

    print(response)
    # не удалось получить ответ
    if response is None:
        print(f'Не удалось получить ответ от РК модуля (uuid = {ticket_uuid})')
        logger.error(f'Не удалось получить ответ от РК модуля (uuid = {ticket_uuid})')
    # удалось получить ответ
    else:
        print(f'Получен ответ от РК модуля (uuid = {ticket_uuid})')
        logger.debug(f'Получен ответ от РК модуля (uuid = {ticket_uuid})')
        ...
    
    response = {'tiket_id': 1,
                'output' :{},
                'msg': '',
                'ret_status': 200}

    return response # ?


def cur_rk_handler(r_type, r_data):
    response = {'tiket_id': 1,
            'output' :{'AppealNumber':1456},
            'msg': '',
            'ret_status': 200}
    
    return response