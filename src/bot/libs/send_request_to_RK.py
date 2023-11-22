from .config import bot_config
from .utils import utils
from db.crud import *
from .config import bot_config
import datetime


def send_request_to_RK_module(id_user , id_chat):
    print('send_request_to_RK_module')
    try:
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

    except Exception as e:
        print(f'Ошибка обновлении данных пользователя в БД перед отправкой в RK модуль: {e}')
        send_error_message(id_chat, id_user)
        return

    try:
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
        }

        for key, value in rk_request['request_data'].items():
            if value is None:
                # TODO: возвращать на заполнение поля
                ...
    except Exception as e:
        print(f'Ошибка при сборке заявки для RK модуля: {e}')
        send_error_message(id_chat, id_user)
        return

    try:
        response = bot_config.rk(rk_request)
        print(response)
    except Exception as e:
        print(f'Ошибка при отправке заявки в RK модуль: {e}')
        send_error_message(id_chat, id_user)
        return

    try:
        if not is_response_correct(response, id_user, id_chat):
            send_error_message(id_chat, id_user)
            return
        
        data = response['output']

        tbl_requests.set_fields(bot_config.session, id_chat, id_user, 'AppealNumber', data['AppealNumber'])
        tbl_requests.close_requests(bot_config.session, id_chat, 'ACCEPTED')
        
        message_text = 'Заявка успешно отправлена в управляющую компанию!\n' + \
                    'Номер заявки: ' + str(data['AppealNumber']) + '.\n'

        bot_config.bot.send_message(id_user, message_text)
        send_error_message(id_chat, id_user)
    
    except Exception as e:
        print(f'Ошибка при обработке ответа от RK модуля: {e}')
        send_error_message(id_chat, id_user)
        return


def get_user_info(id_user , id_chat):
    declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)
    
    if not declarant_id is None:
        return
    
    # TODO: получить номер телефона из заявки
    request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

    if 'phone_number' in request_fields.keys():
        

    rk_request = {
        'ticket_id': 'def',
        'request_type': 'getDeclarant',
        'request_data': {
            'PhoneNumber' : phone_number,
        }
    }
    try:
        response = bot_config.rk(rk_request)
        print(response)
    except Exception as e:
        print(f'Ошибка при отправке заявки в RK модуль: {e}')
        send_error_message(id_chat, id_user)
        return


def is_response_correct(response, id_user, id_chat):
    if response is None or \
       not 'ret_status' in response.keys() or \
       response['ret_status'] != 200 or \
       not 'output' in response.keys() or \
       response['output'] == {}:

        send_error_message(id_user, id_chat)
        return False

    return True


def send_error_message(id_user, id_chat):
    message_text = 'При получении информации от управляющей компаниии возникла ошибка.\n' + \
                    'Информация об ошибке отправлена в РосКвартал.\n\n' + \
                    'Для отправки заявки обратитесь в управляющую компанию по номеру: +7900...'

    tbl_requests.close_requests(bot_config.session, id_chat, 'ERROR')
    bot_config.bot.send_message(id_user, message_text)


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

