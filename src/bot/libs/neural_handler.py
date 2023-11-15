import json
from libs.config import bot_config
from .verification_forms._class import class_verification_form
from db.crud import tbl_requests
import random
import hashlib

def neural_handler(message) -> None:
    
    """Интеллектуальная обработка текста.
    Отправка текста на классификацию и извлечение именнованных сущностей.
    Валидация именованных сущностей, запись их в БД.
    Сопоставление класса, полученного от нейросетевого модуля с вершиной графа, запись его в БД.
    В БД записываем состояние, чтобы потом можно было с него продолжить диалог.

    Args:
        message (dict): объект сообщения из телеграмма
    
    Returns:
        tuple(int, dict): 
    """
    print('-----------------------neural_handler-----------------------')
    # Определяем/формируем набор запросов 
    # для нейросетевого модуля
    requests = []
    
    # генератор индентификаторов 
    # для формируемых запросов
    generate_ticket = lambda: hashlib.md5(str(random.random()).encode()).hexdigest()
    is_ner_needed = True
    if tbl_requests.get_request_class(bot_config.session, message.from_user.id):
        is_ner_needed = False
    else:
        is_ner_needed = True
    print('Нужно ли получать класс', is_ner_needed)
    is_cls_needed = tbl_requests.get_request_class(bot_config.session, message.chat.id) is None

    if is_ner_needed:
        ner_request = {'ticket_id': generate_ticket(), 'cmd':'ner', 'params': {'text': message.text}}
        requests.append(ner_request)

    if is_cls_needed:
        cls_request = {'ticket_id': generate_ticket(), 'cmd':'cls', 'params': {'text': message.text}}
        requests.append(cls_request)
    print('вывод перед отправлкой запросов')
    # Отправка сформированных запросов 
    # в нейросетевой модуль
    for cur_request in requests:
        bot_config.rmq.publish_data(bot_config.rmq.REQUEST_E_NAME,
                              bot_config.rmq.NN_REQUEST_K_NAME,
                              json.dumps(cur_request))
    
    # Получение ответов сформированные запросы
    waiting_tickets = list(map(lambda v: v['ticket_id'], requests))
    responses = []

    print('вывод перед циклом')
    if is_ner_needed:
        for method, properties, body in bot_config.rmq.channel.consume(
            bot_config.rmq.RESPONSE_Q_NAME, auto_ack=False, exclusive=True):
            print('вывод в цикле 1')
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
            print('вывод в цикле 2')
            # Валидация 2: в ответе присутствуют 
            # все обязательные поля
            expected_keys = set(['ticket_id', 'service', 'cmd', 'params'])
            if len(expected_keys.difference(set(formated_body.keys()))) > 0:
                bot_config.rmq.acknowledge(method, 'nack', 
                                            {'multiple':False, 'requeue':False})
                continue
            print('вывод в цикле 3')
            # Валидация 3: в ответе указан
            # ожидаемый тикет
            if formated_body['ticket_id'] not in waiting_tickets:
                bot_config.rmq.acknowledge(method, 'nack', 
                                            {'multiple':False, 'requeue':False})
                continue
            print('вывод в цикле 4')    
            # Сохраняем валидный ответ
            bot_config.rmq.acknowledge(method, 'ack')
            responses.append(formated_body)
            waiting_tickets = list(filter(lambda v: not v == formated_body['ticket_id'],
                                        waiting_tickets))
            print('вывод в цикле 5') 
            if not len(waiting_tickets):
                bot_config.rmq.channel.stop_consuming()
                break
        print('выход из цикла')
        ner_json = {}
        # print(responses)
        for i in responses:
            if 'params' in i:
                if 'class' in i['params']:
                    _class = i['params']['class']
            if 'features' in i:
                ner_json = i['features']

        
        # print(cur_response)
        # TODO: выполнить необходимые операции
        # над полученными данными из нейросетевого модуля
        # for cur_response in responses:
        #     if cur_request['cmd'] == 'cls':
        #         print(cur_request['cmd'])
        #     elif cur_request['cmd'] == 'ner':
        #         print(cur_request['cmd'])
        bot_config.verification_started = True
        print(ner_json)
        # print("заходим в сохранение полей")
        tbl_requests.set_ner(bot_config.session, message.chat.id, ner_json)
        # print("поля должны сораниться")
    
        if is_cls_needed:
            # if _class == 5:

            # else:
            node = bot_config.graph.get_node_by_class_number(_class)
            class_verification_form(message, node)


    
# def neural_handler_cur(message):
#     print(f'neural_handler {message.text}')
#     class_ = 3
#     node = bot_config.graph.get_node_by_class_number(class_)
#     class_verification_form(message, node)

    # node = bot_config.graph.get_node_by_class_number(class_number)
    # ner_json = json.dumps(d, ensure_ascii=False)
    # tbl_requests.set_ner(self.session, chat_id, ner_json)

    # if_all_filds_exists, missing_fields = self.check_fields(class_, chat_id)

