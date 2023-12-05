from typing import Any, Union

import uuid
from libs.config import bot_config
from db.crud import tbl_homedata, tbl_users, tbl_counterdata

def form_request_md_record(id_user, request: dict) -> dict[str, Any]:
    homedata = tbl_homedata.get_addresses(
        bot_config.session,
        request['city'], request['street'],
        request['building'], request['apartment'],
        request['entrance'])
    
    declarant_id = tbl_users.get_declarant_id(bot_config.session, id_user)
    md_data = tbl_counterdata.get_counter_by_id()

    return {
        'HouseId': int(homedata['id_house']),
        'PremiseId': int(homedata['id_premise']),
        'IsResidental': homedata['is_residental'],
        'DeclarantId': int(declarant_id),
        'MetersData': [
            
        ]
    }
