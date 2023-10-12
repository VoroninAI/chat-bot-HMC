from typing import Union, Final
from pydantic import BaseModel

# Данные проверки адреса
class CheckAddress:
    PREFIX: Final[str] = 'checkAddress'

    class Input(BaseModel):
        Address: str

    class Output(BaseModel):
        Exists: bool
        HouseId: Union[int, None] = None
        PremiseId: Union[int, None] = None
        IsResidential: bool