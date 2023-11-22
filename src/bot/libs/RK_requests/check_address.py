from ..config import bot_config
from db.crud import *
from .procces_response import *
import ..logger


def is_address_correct(id_user , id_chat):
    try:
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)
        
        if 'id_house' in request_fields.keys():
            return True

        address_fields = ['city', 'locality', 'street', 'building', 'apartment', 'entrance', 'floor']
        
        address_text = ''

        for field in address_fields:
            if field in request_fields.keys():
                address_text += request_fields[field] + ', '       

        rk_request = {
            'ticket_id': 'def',
            'request_type': 'checkAddress',
            'request_data': {
                'Address' : address_text,
            }
        }
    except Exception as e:
        logger.error(f'Ошибка при составлении запроса в РосКвартал: {e}')
        request_fields = None
        return False

    try:
        response = bot_config.rk(rk_request)
    except Exception as e:
        logger.error(f'Ошибка при получении информации в РосКвартале: {e}')
        return False

    try:
        if not is_response_correct(response, id_user, id_chat):
            return False

        data = response['output']
        if not data['Exists']:
            return False

        if request_fields is None:
            request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        user_info = {
            'declarant_id': data['HouseId'],
            'last_name': data['PremiseId'],
            'first_name': data['IsResidential']
        }

        for key, val in user_info.keys():            
            if not request_fields in None and \
                (not key in request_fields.keys() or \
                 request_fields[key] == '' or \
                 request_fields[key] is None):

                tbl_requests.set_fields(bot_config.session, id_chat, id_user, key, val)
        return True
    
    except Exception as e:
        logger.error(f'Ошибка при обработке ответа от RK модуля: {e}')
        return False
