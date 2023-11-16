import json
from libs.config import bot_config
from .verification_forms._class import class_verification_form
from db.crud import tbl_requests
import random
import hashlib
from pymorphy2 import MorphAnalyzer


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

    # if tbl_requests.get_request_class(bot_config.session, message.from_user.id):
    #     is_ner_needed = False

    is_cls_needed = tbl_requests.get_request_class(bot_config.session, message.chat.id) is None

    if is_ner_needed:
        ner_request = {'ticket_id': generate_ticket(), 'cmd':'ner', 'params': {'text': message.text}}
        requests.append(ner_request)

    if is_cls_needed:
        cls_request = {'ticket_id': generate_ticket(), 'cmd':'cls', 'params': {'text': message.text}}
        requests.append(cls_request)

    # Отправка сформированных запросов 
    # в нейросетевой модуль
    for cur_request in requests:
        bot_config.rmq.publish_data(bot_config.rmq.REQUEST_E_NAME,
                              bot_config.rmq.NN_REQUEST_K_NAME,
                              json.dumps(cur_request))
    
    # Получение ответов сформированные запросы
    waiting_tickets = list(map(lambda v: v['ticket_id'], requests))
    responses = []

    if is_ner_needed:
        for method, properties, body in bot_config.rmq.channel.consume(
            bot_config.rmq.RESPONSE_Q_NAME, auto_ack=False, exclusive=True):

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

            # Валидация 2: в ответе присутствуют 
            # все обязательные поля
            expected_keys = set(['ticket_id', 'service', 'cmd', 'params'])
            if len(expected_keys.difference(set(formated_body.keys()))) > 0:
                bot_config.rmq.acknowledge(method, 'nack', 
                                            {'multiple':False, 'requeue':False})
                continue

            # Валидация 3: в ответе указан
            # ожидаемый тикет
            if formated_body['ticket_id'] not in waiting_tickets:
                bot_config.rmq.acknowledge(method, 'nack', 
                                            {'multiple':False, 'requeue':False})
                continue
 
            # Сохраняем валидный ответ
            bot_config.rmq.acknowledge(method, 'ack')
            responses.append(formated_body)
            waiting_tickets = list(filter(lambda v: not v == formated_body['ticket_id'],
                                        waiting_tickets))

            if not len(waiting_tickets):
                bot_config.rmq.channel.stop_consuming()
                break

        ner_json = {}

        for i in responses:
            if 'params' in i:
                if 'class' in i['params']:
                    _class = i['params']['class']
                if 'features' in i['params']:
                    ner_json = i['params']['features']

        entities = from_ner(ner_json)
        bot_config.verification_started = True

        tbl_requests.set_ner(bot_config.session, message.chat.id, entities)

        if is_cls_needed:
            # if _class == 5:

            # else:
            node = bot_config.graph.get_node_by_class_number(_class)
            class_verification_form(message, node)


def from_ner(ner: dict):
        correspondance: dict = {
            'B-APT': 'apartment',
            'B-PER': 'fullname',
            'B-W': 'keywords',
            'B-HSE': 'building',
            'B-STR': 'street',
            'B-ENT': 'entrance',
            'B-TEL': 'phone_number',
            'B-LVL': 'floor'
        }
        data: dict = {
            'apartment': '',
            'building': '',
            'street': '',
            'entrance': '',
            'phone_number': '',
            'floor': '',
            'fullname': '',
            'first_name': '',
            'last_name': '',
            'middle_name': '',
            'keywords': '',
            'hot_water': '',
            'cold_water': '',
            'electricity': ''
        }
        for key in ner:
            if key == 'B-PER':
                split_name = parse_fio(' '.join(ner['B-PER']))

                if 'first_name' in split_name and split_name['first_name'] != '' :
                    data['first_name'] = split_name['first_name'].normal_form

                if 'last_name' in split_name and split_name['last_name'] != '':
                    data['last_name'] = split_name['last_name'].normal_form

                if 'middle_name' in split_name and split_name['middle_name'] != '':
                    data['middle_name'] = split_name['middle_name'].normal_form

                data[correspondance[key]]

            data[correspondance[key]] = ' '.join(ner[key])

        return data    


def parse_fio(fio_string):
    # Создаем экземпляр морфологического анализатора
    morph = MorphAnalyzer()
    
    # Разбиваем строку на отдельные части ФИО
    fio_parts = fio_string.split()
    
    # Инициализируем словарь для хранения результатов
    result = {
        'first_name': '',
        'last_name': '',
        'middle_name': ''
    }
    
    # Проходим по каждой части ФИО и анализируем ее
    for part in fio_parts:
        # Получаем нормализованную форму слова
        normalized = morph.parse(part)[0]
        # normalized = morph.parse(part)[0].normal_form
        # Определяем категорию слова
        if 'Name' in normalized.tag:
            result['first_name'] = normalized
        elif 'Surn' in normalized.tag:
            result['last_name'] = normalized
        elif 'Patr' in normalized.tag:
            result['middle_name'] = normalized
    
    return result