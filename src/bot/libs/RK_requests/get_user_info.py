from bot.libs import logger
from ..config import bot_config
from db.crud import *
from .procces_response import *
from .add_declarant import add_declarant


def get_user_info(id_user , id_chat, phone_number = None):
    print('get_user_info')
    try:
        if phone_number is None:
            request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

            if not 'phone_number' in request_fields.keys():
                # TODO: обработка этой ситуации
                return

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
        return

    try:
        response = bot_config.rk(rk_request)
    except Exception as e:
        logger.error(f'Ошибка при получении информации в РосКвартале')
        logger.error(str(e))
        send_error_message(id_chat, id_user)
        return

    try:
        if not is_response_correct(response, id_user, id_chat):
            send_error_message(id_chat, id_user)
            return

        data = response['output']
        if not data['Exists']:
            add_declarant(id_user, id_chat) # TODO: написать обработку ответа от функции
            # TODO:  получить ФИО добавить пользователя
            #TODO: вывод сообщения
            return

        if request_fields is None:
            request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        user_info = {
            'declarant_id': data['Addresses'][0]['declarantId'],
            'last_name': data['Addresses'][0]['declarantLastName'],
            'first_name': data['Addresses'][0]['declarantFirstName'],
            'middle_name': data['Addresses'][0]['declarantMiddleName']
        }

        for key, val in user_info.keys():
            tbl_users.update_field(bot_config.session, id_user, key, val)
            
            if not request_fields in None and \
                (not key in request_fields.keys() or \
                 request_fields[key] == '' or \
                 request_fields[key] is None):

                tbl_requests.set_fields(bot_config.session, id_chat, id_user, key, val)
        

        for data_address in data['Addresses']:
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
            print(f'{id_homedata=}')

            for meter_data in data_address['Meters']:
                # TODO: прасить и записывать в БД Values
                meter = {
                    'id_meter': meter_data['MeterId'],
                    'counter_type': meter_data['Type'],
                    'type_description': meter_data['TypeDescription'],
                    'name': meter_data['Name'],
                    'location': meter_data['Location']
                }

                id_meter = tbl_counterdata.add(bot_config.session, id_homedata, meter)

                for value_data in meter_data['Values']:
                    value = {
                        'tariff_type': value_data['TariffType'],
                        'previous_value': value_data['PreviousValue'],
                        'current_value': value_data['CurrentValue']
                    }

    
    except Exception as e:
        logger.error(f'Ошибка при обработке ответа от RK модуля')
        logger.error(str(e))
        send_error_message(id_chat, id_user)
        return
