from typing import Union, Final
from pydantic import BaseModel
from request_data.meters import MetersInfo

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
        DeclarantId: int
        DeclarantFullName: str
        HouseId: int
        PremiseId: int
        IsResidential: bool
        Meters: Union[MetersInfo, None] = None