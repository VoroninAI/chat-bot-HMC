import json
import time
from libs import logger
from uuid import uuid4
from typing import Union, Any
from .config import bot_config
from .utils import utils
from db.crud import *
from .config import bot_config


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


def send_request_to_RK_module(id_user , chat_id):
    print('send_request_to_RK_module')
    
    # обновление данных о пользователе в БД
    request = utils.get_all_request_fields(chat_id)
    user_fields = ['first_name', 'last_name', 'middle_name', 'phone_number']

    for key in user_fields:
        if key in request.keys():
            tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
    home_fields = ['city', 'street', 'building', 'apartment', 'entrance', 'floor']

    for key in home_fields:
        if key in request.keys():
            tbl_homedata.update_field(bot_config.session, id_user, key, request[key])
    
    # TODO: добавить историю сообщений в словарь
    # message_history = utils.get_messages(chat_id)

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

    response = rk_handler(request_type, rk_request)
    print(response)
    process_RK_request(response)

    #TODO поменять на CONFIRM после обновления миграции
    tbl_requests.close_requests(bot_config.session, chat_id)


def check_RK_response(response):
    if response is None or \
       not 'ret_status' in response.keys() or \
       response['ret_status'] != 200 or \
       not 'output' in response.keys() or \:
        'При отправке заявки в управляющую компанию возникла ошибка.\n' + 
        'Информация об ошибке отправлена в РосКвартал.\n\n' + \
        'Для отправки заявки обратитесь в управляющую компанию по номеру: +7900...'
        # TODO: выавдить сообщение об ошибке, возвращать на старт
        ...
        return


def process_RK_request(response, r_type):
    if response is None or \
       not 'ret_status' in response.keys() or \
       response['ret_status'] != 200 or \
       not 'output' in response.keys() or \:
        'При отправке заявки в управляющую компанию возникла ошибка.\n' + 
        'Информация об ошибке отправлена в РосКвартал.\n\n' + \
        'Для отправки заявки обратитесь в управляющую компанию по номеру: +7900...'
        # TODO: выавдить сообщение об ошибке, возвращать на старт
        ...
        return

    data = response['output']

    if r_type == 'addAppeal':
        'Заявка успешно отправлена в управляющую компанию!' + \
        'Номер заявки: ' + data['AppealNumber '] + '.\n'
        # TODO: вывести сообщение пользователю, 
        # закрыть сессию, перевести пользователя на старт   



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
            'output' :{},
            'msg': '',
            'ret_status': 200}
    
    return response