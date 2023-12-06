from libs.config import bot_config, Messages
from db.crud import *
from libs.RK_requests.procces_response import is_response_correct
from libs import logger


def add_declarant(id_user: int, id_chat: int) -> (bool, str):
    """Составление запроса для отправки в RK-модуль.

    Args:
        id_user (int): идентификатор пользователя в телеграмме
        id_chat (int): идентификатор чата в телеграмме

    Returns:
        bool: True, если удалось добавить пользователя, False иначе
        str: phone_number, если неверный формат телефона, None иначе
    """
    logger.info(f'Добавление пользователя {id_user} к адресу в РосКвартале (add_declarant)')
    try:
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        fields = {
            'id_house': 'HouseId', 
            'id_premise': 'PremiseId', 
            'is_residential': 'IsResidential', 
            'last_name': 'LastName', 
            'first_name': 'FirstName', 
            'middle_name': 'MiddleName', 
            'phone_number': 'PhoneNumber'
        }

        rk_request = {}
        user_fields = set(['last_name', 'first_name', 'middle_name', 'phone_number'])

        for field_name, rk_name in fields.items():
            if not field_name in request_fields.keys():
                if field_name in user_fields:
                    return False, bot_config.fields_system_names[field_name]
                return False, None
            else:
                rk_request[rk_name] = request_fields[field_name]

        rk_request = {
            'ticket_id': 'def',
            'request_type': 'addDeclarant',
            'request_data': rk_request
        }
    except Exception as e:
        logger.error(f'Ошибка при составлении запроса в РосКвартал')
        logger.error(str(e))
        request_fields = None
        return False, None
    try:
        response = bot_config.rk(rk_request)

    except Exception as e:
        logger.error(f'Ошибка при получении информации в РосКвартале')
        logger.error(str(e))
        return False, None
    try:
        if not is_response_correct(response, id_user, id_chat):
            if response['ret_status'] == 400 and \
                response['msg'] == Messages.RK_phone_error.value:
                    return False, 'phone_number'
            return False, None

        data = response['output']
        tbl_users.update_field(bot_config.session, id_user, 'declarant_id', data['declarantId'])
        tbl_requests.set_fields(bot_config.session, id_chat, id_user, 'declarant_id', data['declarantId'])
        id_house = data['houseId']
        
        logger.info(f'Пользователь {id_user} добавлен к адресу {id_house=}')
        
        return True, None

    except Exception as e:
        logger.error(f'Ошибка при обработке ответа от RK модуля')
        logger.error(str(e))
        return False, None