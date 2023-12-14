from libs.config import bot_config
from db.crud import tbl_requests, tbl_homedata
from libs.RK_requests.procces_response import send_error_message, is_response_correct
from libs import logger


def check_address(id_user , id_chat):
    """Запрос: проверка адреса.
     Составление зарпоса для отправки в RK-модуль.
     Обработка ответа от RK-модуля.

    Args:
        id_user (int): идентификатор пользователя в телеграмме
        id_chat (int): идентификатор чата в телеграмме

    Returns:
        bool: True, если адрес относится к управляющей компании, False иначе
        bool: True, если выведенно сообщение об ошибке, False иначе
    """
    logger.info(f'Проверка адреса в РосКвартале для пользователя {id_user} (check_address)')
    try:
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        address_fields = {'city': 'г. ', 
                          'locality': '',
                           'street': '', 
                           'building': 'д. ', 
                           'apartment': 'кв. ', 
                           'entrance': 'подъезд ', 
                           'floor': 'этаж'}
        
        address_text = ''

        for field in address_fields:
            if field in request_fields.keys() and \
               not request_fields[field] is None:

                address_text += request_fields[field] + ', '       

        rk_request = {
            'ticket_id': 'def',
            'request_type': 'checkAddress',
            'request_data': {
                'Address' : address_text,
            }
        }
    except Exception as e:
        logger.error(f'Ошибка при составлении запроса в РосКвартал')
        logger.error(str(e))
        return False, False

    try:
        response = bot_config.rk(rk_request)
    except Exception as e:
        logger.error(f'Ошибка при получении информации в РосКвартале')
        logger.error(str(e))
        send_error_message(id_user, id_chat)
        return False, True

    try:
        if response['ret_status'] == 400:
            return False, False
        
        if not is_response_correct(response, id_user, id_chat):
            return False, True

        data = response['output']
        if not data['exists']:
            logger.info('Адрес не валиден')
            return False, False

        if request_fields is None:
            request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        address_info = {
            'id_house': data['houseId'],
            'id_premise': data['premiseId'],
            'is_residential': data['isResidential'],
            'is_active': True
        }
        address = {}
        for field in address_fields.keys():
            if field in request_fields.keys():
                address[field] = request_fields[field]

        address.update(address_info)
        id_homedata = tbl_homedata.add_dict(bot_config.session, id_user, address)
        address_info['id_homedata'] = id_homedata

        tbl_requests.update_fields(bot_config.session, id_chat, address_info)

        logger.info('Адрес валиден')
        return True, False

    except Exception as e:
        logger.error(f'Ошибка при обработке ответа от RK модуля')
        logger.error(str(e))
        return False, False