import json
import time
from libs import logger
# from libs import logger
from uuid import uuid4
from typing import Union, Any
# from libs.config import bot_config
from libs.config import bot_config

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

def collect_data_for_rk() -> tuple[str, dict[str, Any]]:
    r_type = ''
    r_data = dict()

    # TODO: ...

    return r_type, r_data

def rk_handler(message) -> None:
    # уникальный id запроса в rabbitmq
    ticket_uuid = uuid4()
    # тип запроса, тело запроса для модуля РК
    r_type, r_data = collect_data_for_rk()
    # тело запроса для кролика
    request_body = {
        'ticket_id': uuid4(),
        'request_type': r_type,
        'request_data': r_data
    }

    # Отправка сформированных запросов в РК модуль
    logger.debug(f'Отправка запроса (uuid = {ticket_uuid} в модуль РК)')
    bot_config.rmq.publish_data(
        bot_config.rmq.REQUEST_E_NAME,
        bot_config.rmq.RK_REQUEST_K_NAME,
        json.dumps(request_body))

    # Получение ответа на запрос
    response = None
    timeout = 15
    start = time.time()

    logger.debug(f'Ожидание ответа от модуля РК (uuid = {ticket_uuid})')
    for method, properties, body in bot_config.rmq.channel.consume(
        bot_config.rmq.RESPONSE_Q_NAME, auto_ack=False, exclusive=True):
        # Превышен таймаут ответа от РК
        if time.time() - start > timeout:
            logger.warning(f'Ожидание ответа от модуля РК превысило таймаут в {timeout} секунд (uuid = {ticket_uuid}) ')
            break

        # Валидация 1: получен json-ответ
        formated_body = None
        try:
            formated_body = json.loads(body.decode('utf-8'))
            if type(formated_body) is not dict:
                raise TypeError
        except (json.JSONDecodeError, TypeError) as e:
            bot_config.rmq.channel.acknowledge(
                method, 'nack', {'multiple':False, 'requeue':False})

        # Валидация 2: в ответе присутствуют все поля
        expected_keys = set('ticket_id', 'output', 'ret_status', 'msg')
        if len(expected_keys.difference(set(formated_body.keys()))) > 0:
            bot_config.rmq.channel.acknowledge(
                method, 'nack', {'multiple':False, 'requeue':False})
        
        # Валидация 3: в ответе указан ожидаемый тикет
        if formated_body['ticket_id'] != ticket_uuid:
            bot_config.rmq.channel.acknowledge(
                method, 'nack', {'multiple':False, 'requeue':False})
        else:
            # Сохраняем валидный ответ
            bot_config.rmq.channel.acknowledge(method, 'ack')
            response = formated_body
            bot_config.rmq.channel.stop_consuming()
            break
    
    # не удалось получить ответ
    if response is None:
        logger.error(f'Не удалось получить ответ от РК модуля (uuid = {ticket_uuid})')
    # удалось получить ответ
    else:
        logger.debug(f'Получен ответ от РК модуля (uuid = {ticket_uuid})')
        ...

    return response # ?

def cur_rk_handler(r_type, r_data):
    logger.info('abs')
    response = {'tiket_id': 1,
            'output' :{'AppealNumber':1456},
            'msg': '',
            'ret_status': 200}
    
    return response

cur_rk_handler(1, 2)