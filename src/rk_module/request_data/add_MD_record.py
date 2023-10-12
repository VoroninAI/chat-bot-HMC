from typing import Union, Final
from pydantic import BaseModel
from request_data.meters import MetersInfo

# Данные проверки адреса
class AddMDRecord:
    PREFIX: Final[str] = 'addMeteringDevicesRecord'

    class Input(BaseModel):
        HouseId: int
        PremiseId: int
        IsResidential: bool = True
        DeclarantId: int
        Meters: MetersInfo

    # TODO: уточнить у Кирилла
    class Output(BaseModel):
        ...