import json
from libs.config import bot_config
from libs.verification_forms._class import class_verification_form
from db.crud import tbl_requests
import random
import hashlib
from libs import logger
from pika.exceptions import ChannelWrongStateError,AMQPChannelError, ChannelClosed, ChannelError, ConnectionBlockedTimeout, StreamLostError, AMQPConnectionError, ConnectionClosed

def publish(requests):
    for cur_request in requests:
        conn_err = True
        while conn_err:
            try:
                bot_config.rmq.publish_data(bot_config.rmq.REQUEST_E_NAME,
                    bot_config.rmq.NN_REQUEST_K_NAME, json.dumps(cur_request))
                conn_err = False
            except (ChannelWrongStateError,AMQPChannelError, ChannelClosed, ChannelError, 
                ConnectionClosed, ConnectionBlockedTimeout, StreamLostError, AMQPConnectionError) as e:
                bot_config.rmq.disconnect()
                bot_config.rmq.try_to_establish_rabbitmq_connect()

def neural_handler(message) -> None:
    """Интеллектуальная обработка текста.
    Отправка текста на классификацию и извлечение именнованных сущностей.
    Валидация именованных сущностей, запись их в БД.
    Сопоставление класса, полученного от нейросетевого модуля с вершиной графа, запись его в БД.
    В БД записываем состояние, чтобы потом можно было с него продолжить диалог.

    Args:
        message (dict): объект сообщения из телеграмма
    """
    logger.debug(f'Отправка на нейросетевую обработку сообщения от пользователя {message.from_user.id}')
    logger.debug(f'Сообщение: \"{message.text}\"')

    # генератор индентификаторов для формируемых запросов
    generate_ticket = lambda: hashlib.md5(str(random.random()).encode()).hexdigest()

    # Определяем/формируем набор запросов для нейросетевого модуля
    requests = []
    ner_request = {'ticket_id': generate_ticket(), 'cmd':'ner', 'params': {'text': message.text}}
    requests.append(ner_request)

    cls_request = {'ticket_id': generate_ticket(), 'cmd':'cls', 'params': {'text': message.text}}
    requests.append(cls_request)

    # Отправка сформированных запросов в нейросетевой модуль
    publish(requests)

    logger.debug("Сообщения успешно отправлены на нейросетевую обработку")
    logger.debug("Ожидание результатов нейросетевой обработки")

    # Получение ответов сформированные запросы
    waiting_tickets = list(map(lambda v: v['ticket_id'], requests))
    responses = []
    conn_err = True
    while conn_err:    
        try:
            for method, properties, body in bot_config.rmq.channel.consume(
                bot_config.rmq.RESPONSE_Q_NAME, auto_ack=False, exclusive=True):
                logger.debug("Получено сообщение")

                # Валидация 1: получен json-ответ
                formated_body = None
                try:
                    formated_body = json.loads(body.decode('utf-8'))
                    if type(formated_body) is not dict:
                        raise TypeError
                except (json.JSONDecodeError, TypeError) as e:
                    bot_config.rmq.acknowledge(method, 'nack', 
                                        {'multiple':False, 'requeue':False})
                    continue

                # Валидация 2: в ответе присутствуют все обязательные поля
                expected_keys = set(['ticket_id', 'service', 'cmd', 'params'])
                if len(expected_keys.difference(set(formated_body.keys()))) > 0:
                    bot_config.rmq.acknowledge(method, 'nack', 
                                        {'multiple':False, 'requeue':False})
                    continue

                # Валидация 3: в ответе указан ожидаемый тикет
                if formated_body['ticket_id'] not in waiting_tickets:
                    bot_config.rmq.acknowledge(method, 'nack', 
                                        {'multiple':False, 'requeue':False})
                    continue

                # Сохраняем валидный ответ
                bot_config.rmq.acknowledge(method, 'ack')
                responses.append(formated_body)
                waiting_tickets = list(filter(lambda v: not v == formated_body['ticket_id'], waiting_tickets))

                if not len(waiting_tickets):
                    bot_config.rmq.channel.stop_consuming()
                    break

            conn_err = False
        except (ChannelWrongStateError,AMQPChannelError, ChannelClosed, ChannelError, 
                ConnectionClosed, ConnectionBlockedTimeout, StreamLostError, AMQPConnectionError) as e:
            logger.error("Потеря соединения с RabbitMQ-сервисом")
            bot_config.rmq.disconnect()
            bot_config.rmq.try_to_establish_rabbitmq_connect()
            logger.warning("Соединение с RabbitMQ-сервисом восстановлено")
            publish(requests)

    logger.debug("Результаты нейросетевой обработки получены")

    # Обработка ответа
    ner = {}
    for i in responses:
        if 'params' in i:
            if 'class' in i['params']:
                _class = i['params']['class']
            if 'features' in i['params']:
                ner = i['params']['features']
   
    ner_request = {}
    for key, val in ner.items():
        if not val is None and val != '':
            if key == 'phone_number':
                ner_request[key] = ner[key][0]
            else:
                ner_request[key] = val

    bot_config.verification_started = True

    ner_request['text'] = message.text

    tbl_requests.update_fields(bot_config.session, message.chat.id, ner_request)
    if _class == 6:
        _class = 1
 
    class_verification_form(message, _class)
