import sys
sys.path.insert(0, '/home/chatbot/nsemenov/chatbot_nsemenov/src/bot')
from typing import Union, Final
from pydantic import BaseModel
from libs.rk.request_data.meters import MetersInfo

# Данные проверки адреса
class AddMDRecord:
    PREFIX: Final[str] = 'addMeteringDevicesRecord'

    class Input(BaseModel):
        HouseId: int
        PremiseId: int
        IsResidential: bool = True
        DeclarantId: int
        MetersData: list[MetersInfo]

    class Output(BaseModel):
        ...

# a = {
#     'HouseId': 12075,
#     'PremiseId': 154407,
#     'IsResidental': True,
#     'DeclarantId': 1657957,
#     'MetersData': 
#         [{'meterId': 229557, 
#          'type': 1901, 
#          'typeDescription': 'Холодное водоснабжение', 
#          'name': 'декаст осву-15 39331178', 
#          'location': None, 
#          'values': [{'tariffType': 1, 'previousValue': 66.0, 'currentValue': 70}]}]
# }
# print(AddMDRecord.Input(**a).model_dump())