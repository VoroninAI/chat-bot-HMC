from typing import Final
from pydantic import BaseModel
from libs.rk.request_data.meters import MetersInfo

# Данные для добавления жильца
class AddDeclarant:
    PREFIX: Final[str] = 'addDeclarant'

    class Input(BaseModel):
        HouseId: int
        PremiseId: int
        IsResidential: bool = True
        # TODO: single-fullname
        LastName: str
        FirstName: str
        MiddleName: str
        PhoneNumber: str

    class Output(BaseModel):
        declarantId: int
        declarantFullName: str
        houseId: int
        premiseId: int
        isResidential: bool
        meters: list[MetersInfo] = []
