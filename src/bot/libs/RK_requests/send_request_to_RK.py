from libs.config import bot_config
from libs.utils import utils
from db.crud import tbl_homedata, tbl_users
from libs.RK_requests.procces_response import *
from libs import logger

def error_wrapper(message):
    def decorator(function):
        def wrapper(*args, **kwargs):
            try:
                result = function(*args, **kwargs)
                return result
            except Exception as e:
                logger.error(message)
                logger.error(str(e))
            return None
        return wrapper
    return decorator

@error_wrapper(message=f'Ошибка при обновлении данных пользователя в БД перед отправкой в RK модуль')
def update_data(id_user, id_chat):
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

    return request

@error_wrapper(message=f'Ошибка при сборке заявки для RK модуля')
def form_request(id_user, request):
    text = 'Отправка заявки в RK модуль'
    utils.send_message(id_user, text, [])

    if request['_class'] == 5:
        request_type = 'addMeteringDevicesRecord'

    homedata = tbl_homedata.get_addresses(bot_config.session, request['city'], request['street'],
                                        request['building'], request['apartment'],
                                        request['entrance'], request['floor'])

    declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)

    rk_request = {
        'ticket_id': 'def',
        'request_type': 'addAppeal',
        'request_data': {
            'tag': None,
            'HouseId': int(homedata['id_house']),
            'PremiseId' : int(homedata['id_premise']),
            'IsResidental' : homedata['is_residential'],
            'DeclarantId' : int(declarant_id),
            'PhoneNumber' : request['phone_number'],
            'Description' : '', # TODO: записать историю сообщений.
            'AiDescription' : '',
            'AppealWorkGroupName' : request['_class'],
            'AppealWorkName' : request['subclass'],
        }
    }

    for key, value in rk_request['request_data'].items():
        if value is None:
            # TODO: возвращать на заполнение поля
            ...
    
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

def send_request_to_RK_module(id_user , id_chat):
    # обновление данных пользователя
    if not (data := update_data(id_user, id_chat)):
        send_error_message(id_chat, id_user)
        return

    # формирование тела запроса к РК
    if not (request := form_request(id_user, data)):
        send_error_message(id_chat, id_user)
        return
    
    # отправка запроса к РК
    if not (response := send_request(request)):
        send_error_message(id_chat, id_user)
        return
    
    # обработка ответа от РК
    if not postprocess_request(id_chat, id_user, response):
        send_error_message(id_chat, id_user)
        return
