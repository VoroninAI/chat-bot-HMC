from ..config import bot_config
from ..utils import utils
from db.crud import *
from .procces_response import *
from bot.libs import logger


def send_request_to_RK_module(id_user , id_chat):
    logger.info(f'Отправка заявки в РосКвартал от пользователя {id_user}')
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
        logger.error(f'Ошибка обновлении данных пользователя в БД перед отправкой в RK модуль')
        logger.error(str(e))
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
    except Exception as e:
        logger.error(f'Ошибка при сборке заявки для RK модуля')
        logger.error(str(e))
        send_error_message(id_chat, id_user)
        return
    try:
        response = bot_config.rk(rk_request)

    except Exception as e:
        logger.error(f'Ошибка при отправке заявки в RK модуль')
        logger.error(str(e))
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
    
    except Exception as e:
        logger.error(f'Ошибка при обработке ответа от RK модуля')
        logger.error(str(e))
        send_error_message(id_chat, id_user)
        return