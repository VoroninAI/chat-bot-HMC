from typing import Any, Union

import uuid
from libs.config import bot_config
from db.crud import tbl_homedata, tbl_users, tbl_counterdata, tbl_mdvalues
from libs.RK_requests.get_user_info import get_user_info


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

def get_metersdata(id_user, request):
    data = {
        'ticket_id': str(uuid.uuid4()),
        'request_type': 'getDeclarant',
        'request_data': {
            'PhoneNumber': request['phone_number'],
        }
    }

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

    return new_meters

def form_request_md_record(id_user, request: dict) -> dict[str, Any]:
    declarant_id = None

    if 'declarant_id' in request.keys():
        declarant_id = request['declarant_id']
    else:
        declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)

    get_user_info(id_user, id_user)

    meters_data = get_metersdata(id_user, request)

    for i in range(len(meters_data)):
        if meters_data[i]['meterId'] != None\
            and meters_data[i]['meterId'] == request['id_meter']:
            for j in range(len(meters_data[i]['values'])):
                match meters_data[i]['values'][j]['tariffType']:
                    case 1:
                        if request['counter_1'] != 0.0:
                            meters_data[i]['values'][j]['currentValue'] = float(request['counter_1'])
                            meters_data[i]['values'][j]['previousValue'] = float(request['prev_counter_1'])
                    case 2:
                        if request['counter_2'] != 0.0:
                            meters_data[i]['values'][j]['currentValue'] = float(request['counter_2'])
                            meters_data[i]['values'][j]['previousValue'] = float(request['prev_counter_2'])
                    case 3:
                        if request['counter_3'] != 0.0:
                            meters_data[i]['values'][j]['currentValue'] = float(request['counter_3'])
                            meters_data[i]['values'][j]['previousValue'] = float(request['prev_counter_3'])

    data = {
        'HouseId':      int(request['id_house']),
        'PremiseId':    int(request['id_premise']),
        'IsResidental': request['is_residential'],
        'DeclarantId':  int(declarant_id),
        'MetersData': meters_data
    }
                
    return data