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

def form_request_md_record(id_user, request: dict) -> dict[str, Any]:
    declarant_id = None

    if 'declarant_id' in request.keys():
        declarant_id = request['declarant_id']
    else:
        declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)

    get_user_info(id_user, id_user)

    # # Сравниваем, понимаем какие показания счетчиков нужны действительно
    # TODO: найти нужный счетчик, составить запрос
    counter_values = tbl_mdvalues.get_values(bot_config.session, request['id_counterdata'])
    data = {
        'HouseId':      int(request['id_house']),
        'PremiseId':    int(request['id_premise']),
        'IsResidental': request['is_residential'],
        'DeclarantId':  int(declarant_id),
        'MetersData': [{
            'meterId':         request['id_meter'],
            'type':            request['counter_type'],
            'typeDescription': request['type_description'],
            'name':            request['name'],
            'location':        request['location'],
            'values':          []
        }]
    }
    tariff_value_name = {
        1: 'counter_1',
        2: 'counter_2',
        3: 'counter_3'
    }
    import pprint

    for value in counter_values:
        val = {
            'tariffType': value['tariff_type'],
            'previousValue': value['previos_value'],
            'currentValue': value['current_value']
        }
        count_name = tariff_value_name[value['tariff_type']]
        val['currentValue'] = float(request[count_name])
        data['MetersData'][0]['values'].append(val)

    pprint.pprint(data)
    return data