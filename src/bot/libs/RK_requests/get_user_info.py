from bot.libs import logger
from ..config import bot_config
from db.crud import *
from .procces_response import *
from .add_declarant import add_declarant


def get_user_info(id_user, id_chat, phone_number = None):
    logger.info(f'Получение информации о пользователе {id_user} в РосКвартале (get_user_info)')
    try:
        if phone_number is None:
            request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

            if not 'phone_number' in request_fields.keys():
                # TODO: обработка этой ситуации
                return False

            phone_number = request_fields['phone_number']

        rk_request = {
            'ticket_id': 'def',
            'request_type': 'getDeclarant',
            'request_data': {
                'PhoneNumber' : phone_number,
            }
        }
    except Exception as e:
        logger.error(f'Ошибка при составлении запроса в РосКвартал')
        logger.error(str(e))
        request_fields = None
        send_error_message(id_chat, id_user)
        return False

    try:
        response = bot_config.rk(rk_request)
    except Exception as e:
        logger.error(f'Ошибка при получении информации в РосКвартале')
        logger.error(str(e))
        send_error_message(id_chat, id_user)
        return False

    try:
        if not is_response_correct(response, id_user, id_chat):
            send_error_message(id_chat, id_user)
            return False

        data = response['output']

        if not data['exists']:
            return False

        user_info = {
            'declarant_id': data['addresses'][0]['declarantId'],
            'last_name': data['addresses'][0]['declarantLastName'],
            'first_name': data['addresses'][0]['declarantFirstName'],
            'middle_name': data['addresses'][0]['declarantMiddleName']
        }

        for key, val in user_info.items():
            tbl_users.update_field(bot_config.session, id_user, key, val)
            tbl_requests.set_fields(bot_config.session, id_chat, id_user, key, val)

        for data_address in data['addresses']:
            address = {
                'is_active': True,
                'id_house': data_address['houseId'],
                'id_premise': data_address['premiseId'],
                'is_residential': data_address['isResidential'],
                'city': data_address['city'],
                'locality': data_address['locality'],
                'street': data_address['street'],
                'building': data_address['houseNumber'],
                'apartment': data_address['premiseNumber'],
                'entrance': data_address['entranceNumber'],
                'floor': data_address['floorNumber'],
            }
            id_homedata = tbl_homedata.add_dict(bot_config.session, id_user, address)

            for meter_data in data_address['meters']:
                meter = {
                    'id_meter': meter_data['meterId'],
                    'counter_type': str(meter_data['type']),
                    'type_description': meter_data['typeDescription'],
                    'name': meter_data['name'],
                    'location': meter_data['location']
                }

                for value_data in meter_data['values']:
                    meter['tariff_type'] = str(value_data['tariffType'])
                    meter['previos_value'] = value_data['previousValue']
                    meter['current_value'] = value_data['currentValue']
                    tbl_counterdata.add(bot_config.session, id_homedata, meter)

        return True
        
    except Exception as e:
        logger.error(f'Ошибка при обработке ответа от RK модуля')
        logger.error(str(e))
        send_error_message(id_chat, id_user)
        return False
