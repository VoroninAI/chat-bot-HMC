import json
import time
from libs import logger
from uuid import uuid4
from typing import Union, Any
from .config import bot_config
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
