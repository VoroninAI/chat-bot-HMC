from typing import Any, Union

import uuid
from libs.config import bot_config
from db.crud import tbl_homedata, tbl_users, tbl_counterdata

def get_houses_premises_meters(data: list) -> list:
    output = []
    for item in data:
        if 'houseId' in item.keys()\
            and 'premiseId' in item.keys()\
            and 'meters' in item.keys()\
            and len(item['meters']) != 0:
            output.append([
                item['houseId'],
                item['premiseId'],
                item['meters']]
            )

    return output

def form_request_md_record(id_user, request: dict) -> dict[str, Any]:    
    declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)
    # формирование и отправка запроса в Росквартал на получение данных по счетчикам
    data = {
        'ticket_id': str(uuid.uuid4()),
        'request_type': 'getDeclarant',
        'request_data': {
            'PhoneNumber': request['phone_number'],
        }
    }

    # Получаем новые данные от Росквартала
    output = bot_config.RK(data)
    houses_premises_meters = get_houses_premises_meters(output['output']['addresses'])
    
    # Получаем текущие данные по пользователю
    real_house, real_premise, _ = tbl_homedata.get_house_premise_ids(bot_config.session, id_user, {'id_homedata': request['id_homedata']}) 
    
    # Сравниваем, понимаем какие показания счетчиков нужны действительно
    new_meters = None
    for house, premise, meters in houses_premises_meters:
        if house == real_house and real_premise == premise:
            new_meters = meters
            break

    # print('*'*50)
    # print(meters)

    for i in range(len(meters)):
        if new_meters[i]['meterId'] == request['id_meter']:
            new_meters[i]['values'][0]['currentValue'] = float(request['count'])
            # print('x')
            break
    
    return {
        'HouseId': int(request['id_house']),
        'PremiseId': int(request['id_premise']),
        'IsResidental': request['is_residential'],
        'DeclarantId': int(declarant_id),
        'MetersData': new_meters
    }
