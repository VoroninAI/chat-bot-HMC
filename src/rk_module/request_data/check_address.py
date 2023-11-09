from typing import Union, Final
from pydantic import BaseModel

# Данные проверки адреса
class CheckAddress:
    PREFIX: Final[str] = 'checkAddress'

    class Input(BaseModel):
        Address: str

    class Output(BaseModel):
        exists: bool
        houseId: Union[int, None] = None
        premiseId: Union[int, None] = None
        isResidential: bool
