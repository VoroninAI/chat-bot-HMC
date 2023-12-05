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
        MetersData: MetersInfo

    class Output(BaseModel):
        ...