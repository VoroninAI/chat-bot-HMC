import uuid
from libs.config import bot_config, Messages
from libs.utils import utils
from db.crud import tbl_homedata, tbl_users, tbl_requests
from libs.RK_requests.procces_response import send_error_message, is_response_correct#, send_error_message
from libs import logger
from typing import Any
from libs.RK_requests.md_record import form_request_md_record

def build_homedata_by_dict(address: dict):
    entrance = None
    if 'entrance' in address.keys():
        entrance = address['entrance']
    floor = None
    if 'floor' in address.keys():
        floor = address['floor']

    db_address = {
        'is_active': True,
        'id_house': address['id_house'],
        'id_premise': address['id_premise'],
        'is_residential': address['is_residential'],
        'city': address['city'],
        'street': address['street'],
        'building': address['building'],
        'apartment': address['apartment'],
        'floor': floor,
        'entrance': entrance
    }

    return db_address

def get_address_by_chat_id(id_chat: int) -> dict[str, Any]:
    full = tbl_requests.get_fields(bot_config.session, id_chat)
    address = {
        'city': full['city'],
        'street': full['street'],
        'building': full['building'],
        'apartment': full['apartment'],
        # 'entrance': full['entrance'],
        # 'floor': full['floor']
    }
    return full, address

def find_id_homedata(
        user_request: dict[str, Any], 
        user_addresses: list[dict[str, Any]]
    ) -> int | None:

    id_homedata = None
    for address in user_addresses:
        is_equal = True
        for key in user_request.keys():
            if address[key] != user_request[key]:
                is_equal = False
                id_homedata = address['id_homedata']
                break

        if is_equal:
            break

    return id_homedata

def old(id_user, id_chat):
    # обновление данных о пользователе в БД
    request = utils.get_all_request_fields(id_chat)
    user_fields = ['first_name', 'last_name', 'middle_name', 'phone_number']

    for key in user_fields:
        if key in request.keys():
            tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
    home_fields = ['city', 'street', 'building', 'apartment', 'entrance', 'floor']

    for key in home_fields:
        if key in request.keys():
            tbl_homedata.update_field(bot_config.session, request['id_homedata'], id_user, key, request[key])
    
    # TODO: добавить историю сообщений в словарь
    # message_history = utils.get_messages(id_chat)
    node = bot_config.graph.get_node_by_name(request['_class'])
    class_name_for_appeal = node.rk_name
    subclass_name_for_appeal = request['subclass']

    # Удаление пробелов в начале и конце строки
    subclass_name_for_appeal = subclass_name_for_appeal.strip()

    if request['_class'] == 5:
        request_type = 'addMeteringDevicesRecord'
        bot_config.bot.send_message('Заглушка. Отправка показаний', id_user)
        return

    rk_request = {
        'ticket_id': 'def',
        'request_type': 'addAppeal',
        'request_data': {
            'tag': None,
            "HouseId": int(request['id_house']),
            "PremiseId" : int(request['id_premise']),
            "IsResidential" : request['is_residential'],
            "DeclarantId" : int(request['declarant_id']),
            "PhoneNumber" : request['phone_number'],
            "Description" : '', # TODO: записать историю сообщений.
            "AiDescription" : '',
            "AppealWorkGroupName" : class_name_for_appeal,
            "AppealWorkName" : subclass_name_for_appeal,
        }
    }
    response = bot_config.rk(rk_request)

    if not is_response_correct(response, id_user, id_chat):
        return

    data = response['output']

    tbl_requests.set_fields(bot_config.session, id_chat, id_user, 'appealNumber', data['appealNumber'])
    tbl_requests.close_requests(bot_config.session, id_chat, 'ACCEPTED')

    name_fields = bot_config.name_fields
    name_fields.append('phone_number')

    for key in name_fields:
        if key in request.keys() and not request[key] is None:
            tbl_users.update_field(bot_config.session, id_user, key, request[key])

    address_fields = ['id_house', 'id_premise', 'is_residential']
    address_fields.extend(bot_config.address_fields)
    address = {'is_active': True}

    for key in address_fields:
        if key in request.keys() and not request[key] is None:
            address[key] = request[key]
    
    tbl_homedata.add_dict(bot_config.session, id_user, address)

    request_number = str(data['appealNumber'])
    message_text = Messages.request_sended.value + '\n' + \
                    Messages.request_number.value + request_number + '.\n\n' + \
                    Messages.new_dialog.value

    bot_config.bot.send_message(id_user, message_text)
    logger.info(f'Заявка {request_number}, отправлена в РосКвартал от пользователя {id_user}')

def error_wrapper(message):
    def decorator(function):
        def wrapper(*args, **kwargs):
            try:
                result = function(*args, **kwargs)
                return result
            except Exception as e:
                raise
                logger.error(message)
                logger.error(str(e))
            return None
        return wrapper
    return decorator

@error_wrapper(message=f'Ошибка при обновлении данных пользователя в БД перед отправкой в RK модуль')
def update_data(id_user, id_chat):
    # обновление данных о пользователе в БД
    request = utils.get_all_request_fields(id_chat)
    user_fields = bot_config.name_fields
    user_fields.append('phone_number')

    id_homedata = None
    full, address = get_address_by_chat_id(id_chat)
    user_addresses = tbl_homedata.get_addresses_for_user(bot_config.session, id_user)
    if len(user_addresses) > 0:
        logger.info('Поиск id_homedata в БД')
        id_homedata = find_id_homedata(address, user_addresses)
    
    if id_homedata is None:
        logger.info('У пользователя нет записей в tblHomedata')
        db_address = build_homedata_by_dict(full)
        id_homedata = tbl_homedata.add_dict(
            session=bot_config.session,
            id_user=id_user,
            address=db_address)
        logger.info(f'Создана запись для пользователя (id={id_user}) в tblHomedata (id={id_homedata})')

    for key in user_fields:
        if key in request.keys():
            tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
    for key in bot_config.address_fields:
        if key in request.keys():
            tbl_homedata.update_field(bot_config.session, id_homedata, id_user, key, request[key])
    
    # TODO: добавить историю сообщений в словарь
    # message_history = utils.get_messages(id_chat)

    return request

@error_wrapper(message=f'Ошибка при сборке заявки для RK модуля')
def form_request(id_user, request):
    text = 'Отправка заявки в RK модуль'
    utils.send_message(id_user, text, [])

    request_body, request_type = None, None
    # print(request)

    match request['_class']:
        case 'Передача показаний':
            request_body = form_request_md_record(id_user, request)
            request_type = 'addMeteringDevicesRecord'
        case _:
            ...

    if not (request_body or request_type):
        logger.error(f'Не получен request_body или request_type, class: {request["_class"]}')
        return

    rk_request = {
        'ticket_id': str(uuid.uuid4()),
        'request_type': request_type,
        'request_data': request_body
    }
    # print(rk_request)

    # for key, value in request_body['request_data'].items():
    #     if value is None:
    #         # TODO: возвращать на заполнение поля
    #         ...#utils.transition_into_node()
    
    return rk_request

@error_wrapper(message=f'Ошибка при отправке заявки в РК модуля')
def send_request(rk_request):
    response = bot_config.rk(rk_request)
    return response
    
@error_wrapper(message=f'Ошибка при обработке ответа от РК модуля')
def postprocess_request(id_chat, id_user, response):
    if not is_response_correct(response, id_user, id_chat):
        return
    
    data = response['output']

    tbl_requests.set_fields(bot_config.session, id_chat, id_user, 'AppealNumber', data['AppealNumber'])
    tbl_requests.close_requests(bot_config.session, id_chat, 'ACCEPTED')

    message_text = Messages.request_sended.value + '\n' + \
                    Messages.request_number.value + str(data['AppealNumber']) + '.\n'

    bot_config.bot.send_message(id_user, message_text)

    return message_text

def send_request_to_RK_module(id_user, id_chat):
    logger.info('Начало сценария отправки запроса в РК модуль')
    # обновление данных пользователя
    if not (data := update_data(id_user, id_chat)):
        send_error_message(id_chat, id_user)
        return
    
    logger.info('Обновлены данные пользователя')

    # TODO: получить передаваемые значения

    # формирование тела запроса к РК
    if data['_class'] == 'Передача показаний':
        if not (request := form_request(id_user, data)):
            send_error_message(id_chat, id_user)
            return
    else:
        old(id_user, id_chat)
        return
    
    logger.info('Сформировано тело запроса к пользователю')
    
    # отправка запроса к РК
    if not (response := send_request(request)):
        send_error_message(id_chat, id_user)
        return
    
    logger.info('Получен ответ от РК модуля')
    
    # обработка ответа от РК
    if data['_class'] != 'Передача показаний':
        if not postprocess_request(id_chat, id_user, response):
            send_error_message(id_chat, id_user)
            return
    else:
       bot_config.bot.send_message(id_user, 'Данные по значениям прибора учета успешно переданы в управляющую компанию')

    logger.info('Успешно обработан ответ от РК модуля')
