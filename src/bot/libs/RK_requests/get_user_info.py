from ..config import bot_config
from db.crud import *
from .procces_response import *


def get_user_info(id_user , id_chat):
    declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)
    
    if not declarant_id is None:
        return

    request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

    if not 'phone_number' in request_fields.keys():
        return

    rk_request = {
        'ticket_id': 'def',
        'request_type': 'getDeclarant',
        'request_data': {
            'PhoneNumber' : request_fields['phone_number'],
        }
    }

    try:
        response = bot_config.rk(rk_request)
        print(response)

    except Exception as e:
        print(f'Ошибка при получении информации о человеке: {e}')
        send_error_message(id_chat, id_user)
        return

